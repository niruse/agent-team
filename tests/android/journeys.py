"""The most important things a visitor does, in a real Chrome on Android (docs/android.md). A small set on purpose.

    ANDROID_CHECKS=on python -m pytest tests/android/journeys.py -s
    ANDROID_LOOKS=today,new      # which of the looks of the office; each journey runs once in each. "new" when nothing is said

It is not collected with the other tests: it needs a phone, and a phone that is missing is a failure here, never a skip.
The touches go through Android; only the two thumbs at once begin inside the browser. Nothing here measures speed.
"""
import os
import time
from contextlib import contextmanager
from subprocess import SubprocessError

import pytest

from tests.android.adb import Adb
from tests.android.phone import NotAlone, Phone
from tests.test_language_browser import Site
from tests.test_office_browser import Office, big_board, lies_on

languages = pytest.mark.parametrize("lang", ["en", "he"])
STILL = "window.__office.figures().every((f) => f.phase === 'still') && !window.__office.stats().drawing"
OPEN = "(document.querySelector('dialog[open]') || {}).id"
READY = "document.querySelector('dialog[open]') && !document.querySelector('dialog[open].sheet--quiet')"
VISITOR = "window.__office.visitor()"
# The looks, by the switches of the service. Where the way to something differs on purpose, `Look` knows both ways; what is asked is the same.
SWITCHES = {"today": {"feature_new_look": False, "feature_clear_view": False}, "new": {"feature_new_look": True, "feature_clear_view": True}}
LOOKS = [one.strip() for one in (os.environ.get("ANDROID_LOOKS") or "new").split(",")]


class Look:
    def __init__(self, name: str) -> None:
        self.name, self.settings = name, SWITCHES[name]           # a name that is not known is an error, not a journey less
        self.wall, self.menu = self.settings["feature_new_look"], self.settings["feature_clear_view"]

    def site(self, **more) -> Site:
        return Site(**self.settings, **more)

    def office(self, **more) -> Office:
        return Office(**self.settings, **more)

    def choose(self, phone, selector: str) -> None:
        """A button on the picture, or the same one in the one menu."""
        if self.menu:
            phone.press("#menu-open")
            phone.page.wait(f"{OPEN} === 'menu' && {READY}")
            scroll_to(phone, selector, "#menu")
        phone.press(selector)

    def change_view(self, phone) -> None:
        """Down to eye level or up again: the quick button that lies on the picture."""
        phone.press("#quick" if self.menu else "#view-toggle")

    def move_by(self, phone, way: str) -> None:
        """How to move, at eye level: the answer to the question, or "Navigation" in the menu."""
        if not self.menu:
            phone.press(f'#move-ask [data-move="{way}"]')
            return
        self.choose(phone, f'#menu label:has(input[name="move"][value="{way}"])')
        phone.page.wait(f"""document.querySelector('#menu input[name="move"][value="{way}"]').checked""", 10)
        self.close(phone, "menu")

    def to_the_ceos_list(self, phone) -> dict:
        """Into the CEO's room and to everybody's list there; returns where the visitor stands when the list is closed again. In the
        new look that room has a wall with everybody on it, the list is a choice of its own, and an open list moves the visitor a little."""
        self.choose(phone, "#ceo-go")
        if self.wall:
            phone.page.wait(f"!{OPEN} && {VISITOR}.inCeoRoom && {STILL}", 40)
            stood = phone.page.js(VISITOR)
            self.choose(phone, "#everyone")
        phone.page.wait(f"{OPEN} === 'panel' && {READY} && {STILL}", 40)
        return stood if self.wall else phone.page.js(VISITOR)

    def close(self, phone, sheet: str) -> None:
        phone.press(f"#{sheet} [data-close]")
        phone.page.wait(f"!{OPEN}")


@pytest.fixture(params=LOOKS)
def look(request) -> Look:
    return Look(request.param)


@pytest.fixture(scope="session")
def _phone():
    if os.environ.get("ANDROID_CHECKS") != "on":
        pytest.fail("ANDROID_CHECKS is not on (docs/android.md)")
    if os.environ.get("ANDROID_STAND_IN"):
        from tests.android.stand_in import StandIn
        adb = StandIn(os.environ["ANDROID_STAND_IN"])
    else:
        adb = Adb()
    try:
        phone = Phone(adb)
        with Site() as site:
            phone.adb.reach(site.port)
            phone.measure(f"http://127.0.0.1:{site.port}/no-such-page")
    except (NotAlone, OSError, RuntimeError, AssertionError, SubprocessError) as error:             # once, and not seventeen times the same
        try:
            adb.close()
        except (OSError, RuntimeError, SubprocessError):        # a phone that is gone; the first error is the one to say
            pass
        pytest.exit(f"stopped before the first journey: {type(error).__name__}: {error}\n(what the phone was doing: python -m tests.android.adb)", returncode=1)
    yield phone
    phone.close()


