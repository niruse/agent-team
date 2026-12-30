"""What a finger and the phone's own buttons do, through Android itself (`adb shell input`). Numbers are the screen's pixels."""
from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path
from typing import Callable

from tests.android.terms import machine

BROWSER, ACTIVITY = machine()["BROWSER"], machine()["BROWSER_ACTIVITY"]
FLAG_FILE = "/data/local/tmp/chrome-command-line"
# No first-run pages, no usage statistics, no reports of crashes, no account; and nothing over the page that offers to translate.
# The list of graphics chips on which Chrome refuses to draw in 3D has the emulator's, which is no chip at all, on it.
ALL = ("_ --disable-fre --no-first-run --no-default-browser-check --metrics-recording-only --disable-breakpad --disable-sync "
       "--disable-features=Translate --ignore-gpu-blocklist --disable-background-networking --disable-component-update")
# In the third run Chrome's main process crashed some seconds after its start, with all of our flags and with few of them
# (docs/android.md). So it is started in one way after the other, each a change of one thing, until one lives and can be used.
# What it is, the flags (none: no file), whether Chrome is the "debug app", and whether the journeys may use it: those that
# leave out what keeps Chrome's statistics off only look for the cause, on an empty page, and only while it is proved before each
# of them that the phone has no network. Without that proof they are left out.
LADDER = (("all of our flags", ALL, True, True),
          ("drawing without Vulkan", ALL.replace("=Translate", "=Translate,Vulkan"), True, True),
          ("drawing inside the main process", ALL + " --in-process-gpu", True, True),
          ("without --metrics-recording-only", ALL.replace(" --metrics-recording-only", ""), True, False),
          ("without --disable-breakpad", ALL.replace(" --disable-breakpad", ""), True, False),
          ("only --disable-fre", "_ --disable-fre", True, False),
          ("no flags at all", "", True, False),
          ("no flags at all, and not the debug app", "", False, False))
CRASH = r"(?i)\bsignal \d+ \(|FATAL EXCEPTION"


