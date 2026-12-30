"""Rule 13: this repository is public, so nothing private may be in it, in files or in history.

What is scanned: every file git would publish (text and images) and every line ever added in any
commit, plus commit authors and messages. What fails the test:
- an email address other than a noreply one;
- a string shaped like a storage id (25 or more id characters mixing capitals, small letters and
  digits), wherever it stands;
- a phone number;
- a host name that is not on the short allow-list below;
- text hidden in an image (metadata chunks);
- any word of the private deny list. The list itself is private, so it is not in the repository:
  it comes from the PRIVATE_DENY_LIST environment variable (comma separated: personal names,
  places, other projects' and services' names). Set REQUIRE_DENY_LIST=1 so that a missing list
  fails instead of skipping.
"""
import hashlib
import os
import re
import struct
import subprocess
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SELF = "tests/test_no_private_data.py"

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
NOREPLY = re.compile(r"@(users\.)?noreply\.[a-z.]+$|^noreply@", re.IGNORECASE)
ID_LIKE = re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{25,}(?![A-Za-z0-9_-])")
PHONE = re.compile(r"(?<![\w.#-])(?:\+\d{1,3}[ -]?\d{1,3}[ -]?\d{3}[ -]?\d{4}|0\d{1,2}[ -]?\d{3}[ -]?\d{4})(?![\w-])")
HOST = re.compile(r"(?<![\w@.-])((?:[a-z0-9-]+\.)+(?:com|org|net|io|xyz|il|co\.uk))(?![\w-])", re.IGNORECASE)
ALLOWED_HOSTS = ("pypi.org", "github.com", "users.noreply.github.com", "googleapis.com", "drive.google.com",
                 "example.com", "example.org", "example.net", "render.com",
                 "registry.npmjs.org",        # public: where the vendored browser library was taken from
                 "dl.google.com", "developer.android.com",      # public: Google's index of the Android packages, and their terms
                 "news.sulat.com",            # public: the article the team's design rules are taken from
                 "agent-team-demo.onrender.com")   # public: this project's own demo, linked from the README
BARE_ONLY = ("onrender.com",)   # the hosting domain may be named; a service's own host name under it may not
FAKE_ID = "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"   # the made-up id this file's own examples use
# Third-party files are not scanned as text; instead each is pinned to the exact bytes that were checked.
VENDORED = {
    "app/static/vendor/three.module.min.js": "08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7",
    "app/static/vendor/LICENSE.three.txt": "4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454",
    "tests/browser/vendor/axe.min.js": "29348999450cdf2849a8e70b7912fc2da85a849da39c0d0d5394f51d4a9ed95c",
    "tests/browser/vendor/LICENSE-3RD-PARTY.axe.txt": "4f8563870d0fca38bbc3e00b6f670cb7fa9f380ba9f26a7f7d1184a6b18b1653",
    "tests/browser/vendor/LICENSE.axe.txt": "af175b9d96ee93c21a036152e1b905b0b95304d4ae8c2c921c7609100ba8df7e",
}
HOME_PATH = re.compile(r"(?:/home/|/Users/|/root/|[A-Za-z]:\\+Users\\+)[A-Za-z0-9._-]+")     # names a user and a machine
LOCK_FILES = ("requirements.lock", "requirements-dev.lock")      # the only files skipped for being lock files, by exact path
BINARY = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2", ".pdf"}
PNG_CHUNKS = (b"IHDR", b"IDAT", b"IEND")       # all a screenshot needs; anything else could carry text


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True,
                          encoding="utf-8", errors="replace").stdout


def published_files() -> list[Path]:
    out = git("ls-files", "--cached", "--others", "--exclude-standard")
    return [ROOT / line for line in out.splitlines() if line and (ROOT / line).is_file()]


def id_like(text: str) -> list[str]:
    return [m.group(0) for m in ID_LIKE.finditer(text)
            if re.search(r"[A-Z]", m.group(0)) and re.search(r"[a-z]", m.group(0)) and re.search(r"\d", m.group(0))]


