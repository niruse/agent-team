"""A phone in the hand: touches are given in the page's own pixels and go through Android, and the page says where they came down."""
from __future__ import annotations

import os
import time
from contextlib import contextmanager

from tests.android import alone
from tests.android.alone import NotAlone
from tests.android.devtools import Page

# In every page: where each finger really came down, and how many milliseconds after Android made the touch the page had it (both
# by one clock: Chrome takes over Android's own time of the touch). It only listens.
LISTEN = ("window.__downs = []; window.addEventListener('pointerdown', (e) => window.__downs.push({ x: e.clientX, y: e.clientY, kind: e.pointerType, real: e.isTrusted, wait: Math.round(performance.now() - e.timeStamp) }), "
          "{ capture: true, passive: true });")
TO_ARRIVE = 10       # seconds for a touch to reach the page at all
# Seconds after which a touch that did arrive is an error. The emulator draws a moving picture 15 to 25 times a second, so this is the time of 30 frames or
# more: no drawing explains it, and a person would have pressed again long before.
TOO_LATE = 2
OURS = "http://127.0.0.1:"        # the only pages this phone ever opens: its Android is old, and its known faults stay open
OUTSIDE = "https://developer.android.com/"      # tried once, to see that it cannot be reached
SWALLOW = "['touchend', 'click'].forEach((name) => window.addEventListener(name, (e) => { e.preventDefault(); e.stopImmediatePropagation(); }, { capture: true, passive: false })); true"


