"""The Android checks without a phone (docs/android.md): the switch and the terms, the workflow's shape, and the code that
speaks to `adb` and to the browser, against stand-ins. Nothing here reaches the network or downloads anything."""
import itertools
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

from tests.android import adb, alone, devtools, phone, terms

ROOT = Path(__file__).parent.parent
HERE = ROOT / "tests" / "android"
WORKFLOW = (ROOT / ".github" / "workflows" / "android.yml").read_text(encoding="utf-8")
CODE = re.sub(r"(?m)(^|\s)#.*$", "", WORKFLOW)
SAID = terms.machine()
TODAY = date(2030, 3, 10)


# ---- the terms ----

TEXT = "The terms\n\nApril 28, 2026\n"
YES = {"EMULATOR_FILE": "emulator-1.zip", "EMULATOR_SIZE": "1", "EMULATOR_SHA1": "a" * 40, "IMAGE_FILE": "sys-img/play/image-1.zip", "IMAGE_SIZE": "1", "IMAGE_SHA1": "b" * 40, "LICENCE": "sdk-licence",
       "TERMS_DATE": "2026-04-28", "TERMS_SHA1": terms.hashlib.sha1(TEXT.encode()).hexdigest(), "ACCEPTED": "2030-03-01"}


def index(file: str, checksum: str, text: str = TEXT, licence: str = "sdk-licence", channel: str = "channel-0", size: int = 1) -> str:
    return (f'<x><license id="sdk-licence">{text}</license><license id="another">Other</license><remotePackage path="p"><uses-license ref="{licence}"/><channelRef ref="{channel}"/>'
            f"<archives><archive><complete><size>{size}</size><checksum>{checksum}</checksum><url>{file}</url></complete></archive></archives></remotePackage></x>")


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
    (terms.FILES + "repository2-3.xml", index("emulator-1.zip", "a" * 40, size=2), "another size"),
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
    assert set(SAID) == {"EMULATOR_FILE", "EMULATOR_SIZE", "EMULATOR_SHA1", "EMULATOR_SHA256", "IMAGE_FILE", "IMAGE_SIZE", "IMAGE_SHA1", "IMAGE_SHA256", "IMAGE_PLACE", "BROWSER", "BROWSER_ACTIVITY", "LICENCE", "TERMS_DATE", "TERMS_SHA1", "ACCEPTED"}
    assert all(re.fullmatch("[0-9a-f]{40}", SAID[name]) for name in SAID if name.endswith("_SHA1")) and all(re.fullmatch("[0-9a-f]{64}", SAID[name]) for name in SAID if name.endswith("_SHA256"))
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
    assert text.index("curl ") < text.index("stat --format") < text.index("sha256sum --check --strict") < text.index("unzip -q")
    assert "curl --proto '=https' --proto-redir '=https' " in text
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


def download(tmp_path, data: bytes, size: int) -> subprocess.CompletedProcess:
    """The script's own `fetch`, with a curl that brings `data`, and an unpacker that only says that it ran."""
    programs = tmp_path / "programs"
    programs.mkdir()
    (tmp_path / "data").write_bytes(data)
    (programs / "curl").write_text(f'#!/bin/sh\nwhile [ "$1" != --output ]; do shift; done\ncp {tmp_path}/data "$2"\n')
    (programs / "unzip").write_text("#!/bin/sh\necho unpacked\n")
    for one in programs.iterdir():
        one.chmod(0o755)
    part = re.search(r"(?ms)^fetch\(\) \{.*?^\}", (HERE / "emulator.sh").read_text(encoding="utf-8"))[0]
    checksum = terms.hashlib.sha256(b"the file").hexdigest()
    return subprocess.run(["bash", "-c", f"set -euo pipefail\nplace={tmp_path}\n{part}\nfetch a.zip {size} {checksum} there"], capture_output=True, text=True, env={"PATH": f"{programs}:{os.environ['PATH']}"})


@pytest.mark.parametrize("data, size, unpacked, why", [(b"the file", 8, True, ""), (b"the file and more", 8, False, "is not 8 bytes long"), (b"the fil", 8, False, "is not 8 bytes long"), (b"THE FILE", 8, False, "did NOT match")])
def test_a_file_of_another_size_or_checksum_is_never_unpacked(tmp_path, data, size, unpacked, why):
    done = download(tmp_path, data, size)
    assert ("unpacked" in done.stdout) is unpacked and (done.returncode == 0) is unpacked and why in done.stderr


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

