"""The Android checks without a phone (docs/android.md): the switch and the terms, the workflow's shape, and the code that
speaks to `adb` and to the browser, against stand-ins. Nothing here reaches the network or downloads anything."""
import json
import os
import re
import socket
import struct
import subprocess
import sys
import threading
from datetime import date
from pathlib import Path

import pytest

from tests.android import adb, devtools, phone, terms

ROOT = Path(__file__).parent.parent
HERE = ROOT / "tests" / "android"
WORKFLOW = (ROOT / ".github" / "workflows" / "android.yml").read_text(encoding="utf-8")
CODE = re.sub(r"(?m)(^|\s)#.*$", "", WORKFLOW)
SAID = terms.machine()
TODAY = date(2030, 3, 10)


# ---- the terms ----

TEXT = "The terms\n\nApril 28, 2026\n"
YES = {"EMULATOR_FILE": "emulator-1.zip", "EMULATOR_SHA1": "a" * 40, "IMAGE_FILE": "sys-img/play/image-1.zip", "IMAGE_SHA1": "b" * 40, "LICENCE": "sdk-licence",
       "TERMS_DATE": "2026-04-28", "TERMS_SHA1": terms.hashlib.sha1(TEXT.encode()).hexdigest(), "ACCEPTED": "2030-03-01"}


def index(file: str, checksum: str, text: str = TEXT, licence: str = "sdk-licence", channel: str = "channel-0") -> str:
    return (f'<x><license id="sdk-licence">{text}</license><license id="another">Other</license><remotePackage path="p"><uses-license ref="{licence}"/><channelRef ref="{channel}"/>'
            f"<archives><archive><complete><size>1</size><checksum>{checksum}</checksum><url>{file}</url></complete></archive></archives></remotePackage></x>")


@pytest.fixture
def google(monkeypatch):
    """Google's three public pages, which each test changes in its own way."""
    pages = {terms.PAGE: "<p>Last updated April 28, 2026</p>", terms.FILES + "repository2-3.xml": index("emulator-1.zip", "a" * 40),
             terms.FILES + "sys-img/play/sys-img2-3.xml": index("image-1.zip", "b" * 40)}
    monkeypatch.setattr(terms, "fetch", lambda address: pages[address])
    return pages


def test_accepted_and_unchanged_terms_are_in_order(google):
    assert terms.problems(YES, TODAY) == []
    google[terms.FILES + "sys-img/play/sys-img2-3.xml"] = index("image-2.zip", "c" * 40)          # a newer one is out: ours is still pinned by our own checksum
    assert terms.problems(YES, TODAY) == []


@pytest.mark.parametrize("accepted, why", [("", "has not accepted"), ("yes", "has not accepted"), ("2026-04-27", "before the terms"), ("2030-03-11", "in the future")])
def test_without_the_operators_yes_google_is_not_even_asked(monkeypatch, accepted, why):
    monkeypatch.setattr(terms, "fetch", lambda address: pytest.fail("asked"))
    found = terms.problems({**YES, "ACCEPTED": accepted}, TODAY)
    assert len(found) == 1 and why in found[0]


@pytest.mark.parametrize("place, page, why", [
    (terms.PAGE, "Last updated May 1, 2027", "no longer those of 2026-04-28: ask the operator again"),
    (terms.FILES + "repository2-3.xml", index("emulator-1.zip", "a" * 40, text=TEXT + "One more duty."), "emulator-1.zip have changed: ask the operator again"),
    (terms.FILES + "sys-img/play/sys-img2-3.xml", index("image-1.zip", "b" * 40, text="x"), "image-1.zip have changed: ask the operator again"),
    (terms.FILES + "repository2-3.xml", index("emulator-1.zip", "a" * 40, licence="another"), "under another licence (another)"),
    (terms.FILES + "repository2-3.xml", index("emulator-1.zip", "c" * 40), "another checksum"),
    (terms.FILES + "repository2-3.xml", index("emulator-1.zip", "a" * 40, channel="channel-2"), "not a stable release"),
    (terms.FILES + "repository2-3.xml", "<x/>", "have changed"),
])
def test_changed_terms_or_files_stop_it(google, place, page, why):
    google[place] = page
    found = terms.problems(YES, TODAY)
    assert len(found) == 1 and why in found[0], found