def bad_hosts(text: str) -> list[str]:
    found = []
    for match in HOST.finditer(text):
        host = match.group(1).lower()
        if host not in BARE_ONLY and not any(host == ok or host.endswith("." + ok) for ok in ALLOWED_HOSTS):
            found.append(host)
    return found


def findings(text: str) -> list[str]:
    found = [f"email {m.group(0)}" for m in EMAIL.finditer(text) if not NOREPLY.search(m.group(0))]
    found += [f"id-like string {value[:6]}..." for value in id_like(text)]
    found += [f"phone {m.group(0)}" for m in PHONE.finditer(text)]
    found += [f"host {host}" for host in bad_hosts(text)]
    found += [f"home path {m.group(0)}" for m in HOME_PATH.finditer(text)]
    return found


def deny_list() -> list[str]:
    return [word.strip().lower() for word in os.environ.get("PRIVATE_DENY_LIST", "").split(",") if word.strip()]


def denied(text: str, words: list[str]) -> list[str]:
    """Deny-listed words that stand as whole words, in any script (Latin, Hebrew, ...)."""
    lowered = text.lower()
    return [word for word in words if re.search(r"(?<![^\W_])" + re.escape(word) + r"(?![^\W_])", lowered)]


def text_problems(data: bytes) -> list[str]:
    """A published text file must be plain UTF-8: no zero bytes, no other encoding to hide words in."""
    found = []
    if b"\x00" in data:
        found.append("zero byte")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        found.append("UTF-16 byte order mark")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        found.append("not UTF-8")
    return found