def test_the_look_of_the_journeys_is_the_one_the_visitors_get():
    """What runs when nothing else is asked for has every feature as render.yaml has it, on both sites. A green run on another mix would say nothing about them."""
    from app.config import load_settings
    from tests.android.journeys import SWITCHES
    from tests.conftest import live_settings
    from tests.test_deploy import services
    assert 'os.environ.get("ANDROID_LOOKS") or "new"' in (HERE / "journeys.py").read_text(encoding="utf-8")
    features = lambda settings: {name: value for name, value in vars(settings).items() if name.startswith("feature_")}
    runs = features(live_settings(**SWITCHES["new"]))
    assert runs["feature_new_look"] and runs["feature_clear_view"] and runs["feature_tall_sheets"]
    for name, service in services().items():
        assert features(load_settings({key: value for key, (_, value) in service["env"].items() if key.startswith("FEATURE_")})) == runs, name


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
answers = {{"pm": "package:{SAID['BROWSER']}", "dumpsys": "    versionName=133.0.1 x", "getprop": "16", "wm": "Physical size: 720x1600\\nOverride size: 700x1500", "forward": "40123",
           "connectivity": "NetworkProviders for:\\nActive default network: none\\n", "adb_enabled": "1", "debug_app": "{SAID['BROWSER']}", "cat": {adb.ALL!r}, "start": "Status: ok\\nComplete",
           "/proc/net/unix": "0: 2 0 1 @jdwp-control\\n0: 2 0 1 @chrome_devtools_remote\\n0: 2 0 1 @webview_devtools_remote_9", "activities": "  topResumedActivity=ActivityRecord{{1f u0 {SAID['BROWSER']}/.FirstRunActivity t8}}", "broken": "", "pidof {SAID['BROWSER']} || true": "4455"}}
