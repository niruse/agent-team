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
  places, other projects' and services' names). Set REQUIRE_DENY_LIST=1 in CI so a missing list
  fails instead of skipping.
"""
import os
import re
import struct
import subprocess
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
                 "news.sulat.com")            # public: the article the team's design rules are taken from
BARE_ONLY = ("onrender.com",)   # the hosting domain may be named; a service's own host name under it may not
FAKE_ID = "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"   # the made-up id this file's own examples use
VENDORED = {"app/static/vendor/three.module.min.js", "app/static/vendor/LICENSE.three.txt"}   # third-party, pinned by hash
BINARY = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2", ".pdf"}
PNG_TEXT_CHUNKS = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}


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
    return found


def deny_list() -> list[str]:
    return [word.strip().lower() for word in os.environ.get("PRIVATE_DENY_LIST", "").split(",") if word.strip()]


def denied(text: str, words: list[str]) -> list[str]:
    lowered = text.lower()
    return [word for word in words if re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", lowered)]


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


def test_no_private_data_in_any_file_git_would_publish():
    files = published_files()
    assert len(files) > 20
    assert ROOT / "docs" / "brief.md" not in files       # the brief holds real ids: it is ignored, never committed
    bad = {}
    for path in files:
        relative = str(path.relative_to(ROOT))
        if path.suffix.lower() in BINARY or relative == SELF or path.suffix == ".lock" or relative in VENDORED:
            continue      # a vendored file is checked by its hash instead (tests/test_office.py)
        found = findings(path.read_text(encoding="utf-8", errors="replace"))
        if found:
            bad[relative] = found
    assert bad == {}


def test_lock_files_hold_only_pins_and_hashes():
    for name in ("requirements.lock", "requirements-dev.lock"):
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            assert re.match(r"^(#.*|[A-Za-z0-9_.-]+==\S+ \\|    --hash=sha256:[0-9a-f]{64}( \\)?)$", line), line


def test_images_carry_no_metadata_and_only_known_types_are_published():
    images = [p for p in published_files() if p.suffix.lower() in BINARY]
    assert images and all(p.suffix.lower() == ".png" for p in images)
    for path in images:
        hidden = PNG_TEXT_CHUNKS & set(png_chunks(path.read_bytes()))
        assert not hidden, (path.name, hidden)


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
            # In an image only real text counts: runs of six or more printable characters. Compressed
            # pixel data, read as text, holds every short word by chance.
            data = b" ".join(re.findall(rb"[\x20-\x7e]{6,}", data))
        text = data.decode("utf-8", errors="replace") + " " + path.name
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


def test_png_metadata_is_detected():
    def chunk(kind: bytes, data: bytes = b"") -> bytes:
        return struct.pack(">I", len(data)) + kind + data + b"\x00\x00\x00\x00"
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", b"\x00" * 13) + chunk(b"tEXt", b"Author\x00Someone") + chunk(b"IEND")
    assert png_chunks(png) == [b"IHDR", b"tEXt", b"IEND"]


HOME_PATH = re.compile(r"(?:/home/|/Users/|/root/|[A-Za-z]:\\\\Users\\\\)[A-Za-z0-9._-]+")


def test_no_home_directory_path_in_any_published_file_or_in_history():
    """Review S5: a path under someone's home folder names a user and a machine."""
    assert HOME_PATH.search("see /home/someone/project") and HOME_PATH.search("C:\\\\Users\\\\someone")
    bad = [str(p.relative_to(ROOT)) for p in published_files()
           if p.suffix.lower() not in BINARY and str(p.relative_to(ROOT)) != SELF
           and HOME_PATH.search(p.read_text(encoding="utf-8", errors="replace"))]
    assert bad == []
    own = (ROOT / SELF).read_text(encoding="utf-8").splitlines()
    assert not [line for line in history_added_lines().splitlines() if HOME_PATH.search(line) and line not in own]
