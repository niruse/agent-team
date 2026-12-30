"""What a finger and the phone's own buttons do, through Android itself (`adb shell input`). Numbers are the screen's pixels."""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from tests.android.terms import machine

BROWSER = machine()["BROWSER"]
# First-run pages and the offer to translate would lie over the page. The list of graphics chips on which Chrome refuses
# to draw in 3D has the emulator's, which is no chip at all, on it. The second line: no usage statistics, no reports of crashes, no account.
FLAGS = ("_ --disable-fre --no-first-run --no-default-browser-check --disable-features=Translate --ignore-gpu-blocklist "
         "--metrics-recording-only --disable-breakpad --disable-sync --disable-background-networking --disable-component-update")


class Adb:
    def __init__(self, program: str = "", serial: str = "") -> None:
        home = os.environ.get("ANDROID_HOME")
        self.program = program or os.environ.get("ADB") or (str(Path(home) / "platform-tools" / "adb") if home else "adb")
        self.serial = serial or os.environ.get("ANDROID_SERIAL", "")

    def run(self, *args: str, timeout: int = 60) -> str:
        done = subprocess.run([self.program, *(["-s", self.serial] if self.serial else []), *args], capture_output=True, text=True, timeout=timeout)
        if done.returncode:
            raise RuntimeError(f"adb {' '.join(args)}: {(done.stderr or done.stdout).strip()}")
        return done.stdout.strip()

    def shell(self, *args: str) -> str:
        return self.run("shell", *args)

    # ---- before the first test ----

    def prepare(self) -> str:
        """The phone stays awake and unlocked, and nothing but the page is on its screen. Returns what it is."""
        packages = self.shell("pm", "list", "packages", BROWSER).split()
        if f"package:{BROWSER}" not in packages:
            raise RuntimeError(f"this Android has no {BROWSER}")
        for command in (("svc", "power", "stayon", "true"), ("wm", "dismiss-keyguard"), ("settings", "put", "global", "hide_error_dialogs", "1"),
                        ("settings", "put", "system", "accelerometer_rotation", "0"), ("settings", "put", "system", "user_rotation", "0"),
                        ("svc", "wifi", "disable"), ("svc", "data", "disable"),       # nothing on it talks to anybody: the page comes by the cable
                        ("am", "set-debug-app", "--persistent", BROWSER), (f"echo '{FLAGS}' > /data/local/tmp/chrome-command-line",)):
            self.shell(*command)
        version = re.search(r"versionName=(\S+)", self.shell("dumpsys", "package", BROWSER))
        return f"Android {self.shell('getprop', 'ro.build.version.release')}, {BROWSER} {version[1] if version else '(version not said)'}"

    def network(self) -> str:
        """The network Android would use now, in its own words. "none" when it is alone."""
        found = re.search(r"Active default network: (\S+)", self.shell("dumpsys", "connectivity"))
        return found[1] if found else "not said"

    def start_browser(self) -> int:
        """Starts the browser anew. Returns the port here on which its DevTools answer."""
        self.shell("am", "force-stop", BROWSER)
        self.shell("am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", "about:blank", BROWSER)
        return int(self.run("forward", "tcp:0", "localabstract:chrome_devtools_remote"))

    def reach(self, port: int) -> None:
        """The phone's own 127.0.0.1:<port> is this machine's."""
        self.run("reverse", f"tcp:{port}", f"tcp:{port}")

    # ---- a hand ----

    def tap(self, x: float, y: float) -> None:
        self.shell("input", "tap", str(round(x)), str(round(y)))

    def swipe(self, x: float, y: float, to_x: float, to_y: float, ms: int) -> None:
        """One finger goes down, moves in a straight line for this long, and is lifted."""
        self.shell("input", "swipe", *(str(round(n)) for n in (x, y, to_x, to_y, ms)))

    def back(self) -> None:
        self.shell("input", "keyevent", "KEYCODE_BACK")

    def home(self) -> None:
        self.shell("input", "keyevent", "KEYCODE_HOME")

    def return_to_browser(self) -> None:
        self.shell("am", "start", "-W", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", BROWSER)

    def turn(self, sideways: bool) -> None:
        self.shell("settings", "put", "system", "user_rotation", "1" if sideways else "0")

    def size(self) -> tuple[int, int]:
        """The screen's width and height, held upright."""
        found = re.findall(r"(\d+)x(\d+)", self.shell("wm", "size"))
        return int(found[-1][0]), int(found[-1][1])

    def close(self) -> None:
        self.turn(False)
