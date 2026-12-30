"""Takes the place of `adb` when there is no phone: a desktop Chromium of a phone's size (docs/android.md).

    ANDROID_CHECKS=on ANDROID_STAND_IN=<path of a Chromium> python -m pytest tests/android/journeys.py

For writing and changing the journeys only. It says nothing about Android: its touches begin inside the browser, "back"
is the browser's own history, and there is no other app to go to. The first journey, which asks what it runs on, fails.
"""
from __future__ import annotations

import os
import re
import signal
import subprocess
import tempfile
import time

from tests.android.devtools import Page

WIDTH, HEIGHT = 360, 672


class StandIn:
    def __init__(self, program: str) -> None:
        self.program, self.browser, self.hand = program, None, None

    def prepare(self) -> str:
        return "a stand-in, not a phone"

    def calm_down(self) -> None:
        """Nothing to wait for."""

    def wait_for_the_slow(self) -> bool:
        return False

    def network(self) -> str:
        return "none"               # as far as its browser goes: see start_browser

    def start_browser(self) -> int:
        self.stop()
        self.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.browser = subprocess.Popen([self.program, "--headless", "--no-sandbox", "--remote-debugging-port=0", "--enable-unsafe-swiftshader", "--touch-events=enabled",
                                         f"--user-data-dir={self.folder.name}", "about:blank"], stderr=subprocess.PIPE, text=True, start_new_session=True)
        port = next(int(found[1]) for line in self.browser.stderr if (found := re.search(r"ws://127\.0\.0\.1:(\d+)/", line)))
        self.hand = Page(port)
        self.hand.send("Network.enable")
        self.hand.send("Network.setBlockedURLs", urls=["https://*"])          # it is to be alone too; our own pages are http
        self.hand.send("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        self.turn(False)
        return port

    def reach(self, port: int) -> None:
        """It is on this machine already."""

    def turn(self, sideways: bool) -> None:
        width, height = (HEIGHT, WIDTH) if sideways else (WIDTH, HEIGHT)
        self.hand.send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=2, mobile=True)

    def size(self) -> tuple[int, int]:
        return WIDTH * 2, HEIGHT * 2

    def _touch(self, kind: str, *at: float) -> None:
        self.hand.send("Input.dispatchTouchEvent", type=kind, touchPoints=[{"x": at[0] / 2, "y": at[1] / 2}] if at else [])

    def tap(self, x: float, y: float) -> None:
        self._touch("touchStart", x, y)
        self._touch("touchEnd")

    def swipe(self, x: float, y: float, to_x: float, to_y: float, ms: int) -> None:
        self._touch("touchStart", x, y)
        steps = max(2, ms // 25)
        for step in range(1, steps + 1):
            self._touch("touchMove", x + (to_x - x) * step / steps, y + (to_y - y) * step / steps)
            time.sleep(ms / steps / 1000)
        self._touch("touchEnd")

    def finger(self, what: str, x: float, y: float) -> None:
        self._touch({"DOWN": "touchStart", "MOVE": "touchMove", "UP": "touchEnd"}[what], *(() if what == "UP" else (x, y)))

    def back(self) -> None:
        if self.hand.js("Boolean(document.querySelector('dialog[open]'))"):
            for kind in ("rawKeyDown", "keyUp"):
                self.hand.send("Input.dispatchKeyEvent", type=kind, key="Escape", code="Escape", windowsVirtualKeyCode=27)
            return
        history = self.hand.send("Page.getNavigationHistory")
        self.hand.send("Page.navigateToHistoryEntry", entryId=history["entries"][history["currentIndex"] - 1]["id"])

    def home(self) -> None:
        raise RuntimeError("the stand-in has no other app to go to")

    def return_to_browser(self) -> None:
        """Never left."""

    def stop(self) -> None:
        if self.browser:
            self.hand.close()
            os.killpg(self.browser.pid, signal.SIGKILL)       # the browser is many processes
            self.browser.wait()
            self.browser.stderr.close()
            self.folder.cleanup()
            self.browser = None

    close = stop
