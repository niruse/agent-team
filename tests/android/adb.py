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
# In both sets: no first-run pages, no usage statistics, no reports of crashes, no account.
FEW = "_ --disable-fre --no-first-run --no-default-browser-check --metrics-recording-only --disable-breakpad --disable-sync"
# The offer to translate would lie over the page. The list of graphics chips on which Chrome refuses to draw in 3D has the
# emulator's, which is no chip at all, on it.
ALL = FEW + " --disable-features=Translate --ignore-gpu-blocklist --disable-background-networking --disable-component-update"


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
        for command in (("svc", "power", "stayon", "true"), ("wm", "dismiss-keyguard"),
                        # Not hidden: with hidden dialogs Android does not ask whether to wait for a program that is slow, it ends
                        # it (AppErrors.java, handleShowAnrUi). That is what most likely ended Chrome in the second run on GitHub.
                        ("settings", "put", "global", "hide_error_dialogs", "0"),
                        ("settings", "put", "system", "accelerometer_rotation", "0"), ("settings", "put", "system", "user_rotation", "0"),
                        ("cmd", "connectivity", "airplane-mode", "enable"), ("svc", "wifi", "disable"), ("svc", "data", "disable"),       # nothing on it talks to anybody: the page comes by the cable
                        # On an Android that is not a developer's build Chrome reads the file with our flags only while it is the
                        # "debug app" and debugging is on (CommandLineInitUtil.java). The file has to be readable for it.
                        ("settings", "put", "global", "adb_enabled", "1"), ("am", "set-debug-app", "--persistent", BROWSER)):
            self.shell(*command)
        try:                        # or its question lies over the page
            self.shell("pm", "grant", BROWSER, "android.permission.POST_NOTIFICATIONS")
        except RuntimeError as error:
            print(f"the browser may ask about notifications: {error}")
        return f"Android {self.shell('getprop', 'ro.build.version.release')} ({self.shell('getprop', 'ro.build.type')}), {BROWSER} {self.version()}"

    def version(self) -> str:
        found = re.search(r"versionName=(\S+)", self.shell("dumpsys", "package", BROWSER))
        return found[1] if found else "(version not said)"

    def network(self) -> str:
        """The network Android would use now, in its own words. "none" when it is alone."""
        found = re.search(r"Active default network: (\S+)", self.shell("dumpsys", "connectivity"))
        return found[1] if found else "not said"

    def write_flags(self, flags: str) -> None:
        self.shell(f"echo '{flags}' > {FLAG_FILE} && chmod 644 {FLAG_FILE}")
        now = (self.shell("settings", "get", "global", "adb_enabled"), self.shell("settings", "get", "global", "debug_app"), self.shell("cat", FLAG_FILE))
        if now != ("1", BROWSER, flags):
            raise RuntimeError(f"the browser would not read our flags: debugging {now[0]}, debug app {now[1]}, the file {'is ours' if now[2] == flags else 'is not ours'}")

    def calm_down(self, seconds: float = 120) -> None:
        """A phone that has just started is busy with itself for a while, and a browser started then is slow enough to be called dead."""
        started = time.monotonic()
        while (load := self.load()) > 4 and time.monotonic() - started < seconds:
            time.sleep(3)
        print(f"The phone's load before the browser starts: {load}, after {time.monotonic() - started:.0f} seconds")

    def load(self) -> float:
        found = re.search(r"load average: ([\d.]+)", self.shell("uptime"))
        return float(found[1]) if found else 0.0

    def start_browser(self) -> int:
        """Starts the browser anew. Returns the port here on which its DevTools answer. When it does not come up with all our
        flags it is tried once more with few of them, and the log says which set it was."""
        for name, flags in (("all", ALL), ("few", FEW)):
            self.write_flags(flags)
            try:
                socket = self._open_browser()
            except RuntimeError as error:
                print(f"The browser with {name} of our flags: {error}\n{self.describe()}")
                last = error
                continue
            print(f"The browser came up with {name} of our flags")
            return int(self.run("forward", "tcp:0", f"localabstract:{socket}"))
        raise RuntimeError(f"with few of our flags too: {last}")

    def _open_browser(self, seconds: float = 240, away: float = 20) -> str:
        """The name of its DevTools socket. Chrome opens it some time after its first page, and never while its first-run
        screen is open; the very first start on a new phone is slow."""
        self.shell("am", "force-stop", BROWSER)
        said = self.shell("am", "start", "-W", "-n", f"{BROWSER}/{ACTIVITY}", "-a", "android.intent.action.VIEW", "-d", "about:blank")
        if "Complete" not in said:
            raise RuntimeError(f"it did not start: {said}")
        started = seen = time.monotonic()
        while not (sockets := [name for name in self.sockets() if re.fullmatch(r"chrome_devtools_remote(_\d+)?", name)]):
            self.wait_for_the_slow()
            now, front = time.monotonic(), self.in_front()
            seen = now if BROWSER in front else seen
            if now - seen > away:
                raise RuntimeError(f"it was gone {seen - started:.0f} seconds after its start; in front: {front}")
            if now - started > seconds or now - started > seconds / 4 and "firstrun" in front.lower():       # that screen does not go away by itself
                raise RuntimeError(f"it did not open its DevTools in {now - started:.0f} seconds; in front: {front}")
            time.sleep(2)
        return sockets[0]

    def wait_for_the_slow(self) -> bool:
        """Android asks whether to close a program that does not answer, or to wait: the answer is always to wait. What it
        says of a program that crashed is closed, or it would lie over the page. Both are printed."""
        asked = re.search(r"mCurrentFocus=.*Application (Not Responding|Error): ([\w.:]+)", self.shell("dumpsys", "window", "displays"))
        if not asked:
            return False
        slow = asked[1] == "Not Responding"
        print(f"Android says that {asked[2]} " + ("does not answer; told it to wait" if slow else "crashed"))
        screen = "/data/local/tmp/question.xml"
        self.shell("uiautomator", "dump", screen)
        button = re.search(rf'resource-id="android:id/{"aerr_wait" if slow else "aerr_close"}"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', self.shell("cat", screen))
        if button:                  # otherwise it has gone away by itself meanwhile
            left, top, right, bottom = map(int, button.groups())
            self.tap((left + right) / 2, (top + bottom) / 2)
        return True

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
        def lines(command: str, wanted: str, most: int):
            """The last lines that are about the browser, each cut short. Nothing else is taken over."""
            return lambda: "".join(f"\n    {line.strip()[:300]}" for line in [one for one in self.shell(command).splitlines() if re.search(wanted, one)][-most:])
        about = re.escape(BROWSER)
        rows = {"build": lambda: self.shell("getprop", "ro.build.type"), "browser": self.version, "its processes": lambda: self.shell(f"pidof {BROWSER} || true"), "in front": self.in_front,
                "DevTools sockets": lambda: ", ".join(self.sockets()), "network": self.network, "load": lambda: str(self.load()),
                "debugging": lambda: self.shell("settings", "get", "global", "adb_enabled"), "debug app": lambda: self.shell("settings", "get", "global", "debug_app"),
                "file of flags": lambda: self.shell("ls", "-lZ", FLAG_FILE),
                # Android's own record of why each of its processes ended: a crash, no answer, memory, somebody's request.
                "how it ended": lines(f"dumpsys activity exit-info {BROWSER}", r"process=|reason=|description=", 16),
                "events": lines("logcat -b events -d -v time am_crash am_anr am_proc_died am_kill am_proc_start am_low_memory wm_finish_activity '*:S'", about + "|am_low_memory", 25),
                "no answer": lines("logcat -d -v time ActivityManager:E '*:S'", r"ANR in|Reason:|Load:|" + about, 15),
                "crashes": lines("logcat -b crash -d -v time", r".", 40),
                "log": lines("logcat -d -v time chromium:W cr_CommandLine:V cr_DevToolsServer:V cr_FirstRun:V ActivityTaskManager:I AndroidRuntime:E libc:F DEBUG:F '*:S'", r"(?i)chrom|AndroidRuntime|libc|DEBUG", 40)}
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