@pytest.fixture
def phone(_phone):
    try:
        _phone.forget()
    except (OSError, ConnectionError, AssertionError):       # the test before this one left a browser that is gone, and failed for it
        _phone.start()
        _phone.forget()
    yield _phone
    print(_phone.how_long())
    try:
        _phone.stayed_at_home()
    except NotAlone as error:
        pytest.exit(f"stopped: {error}", returncode=1)
    assert _phone.page.errors == []


@contextmanager
def on(phone: Phone, server):
    """The page is left before its server goes: otherwise it asks once more, and the refusal is an error of the next test."""
    with server:
        try:
            yield server
        finally:
            phone.leave()


def visit(phone: Phone, server, path: str) -> None:
    phone.adb.reach(server.port)
    phone.go(f"http://127.0.0.1:{server.port}{path}")
    if path.startswith("/office"):
        phone.page.wait("window.__office || !document.querySelector('#no-3d').hidden", 60)
        assert phone.page.js("document.querySelector('#no-3d').hidden"), "this Chrome does not draw in 3D"
        phone.page.wait(STILL, 60)


def go_in(phone: Phone, look: Look, way: str) -> None:
    """Down to eye level, and the answer to the question how to move."""
    look.change_view(phone)
    phone.page.wait(f"!{VISITOR}.above && {STILL}", 40)
    look.move_by(phone, way)


def hold_until(phone: Phone, name: str, held, metres: float = 0, radians: float = 0, seconds: float = 20) -> None:
    """Holds what `held` holds until the visitor has come this far and turned this much since then. Not for a fixed time: a
    slow machine draws few frames, and the office walks at most 0.3 m in each. The log says how long it took, and in how many."""
    far = "({ metres: Math.abs(v.x - w.from.x) + Math.abs(v.z - w.from.z), radians: Math.abs(v.yaw - w.from.yaw), frames: w.frames, seconds: (performance.now() - w.began) / 1000 })"
    phone.page.js(f"""(() => {{ const w = window.__held = {{ from: {VISITOR}, frames: 0, began: performance.now() }};
      const count = () => {{ if (window.__held === w) {{ w.frames += 1; requestAnimationFrame(count); }} }}; requestAnimationFrame(count); }})()""")
    until = time.monotonic() + seconds
    with held:
        while True:
            now = phone.page.js(f"(() => {{ const w = window.__held, v = {VISITOR}; return {far}; }})()")
            enough = now["metres"] >= metres and now["radians"] >= radians
            if enough or time.monotonic() > until:
                break
            time.sleep(0.1)
    phone.page.js("window.__held = null")
    said = f"{name}: {now['metres']:.2f} m and {now['radians']:.2f} radians in {now['seconds']:.1f} seconds and {now['frames']} frames"
    print(said)
    assert enough, f"{said}; meant were {metres} m and {radians} radians"
    phone.page.wait(STILL)


def scroll_to(phone: Phone, selector: str, inside: str = "") -> None:
    """With a finger, until the element is whole in its sheet (or on the page), and what scrolls has come to rest."""
    seen = f"""(async () => {{
      const e = document.querySelector({selector!r}), sheet = {inside!r} ? document.querySelector({inside!r}) : null, foot = sheet && sheet.querySelector('.sheet__rest');
      const at = () => e.getBoundingClientRect(); let last;
      do {{ last = at().top; await new Promise((done) => setTimeout(done, 150)); }} while (at().top !== last);
      const room = sheet ? sheet.getBoundingClientRect() : {{ top: 0, bottom: innerHeight, left: 0, right: innerWidth }};
      const top = Math.max(0, room.top), bottom = Math.min(innerHeight, room.bottom, foot && foot.checkVisibility() ? foot.getBoundingClientRect().top + 1 : innerHeight);
      return {{ way: at().bottom > bottom ? 1 : at().top < top ? -1 : 0, x: (room.left + room.right) / 2, top, bottom }}; }})()"""
    for _ in range(80):
        now = phone.page.js(seen)
        if not now["way"]:
            return
        middle, by = (now["top"] + now["bottom"]) / 2, now["way"] * min(160, (now["bottom"] - now["top"]) / 3)
        phone.swipe(now["x"], middle + by, now["x"], middle - by, 300)
    raise AssertionError(f"a finger does not bring {selector} into view")