words = [word for word in args if word in answers]
if "broken" in words: sys.exit("error: device offline")
print(answers[words[-1]] if words else "")
""")
    program.chmod(0o755)
    made = adb.Adb(str(program), "emulator-5554")
    made.asked = lambda: [json.loads(line) for line in (tmp_path / "asked").read_text().splitlines()]
    return made


def test_a_hand_is_androids_own_input(hand):
    hand.tap(10.4, 20.6), hand.swipe(1, 2, 3, 4, 500), hand.finger("DOWN", 5.4, 6), hand.back(), hand.home(), hand.turn(True), hand.reach(8000)
    inputs = [["tap", "10", "21"], ["swipe", "1", "2", "3", "4", "500"], ["motionevent", "DOWN", "5", "6"], ["keyevent", "KEYCODE_BACK"], ["keyevent", "KEYCODE_HOME"]]
    assert hand.asked() == [["-s", "emulator-5554", "shell", *words] for words in
                            ([*(["input", *one] for one in inputs), ["settings", "put", "system", "user_rotation", "1"]])] + [["-s", "emulator-5554", "reverse", "tcp:8000", "tcp:8000"]]


def test_the_phone_is_prepared_and_the_browser_started_without_statistics_or_an_account(hand, monkeypatch):
    clock = itertools.count(0, 5)
    monkeypatch.setattr(adb, "time", type("Clock", (), {"monotonic": lambda: next(clock), "sleep": lambda _: None}))
    assert hand.prepare() == f"Android 16 (16), {SAID['BROWSER']} 133.0.1" and hand.size() == (700, 1500) and hand.start_browser() == 40123
    written = [" ".join(one) for one in hand.asked()]
    assert "chmod 644" in next(one for one in written if "chrome-command-line" in one)
    for _, flags in adb.STARTS:                                     # whichever way the browser comes up
        assert {"--metrics-recording-only", "--disable-breakpad", "--disable-fre"} <= set(flags.split())
        assert not {"--disable-sync", "--no-first-run", "--no-default-browser-check"} & set(flags.split())        # the fourth run: they crash it
        assert flags.count("--disable-features=") <= 1              # a second one would take the place of the first
    assert "shell settings put global hide_error_dialogs 0" in " ".join(written)       # hidden, a slow browser is closed and not waited for
    assert any("svc wifi disable" in one for one in written) and any("svc data disable" in one for one in written) and any("airplane-mode enable" in one for one in written)
    assert any("set-debug-app" in one for one in written)          # without it Chrome on a phone that is not a developer's own does not read them
    assert not any("account" in one for one in written)
    assert any(f"-n {SAID['BROWSER']}/{SAID['BROWSER_ACTIVITY']} " in one for one in written) and written[-1].endswith("forward tcp:0 localabstract:chrome_devtools_remote")


@pytest.mark.parametrize("name, answer, why", [("adb_enabled", "0", "debugging 0"), ("debug_app", "null", "debug app null"), ("cat", "_ --other", "the file is not ours")])
def test_a_phone_on_which_the_browser_would_ignore_our_flags_is_said_at_once(hand, name, answer, why):
    """The first run on GitHub waited for a browser that perhaps never read them."""
    real = hand.shell
    hand.shell = lambda *args: answer if name in args and "put" not in args else real(*args)
    with pytest.raises(RuntimeError, match=f"would not read our flags: .*{why}"):
        hand.start_browser()


class Phonelike(adb.Adb):
    """A phone with a browser that behaves as told, and a clock of its own. `life(self, seconds)`: "open" (its DevTools), "up", "gone", "asked" or "first"."""

    def __init__(self, monkeypatch, life, loads=(1.0,)) -> None:
        super().__init__("no adb is asked")
        self.now, self.started, self.life, self.loads, self.flags, self.taps, self.waited = 0.0, 0.0, life, list(loads), "", [], False
        self.debug_app, self.starts_seen, self.crashes = "null", [], []
        monkeypatch.setattr(adb, "time", type("Clock", (), {"monotonic": lambda: self.now, "sleep": self.sleep}))

    def sleep(self, seconds: float) -> None:
        self.now += seconds

    def run(self, *args, timeout=60) -> str:
        return "40123" if args[0] == "forward" else ""

    def shell(self, *args) -> str:
        said, state = " ".join(args), self.life(self, self.now - self.started)
        if said.startswith("echo "):
            self.flags = re.search("'(.*)'", said)[1]
        if "chrome-command-line" in said:
            return self.flags
        if "debug-app" in said:
            self.debug_app = adb.BROWSER
        if "am start" in said:
            self.started = self.now
            self.starts_seen.append(self.flags)
            return "Status: ok\nComplete"
        if "input tap" in said:
            self.taps.append(args[-2:])
            self.waited = True
        if said.startswith("logcat -b crash"):
            if state == "gone" and len(self.crashes) < 2 * len(self.starts_seen):
                pid = 4000 + len(self.starts_seen)
                self.crashes += [f"F/libc ( 77): Fatal signal 6 (SIGABRT), pid 77 ({adb.BROWSER}:privileged_process0)", f"F/libc ( {pid}): Fatal signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x{len(self.starts_seen)}, pid {pid} (.android.chrome)"]
            return "\n".join(self.crashes)
        if said.startswith("pidof"):
            return "" if state == "gone" else str(4000 + len(self.starts_seen))
        front = {"gone": "com.example.launcher/.Home", "first": f"{adb.BROWSER}/.FirstRunActivity"}.get(state, f"{adb.BROWSER}/.Main")
        question = '<node text="Close" resource-id="android:id/aerr_close" bounds="[0,0][9,9]"/><node text="Wait" resource-id="android:id/aerr_wait" class="b" bounds="[100,700][300,800]"/>'
        return {"settings get global adb_enabled": "1", "settings get global debug_app": self.debug_app, "uptime": f"up 1 min, load average: {self.loads.pop(0) if len(self.loads) > 1 else self.loads[0]}, 1, 1",
                "cat /proc/net/unix": "0: 1 @chrome_devtools_remote" if state == "open" else "", "dumpsys activity activities": f"  mResumedActivity: ActivityRecord{{1 u0 {front} t8}}",
                "dumpsys window displays": f"  mCurrentFocus=Window{{1 u0 Application Not Responding: {adb.BROWSER}}}" if state == "asked" else "", "cat /data/local/tmp/question.xml": question}.get(said, "")


def test_a_browser_that_is_slow_but_alive_is_waited_for(monkeypatch, capsys):
    held = Phonelike(monkeypatch, lambda self, seconds: "open" if seconds > 200 else "up")
    assert held.start_browser() == 40123 and held.now > 200
    assert "came up with all of our flags" in capsys.readouterr().out


def test_when_android_asks_the_answer_is_to_wait(monkeypatch, capsys):
    held = Phonelike(monkeypatch, lambda self, seconds: "open" if self.waited and seconds > 30 else "asked" if seconds > 10 and not self.waited else "up")
    assert held.start_browser() == 40123 and held.taps == [("200", "750")]
    assert f"{adb.BROWSER} does not answer; told it to wait" in capsys.readouterr().out


def test_a_browser_that_crashes_is_started_once_more_with_few_flags_and_each_start_is_one_line(monkeypatch, capsys):
    """The third run on GitHub: a crash some seconds after the start."""
    held = Phonelike(monkeypatch, lambda self, seconds: "open" if self.flags == adb.FEW else "gone" if seconds > 3 else "up")
    assert held.start_browser() == 40123 and held.now < 60          # it does not wait four minutes for a browser that has gone
    few = adb.STARTS[1][0]
    assert capsys.readouterr().out.splitlines() == [
        "Start with all of our flags: died, at most 4 seconds after Android said that it had started; F/libc ( 4001): Fatal signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x1, pid 4001 (.android.chrome)",
        f"Start with {few}: lived 20 seconds", f"The browser came up with {few}"]
    held.start_browser()                                            # and after a test that lost its browser, that way again and no other
    assert held.starts_seen == [adb.ALL, adb.FEW, adb.FEW]


def test_when_both_starts_crash_the_log_has_a_line_for_each_and_the_run_stops(monkeypatch, capsys):
    held = Phonelike(monkeypatch, lambda self, seconds: "gone" if seconds > 3 else "up")
    with pytest.raises(RuntimeError, match="did not come up"):
        held.start_browser()
    said = capsys.readouterr().out.splitlines()
    assert len(said) == 2 and held.starts_seen == [adb.ALL, adb.FEW]
    assert all(line.startswith(f"Start with {what}: died") and f"fault addr 0x{number}," in line for number, (line, (what, _)) in enumerate(zip(said, adb.STARTS), 1))


@pytest.mark.parametrize("state, why", [("up", "it did not open its DevTools in 24\\d seconds"), ("first", "it did not open its DevTools in 6\\d seconds more; in front: .*FirstRunActivity"), ("late", "it died \\d+ seconds later")])
def test_a_browser_that_lives_but_cannot_be_used_is_said(monkeypatch, capsys, state, why):
    held = Phonelike(monkeypatch, lambda self, seconds: ("gone" if seconds > 40 else "up") if state == "late" else state)
    with pytest.raises(RuntimeError, match="did not come up"):
        held.start_browser()
    assert len(re.findall(f"  but {why}", capsys.readouterr().out)) == 2 and held.now < 600


def test_a_browser_that_cannot_be_started_is_said(monkeypatch, capsys):
    held = Phonelike(monkeypatch, lambda self, seconds: "up")
    real = held.shell
    held.shell = lambda *args: "Error: Activity class\ndoes not exist." if "start" in args else real(*args)
    with pytest.raises(RuntimeError, match="did not come up"):
        held.start_browser()
    assert capsys.readouterr().out.count("did not start: Error: Activity class does not exist.") == 2


def test_a_busy_phone_is_left_alone_for_a_while_but_not_for_ever(monkeypatch, capsys):
    held = Phonelike(monkeypatch, None, loads=(9.5, 6.0, 3.9))
    held.life = lambda self, seconds: "up"
    held.calm_down()
    assert held.now == 6 and "3.9, after 6 seconds" in capsys.readouterr().out
    held = Phonelike(monkeypatch, lambda self, seconds: "up", loads=(9.5,))
    held.calm_down()
    assert 60 <= held.now <= 63


def test_what_is_said_of_a_run_that_failed_goes_on_when_one_answer_is_missing(hand):
    said = hand.describe()
    for row in ("browser: 133.0.1", f"in front: {SAID['BROWSER']}/.FirstRunActivity", "DevTools sockets: chrome_devtools_remote, webview_devtools_remote_9", "network: none", "debugging: 1"):
        assert f"  {row}\n" in said, said
    hand.program = "/nowhere/adb"
    assert hand.describe().count("not known (FileNotFoundError)") == 16


def test_what_is_said_of_a_browser_that_ended_is_short_and_about_it_only(hand):
    logs = {"-b events": [f"am_anr: [0,{number},{adb.BROWSER},Input dispatching timed out]" for number in range(60)] + ["am_proc_died: [0,9,com.example.another]"],
            "-b crash": ["Fatal signal 6, an older one", "backtrace:", "#00 pc 01 old"] + ["Fatal signal 11 (SIGSEGV), fault addr 0x0", "x" * 900] + [f"#{number:02} pc 03b4  /data/app/~~a==/b==/Trichrome.apk!libmonochrome_64.so (BuildId: 8a)" for number in range(36)], "exit-info": ["  reason=6 (ANR)", "  description=user request after error", "  importance=100"], "ActivityManager:E": [f"ANR in {adb.BROWSER}", "Load: 9.5 / 3 / 1", "12% 9/com.example.another"]}
    hand.shell = lambda *args: next(("\n".join(lines) for key, lines in logs.items() if key in " ".join(args)), "")
    said = hand.describe()
    assert "reason=6 (ANR)" in said and "user request after error" in said and "importance" not in said and "com.example.another" not in said
    assert said.count("am_anr") == 25 and said.count("x" * 300) == 1 and max(map(len, said.splitlines())) <= 304 and f"ANR in {adb.BROWSER}" in said and "Load: 9.5" in said
    assert said.count("Fatal signal") == 1 and said.count(" pc ") == 14 and "#13 pc 03b4  Trichrome.apk!libmonochrome_64.so (BuildId: 8a)" in said


def test_no_picture_is_ever_taken():
    assert "screencap" not in (HERE / "adb.py").read_text(encoding="utf-8")


def test_android_says_itself_whether_it_has_a_network(hand):
    assert hand.network() == "none"
    hand.shell = lambda *args: "Active default network: 101"
    assert hand.network() == "101"
    hand.shell = lambda *args: ""
    assert hand.network() == "not said"                            # an Android that words it otherwise is no proof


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
        self.named = "ws://127.0.0.1:1/page/1"           # a port where nobody is: what the browser names is not followed
        self.paths = []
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
            self.paths.append(path.decode())
            while stream.readline().strip():
                pass
            if path == b"/json/list":
                body = json.dumps([{"type": "service_worker"}, {"type": "page", "webSocketDebuggerUrl": self.named}]).encode()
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
    assert page.js("true") is True and page.errors == ["exception: TypeError: x", "log: blocked (no address)", "console: board: 5"]


MISSING = {"source": "network", "level": "error", "text": "Failed to load resource: the server responded with a status of 404 (Not Found)", "url": "http://127.0.0.1:50725/favicon.ico"}


def heard(browser, **changed) -> list[str]:
    page = devtools.Page(browser.port)
    browser.answers["Runtime.evaluate"] = lambda number: frame(json.dumps({"method": "Log.entryAdded", "params": {"entry": {**MISSING, **changed}}}).encode()) + value(True)(number)
    page.js("true")
    return page.errors


def test_the_icon_that_chrome_asks_for_by_itself_is_no_error(browser):
    """As Chromium says it; in the fifth run it was the only error, once in each journey."""
    assert heard(browser) == []


@pytest.mark.parametrize("changed", [{"url": "http://127.0.0.1:50725/static/office.js"}, {"url": "http://127.0.0.1:50725/static/favicon.ico"}, {"url": "http://127.0.0.1:50725/favicon.ico?x=1"}, {"url": "https://example.com/favicon.ico"},
                                     {"url": ""}, {"text": "Failed to load resource: the server responded with a status of 500 (Internal Server Error)"}, {"text": "Failed to load resource: net::ERR_CONNECTION_REFUSED"}, {"source": "javascript"}])
def test_every_other_resource_that_fails_is_an_error_with_its_address(browser, changed):
    said = {**MISSING, **changed}
    assert heard(browser, **changed) == [f"log: {said['text']} ({said['url'] or 'no address'})"]


def test_the_icon_is_left_out_only_while_the_site_names_none():
    """So nobody but Chrome itself asks for it. When this fails because the site has an icon now: take NO_ICON and ICON out of devtools.py."""
    ours = [path for path in (ROOT / "app").rglob("*") if path.suffix in (".html", ".js", ".css", ".py", ".json", ".webmanifest")]
    assert ours and [path.name for path in ours if re.search(r"""favicon|rel=["']?(?:shortcut )?icon""", path.read_text(encoding="utf-8"))] == []


