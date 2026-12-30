"""What a finger and the phone's own buttons do, through Android itself (`adb shell input`). Numbers are the screen's pixels."""
from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path

from tests.android.terms import machine

BROWSER, ACTIVITY = machine()["BROWSER"], machine()["BROWSER_ACTIVITY"]
FLAG_FILE = "/data/local/tmp/chrome-command-line"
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
                        ("cmd", "connectivity", "airplane-mode", "enable"), ("svc", "wifi", "disable"), ("svc", "data", "disable"),       # nothing on it talks to anybody: the page comes by the cable
                        # On an Android that is not a developer's build Chrome reads the file with our flags only while it is the
                        # "debug app" and debugging is on (CommandLineInitUtil.java). The file has to be readable for it.
                        ("settings", "put", "global", "adb_enabled", "1"), ("am", "set-debug-app", "--persistent", BROWSER),
                        (f"echo '{FLAGS}' > {FLAG_FILE} && chmod 644 {FLAG_FILE}",)):
            self.shell(*command)
        try:                        # or its question lies over the page
            self.shell("pm", "grant", BROWSER, "android.permission.POST_NOTIFICATIONS")
        except RuntimeError as error:
            print(f"the browser may ask about notifications: {error}")
        now = (self.shell("settings", "get", "global", "adb_enabled"), self.shell("settings", "get", "global", "debug_app"), self.shell("cat", FLAG_FILE))
        if now != ("1", BROWSER, FLAGS):
            raise RuntimeError(f"the browser would not read our flags: debugging {now[0]}, debug app {now[1]}, the file {'is ours' if now[2] == FLAGS else 'is not ours'}")
        return f"Android {self.shell('getprop', 'ro.build.version.release')} ({self.shell('getprop', 'ro.build.type')}), {BROWSER} {self.version()}"

    def version(self) -> str:
        found = re.search(r"versionName=(\S+)", self.shell("dumpsys", "package", BROWSER))
        return found[1] if found else "(version not said)"

    def network(self) -> str:
        """The network Android would use now, in its own words. "none" when it is alone."""
        found = re.search(r"Active default network: (\S+)", self.shell("dumpsys", "connectivity"))
        return found[1] if found else "not said"

    def start_browser(self, seconds: float = 240) -> int:
        """Starts the browser anew. Returns the port here on which its DevTools answer. Chrome opens them some time after its
        first page, and never while its first-run screen is open; the very first start on a new phone is slow."""
        self.shell("am", "force-stop", BROWSER)
        said = self.shell("am", "start", "-W", "-n", f"{BROWSER}/{ACTIVITY}", "-a", "android.intent.action.VIEW", "-d", "about:blank")
        if "Complete" not in said:
            raise RuntimeError(f"the browser did not start: {said}")
        started = time.monotonic()
        while not (sockets := [name for name in self.sockets() if re.fullmatch(r"chrome_devtools_remote(_\d+)?", name)]):
            waited, front = time.monotonic() - started, self.in_front()
            if waited > seconds or waited > seconds / 4 and "firstrun" in front.lower():       # that screen does not go away by itself
                raise RuntimeError(f"the browser did not open its DevTools in {waited:.0f} seconds; in front: {front}")
            time.sleep(2)
        return int(self.run("forward", "tcp:0", f"localabstract:{sockets[0]}"))

    def sockets(self) -> list[str]:
        """The names of the open sockets that belong to somebody's DevTools."""
        return sorted(set(re.findall(r"@(\S*devtools_remote\S*)", self.shell("cat", "/proc/net/unix"))))

    def in_front(self) -> str:
        """The screen that is open now, by the name of its program."""
        found = re.search(r"ResumedActivity[:=].*?\s(\S+/\S+)", self.shell("dumpsys", "activity", "activities"))
        return found[1].rstrip("}") if found else "nothing"

    def describe(self) -> str:
        """For the log of a run that failed: what the phone and the browser were doing. No page, no picture, no list of anything else."""
        def said(what) -> str:
            try:
                return what() or "nothing"
            except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                return f"not known ({type(error).__name__})"
        log = lambda: "\n    ".join([line for line in self.shell("logcat", "-d", "-v", "brief", "chromium:W", "cr_CommandLine:V", "cr_DevToolsServer:V", "cr_FirstRun:V", "ActivityTaskManager:I",
                                                                "AndroidRuntime:E", "'*:S'").splitlines() if "chrom" in line.lower() or "AndroidRuntime" in line][-40:])
        rows = {"build": lambda: self.shell("getprop", "ro.build.type"), "browser": self.version, "in front": self.in_front, "DevTools sockets": lambda: ", ".join(self.sockets()),
                "network": self.network, "debugging": lambda: self.shell("settings", "get", "global", "adb_enabled"), "debug app": lambda: self.shell("settings", "get", "global", "debug_app"),
                "file of flags": lambda: self.shell("ls", "-lZ", FLAG_FILE), "log": log}
        return "\n".join(f"  {name}: {said(what)}" for name, what in rows.items())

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


if __name__ == "__main__":
    print(Adb().describe())