def test_it_is_chrome_on_a_phone(phone, look):
    with on(phone, look.site()) as site:
        visit(phone, site, "/office")
        is_it = phone.page.js("""(() => { const gl = document.createElement('canvas').getContext('webgl2'), info = gl && gl.getExtension('WEBGL_debug_renderer_info');
          return { agent: navigator.userAgent, touch: navigator.maxTouchPoints, coarse: matchMedia('(pointer: coarse)').matches, size: [innerWidth, innerHeight, devicePixelRatio],
            draws: info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : '' }; })()""")
    print(is_it)
    assert "Android" in is_it["agent"] and "Mobile" in is_it["agent"] and "Chrome/" in is_it["agent"]
    assert is_it["touch"] >= 2 and is_it["coarse"] and is_it["size"][0] < 500


@languages
def test_the_list_opens_and_a_finger_reaches_its_end_and_the_office_and_back_returns(phone, look, lang):
    with on(phone, look.site()) as site:
        visit(phone, site, f"/?lang={lang}")
        assert phone.page.js("[document.documentElement.lang, document.documentElement.scrollWidth <= innerWidth]") == [lang, True]
        assert phone.page.js("[...document.querySelectorAll('#agents-list > li')].filter((one) => one.checkVisibility()).length") > 5
        scroll_to(phone, "#tasks-list > li:not([hidden]):nth-last-child(1 of :not([hidden]))")
        scroll_to(phone, "#nav-office")
        phone.press("#nav-office")
        phone.page.wait("location.pathname === '/office' && window.__office", 60)
        assert phone.page.js("document.documentElement.lang") == lang
        phone.adb.back()
        phone.page.wait("location.pathname === '/'", 30)


@languages
def test_from_above_everybody_is_in_view_and_a_finger_opens_a_card(phone, look, lang):
    with on(phone, look.office(default_lang=lang)) as office:
        visit(phone, office, "/office")
        page = phone.page
        assert page.js(f"[document.documentElement.lang, document.documentElement.scrollWidth <= innerWidth, {VISITOR}.above]") == [lang, True, True]
        spot = page.js("window.__office.screen('tester')")
        assert 0 < spot["x"] < page.js("innerWidth") and 0 < spot["y"] < page.js("innerHeight")
        phone.tap(spot["x"], spot["y"])
        page.wait(f"{OPEN} === 'card' && document.querySelector('#card').dataset.id === 'tester'")
        page.wait(READY)
        look.close(phone, "card")


def test_a_tap_on_the_floor_walks_there(phone, look):
    with on(phone, look.office()) as office:
        visit(phone, office, "/office")
        go_in(phone, look, "tap")
        before, spot = phone.page.js(VISITOR), phone.page.js("window.__office.floor(15, 16)")
        phone.tap(spot["x"], spot["y"])
        phone.page.wait(f"Math.hypot({VISITOR}.x - 15, {VISITOR}.z - 16) < 0.7", 40)
        assert (before["x"], before["z"]) != (15, 16)


def test_the_joysticks_walk_and_look_one_at_a_time_and_together(phone, look):
    with on(phone, look.office()) as office:
        visit(phone, office, "/office")
        go_in(phone, look, "stick")
        page, walk, turn = phone.page, phone.box("#stick"), phone.box("#look-stick")
        first = page.js(VISITOR)
        hold_until(phone, "walking", phone.finger(walk["x"], walk["y"], 0, -45), metres=1)
        walked = page.js(VISITOR)
        assert abs(walked["x"] - first["x"]) + abs(walked["z"] - first["z"]) > 0.5 and abs(walked["yaw"] - first["yaw"]) < 0.05
        hold_until(phone, "looking", phone.finger(turn["x"], turn["y"], -45, 0), radians=0.5)
        looked = page.js(VISITOR)
        assert abs(looked["yaw"] - walked["yaw"]) > 0.3 and abs(looked["x"] - walked["x"]) + abs(looked["z"] - walked["z"]) < 0.05
        hold_until(phone, "both", phone.two_fingers((walk["x"], walk["y"], 0, 40), (turn["x"], turn["y"], 40, 0)), metres=0.7, radians=0.5)
        both = page.js(VISITOR)
        assert abs(both["yaw"] - looked["yaw"]) > 0.3 and abs(both["x"] - looked["x"]) + abs(both["z"] - looked["z"]) > 0.3
        assert page.js("String(getSelection())") == ""
        assert page.js(f"new Promise((done) => setTimeout(() => done({VISITOR}), 500))") == both                      # both sticks are at rest