class Adb:
    def __init__(self, program: str = "", serial: str = "") -> None:
        home = os.environ.get("ANDROID_HOME")
        self.program = program or os.environ.get("ADB") or (str(Path(home) / "platform-tools" / "adb") if home else "adb")
        self.serial = serial or os.environ.get("ANDROID_SERIAL", "")
        self.ladder = LADDER
        self.proof: Callable[[], None] | None = None         # that there is no network, asked without the browser (alone.py); None: there is none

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
                        # it (AppErrors.java, handleShowAnrUi).
                        ("settings", "put", "global", "hide_error_dialogs", "0"),
                        ("settings", "put", "system", "accelerometer_rotation", "0"), ("settings", "put", "system", "user_rotation", "0"),
                        ("settings", "put", "global", "adb_enabled", "1")):
            self.shell(*command)
        self.cut_off()
        return f"Android {self.shell('getprop', 'ro.build.version.release')} ({self.shell('getprop', 'ro.build.type')}), {BROWSER} {self.version()}"

    def cut_off(self) -> None:
        """Nothing on it talks to anybody: the page comes by the cable."""
        for command in (("cmd", "connectivity", "airplane-mode", "enable"), ("svc", "wifi", "disable"), ("svc", "data", "disable")):
            self.shell(*command)

    def version(self) -> str:
        found = re.search(r"versionName=(\S+)", self.shell("dumpsys", "package", BROWSER))
        return found[1] if found else "(version not said)"

    def network(self) -> str:
        """The network Android would use now, in its own words. "none" when it is alone."""
        found = re.search(r"Active default network: (\S+)", self.shell("dumpsys", "connectivity"))
        return found[1] if found else "not said"

    def as_new(self, flags: str, debug_app: bool) -> None:
        """The browser as on its first day, so that no start has the crash before it to go by, and with these flags. On an
        Android that is not a developer's build it reads them only while it is the "debug app" and debugging is on
        (CommandLineInitUtil.java), and the file has to be readable for it."""
        self.shell("am", "force-stop", BROWSER)
        for command in (("clear", BROWSER), ("grant", BROWSER, "android.permission.POST_NOTIFICATIONS")):        # or its question lies over the page
            try:
                self.shell("pm", *command)
            except RuntimeError as error:
                print(f"the browser is not quite as new, or may ask about notifications: {error}")
        self.shell(*(("am", "set-debug-app", "--persistent", BROWSER) if debug_app else ("am", "clear-debug-app")))
        self.shell(f"echo '{flags}' > {FLAG_FILE} && chmod 644 {FLAG_FILE}" if flags else f"rm -f {FLAG_FILE}")
        if flags:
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
        """Starts the browser anew, and returns the port here on which its DevTools answer. One line in the log for each way of
        starting it: what was tried, whether it lived, and the first line of the crash. The way that worked is kept."""
        for way in self.ladder:
            what, flags, debug_app, useful = way
            if not useful and not self.proof:
                print(f"Start with {what}: left out, because it is not proved without the browser that the phone has no network")
                continue
            self.as_new(flags, debug_app)
            if not useful:
                self.proof()
            before = len(self.crash_lines())
            browser, lived = self._lives()
            print(f"Start with {what}: {lived or 'lived 20 seconds'}{self._first_line(before, browser) if lived else ''}")
            if lived or not useful:
                continue
            try:
                socket = self._its_devtools(browser)
            except RuntimeError as error:
                print(f"  but {error}")
                continue
            print(f"The browser came up with {what}")
            self.ladder = (way,)
            return int(self.run("forward", "tcp:0", f"localabstract:{socket}"))
        if self.proof and any(not way[3] for way in self.ladder):
            self.proof()                    # and none came while the last of them ran
        raise RuntimeError("the browser did not come up in any way that the journeys may use; the lines above say what was tried")

    def main_process(self) -> str:
        return self.shell(f"pidof {BROWSER} || true")

    def _lives(self, seconds: float = 20) -> tuple[str, str]:
        """Its main process, and what became of it: nothing when it is still the same after this time."""
        try:
            said = self.shell("am", "start", "-W", "-n", f"{BROWSER}/{ACTIVITY}", "-a", "android.intent.action.VIEW", "-d", "about:blank")
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            said = str(error)
        if "Complete" not in said:
            return "", f"did not start: {' '.join(said.split())[:300]}"
        started, browser = time.monotonic(), self.main_process()
        if not browser:
            return "", "died before Android said that it had started"
        while (after := time.monotonic() - started) < seconds:
            if self.main_process() != browser:
                return browser, f"died, at most {after:.0f} seconds after Android said that it had started"
            self.wait_for_the_slow()
            time.sleep(1)
        return browser, ""

    def crash_lines(self) -> list[str]:
        return self.shell("logcat -b crash -d -v time").splitlines()

    def _first_line(self, before: int, browser: str, seconds: float = 10) -> str:
        """Android writes it down a moment after the crash. The main process's own, when others crashed too."""
        until = time.monotonic() + seconds
        while not (found := [line for line in self.crash_lines()[before:] if re.search(CRASH, line)]) and time.monotonic() < until:
            time.sleep(1)
        own = [line for line in found if browser and re.search(rf"\bpid {browser}\b|\( *{browser}\)", line)]
        return "; " + (own or found or ["Android wrote down no crash"])[0].strip()[:300]

    def _its_devtools(self, browser: str, seconds: float = 240) -> str:
        """The name of its DevTools socket. Chrome opens it some time after its first page, and never while its first-run
        screen is open; the very first start on a new phone is slow."""
        started = time.monotonic()
        while not (sockets := [name for name in self.sockets() if re.fullmatch(r"chrome_devtools_remote(_\d+)?", name)]):
            self.wait_for_the_slow()
            after, front = time.monotonic() - started, self.in_front()
            if self.main_process() != browser:
                raise RuntimeError(f"it died {after:.0f} seconds later; in front: {front}")
            if after > seconds or after > seconds / 4 and "firstrun" in front.lower():       # that screen does not go away by itself
                raise RuntimeError(f"it did not open its DevTools in {after:.0f} seconds more; in front: {front}")
            time.sleep(2)
        return sockets[0]

    def wait_for_the_slow(self) -> bool:
        """Android asks whether to close a program that does not answer, or to wait: the answer is always to wait. What it
        says of a program that crashed is closed, or it would lie over the page. Both are printed, but for the browser's own crash: start_browser says that."""
        asked = re.search(r"mCurrentFocus=.*Application (Not Responding|Error): ([\w.:]+)", self.shell("dumpsys", "window", "displays"))
        if not asked:
            return False
        slow = asked[1] == "Not Responding"
        if slow or asked[2] != BROWSER:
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
        def crash() -> str:
            """The last one, once: its head and 14 frames. A frame's long path is cut to the file, so that the file's own number fits."""
            every = self.crash_lines()
            begins = max((number for number, line in enumerate(every) if re.search(r"Fatal signal|FATAL EXCEPTION", line)), default=0)
            kept, frames = [], 0
            for line in every[begins:]:
                frames += bool(re.search(r"#\d+ pc |\bat \S+\(", line))
                if frames > 14 or len(kept) == 45:
                    break
                kept.append("\n    " + re.sub(r"/data/app/\S*/", "", line.strip())[:300])
            return "".join(kept)
        about = re.escape(BROWSER)
        rows = {"build": lambda: self.shell("getprop", "ro.build.type"), "browser": self.version, "its processes": self.main_process, "in front": self.in_front,
                "DevTools sockets": lambda: ", ".join(self.sockets()), "network": self.network, "load": lambda: str(self.load()),
                "memory": lambda: ", ".join(re.findall(r"(?:MemTotal|MemAvailable): +\d+ kB", self.shell("cat", "/proc/meminfo"))),
                "debugging": lambda: self.shell("settings", "get", "global", "adb_enabled"), "debug app": lambda: self.shell("settings", "get", "global", "debug_app"),
                "file of flags": lambda: self.shell("ls", "-lZ", FLAG_FILE),
                # Android's own record of why each of its processes ended: a crash, no answer, memory, somebody's request.
                "how it ended": lines(f"dumpsys activity exit-info {BROWSER}", r"process=|reason=|description=", 16),
                "events": lines("logcat -b events -d -v time am_crash am_anr am_proc_died am_kill am_proc_start am_low_memory wm_finish_activity '*:S'", about + "|am_low_memory", 25),
                "no answer": lines("logcat -d -v time ActivityManager:E '*:S'", r"ANR in|Reason:|Load:|" + about, 15),
                "crashes": crash,
                "log": lines("logcat -d -v time chromium:W cr_CommandLine:V cr_DevToolsServer:V cr_FirstRun:V ActivityTaskManager:I AndroidRuntime:E '*:S'", r"(?i)chrom|AndroidRuntime", 40)}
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