def png_problems(data: bytes) -> list[str]:
    """Why a PNG is refused. Accepted: the signature, one IHDR, IDAT chunks, one IEND, nothing after
    it, every checksum right, plain 8-bit RGB or RGBA, and pixel data of exactly the size the header
    says. That leaves no place for text of any length, encoding or script."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return ["not a PNG"]
    found, kinds, pixels, at, header = [], [], b"", 8, None
    while at < len(data):
        if at + 12 > len(data):
            found.append("cut chunk"); break
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + length]
        if len(body) != length or at + 12 + length > len(data):
            found.append("cut chunk"); break
        if zlib.crc32(kind + body) != struct.unpack(">I", data[at + 8 + length:at + 12 + length])[0]:
            found.append(f"bad checksum in {kind!r}")
        kinds.append(kind)
        if kind == b"IHDR":
            header = body
        elif kind == b"IDAT":
            pixels += body
        at += 12 + length
        if kind == b"IEND":
            break
    if at != len(data):
        found.append("bytes after the end of the image")
    for kind in kinds:
        if kind not in PNG_CHUNKS:
            found.append(f"chunk {kind!r} is not allowed")
    if kinds[:1] != [b"IHDR"] or kinds[-1:] != [b"IEND"] or kinds.count(b"IHDR") != 1 or kinds.count(b"IEND") != 1 or b"IDAT" not in kinds:
        found.append("chunks out of order")
    if kinds and any(k != b"IDAT" for k in kinds[1:-1]):
        found.append("something between the pixel chunks")
    if header is None or len(header) != 13:
        return found + ["no header"]
    width, height, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", header)
    if depth != 8 or colour not in (2, 6) or interlace != 0:
        return found + ["not plain 8-bit RGB or RGBA"]
    try:
        unpacker = zlib.decompressobj()
        raw = unpacker.decompress(pixels) + unpacker.flush()
    except zlib.error:
        return found + ["pixel data is not valid"]
    if not unpacker.eof or unpacker.unused_data or unpacker.unconsumed_tail:
        found.append("extra bytes in the pixel data")
    if len(raw) != height * (1 + width * (3 if colour == 2 else 4)):
        found.append("pixel data is not the size the header says")
    return found


def png_pixels(data: bytes) -> bytes:
    at, pixels = 8, b""
    while at + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        if kind == b"IDAT":
            pixels += data[at + 8:at + 8 + length]
        at += 12 + length
    return zlib.decompress(pixels)


def png_chunks(data: bytes) -> list[bytes]:
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    chunks, at = [], 8
    while at + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        chunks.append(kind)
        at += 12 + length
    return chunks


def history_added_lines() -> str:
    """Every line any commit ever added, on every branch, with commit messages."""
    patch = git("log", "--all", "-p", "--no-color", "--format=commit %H%n%an <%ae>%n%cn <%ce>%n%B")
    keep = [line[1:] for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++")]
    keep += [line for line in patch.splitlines() if not line.startswith(("+", "-", " ", "@@", "diff ", "index "))]
    return "\n".join(keep)


def scanned_as_text(relative: str) -> bool:
    """Every published file is read as text, except images (checked by structure), this file, the two
    real lock files (checked line by line below) and vendored files (checked by their hash)."""
    return not (Path(relative).suffix.lower() in BINARY or relative == SELF or relative in LOCK_FILES or relative in VENDORED)


def test_no_private_data_in_any_file_git_would_publish():
    files = published_files()
    assert len(files) > 20
    assert ROOT / "docs" / "brief.md" not in files       # the brief holds real ids: it is ignored, never committed
    bad = {}
    for path in files:
        relative = str(path.relative_to(ROOT))
        if not scanned_as_text(relative):
            continue
        data = path.read_bytes()
        found = text_problems(data) + findings(data.decode("utf-8", errors="replace"))
        if found:
            bad[relative] = found
    assert bad == {}


def test_lock_files_hold_only_pins_and_hashes():
    for name in LOCK_FILES:
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            assert re.match(r"^(#.*|[A-Za-z0-9_.-]+==\S+ \\|    --hash=sha256:[0-9a-f]{64}( \\)?)$", line), line


def test_vendored_files_are_exactly_the_checked_ones():
    """Review O6: a file that is not scanned must not be able to change. One added byte fails this."""
    for name, digest in VENDORED.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    vendor = sorted(str(p.relative_to(ROOT)) for p in [*(ROOT / "app" / "static" / "vendor").iterdir(), *(ROOT / "tests" / "browser" / "vendor").iterdir()])
    assert vendor == sorted(VENDORED)


def test_images_are_pixel_data_only():
    images = [p for p in published_files() if p.suffix.lower() in BINARY]
    assert images and all(p.suffix.lower() == ".png" for p in images)
    for path in images:
        assert png_problems(path.read_bytes()) == [], path.name


def test_history_holds_no_private_data_either():
    added = history_added_lines()
    own = (ROOT / SELF).read_text(encoding="utf-8")
    lock_line = re.compile(r"^\s*--hash=sha256:[0-9a-f]{64}")
    vendored = set()
    for name in VENDORED:
        vendored.update((ROOT / name).read_text(encoding="utf-8", errors="replace").splitlines())
    lines = [line for line in added.splitlines()
             if line not in own.splitlines() and not lock_line.match(line) and FAKE_ID not in line and line not in vendored]
    assert findings("\n".join(lines)) == []
    for address in EMAIL.findall(git("log", "--all", "--format=%an <%ae> %cn <%ce>")):
        assert NOREPLY.search(address), address
    assert git("log", "--all", "--oneline", "--", "docs/brief.md").strip() == ""


def test_deny_list_words_are_nowhere_in_files_images_or_history():
    words = deny_list()
    if not words:
        if os.environ.get("REQUIRE_DENY_LIST") == "1":
            pytest.fail("REQUIRE_DENY_LIST=1 but PRIVATE_DENY_LIST is empty")
        pytest.skip("PRIVATE_DENY_LIST is not set (the list is private and is not kept in the repository)")
    bad = {}
    for path in published_files():
        data = path.read_bytes()
        if path.suffix.lower() in BINARY:
            # test_images_are_pixel_data_only leaves an image no place for text except the pixel
            # values themselves. Those are searched for the longer words only (plain and as UTF-16):
            # megabytes of pixel values hold every three-letter word by chance.
            raw = png_pixels(data)
            long_words = [word for word in words if len(word) >= 6]
            text = raw.decode("latin-1") + " " + raw.decode("utf-16-le", errors="replace") + " " + raw.replace(b"\x00", b"").decode("latin-1")
            hit = denied(text, long_words) + denied(str(path.relative_to(ROOT)), words)
            if hit:
                bad[str(path.relative_to(ROOT))] = len(hit)
            continue
        text = data.decode("utf-8", errors="replace") + " " + str(path.relative_to(ROOT))      # folder names count too
        hit = denied(text, words)
        if hit:
            bad[str(path.relative_to(ROOT))] = len(hit)      # the words themselves are not printed
    assert bad == {}
    assert len(denied(history_added_lines(), words)) == 0


@pytest.mark.parametrize("text", [
    "write to someone@example.com",
    "fileId: 1AbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "the folder id `1AbCdEfGhIjKlMnOpQrStUvWxYz012345`",
    "| agent `manager` | `1AbCdEfGhIjKlMnOpQrStUvWxYz012345` |",          # a bare id in a table cell
    "1AbCdEfGhIjKlMnOpQrStUvWxYz012345",                                  # a bare id on its own
    "https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz012345/view",
    "call 052-1234567",
    "call +972 52 123 4567",
    "see my-other-site.onrender.com",
    "https://some-family-site.xyz/page",
    "host: internal.corp.co.il",
    "see /home/someone/project/notes.txt",                                # a home folder names a user and a machine
    "open /Users/someone/Desktop",
    "C:\\Users\\someone\\Documents",
    "cd /root/work",
])
def test_the_scanner_catches_private_data(text):
    assert findings(text)


@pytest.mark.parametrize("text", [
    "agent-team@users.noreply.github.com",
    "fastapi==0.168.1\nuvicorn==0.58.0\ngoogle-auth==2.63.7\nrequests==2.34.2",
    "    --hash=sha256:0a30ef8f5322a4173720ae6712dc9a5e58f5a19868f3f167b4b5778db066c2b5",
    "default-src 'none'; script-src 'self'; frame-ancestors 'none'",
    "Strict-Transport-Security: max-age=31536000; includeSubDomains",
    '"deadline": "2026-12-29T07:20:00+02:00"',
    'data-id="T-002" id="refresh-toggle" grid-template-columns: 320px 1fr',
    "--late: #A3241B; contrast 14.22 and 15.04; max width 1120px",
    "drive-file-id-agent-developer",
    "def test_invalid_cards_are_last_dashed_and_have_no_details():",
    "test_folder_ids_are_remembered_so_a_refresh_is_one_call_per_folder",
    "https://www.googleapis.com/auth/drive.metadata.readonly and https://pypi.org/pypi/x/1/json",
    "https://github.com/fastapi/fastapi and board.example.com and evil.example",
    "uvicorn app.main:app; self.app(scope); settings.demo; strings.py; re.compile(x); response.json()",
    "https://oauth2.googleapis.com/token",
])
def test_the_scanner_has_no_false_positives(text):
    assert findings(text) == []


def test_the_deny_list_matcher():
    assert denied("written by Dana Levi in Haifa", ["dana", "haifa"]) == ["dana", "haifa"]
    assert denied("a pedantic chaifa", ["dana", "haifa"]) == []          # whole words only
    assert denied("anything", []) == []


def make_png(extra: bytes = b"", after: bytes = b"", pad_pixels: bytes = b"", colour: int = 2) -> bytes:
    """A valid 2x1 image, optionally with an extra chunk before IEND, bytes after the end, or extra pixel bytes."""
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    header = struct.pack(">IIBBBBB", 2, 1, 8, colour, 0, 0, 0)
    raw = b"\x00" + bytes(range(6 if colour == 2 else 8)) + pad_pixels
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + extra + chunk(b"IEND", b"") + after


def text_chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def test_a_clean_image_passes():
    assert png_problems(make_png()) == [] and png_problems(make_png(colour=6)) == []


@pytest.mark.parametrize("name, image", [
    ("a word in a run shorter than six characters", make_png(extra=text_chunk(b"tEXt", b"A\x00dana"))),
    ("a word split by a zero byte", make_png(extra=text_chunk(b"tEXt", b"Author\x00d\x00a\x00n\x00a"))),
    ("a word written as UTF-16", make_png(extra=text_chunk(b"iTXt", "dana".encode("utf-16-le")))),
    ("a word in Hebrew", make_png(extra=text_chunk(b"zTXt", "\u05d3\u05e0\u05d4".encode("utf-8")))),
    ("a chunk type nobody knows", make_png(extra=text_chunk(b"prVt", b"dana"))),
    ("bytes after the end of the image", make_png(after=b"dana")),
    ("a second image after the end", make_png(after=make_png())),
    ("text hidden as extra pixel bytes", make_png(pad_pixels=b"dana")),
    ("text inside the compressed stream's tail", make_png()[:-12] + b"dana" + make_png()[-12:]),
    ("a time stamp", make_png(extra=text_chunk(b"tIME", b"\x07\xea\x0c\x1d\x08\x00\x00"))),
    ("camera data", make_png(extra=text_chunk(b"eXIf", b"MM\x00*"))),
    ("a palette image", make_png(colour=3)),
])
def test_the_reviewers_image_bypasses_are_refused(name, image):
    """Review O6 (b) and (c): each of these passed the old scan."""
    assert png_problems(image) != [], name


def test_the_reviewers_licence_bypass_is_refused():
    """Review O6 (a): private data appended to the vendored licence file changes its hash."""
    for name, digest in VENDORED.items():
        data = (ROOT / name).read_bytes()
        for added in (b"\nsomeone@example.com", b"\n052-1234567", b" ", b"\n"):
            assert hashlib.sha256(data + added).hexdigest() != digest


@pytest.mark.parametrize("data", ["dana".encode("utf-16"), "dana".encode("utf-16-le"), b"da\x00na", b"\xff\xfe\x00", "\u05d3\u05e0\u05d4".encode("utf-16-be"), b"caf\xe9"])
def test_text_files_cannot_hide_words_in_another_encoding(data):
    assert text_problems(data) != []
    assert text_problems("plain text, \u05e2\u05d1\u05e8\u05d9\u05ea too".encode("utf-8")) == []


def test_the_deny_list_matches_hebrew_and_short_words():
    assert denied("\u05e0\u05db\u05ea\u05d1 \u05e2\u05dc \u05d9\u05d3\u05d9 \u05d3\u05e0\u05d4.", ["\u05d3\u05e0\u05d4"]) == ["\u05d3\u05e0\u05d4"]
    assert denied("\u05de\u05d3\u05e0\u05d4\u05dc", ["\u05d3\u05e0\u05d4"]) == []            # inside a longer Hebrew word
    assert denied("by dan, here", ["dan"]) == ["dan"] and denied("danish", ["dan"]) == [] and denied("dan_x", ["dan"]) == ["dan"]




# ---- the fifth review's bypasses (U2) ----

def test_only_the_two_real_lock_files_are_skipped():
    assert not scanned_as_text("requirements.lock") and not scanned_as_text("requirements-dev.lock")
    for name in ("notes.lock", "docs/requirements.lock", "app/anything.lock", "Requirements.lock"):
        assert scanned_as_text(name), name
    assert findings("write to someone@example.com or call 052-1234567")      # ... so this, in such a file, is found


def test_a_deny_listed_folder_name_is_found():
    assert denied("docs/dana/plan.md", ["dana"]) == ["dana"] and denied("dana-notes/readme.md", ["dana"]) == ["dana"]
    assert denied("docs/pedana/plan.md", ["dana"]) == []


def test_a_home_directory_path_is_found_in_files_and_history():
    assert [found for found in findings("log: /home/someone/app started") if found.startswith("home path")]
    assert HOME_PATH.search("see /home/someone/project") and HOME_PATH.search("C:\\\\Users\\\\someone")
    assert findings("https://example.com/home/") == [] and findings("the home page and /homework") == []