@pytest.mark.parametrize("named", ["ws://203.0.113.9:80/page/1", "ws://somebody.example.com/page/1", "ws://127.0.0.1:1/page/1"])
def test_only_this_machine_and_the_known_port_are_spoken_to_whatever_the_browser_names(browser, monkeypatch, named):
    """The security defender's N2."""
    called, real = [], socket.create_connection
    monkeypatch.setattr(devtools.socket, "create_connection", lambda where, *args, **more: called.append(where) or real(("127.0.0.1", browser.port), *args, **more))
    browser.named = named
    devtools.Page(browser.port)
    assert set(called) == {("127.0.0.1", browser.port)} and browser.paths == ["/json/list", "/page/1"]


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
    """A phone without a browser: two pixels to one, the page 80 below the top edge. The page has a touch only when it was asked `late` times;
    `other` is what it says of the touch in place of the truth, and `None` that it never came."""

    def __init__(self, monkeypatch, late=0, other={}, leads_away=False) -> None:
        self.sideways, self.edges, self.touched, self.waits = False, {False: {"left": 0, "top": 80, "height": 640}}, [], []
        self.now, self.clock, self.which, self.downs, self.coming = {"scale": 2, "height": 640}, 0.0, 1000.5, [], []
        self.late, self.other, self.leads_away = late, other, leads_away
        self.adb = type("Hand", (), {"tap": lambda _, x, y: self.touch(x, y), "swipe": lambda _, *all: self.touch(*all)})()
        self.page = type("Said", (), {"js": lambda _, code: self.asked(code)})()
        monkeypatch.setattr(phone, "time", type("Clock", (), {"monotonic": lambda: self.clock, "sleep": self.pass_}))

    def pass_(self, seconds: float) -> None:
        self.clock += seconds

    def touch(self, *all) -> None:
        self.touched.append(all)
        if self.leads_away:
            self.which, self.downs = 2000.5, []
        elif self.other is not None:
            top = 80 - (self.now["height"] - 640)
            self.coming = [self.late, {"x": all[0] / 2, "y": all[1] / 2 - top, "kind": "touch", "real": True, "wait": 12, **self.other}]

    def asked(self, code: str):
        if "__downs" not in code:
            return self.now
        if code.endswith("window.__downs.length]"):
            return [self.which, len(self.downs)]
        if self.coming and self.coming[0] <= 0:
            self.downs.append(self.coming[1])
            self.coming = []
        elif self.coming:
            self.coming[0] -= 1
        place = int(re.search(r"__downs\[(\d+)\]", code)[1])
        return [self.which, self.downs[place] if place < len(self.downs) else None]