def test_when_google_does_not_answer_nothing_is_downloaded(monkeypatch, capsys):
    monkeypatch.setattr(terms, "machine", lambda: {**YES, "ACCEPTED": "2026-05-01"})
    monkeypatch.setattr(terms, "fetch", lambda address: (_ for _ in ()).throw(OSError("down")))
    assert terms.main() == 1 and "could not be checked" in capsys.readouterr().err


def test_the_machine_is_described_in_one_place_and_completely():
    assert set(SAID) == {"EMULATOR_FILE", "EMULATOR_SHA1", "IMAGE_FILE", "IMAGE_SHA1", "IMAGE_PLACE", "BROWSER", "LICENCE", "TERMS_DATE", "TERMS_SHA1", "ACCEPTED"}
    assert all(re.fullmatch("[0-9a-f]{40}", SAID[name]) for name in SAID if name.endswith("_SHA1"))
    assert SAID["LICENCE"] == "android-sdk-license" and "playstore" in SAID["IMAGE_FILE"] and SAID["IMAGE_PLACE"].split("/")[1] == SAID["IMAGE_FILE"].split("/")[1]
    for path in (*HERE.glob("*.py"), HERE / "emulator.sh", ROOT / ".github" / "workflows" / "android.yml"):
        text = path.read_text(encoding="utf-8")
        assert not any(SAID[name] in text for name in ("EMULATOR_FILE", "IMAGE_FILE", "IMAGE_PLACE", "BROWSER")), path.name


def test_the_yes_in_the_document_is_the_one_that_counts():
    text = (ROOT / "docs" / "android.md").read_text(encoding="utf-8")
    row = re.search(r"(?m)^ *\| (\S.*?) \| Android SDK licence: .*?page (\d{4}-\d\d-\d\d).*?packages (\d{4}-\d\d-\d\d).*? \| (.+?) \|$", text)
    assert row and row[1] == (SAID["ACCEPTED"] or "not given yet") and row[2] == SAID["TERMS_DATE"] and row[3] in (HERE / "machine.env").read_text(encoding="utf-8")


# ---- the emulator's script ----

def script(tmp_path, folder=HERE, **env) -> subprocess.CompletedProcess:
    """With programs of our own in the place of everything that could download or start something."""
    programs = tmp_path / "programs"
    programs.mkdir(exist_ok=True)
    for name in ("curl", "sudo", "nohup", "unzip"):
        (programs / name).write_text(f"#!/bin/sh\necho {name} >> {tmp_path}/ran\nexit 1\n")
        (programs / name).chmod(0o755)
    return subprocess.run(["bash", str(folder / "emulator.sh"), str(tmp_path / "place")], capture_output=True, text=True,
                          env={"PATH": f"{programs}:{os.environ['PATH']}", "PYTHON": sys.executable, "ANDROID_HOME": str(tmp_path), **env})


@pytest.mark.parametrize("env", [{}, {"ANDROID_CHECKS": "off"}, {"ANDROID_CHECKS": "ON"}, {"ANDROID_CHECKS": ""}])
def test_off_is_the_default_and_then_nothing_happens(tmp_path, env):
    done = script(tmp_path, **env)
    assert done.returncode == 1 and "Android checks are off" in done.stderr and not (tmp_path / "ran").exists() and not (tmp_path / "place").exists()


def test_the_terms_are_asked_about_before_anything_is_downloaded():
    text = (HERE / "emulator.sh").read_text(encoding="utf-8")
    assert "set -euo pipefail" in text and text.index("terms.py\"") < text.index("curl ") and text.count("curl ") == 1
    assert text.index("curl ") < text.index("sha1sum --check --strict") < text.index("unzip -q")
    for word in ("sdkmanager", "--licenses", "yes |"):
        assert word not in re.sub(r"(?m)#.*$", "", text), word
    assert "-no-metrics" in text and "-no-window" in text


def test_without_the_operators_yes_the_switch_alone_downloads_nothing(tmp_path):
    copy = tmp_path / "copy"
    copy.mkdir()
    for name in ("emulator.sh", "terms.py", "machine.env"):
        (copy / name).write_text(re.sub(r"(?m)^ACCEPTED=.*$", "ACCEPTED=", (HERE / name).read_text(encoding="utf-8")), encoding="utf-8")
    done = script(tmp_path, copy, ANDROID_CHECKS="on")
    assert done.returncode == 1 and "has not accepted the terms" in done.stderr and not (tmp_path / "ran").exists() and not (tmp_path / "place").exists()


# ---- the workflow ----