def test_sideways_every_button_is_whole_and_works(phone, look):
    with on(phone, look.office()) as office:
        visit(phone, office, "/office")
        phone.turn(True)
        page = phone.page
        page.wait(STILL)
        boxes = page.js("""Object.fromEntries([...document.querySelectorAll('.hud > .btn, .hud .lang, .hud #notices summary, #view-buttons .btn')].filter((e) => e.checkVisibility() && e.getBoundingClientRect().width > 1).map((e, n) => {
          const r = e.getBoundingClientRect(); return [n + ' ' + e.textContent.trim(), { left: r.left, right: r.right, top: r.top, bottom: r.bottom }]; }))""")
        width, height = page.js("[innerWidth, innerHeight]")
        assert len(boxes) >= (3 if look.menu else 5)
        for name, box in boxes.items():
            assert box["left"] >= 0 and box["right"] <= width and box["top"] >= 0 and box["bottom"] <= height, (name, box, width, height)
            assert [other for other in boxes if other != name and lies_on(box, boxes[other])] == [], name
        look.to_the_ceos_list(phone)
        look.close(phone, "panel")
        phone.turn(False)
        page.wait(STILL)
        above = page.js(f"{VISITOR}.above")
        look.change_view(phone)
        page.wait(f"{STILL} && {VISITOR}.above !== {str(above).lower()}")


@languages
@pytest.mark.parametrize("path", ["/", "/office"])
def test_the_accessibility_menu_each_option_once_and_reset(phone, look, path, lang):
    with on(phone, look.site()) as site:
        visit(phone, site, f"{path}?lang={lang}")
        page = phone.page
        phone.press("#a11y-open")
        page.wait(f"{OPEN} === 'a11y' && {READY}")
        at_first = page.js("JSON.stringify(officeA11y.holds())")
        scroll_to(phone, '#a11y [data-step="1"]', "#a11y")
        phone.press('#a11y [data-step="1"]')
        page.wait("officeA11y.holds().text === 115")
        options = page.js("[...document.querySelectorAll('#a11y [data-option]')].filter((e) => e.checkVisibility()).map((e) => [e.dataset.option, e.dataset.value ?? null])")
        assert {"contrast", "spacing", "font", "still", "links"} <= {name for name, _ in options}
        for name, value in options:
            selector = f'#a11y [data-option="{name}"]' + ("" if value is None else f'[data-value="{value}"]')
            scroll_to(phone, selector, "#a11y")
            phone.press(selector)
            page.wait(f"document.querySelector({selector!r}).getAttribute('aria-pressed') === 'true'", 10)
            if value is None:
                assert page.js(f"officeA11y.holds()[{name!r}]") is True, name
            elif value:
                assert page.js("officeA11y.holds().contrast") == value
        assert page.js("document.querySelector('#a11y').scrollWidth <= document.querySelector('#a11y').clientWidth + 1")
        scroll_to(phone, "#a11y [data-reset]", "#a11y")
        phone.press("#a11y [data-reset]")
        page.wait(f"JSON.stringify(officeA11y.holds()) === {at_first!r}", 10)
        scroll_to(phone, "#a11y [data-close]", "#a11y")
        phone.press("#a11y [data-close]")
        page.wait(f"!{OPEN}")
        assert page.js("document.documentElement.lang") == lang


@languages
def test_the_ceos_list_to_its_end_and_the_last_ones_card(phone, look, lang):
    with on(phone, look.office(agents=big_board(28, 9), default_lang=lang)) as office:
        visit(phone, office, "/office")
        page = phone.page
        look.to_the_ceos_list(phone)
        if page.js("document.querySelector('#panel-more').checkVisibility()"):
            scroll_to(phone, "#panel-more", "#panel")
            phone.press("#panel-more")
        assert page.js("document.querySelectorAll('#panel-rows .row').length") == 28
        scroll_to(phone, "#panel-rows .row:last-child", "#panel")
        last = page.js("document.querySelector('#panel-rows .row:last-child').dataset.id")
        phone.press("#panel-rows .row:last-child .row__link")
        page.wait(f"{OPEN} === 'card' && document.querySelector('#card').dataset.id === {last!r}")