def test_a_touch_comes_down_where_it_is_meant_also_when_the_address_bar_is_gone(monkeypatch):
    held = Still(monkeypatch)
    held.tap(100, 50)
    held.now = {"scale": 2, "height": 696}                     # the bar, 56 high, went away: the page begins higher
    held.tap(100, 50)
    held.swipe(10, 20, 10, 5, 300)
    assert held.touched == [(200, 260), (200, 148), (20, 88, 20, 58, 300)]


@pytest.mark.parametrize("other, why", [({"x": 101, "y": 49}, ""), ({"y": 90}, "came down"), ({"kind": "mouse"}, "came down"), ({"real": False}, "came down"),
                                        ({"wait": 2000}, ""), ({"wait": 2001}, "only after 2001 ms"), (None, "no touch reached the page in 10 seconds")])
def test_a_touch_that_came_down_elsewhere_late_or_never_or_was_no_finger_is_said(monkeypatch, other, why):
    held = Still(monkeypatch, other=other)
    if not why:
        held.tap(100, 50)
    else:
        with pytest.raises(AssertionError, match=why):
            held.tap(100, 50)


def test_a_touch_that_is_still_on_its_way_is_not_taken_for_the_one_before_it(monkeypatch):
    """Run 52943039701: "meant (283, 509), came down (201.5, 436)", which was the press before."""
    held = Still(monkeypatch, late=5)
    held.tap(201.5, 436)
    held.tap(283, 509)
    assert [(one["x"], one["y"]) for one in held.downs] == [(201.5, 436), (283, 509)] and 0.1 < held.clock < 1