def test_the_workflow_is_off_by_default_and_apart_from_the_main_run():
    assert "if: ${{ vars.ANDROID_CHECKS != 'off' && (vars.ANDROID_CHECKS == 'on' || startsWith(github.ref, 'refs/heads/test/android')) }}" in CODE and CODE.count("runs-on:") == CODE.count("timeout-minutes:") == 1 and "ubuntu-24.04" in CODE
    assert "ANDROID" not in (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    from tests.test_parts import PARTS
    assert len(PARTS) + 1 <= 20                                   # both start on the same push: what a free account may run at once


def test_the_workflow_has_read_only_rights_no_secrets_and_no_strangers():
    assert CODE.count("permissions") == 1 and re.search(r"(?m)^permissions:\n  contents: read *\n\n", CODE)
    triggers = CODE.split("\non:\n")[1].split("\npermissions:")[0]
    assert re.findall(r"(?m)^  (\w+):", triggers) == ["push", "workflow_dispatch"] and '["test/**"]' in triggers
    for word in ("secrets", "pull_request", "id-token", "write", "deploy", "github.token", "GITHUB_TOKEN", "environment:"):
        assert word not in CODE, word
    assert CODE.count("persist-credentials: false") == CODE.count("actions/checkout@") == 1 and not re.search(r"(?m)^\s+ref:", CODE)
    installs = re.findall(r"pip install.*", CODE)
    assert len(installs) == 1 and "--require-hashes" in installs[0] and "--only-binary :all:" in installs[0]


def test_nothing_of_the_sdk_is_kept_and_no_outside_action_is_used():
    used = re.findall(r"uses: (\S+)", CODE)
    assert [one.split("@")[0] for one in used] == ["actions/checkout", "actions/setup-python"] and all(re.search(r"@[0-9a-f]{40}$", one) for one in used)
    others = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    assert all(one in others for one in used)                     # the same versions as the main run
    for word in ("cache:", "actions/cache", "upload-artifact", "screencap", "sdkmanager", "--licenses"):
        assert word not in CODE, word
    kept = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    assert not [name for name in kept if name.endswith((".zip", ".apk", ".img"))]


def test_the_terms_come_first_and_no_expression_stands_inside_a_command():
    assert CODE.index("terms.py") < CODE.index("emulator.sh") < CODE.index("journeys.py")
    for block in re.findall(r"(?m)^( +)run: (.*(?:\n(?:\1  .*|\s*$))*)", CODE):
        assert "${{" not in block[1], block[1]


# ---- the journeys ----

def test_what_the_journeys_press_exists_in_the_pages():
    """They run only with the switch on. Without this they would go out of date unseen."""
    text = (HERE / "journeys.py").read_text(encoding="utf-8")
    pages = "".join(path.read_text(encoding="utf-8") for path in (ROOT / "app" / "templates").glob("*.html"))
    scripts = "".join((ROOT / "app" / "static" / name).read_text(encoding="utf-8") for name in ("office.js", "a11y.js", "a11y-first.js"))
    ids = set(re.findall(r"['\"\s(]#([a-z][a-z0-9-]+)", text))
    assert len(ids) > 12 and [one for one in ids if f'id="{one}"' not in pages and f'{one}"' not in pages] == []
    asked = set(re.findall(r"window\.__office\.(\w+)", text + (HERE / "phone.py").read_text(encoding="utf-8")))
    assert asked and [one for one in asked if not re.search(rf"(?m)^    {one}: ", scripts)] == []


def test_a_phone_that_is_missing_is_a_failure_and_never_a_skip():
    env = {name: value for name, value in os.environ.items() if not name.startswith(("ANDROID_", "ADB"))}
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/android/journeys.py"], cwd=ROOT, capture_output=True, text=True, env=env)
    assert done.returncode == 1 and "ANDROID_CHECKS is not on" in done.stdout and "skipped" not in done.stdout


# ---- adb ----

@pytest.fixture
def hand(tmp_path):
    """An `adb` that writes down what it is asked, and answers from a list."""
    program = tmp_path / "adb"
    program.write_text(f"""#!{sys.executable}
import json, sys
args = sys.argv[1:]
open({str(tmp_path / 'asked')!r}, "a").write(json.dumps(args) + "\\n")
answers = {{"pm": "package:{SAID['BROWSER']}", "dumpsys": "    versionName=133.0.1 x", "getprop": "16", "wm": "Physical size: 720x1600\\nOverride size: 700x1500", "forward": "40123", "broken": ""}}
words = [word for word in args if word in answers]
if "broken" in words: sys.exit("error: device offline")
print(answers[words[0]] if words else "")
""")
    program.chmod(0o755)
    made = adb.Adb(str(program), "emulator-5554")
    made.asked = lambda: [json.loads(line) for line in (tmp_path / "asked").read_text().splitlines()]
    return made


def test_a_hand_is_androids_own_input(hand):
    hand.tap(10.4, 20.6), hand.swipe(1, 2, 3, 4, 500), hand.back(), hand.home(), hand.turn(True), hand.reach(8000)
    inputs = [["tap", "10", "21"], ["swipe", "1", "2", "3", "4", "500"], ["keyevent", "KEYCODE_BACK"], ["keyevent", "KEYCODE_HOME"]]
    assert hand.asked() == [["-s", "emulator-5554", "shell", *words] for words in
                            ([*(["input", *one] for one in inputs), ["settings", "put", "system", "user_rotation", "1"]])] + [["-s", "emulator-5554", "reverse", "tcp:8000", "tcp:8000"]]


def test_the_phone_is_prepared_and_the_browser_started_without_statistics_or_an_account(hand):
    assert hand.prepare() == f"Android 16, {SAID['BROWSER']} 133.0.1" and hand.size() == (700, 1500) and hand.start_browser() == 40123
    written = [" ".join(one) for one in hand.asked()]
    flags = next(one for one in written if "chrome-command-line" in one)
    assert all(flag in flags for flag in ("--metrics-recording-only", "--disable-breakpad", "--disable-sync", "--disable-fre"))
    assert any("svc wifi disable" in one for one in written) and any("svc data disable" in one for one in written)
    assert any("set-debug-app" in one for one in written)          # without it Chrome on a phone that is not a developer's own does not read them
    assert not any("account" in one for one in written)


def test_what_adb_refuses_is_said(hand):
    with pytest.raises(RuntimeError, match="adb shell broken: error: device offline"):
        hand.shell("broken")
    empty = adb.Adb(hand.program)
    empty.shell = lambda *args: ""
    with pytest.raises(RuntimeError, match="this Android has no"):
        empty.prepare()


# ---- the browser's protocol ----

def frame(data: bytes, kind: int = devtools.TEXT, last: bool = True) -> bytes:
    size = len(data)
    return bytes([0x80 * last | kind]) + (bytes([size]) if size < 126 else bytes([126]) + struct.pack(">H", size) if size < 1 << 16 else bytes([127]) + struct.pack(">Q", size)) + data


class Browser:
    """One page's DevTools, as far as Page speaks to them. `answer` maps a method to what is sent back, in frames."""

    def __init__(self) -> None:
        self.asked, self.pongs, self.answers = [], [], {}
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self) -> None:
        while True:
            try:
                connection, _ = self.server.accept()
            except OSError:
                return
            stream = connection.makefile("rb")
            path = stream.readline().split()[1]
            while stream.readline().strip():
                pass
            if path == b"/json/list":
                body = json.dumps([{"type": "service_worker"}, {"type": "page", "webSocketDebuggerUrl": f"ws://127.0.0.1:{self.port}/page/1"}]).encode()
                connection.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % len(body) + body)
                stream.close(), connection.close()
                continue
            connection.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n\r\n")
            while head := stream.read(2):
                assert head[1] & 0x80, "what a client sends has to be masked"
                size = head[1] & 0x7F
                size = struct.unpack(">H", stream.read(2))[0] if size == 126 else struct.unpack(">Q", stream.read(8))[0] if size == 127 else size
                mask, data = stream.read(4), stream.read(size)
                data = bytes(byte ^ mask[place % 4] for place, byte in enumerate(data))
                if head[0] & 0x0F == devtools.PONG:
                    self.pongs.append(data)
                    continue
                said = json.loads(data)
                self.asked.append(said)
                connection.sendall(self.answers.get(said["method"], lambda number: frame(json.dumps({"id": number, "result": {}}).encode()))(said["id"]))