class Phone:
    def __init__(self, adb) -> None:
        self.adb = adb
        self.what = adb.prepare()
        print(f"\n{self.what}")
        self.sideways, self.edges, self.waits = False, {}, []
        self.page: Page
        self.no_network()
        if os.environ.get("ANDROID_CONTROL") == alone.SUCCEEDED:          # emulator.sh asked, before it switched the network off
            alone.prove(adb)
        else:
            print("No proof without the browser: the phone was not seen to reach this machine while its network was on")
        self.adb.calm_down()
        self.start()
        self.nothing_answers()

    def start(self) -> None:
        self.page = Page(self.adb.start_browser())
        self.page.send("Page.addScriptToEvaluateOnNewDocument", source=LISTEN)

    def no_network(self, seconds: float = 30) -> None:
        """Before the browser starts: Android says itself that it has no network."""
        until = time.monotonic() + seconds
        while (network := self.adb.network()) != "none":            # switching it off takes a moment
            if time.monotonic() > until:
                raise NotAlone(f"Android still has a network ({network})")
            time.sleep(1)
        print("Android's word for its network: none")

    def nothing_answers(self) -> None:
        """Before the first page: a request to the outside really fails."""
        tried = self.page.js(f"Promise.race([fetch({OUTSIDE!r}, {{ mode: 'no-cors', cache: 'no-store' }}).then(() => 'answered', () => 'failed'), "
                             "new Promise((done) => setTimeout(() => done('neither answered nor failed'), 20000))])")
        if tried != "failed":
            raise NotAlone(f"{OUTSIDE} {tried}")
        print(f"A request to {OUTSIDE}: failed, as it should")
        self.page.errors.clear()

    def stayed_at_home(self) -> None:
        """Every page of this browser so far was ours."""
        strange = [one["url"] for one in self.page.send("Page.getNavigationHistory")["entries"] if one["url"] != "about:blank" and not one["url"].startswith(OURS)]
        if strange:
            raise NotAlone(f"it was on {strange[0]}")

    def forget(self) -> None:
        """As on a first visit: no cookies, held upright. (What a page stores belongs to its port, and every test has its own.)"""
        self.adb.wait_for_the_slow()             # a question of Android's would take the next touches
        self.page.send("Network.clearBrowserCookies")
        self.turn(False)
        self.page.errors.clear()

    def measure(self, address: str) -> None:
        """Where the page begins on the screen, held upright and sideways: one touch in the middle of each, and the page's
        word for where it was. The browser's bars differ between versions, so nothing about them is assumed."""
        for sideways in (True, False):
            self.turn(sideways)
            self.go(address)
            self.page.js(SWALLOW)
            width, height = self.adb.size()[::-1] if sideways else self.adb.size()
            self.adb.tap(width / 2, height / 2)
            down = self.page.wait("window.__downs[0]", 15)
            scale = self.page.js("window.devicePixelRatio")
            self.edges[sideways] = {"left": width / 2 / scale - down["x"], "top": height / 2 / scale - down["y"], "height": self.page.js("window.innerHeight")}
        self.page.errors.clear()

    def go(self, address: str) -> None:
        if not address.startswith(OURS):
            raise NotAlone(f"{address} is not a page of ours")
        self.page.send("Page.navigate", url=address)
        path = address.split("/", 3)[3].split("?")[0]
        self.page.wait(f"document.readyState === 'complete' && location.pathname === {('/' + path)!r} && Boolean(window.__downs)", 60)

    def leave(self) -> None:
        self.page.send("Page.navigate", url="about:blank")
        self.page.wait("location.href === 'about:blank'")

    def on_screen(self, x: float, y: float) -> tuple[float, float]:
        edge = self.edges[self.sideways]
        now = self.page.js("({ scale: window.devicePixelRatio, height: window.innerHeight })")
        top = edge["top"] - (now["height"] - edge["height"])          # the address bar goes away when a page is scrolled
        return (x + edge["left"]) * now["scale"], (y + top) * now["scale"]

    def _so_far(self) -> list:
        """Which page this is, and how many touches it had."""
        return self.page.js("[performance.timeOrigin, window.__downs.length]")

    def _came_down(self, x: float, y: float, before: list) -> None:
        """This touch, not the one before it, reached the page in time, was a finger's, and came down where it was meant to.
        Android says that a touch is done before the page has it: a page that is busy has it later."""
        until = time.monotonic() + TO_ARRIVE
        while True:
            try:
                page, down = self.page.js(f"[performance.timeOrigin, window.__downs[{before[1]}] || null]")
                if page != before[0]:            # that touch already led to another page
                    return
                if down:
                    break
            except RuntimeError:                 # it is leading there now
                pass
            assert time.monotonic() < until, f"meant ({x:.0f}, {y:.0f}), and no touch reached the page in {TO_ARRIVE} seconds"
            time.sleep(0.02)
        self.waits.append(down["wait"])
        assert down["kind"] == "touch" and down["real"] and abs(down["x"] - x) <= 3 and abs(down["y"] - y) <= 3, f"meant ({x:.0f}, {y:.0f}), came down {down}"
        assert down["wait"] <= TOO_LATE * 1000, f"the page had the touch at ({x:.0f}, {y:.0f}) only after {down['wait']} ms"

    def how_long(self) -> str:
        """For the log, once after each journey: how long each touch waited for the page."""
        waits, self.waits = self.waits, []
        return f"{len(waits)} touches, the longest wait {max(waits)} ms, half of them at most {sorted(waits)[(len(waits) - 1) // 2]} ms; in their order: {' '.join(map(str, waits))}" if waits else "no touch was timed"

    def tap(self, x: float, y: float) -> None:
        before = self._so_far()
        self.adb.tap(*self.on_screen(x, y))
        self._came_down(x, y, before)

    def swipe(self, x: float, y: float, to_x: float, to_y: float, ms: int = 400) -> None:
        before = self._so_far()
        self.adb.swipe(*self.on_screen(x, y), *self.on_screen(to_x, to_y), ms)
        self._came_down(x, y, before)

    def box(self, selector: str) -> dict:
        return self.page.wait(f"(() => {{ const e = document.querySelector({selector!r}); if (!e || !e.checkVisibility()) {{ return null; }} const r = e.getBoundingClientRect(); "
                              "return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, x: (r.left + r.right) / 2, y: (r.top + r.bottom) / 2 }; })()", 20)

    def press(self, selector: str) -> None:
        """A finger on the middle of an element, which has to be what is really there: nothing may lie over it."""
        self.page.wait(f"(() => {{ const e = document.querySelector({selector!r}); if (!e || !e.checkVisibility()) {{ return false; }} const r = e.getBoundingClientRect(); "
                       "const there = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return Boolean(there) && (e.contains(there) || there.contains(e)); })()", 20)
        box = self.box(selector)
        self.tap(box["x"], box["y"])

    @contextmanager
    def finger(self, x: float, y: float, by_x: float, by_y: float):
        """One finger comes down, moves by this much, and stays for as long as the caller needs."""
        there, before = self.on_screen(x + by_x, y + by_y), self._so_far()
        self.adb.finger("DOWN", *self.on_screen(x, y))
        try:
            self.adb.finger("MOVE", *there)
            yield
        finally:
            self.adb.finger("UP", *there)
        self._came_down(x, y, before)

    @contextmanager
    def two_fingers(self, one: tuple, other: tuple):
        """Two thumbs at once, each (x, y, by x, by y), held as `finger`. `adb` has one finger only, so these two begin inside the browser."""
        def touch(kind: str, part: float) -> None:
            points = [] if kind == "touchEnd" else [{"x": x + part * dx, "y": y + part * dy, "id": number} for number, (x, y, dx, dy) in enumerate((one, other))]
            self.page.send("Input.dispatchTouchEvent", type=kind, touchPoints=points)
        touch("touchStart", 0)
        try:
            for step in range(1, 6):
                touch("touchMove", step / 5)
            yield
        finally:
            touch("touchEnd", 1)

    def turn(self, sideways: bool) -> None:
        self.adb.turn(sideways)
        self.page.wait(f"(window.innerWidth > window.innerHeight) === {str(sideways).lower()}", 30)
        time.sleep(1)                   # Android turns the picture for some moments more
        self.sideways = sideways

    def close(self) -> None:
        self.page.close()
        self.adb.close()