def test_a_touch_that_leads_to_another_page_is_not_waited_for(monkeypatch):
    held = Still(monkeypatch, leads_away=True)
    held.tap(100, 50)
    assert held.clock == 0 and held.how_long() == "no touch was timed"


def test_the_log_says_how_long_the_touches_waited(monkeypatch):
    held = Still(monkeypatch)
    for wait in (40, 7, 310):
        held.other = {"wait": wait}
        held.tap(100, 50)
    assert held.how_long() == "3 touches, the longest wait 310 ms, half of them at most 40 ms; in their order: 40 7 310"
    assert held.waits == [] and "e.timeStamp" in phone.LISTEN


# ---- no network, proved without the browser ----

CUT = {"word": "none", "nc": "nc: connect: Network is unreachable\nended 1", "way": "RTNETLINK answers: Network is unreachable", "new way": "RTNETLINK answers: Network is unreachable"}


class Wire:
    """A phone's shell whose `nc` really connects to the listener while `on`, and otherwise says what it is told."""

    def __init__(self, on=False, **said) -> None:
        self.on, self.said, self.asked = on, {**CUT, **said}, []

    def network(self) -> str:
        return "101" if self.on else self.said["word"]

    def cut_off(self) -> None:
        self.asked.append("cut off")
        self.on = False

    def shell(self, *args) -> str:
        said = " ".join(args)
        self.asked.append(said.split()[0])
        if said.startswith("nc "):
            assert f" {alone.HERE} {alone.PORT} " in said
            if self.on:
                with alone.socket.create_connection(("127.0.0.1", alone.PORT), timeout=5) as connection:
                    return connection.makefile().read() + "ended 0"
            return self.said["nc"]
        new = said.startswith("ip -6 route get 2001:db8::1 ")
        assert new or said.startswith("ip route get 203.0.113.1 ")
        return "203.0.113.1 via 10.0.2.2 dev wlan0" if self.on else self.said["new way" if new else "way"]