@pytest.fixture
def browser():
    made = Browser()
    yield made
    made.server.close()


def value(what, **more):
    return lambda number: frame(json.dumps({"id": number, "result": {"result": {"value": what}, **more}}).encode())


def test_answers_of_every_size_in_pieces_and_with_a_ping_between(browser):
    page = devtools.Page(browser.port)
    assert [one["method"] for one in browser.asked] == ["Page.enable", "Runtime.enable", "Log.enable"]
    for size in (1, 125, 126, 70_000):
        browser.answers["Runtime.evaluate"] = value("א" * size)
        assert page.js("x" * size) == "א" * size and browser.asked[-1]["params"]["expression"] == "x" * size

    def pieces(number):
        whole = json.dumps({"id": number, "result": {"result": {"value": 7}}}).encode()
        return frame(whole[:9], last=False) + frame(b"there?", devtools.PING) + frame(whole[9:], devtools.CONTINUED)
    browser.answers["Runtime.evaluate"] = pieces
    assert page.js("1") == 7 and page.js("2") == 7 and browser.pongs[0] == b"there?"


def test_what_the_page_complains_about_is_kept_and_an_answer_is_still_found(browser):
    page = devtools.Page(browser.port)
    events = [("Runtime.exceptionThrown", {"exceptionDetails": {"text": "Uncaught", "exception": {"description": "TypeError: x"}}}), ("Log.entryAdded", {"entry": {"level": "error", "text": "blocked"}}),
              ("Log.entryAdded", {"entry": {"level": "info", "text": "fine"}}), ("Runtime.consoleAPICalled", {"type": "error", "args": [{"value": "board:"}, {"value": 5}]}), ("Runtime.consoleAPICalled", {"type": "log", "args": []})]
    browser.answers["Runtime.evaluate"] = lambda number: b"".join(frame(json.dumps({"method": method, "params": params}).encode()) for method, params in events) + value(True)(number)
    assert page.js("true") is True and page.errors == ["exception: TypeError: x", "log: blocked", "console: board: 5"]