def test_a_sheet_is_dragged_and_a_touch_outside_closes_it_and_nothing_else(phone, look):
    with on(phone, look.office(agents=big_board(28, 9))) as office:
        visit(phone, office, "/office")
        page = phone.page
        before = look.to_the_ceos_list(phone)
        rested = "!document.querySelector('#panel').hasAttribute('data-drag') && !document.querySelector('#panel').style.translate"
        for by, size in ((-250, "tall"), (250, "half")):                # by its head: higher, and back
            head = phone.box("#panel-h")
            phone.swipe(head["x"], head["y"], head["x"], head["y"] + by, 500)
            page.wait(f"document.querySelector('#panel').dataset.size === '{size}' && {rested}", 10)
        box = phone.box("#panel")
        phone.swipe(box["x"], box["bottom"] - 90, box["x"], box["top"] + 60, 500)
        page.wait("document.querySelector('#panel').scrollTop > 40")
        page.wait("new Promise((done) => { const at = document.querySelector('#panel').scrollTop; setTimeout(() => done(document.querySelector('#panel').scrollTop === at), 300); })")
        assert page.js(f"[{OPEN}, scrollY]") == ["panel", 0]              # the page behind it does not move
        assert box["top"] > 40, "no room beside the sheet to touch"
        was = page.js("JSON.stringify([(window.__office.screen_() || {}).showing, (window.__office.screen_() || {}).from])") if look.wall else None        # (today's look has no wall)
        phone.tap(box["x"], box["top"] / 2)
        # In the new look closing the list lets the visitor glide back, and that begins a moment later: so it is waited for.
        page.wait(f"!{OPEN} && {STILL} && {VISITOR}.inCeoRoom && Math.hypot({VISITOR}.x - {before['x']}, {VISITOR}.z - {before['z']}) < 0.01", 10)
        # The page's own refresh draws a picture every few seconds, so "still" is waited for and not asked at one instant.
        # A touch that went through the closing sheet would change the wall's filter or the view: both are compared with before
        # (the view only in the new look: there `before` was taken with the list closed).
        page.js("new Promise((done) => setTimeout(() => done(true), 700))")
        page.wait(STILL, 5)
        now = page.js("JSON.stringify([(window.__office.screen_() || {}).showing, (window.__office.screen_() || {}).from])") if look.wall else None
        at = page.js(f"[{VISITOR}.x, {VISITOR}.z]")
        same_view = f" && Math.abs({VISITOR}.yaw - {before['yaw']}) < 0.001 && Math.abs({VISITOR}.pitch - {before['pitch']}) < 0.001" if look.wall else ""
        calm = page.js(f"!{OPEN} && !window.__office.stats().walking && Math.hypot({VISITOR}.x - {before['x']}, {VISITOR}.z - {before['z']}) < 0.01{same_view}")
        assert calm and now == was, f"it walks away or changes something after the touch: the visitor stands at {at}, before {[before['x'], before['z']]}; the wall was {was} and is {now}"


def test_the_back_button_closes_the_sheet_and_then_leaves_the_office(phone, look):
    with on(phone, look.site()) as site:
        visit(phone, site, "/")
        visit(phone, site, "/office")
        phone.press("#menu-open" if look.menu else "#move-open")
        phone.page.wait(f"{OPEN} === '{'menu' if look.menu else 'settings'}' && {READY}")
        phone.adb.back()
        phone.page.wait(f"!{OPEN}", 15)
        assert phone.page.js("location.pathname") == "/office"
        phone.adb.back()
        phone.page.wait("location.pathname === '/'", 30)


def test_after_another_app_the_office_is_still_there_and_takes_a_touch(phone, look):
    with on(phone, look.office()) as office:
        visit(phone, office, "/office")
        phone.adb.home()
        phone.page.wait("document.visibilityState === 'hidden'", 20)
        phone.adb.return_to_browser()
        phone.page.wait(f"document.visibilityState === 'visible' && document.querySelector('#scene').checkVisibility() && {STILL}", 40)
        # When it does not work the log has to say which it was: no touch reached the page, one came down beside, or the page had it and did nothing.
        phone.page.js("""(() => { window.__touched = []; ['pointerdown', 'pointerup', 'pointercancel', 'click'].forEach((name) => window.addEventListener(name, (e) =>
          window.__touched.push([name, Math.round(e.clientX), Math.round(e.clientY), ((e.target.closest && e.target.closest('[id]')) || {}).id || '', e.isTrusted]), true)); })()""")
        state = """(() => { const about = window.__office.stats(), r = (document.querySelector('#quick') || document.querySelector('#view-toggle')).getBoundingClientRect(); return JSON.stringify({
          touched: window.__touched, button: [r.left, r.top, r.right, r.bottom].map(Math.round), window: [innerWidth, innerHeight], seen: document.visibilityState,
          pictureLost: about.lost, pictureBack: about.restored, without3d: !document.querySelector('#no-3d').hidden }); })()"""
        before = phone.page.js(state)
        look.change_view(phone)
        try:
            phone.page.wait(f"!{VISITOR}.above", 30)
        except AssertionError as error:
            raise AssertionError(f"{error}\nbefore the press: {before}\nnow: {phone.page.js(state)}") from None