@pytest.fixture(autouse=True)
def _a_free_port(monkeypatch):
    with socket.create_server(("127.0.0.1", 0)) as one:
        port = one.getsockname()[1]
    monkeypatch.setattr(alone, "PORT", port)
    monkeypatch.delenv("ANDROID_CONTROL", raising=False)


def test_the_control_succeeds_only_when_the_phone_heard_the_listeners_word():
    assert alone.control(Wire(on=True), 0) == alone.SUCCEEDED
    for said in (CUT["nc"], "sh: nc: inaccessible or not found\nended 127", "ended 0", "a word of somebody else's ended 0"):
        assert alone.control(Wire(nc=said), 0).startswith("did not succeed: ")
    with socket.create_server(("127.0.0.1", alone.PORT)):           # and when we cannot listen at all
        assert alone.control(Wire(on=True), 0).startswith("did not succeed: OSError")


def test_the_proof_needs_the_expected_answer_to_every_question(capsys):
    alone.prove(Wire())
    alone.prove(Wire(nc="nc: Timeout\nended 1"))
    assert "Android says none; 10.0.2.2: nc: connect: Network is unreachable ended 1; 203.0.113.1: RTNETLINK answers: Network is unreachable; 2001:db8::1: RTNETLINK answers: Network is unreachable" in capsys.readouterr().out


@pytest.mark.parametrize("said, why", [
    ({"word": "101"}, "has a network"), ({"word": "not said"}, "has a network"), ({"on": True}, "has a network"),
    ({"nc": "ended 0"}, "no clear answer to whether"), ({"nc": ""}, "no clear answer to whether"), ({"nc": "sh: nc: inaccessible or not found\nended 127"}, "no clear answer to whether"),
    ({"nc": "nc: connect: Connection refused\nended 1"}, "no clear answer to whether"), ({"nc": "Network is unreachable\nended 0"}, "no clear answer to whether"),
    ({"way": "203.0.113.1 via 10.0.2.2 dev eth0 src 10.0.2.15"}, "no clear answer that"), ({"way": ""}, "no clear answer that"), ({"way": "Permission denied"}, "no clear answer that"),
    ({"new way": "2001:db8::1 from :: via fe80::2 dev wlan0 metric 1024"}, "no way to 2001:db8::1"), ({"new way": ""}, "no way to 2001:db8::1")])
def test_any_other_answer_stops_the_run(said, why):
    with pytest.raises(alone.NotAlone, match=why):
        alone.prove(Wire(**said))


def test_a_phone_that_reached_us_or_a_listener_that_is_deaf_proves_nothing(monkeypatch):
    wire = Wire(on=True)
    wire.network = lambda: "none"                                   # Android's word alone is not believed
    with pytest.raises(alone.NotAlone, match="the phone reached 10.0.2.2"):
        alone.prove(wire)
    wire = Wire()
    wire.shell = lambda *args: (_ for _ in ()).throw(RuntimeError("device offline"))
    with pytest.raises(alone.NotAlone, match="no clear answer .*device offline"):
        alone.prove(wire)
    monkeypatch.setattr(alone.Listener, "answers", lambda self: False)
    with pytest.raises(alone.NotAlone, match="nothing is proved"):
        alone.prove(Wire())


@pytest.mark.parametrize("on, result", [(True, "succeeded"), (False, "failed")])
def test_after_the_control_the_network_goes_off_whatever_it_said(monkeypatch, tmp_path, on, result):
    wire, real = Wire(on=on), alone.control
    monkeypatch.setattr(alone, "Adb", lambda: wire)
    monkeypatch.setattr(alone, "control", lambda hand: real(hand, 0))
    monkeypatch.setenv("GITHUB_ENV", str(tmp_path / "env"))
    alone.main()
    assert wire.asked == ["nc", "cut off"] and (tmp_path / "env").read_text() == f"ANDROID_CONTROL={result}\n"