def test_errors_and_a_wait_that_ends(browser):
    page = devtools.Page(browser.port)
    browser.answers["Page.navigate"] = lambda number: frame(json.dumps({"id": number, "error": {"message": "no such page"}}).encode())
    with pytest.raises(RuntimeError, match="Page.navigate: no such page"):
        page.send("Page.navigate", url="x")
    browser.answers["Runtime.evaluate"] = value(None, exceptionDetails={"text": "Uncaught", "exception": {"description": "ReferenceError: y"}})
    with pytest.raises(RuntimeError, match="in the page: ReferenceError: y: y"):
        page.js("y")
    with pytest.raises(AssertionError, match="not within 0.3 seconds: y .*ReferenceError"):
        page.wait("y", 0.3)
    browser.answers["Runtime.evaluate"] = lambda number: frame(b"", devtools.CLOSE)
    with pytest.raises(ConnectionError, match="closed the connection"):
        page.js("1")


def test_a_browser_that_never_answers_is_given_up():
    with socket.create_server(("127.0.0.1", 0)) as nobody:
        port = nobody.getsockname()[1]
    with pytest.raises(ConnectionError, match=f"no page to look into on port {port}"):
        devtools.Page(port, wait=0)


# ---- the phone: from the page's pixels to the screen's ----

class Still(phone.Phone):
    """A phone without a browser: two pixels to one, the page 80 below the top edge."""

    def __init__(self) -> None:
        self.sideways, self.edges, self.touched = False, {False: {"left": 0, "top": 80, "height": 640}}, []
        self.now, self.down = {"scale": 2, "height": 640}, None
        self.adb = type("Hand", (), {"tap": lambda _, x, y: self.touched.append((x, y)), "swipe": lambda _, *all: self.touched.append(all)})()
        self.page = type("Said", (), {"js": lambda _, code: self.down if "__downs" in code else self.now})()


def test_a_touch_comes_down_where_it_is_meant_also_when_the_address_bar_is_gone():
    held = Still()
    held.tap(100, 50)
    held.now = {"scale": 2, "height": 696}                     # the bar, 56 high, went away: the page begins higher
    held.tap(100, 50)
    held.swipe(10, 20, 10, 5, 300)
    assert held.touched == [(200, 260), (200, 148), (20, 88, 20, 58, 300)]


@pytest.mark.parametrize("down, right", [({"x": 101, "y": 49, "kind": "touch", "real": True}, True), ({"x": 100, "y": 90, "kind": "touch", "real": True}, False),
                                         ({"x": 100, "y": 50, "kind": "mouse", "real": True}, False), ({"x": 100, "y": 50, "kind": "touch", "real": False}, False)])
def test_a_touch_that_came_down_elsewhere_or_was_no_finger_is_said(down, right):
    held = Still()
    held.down = down
    if right:
        held.tap(100, 50)
    else:
        with pytest.raises(AssertionError, match="came down"):
            held.tap(100, 50)