def test_a_network_that_stays_on_ends_the_first_step():
    wire = Wire(word="101")
    with pytest.raises(alone.NotAlone, match="could not be switched off: 101"):
        alone.cut_off(wire, 0)
    text = (HERE / "emulator.sh").read_text(encoding="utf-8")
    assert text.index("sys.boot_completed") < text.index("-m tests.android.alone") and "||" not in text[text.index("-m tests.android.alone"):]


@pytest.mark.parametrize("control, proved", [("succeeded", 1), ("failed", 0), ("", 0)])
def test_the_journeys_take_the_controls_word_and_prove_it_before_the_browser(monkeypatch, control, proved):
    done = []
    monkeypatch.setenv("ANDROID_CONTROL", control)
    monkeypatch.setattr(alone, "prove", lambda hand: done.append("proof"))
    monkeypatch.setattr(phone.Phone, "start", lambda self: done.append("browser"))
    monkeypatch.setattr(phone.Phone, "nothing_answers", lambda self: None)
    hand = type("Hand", (), {"prepare": lambda _: "a phone", "network": lambda _: "none", "calm_down": lambda _: None})()
    phone.Phone(hand)
    assert done == ["proof"] * proved + ["browser"]


# ---- alone, and only on our own pages ----

class Alone(phone.Phone):
    def __init__(self, network="none", outside="failed", history=()) -> None:
        self.adb = type("Hand", (), {"network": lambda _: network})()
        self.page = type("Said", (), {"errors": [], "js": lambda _, code: outside if phone.OUTSIDE in code else pytest.fail(code), "send": lambda _, method, **params: {"entries": [{"url": one} for one in history]}})()


def test_the_run_stops_when_the_phone_still_reaches_the_network():
    Alone().no_network(0), Alone().nothing_answers()
    for network in ("101", "not said"):
        with pytest.raises(phone.NotAlone, match="still has a network"):
            Alone(network=network).no_network(0)
    for outside in ("answered", "neither answered nor failed"):
        with pytest.raises(phone.NotAlone, match=outside):
            Alone(outside=outside).nothing_answers()


def test_the_proof_comes_before_the_browser_and_the_first_page_and_is_in_the_log(monkeypatch, capsys):
    done = []
    monkeypatch.setattr(phone, "Page", lambda port: type("Made", (), {"errors": [], "send": lambda _, method, **params: done.append(method), "js": lambda _, code: done.append("asked outside") or "failed"})())
    hand = type("Hand", (), {"prepare": lambda _: "a phone", "network": lambda _: done.append("network") or "none", "calm_down": lambda _: done.append("calm"), "start_browser": lambda _: done.append("browser") or 1})()
    phone.Phone(hand)
    assert done == ["network", "calm", "browser", "Page.addScriptToEvaluateOnNewDocument", "asked outside"]
    said = capsys.readouterr().out
    assert "a phone" in said and "Android's word for its network: none" in said and f"{phone.OUTSIDE}: failed" in said
    text = (HERE / "journeys.py").read_text(encoding="utf-8")
    assert text.index("Phone(adb)") < text.index("phone.measure(") < text.index("pytest.exit(") and text.count("returncode=1") == 2
    assert "describe()" not in text                               # the workflow asks for it when a run failed: once is enough


@pytest.mark.parametrize("address", ["https://example.com/", "http://127.0.0.1.example.com:80/", "http://localhost:80/", "https://127.0.0.1:1/", "file:///sdcard/x", "chrome://version", "about:blank"])
def test_the_journeys_can_open_nothing_but_our_own_pages(address):
    with pytest.raises(phone.NotAlone, match="is not a page of ours"):
        Alone().go(address)


def test_nothing_goes_round_that():
    code = {path.name: path.read_text(encoding="utf-8") for path in HERE.glob("*.py")}
    assert {name: text.count("Page.navigate\"") for name, text in code.items() if "Page.navigate\"" in text} == {"phone.py": 2}      # go(), and leave() to an empty page
    assert re.findall(r'"Page\.navigate", url=(\S+?)\)', code["phone.py"]) == ["address", '"about:blank"']
    assert re.findall(r'VIEW", "-d", ([^,)]+)', code["adb.py"]) == ['"about:blank"']
    assert set(re.findall(r"https?://[^/\s\"'{]+", code["journeys.py"])) == {"http://127.0.0.1:"} and "location.href =" not in code["journeys.py"]


def test_a_page_that_led_elsewhere_stops_the_run():
    Alone(history=["about:blank", "http://127.0.0.1:8000/office"]).stayed_at_home()
    with pytest.raises(phone.NotAlone, match="it was on https://example.com/"):
        Alone(history=["http://127.0.0.1:8000/", "https://example.com/"]).stayed_at_home()
