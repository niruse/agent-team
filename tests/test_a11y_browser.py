"""The accessibility menu and the view buttons (docs/office-spec.md, section 20.11), on every page, in both engines."""
import json

import pytest

from tests.conftest import agent_file
from tests import test_office_browser as office_tests
from tests.test_axe_browser import STRONGEST, board, keep, lang  # noqa: F401  (`lang`: the page's language, a fixture)
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_office_browser import CUT_WORDS, UNREACHED, Office, clean, figure, near, say, whole_team

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")

SCREENS = ["320x568", "390x844", "844x340", "1280x800"]
LIST = {"probe": "(() => { window.location.href = '/'; })()", "wait": 1000}
# What the words on the page look like: the smallest and the poorest contrast of all that is seen, and what runs out of its place.
TEXTS = """(() => {
  const light = (c) => { const v = c.map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const rgb = (text) => text.match(/[\\d.]+/g).map(Number);
  const root = document.querySelector('dialog[open]') || document.body, seen = [...root.querySelectorAll('*')].filter((e) => !e.closest('.sr-only, canvas, svg, option, .skip') && e.checkVisibility() &&
    [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()));
  const read = seen.map((e) => { const style = getComputedStyle(e); let at = e, ground = null;
    while (at && !ground) { const c = rgb(getComputedStyle(at).backgroundColor); if (c.length < 4 || c[3] > 0.5) { ground = c; } at = at.parentElement; }
    ground = ground || rgb(getComputedStyle(document.body).backgroundColor);
    const a = light(rgb(style.color).slice(0, 3)), b = light(ground.slice(0, 3)), size = parseFloat(style.fontSize);
    return { text: e.textContent.trim().slice(0, 30), ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), size, letters: parseFloat(style.letterSpacing) / size, words: parseFloat(style.wordSpacing) / size,
      line: parseFloat(style.lineHeight) / size, family: style.fontFamily.split(',')[0], weight: Number(style.fontWeight) }; });
  const cut = [...root.querySelectorAll('.btn, .card, .banner, .sheet, p, li, dd, dt, h1, h2, h3')].filter((e) => e.checkVisibility() && !e.closest('.sr-only') && !e.matches('.sr-only, .skip') && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline')
    .map((e) => [e.className || e.tagName, e.textContent.trim().slice(0, 30), e.scrollWidth - e.clientWidth]);
  const body = [...document.querySelectorAll('.card__doing')].find((e) => e.checkVisibility()) || document.querySelector('.error__text');
  return { root: parseFloat(getComputedStyle(document.documentElement).fontSize), count: read.length, poorest: read.sort((a, b) => a.ratio - b.ratio)[0], smallest: Math.min(...read.map((r) => r.size)), tightest: Math.min(...read.map((r) => r.letters)), closest: Math.min(...read.map((r) => r.words)),
    families: [...new Set(read.map((r) => r.family))], cut, sideways: document.documentElement.scrollWidth - window.innerWidth, line: body ? parseFloat(getComputedStyle(body).lineHeight) / parseFloat(getComputedStyle(body).fontSize) : 0,
    after: body ? parseFloat(getComputedStyle(body).marginBlockEnd) / parseFloat(getComputedStyle(body).fontSize) : 0 };
})()"""
MENU = """Object.fromEntries([...document.querySelectorAll('#a11y [data-option]')].map((b) => [b.dataset.option + (b.dataset.value === undefined ? '' : ':' + b.dataset.value), b.getAttribute('aria-pressed') === 'true']))"""
SAID = "document.querySelector('#a11y-said').textContent"
FOCUS = "document.activeElement.id || document.activeElement.className || document.activeElement.tagName"
OPEN = "document.querySelector('#a11y').open"
# Every control of the office, and which of them lie on one another or leave the window.
CONTROLS = """(() => { const shown = [...document.querySelectorAll('.hud .btn, #notices summary, .view .btn, .pad canvas, .ask > span')].filter((e) => e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden').map((e) => { const r = e.getBoundingClientRect(); return { name: e.id || e.dataset.view || e.textContent.trim(), l: r.left, r: r.right, t: r.top, b: r.bottom }; });
  const rows = document.querySelector('.hud--top').offsetHeight + document.querySelector('.hud--bottom').offsetHeight;
  return { names: shown.map((s) => s.name), over: shown.flatMap((a, i) => shown.slice(i + 1).filter((b) => a.l < b.r - 1.5 && b.l < a.r - 1.5 && a.t < b.b - 1 && b.t < a.b - 1).map((b) => a.name + ' / ' + b.name)),
    out: shown.filter((s) => s.l < -1 || s.r > innerWidth + 1 || s.t < -1 || s.b > innerHeight + 1).map((s) => s.name), free: 1 - rows / innerHeight }; })()"""


def pick(option: str, value: str | None = None) -> dict:
    return {"click": f'#a11y [data-option="{option}"]' + ("" if value is None else f'[data-value="{value}"]')}


class Counted(Office):
    """The app, and every request that reached it, in order, each as one text: the method, the address and all its headers.
    The step {"control": "mark"} starts a new part of the list."""

    def __init__(self, *args, **settings) -> None:
        super().__init__(*args, **settings)
        self.parts = [[]]

    def control(self, what: str) -> None:
        if what == "mark":
            self.parts.append([])
        else:
            super().control(what)

    async def asgi(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] != "/__control":
            headers = sorted(f"{name.decode()}: {value.decode()}" for name, value in scope["headers"])
            asked = f"{scope['method']} {scope['path']}?{scope['query_string'].decode()} | {' | '.join(headers)}"
            self.parts[-1].append(asked.replace(f":{self.port}", ":port"))       # the port is another one in every run
        await super().asgi(scope, receive, send)


MARK = {"control": "mark"}
KEEP = "Object.entries(%s).forEach(([key, value]) => localStorage.setItem(key, value))"
PAGES = pytest.mark.parametrize("page", ["/", "/office", "/nothing"], ids=["list", "office", "message"])


def board_questions(asked: list) -> list:
    """The regular question for the board. It comes every few seconds, so how many fall in a part is chance."""
    return [one for one in asked if one.startswith("GET /api/board?")]


def cursors(asked: list) -> int:
    return sum("/cursor.png?" in address for address in asked)


# ---- the menu itself ----

@pytest.mark.parametrize("page", ["/office", "/", "/nothing"])
def test_the_menu_opens_by_button_by_tab_and_by_key_and_gives_the_focus_back(lang, page):
    with Office(**board()) as office:
        result = office.run([{"goto": "/office"}, {"probe": f"(() => {{ window.location.href = '{page}'; }})()", "wait": 1200},
                             {"press": ["Tab", "Tab"] if page == "/" else "Tab"}, {"probe": FOCUS}, {"press": "Enter"}, {"probe": OPEN}, {"probe": FOCUS}, {"press": "Escape"}, {"probe": OPEN}, {"probe": FOCUS},
                             {"press": "Alt+a"}, {"probe": OPEN}, {"click": "#a11y [data-close]"}, {"probe": OPEN}, {"probe": FOCUS}, {"probe": TEXTS}])
    _, first, opened, title, closed, back, by_key, again, back_again, texts = result["probes"]
    assert first == "a11y-open" and opened and title == "a11y-h" and not closed and back == "a11y-open"
    assert by_key and not again and back_again == "a11y-open" and texts["sideways"] <= 0
    assert [line for line in clean(result) if "404" not in line] == []


def test_the_menu_takes_the_place_of_another_sheet_and_never_opens_from_a_text_field():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900}, {"press": "Alt+a"}, {"probe": "[...document.querySelectorAll('dialog[open]')].map((d) => d.id)"}, {"press": "Escape", "wait": 300},
                             {"probe": "(() => { const i = document.createElement('input'); i.id = 'typing'; document.querySelector('.hud--top').append(i); i.focus(); })()"}, {"press": "Alt+a"}, {"probe": OPEN}])
    assert result["probes"] == [["a11y"], None, False]


def test_every_change_is_said_once_kept_in_this_browser_only_and_undone_by_reset(lang):
    s = lambda key: say(key)
    steps = [{"goto": "/office"}, MARK, {"click": "#a11y-open"}, {"click": '[data-step="1"]'}, {"probe": SAID}, pick("contrast", "dark"), {"probe": SAID}, pick("links"), {"probe": SAID}, pick("links"), {"probe": SAID}, pick("font"), pick("cursor"), {"probe": MENU},
             {"probe": "[JSON.parse(localStorage.getItem('office-a11y')), document.cookie, location.href.replace(location.origin, '')]"}, MARK,
             {"press": "Escape"}, LIST, {"probe": "['data-text', 'data-contrast', 'data-font', 'data-links'].map((n) => document.documentElement.getAttribute(n))"},
             {"click": "#a11y-open"}, {"probe": MENU}, {"click": "#a11y [data-reset]"}, {"probe": SAID}, {"probe": MENU}, {"probe": "[localStorage.getItem('office-a11y'), document.documentElement.getAttributeNames().filter((name) => name !== 'data-by').sort()]"}]
    with Counted(**board()) as office:
        result = office.run(steps, viewport="1280x800")
    larger, dark, on, off, now, stored, _, attributes, there, said, after, cleared = result["probes"]
    assert larger == s("a11y_size_now").replace("{n}", "115") and dark == f"{s('a11y_contrast')}: {s('a11y_contrast_dark')}"
    assert on == s("a11y_on").replace("{name}", s("a11y_links")) and off == s("a11y_off").replace("{name}", s("a11y_links")) and said == s("a11y_was_reset")
    assert stored == [{"text": 115, "contrast": "dark", "font": True, "cursor": True}, "", "/office"] and attributes == ["115", "dark", "", None]
    chosen = {name for name, pressed in now.items() if pressed}
    assert chosen == {name for name, pressed in there.items() if pressed} == {"contrast:dark", "font", "cursor"} and [one for one in office.parts[1] if one not in board_questions(office.parts[1])] == []       # no request while choosing
    # (`data-by` says that the page was last used by a finger or a mouse, for the ring of the focus: no choice of the visitor's)
    assert {name for name, pressed in after.items() if pressed} == {"contrast:"} and cleared == [None, ["data-a11y", "dir", "lang"]] and clean(result) == []


@PAGES
def test_choosing_an_option_causes_no_request(page):
    """Accessibility review, M9: the large cursor's picture was fetched when it was chosen, so the server could tell who chose it."""
    every = [pick("spacing"), pick("font"), pick("still"), pick("links"), pick("cursor"), {"click": '[data-step="1"]'}, {"click": '[data-step="-1"]'}, pick("contrast", "light"), pick("contrast", "dark"), pick("contrast", "")]
    paused = [{"goto": "/healthz"}, {"probe": KEEP % '{"board-refresh-paused": "1"}'}, MARK]       # so that not even the regular question falls between the choices
    with Counted(**board()) as office:
        result = office.run([*paused, {"goto": page, "wait": 500}, MARK, {"click": "#a11y-open"}, *[{**step, "wait": 300} for step in every], {"probe": "getComputedStyle(document.body).cursor.includes('cursor.png')"},
                             {"click": "#a11y [data-reset]", "wait": 300}, {**pick("cursor"), "wait": 300}, {"press": "Escape", "wait": 300}], viewport="1280x800")
    _, opened, choosing = office.parts
    assert cursors(opened) == 1, opened                                        # asked for with nothing chosen
    assert result["probes"][1:] == [True] and choosing == [], choosing


def opened_with(kept: dict, page: str, last: dict) -> list:
    """What a page asks for in a new browser, so with an empty cache, when these choices are kept in it already."""
    with Counted(**board()) as office:
        result = office.run([{"goto": "/healthz"}, {"probe": KEEP % json.dumps(kept)}, MARK, {"goto": page, **last}, {"probe": "Object.keys(localStorage).sort()"}], viewport="1280x800")
    assert result["probes"][-1] == sorted(kept)
    return office.parts[1]


@PAGES
def test_a_page_asks_for_the_same_whatever_was_chosen_before(page):
    """The way of moving and the drag are kept in the browser too. The refresh is paused, so that every request can be compared."""
    paused = {"board-refresh-paused": "1"}
    kept = {"nothing": {}, "cursor": {"office-a11y": '{"cursor": true}'}, "light": {"office-a11y": STRONGEST % "light"}, "dark": {"office-a11y": STRONGEST % "dark"},
            "joysticks": {"office-move": "stick", "office-drag": "invert"}, "tap": {"office-move": "tap"}}
    asked = {name: sorted(opened_with({**paused, **choices}, page, {"wait": 700})) for name, choices in kept.items()}
    assert cursors(asked["nothing"]) == 1 and [name for name in kept if asked[name] != asked["nothing"]] == [], asked


@pytest.mark.parametrize("page", ["/", "/office"], ids=["list", "office"])
def test_the_regular_question_for_the_board_carries_no_choice(page):
    everything = {"office-a11y": STRONGEST % "dark", "office-move": "stick", "office-drag": "invert"}
    plain, chosen = (opened_with(kept, page, {"waitPoll": True}) for kept in ({}, everything))
    assert len(set(board_questions(plain))) == 1 and set(plain) == set(chosen), (plain, chosen)


def test_with_the_menu_switched_off_the_cursors_picture_is_never_fetched():
    with Counted(feature_a11y_menu=False) as office:
        office.run([{"goto": "/healthz"}, keep('{"cursor": true}'), *[{"goto": page, "wait": 500} for page in ("/", "/office", "/nothing")]], viewport="1280x800")
    assert len(office.parts[0]) > 5 and cursors(office.parts[0]) == 0


def test_another_tab_follows_and_bad_or_blocked_storage_harms_nothing():
    attributes = "[document.documentElement.dataset.text, document.documentElement.dataset.contrast]"
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"tab": ["/", "window.officeA11y.choose('text', 150)"]}, {"probe": attributes},
                             keep('{"text": 9999, "contrast": "<b>", "still": "yes", "other": 1}'), {"goto": "/office"}, {"probe": attributes}, keep("not json"), {"goto": "/office"}, {"probe": attributes},
                             {"probe": "(() => { Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } }); })()"}, {"click": "#a11y-open"}, {"click": '[data-step="1"]'}, {"probe": attributes}])
    assert [p for p in result["probes"] if p] == [["150", None], [None, None], [None, None], ["115", None]] and clean(result) == []


def test_the_size_buttons_stop_at_the_ends_and_stay_under_the_finger():
    place = """document.querySelector('[data-step="1"]').getBoundingClientRect().top"""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#a11y-open"}] + [step for _ in range(6) for step in ({"probe": place}, {"force": '[data-step="1"]'}, {"probe": place})]
                            + [{"probe": """[...document.querySelectorAll('[data-step]')].map((b) => b.getAttribute('aria-disabled')).concat(document.querySelector('#a11y-size-now').textContent, document.activeElement.dataset.step)"""}], viewport="390x844")
    *moves, end = result["probes"]
    assert end == ["false", "true", "200%", "1"]
    sheet_moves = [abs(a - b) for a, b in zip(moves[::2], moves[1::2])]
    assert max(sheet_moves) <= 48, sheet_moves          # (at the very top there is nothing to scroll: the title above may still grow)


def test_with_the_menu_switched_off_there_is_none_and_no_choice_holds():
    with Office(feature_a11y_menu=False, feature_view_buttons=False) as office:
        result = office.run([{"goto": "/office"}, keep(STRONGEST % "dark"), {"goto": "/office"}, {"probe": "[document.querySelector('#a11y, #a11y-open, #view-buttons'), document.documentElement.getAttributeNames().sort()]"}, {"press": "Alt+a"}, {"probe": "document.querySelector('dialog[open]')"}])
        reduced = office.run([{"goto": "/office"}, {"probe": "document.documentElement.hasAttribute('data-still')"}], REDUCED="1")
    assert result["probes"][1:] == [[None, ["dir", "lang"]], None] and clean(result) == [] and reduced["probes"] == [True]


# ---- every option alone, on ordinary HTML ----

@pytest.mark.parametrize("viewport", SCREENS)
@pytest.mark.parametrize("option", ['"text": 115', '"text": 150', '"text": 200', '"contrast": "light"', '"contrast": "dark"', '"spacing": true', '"font": true', '"links": true'])
def test_every_option_alone_on_the_list_the_messages_and_the_sheets(lang, option, viewport):
    card = {"probe": "(() => { window.location.hash = '#a-somebody'; })()", "wait": 1000}
    with Office(**board()) as office:
        result = office.run([{"goto": "/office"}, {"probe": TEXTS}, keep("{%s}" % option), {"goto": "/office"}, card, {"probe": TEXTS}, {"press": "Escape"}, {"click": "#a11y-open"}, {"probe": TEXTS}, LIST, {"probe": TEXTS},
                             {"probe": "(() => { window.location.href = '/nothing'; })()", "wait": 700}, {"probe": TEXTS}], viewport=viewport)
    plain = result["probes"][0]["root"]
    pages = dict(zip(("card", "menu", "list", "message"), [p for p in result["probes"][1:] if p]))
    assert len(pages) == 4
    name, value = json.loads("{%s}" % option).popitem()
    for page, seen in pages.items():
        assert seen["sideways"] <= 0 and seen["cut"] == [] and seen["count"] >= 2, (page, seen["sideways"], seen["cut"])
        if name == "text":
            assert near(seen["root"], plain * value / 100, 0.1), page
        if name == "contrast":
            assert seen["poorest"]["ratio"] >= 7, (page, seen["poorest"])
        if name == "spacing":
            assert seen["tightest"] >= 0.119 and seen["closest"] >= 0.159, page
            assert page not in ("list", "message") or (seen["line"] >= 1.5 and seen["after"] >= 1.99), (page, seen["line"], seen["after"])
        if name == "font":
            assert seen["families"] == ["Arial"] and seen["smallest"] >= 14, (page, seen["families"], seen["smallest"])


@pytest.mark.parametrize("viewport", SCREENS)
@pytest.mark.parametrize("contrast", ["light", "dark"])
def test_everything_at_its_strongest_cuts_and_covers_nothing(lang, contrast, viewport):
    with Office(**board()) as office:
        result = office.run([{"goto": "/office"}, keep(STRONGEST % contrast), {"goto": "/office"}, {"probe": CONTROLS}, {"probe": CUT_WORDS}, {"click": "#view-toggle", "wait": 500}, {"probe": CONTROLS}, {"click": "#ceo-go", "wait": 300}, *office_tests.open_the_list(False), {"probe": TEXTS}, {"press": "Escape"},
                             {"click": "#a11y-open"}, {"probe": TEXTS}, LIST, {"probe": TEXTS}], viewport=viewport)
    _, above, words, eye, people, menu, _, listed = result["probes"]
    assert words == [] and clean(result) == []
    for name, controls in (("above", above), ("eye", eye)):
        assert controls["over"] == [] and controls["out"] == [], (name, controls)
        assert controls["free"] >= 0.4 or viewport == "844x340", (name, controls["free"])
        assert {"a11y-open", "move-open", "nav-list", "view-toggle", "ceo-go"} <= set(controls["names"]), name
    for name, seen in (("people", people), ("menu", menu), ("list", listed)):
        assert seen["sideways"] <= 0 and seen["cut"] == [] and seen["poorest"]["ratio"] >= 7, (name, seen["cut"], seen["poorest"])


# ---- what the device itself asks for ----

def test_the_devices_own_settings_hold_without_the_menu_and_are_shown_as_such():
    notes = "[...document.querySelectorAll('.a11y__device')].filter((e) => e.checkVisibility()).map((e) => e.dataset.device)"
    holds = "[window.officeA11y.holds().still, window.officeA11y.holds().contrast, window.__office ? window.__office.texts().colors.bg : '']"
    steps = [{"goto": "/office"}, {"probe": holds}, {"click": "#a11y-open"}, {"probe": notes}, {"click": "#a11y [data-reset]"}, {"probe": holds}]
    with Office() as office:
        reduced, forced, more = office.run([*steps, {"probe": "document.querySelector('[data-option=still]').getAttribute('aria-disabled')"}], REDUCED="1"), office.run(steps, FORCED="1", SCHEME="dark"), office.run(steps, CONTRAST="more")
    assert reduced["probes"][0][0] is True and reduced["probes"][1] == ["still"] and reduced["probes"][2][0] is True and reduced["probes"][3] == "true"
    if forced["probes"][0][1]:       # (WebKit has no forced colours)
        assert forced["probes"][0][1:] == ["dark", "#000000"] and forced["probes"][1] == ["contrast"]
    else:
        assert office_tests.os.environ["ENGINE"] == "webkit"
    assert more["probes"][0][1:] == ["light", "#FFFFFF"] and more["probes"][1] == []


@pytest.mark.parametrize("contrast, scheme, ground", [("light", "dark", "#FFFFFF"), ("dark", "light", "#000000")])
def test_the_choice_wins_over_the_devices_scheme_in_the_scene_too(contrast, scheme, ground):
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#a11y-open"}, pick("contrast", contrast), {"press": "Escape", "snap": "after"}, {"probe": "[window.__office.texts().colors.bg, getComputedStyle(document.documentElement).colorScheme]"}], SCHEME=scheme)
    assert result["probes"] == [[ground, contrast]]
    assert result["snaps"]["after"]["pixels"]["top"] == [int(ground[i:i + 2], 16) for i in (1, 3, 5)] and clean(result) == []


# ---- the scene and what is drawn in it ----

@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_tags_and_signs_grow_with_the_text_and_cover_nothing(lang, viewport):
    with Office(**whole_team(5)) as office:
        steps = [{"goto": "/office"}]
        for size in (100, 150, 200):
            steps += [{"probe": f"window.officeA11y.choose('text', {size})", "wait": 300, "snap": str(size)}, {"probe": "window.__office.texts()"}]
        result = office.run(steps, viewport=viewport)
    texts = dict(zip((100, 150, 200), [p for p in result["probes"] if p]))
    for size, read in texts.items():
        snap, factor = result["snaps"][str(size)], size / 100
        assert read["scale"] == factor and all(near(tag["px"], 24 * factor * (114 / 72 if tag["lines"] == 2 else 1), 0.5) for tag in read["tags"]) and read["tags"], (size, read["tags"][:3])
        labels = [f["rect"] for f in snap["figures"] if f["rect"]] + [sign["rect"] for sign in snap["signs"] if sign["rect"]]
        assert office_tests.overlapping(labels) == [] and all(2 * f["rect"]["halfWidth"] <= 1.8 for f in snap["figures"] if f["rect"])
        assert all(sign["px"] >= 18 * factor - 0.1 for sign in snap["signs"] if sign["shown"])
        assert figure(snap, "frontend-developer")["rect"] and figure(snap, "accessibility-and-privacy")["rect"], size       # late and stuck always have theirs
    assert clean(result) == []


def test_the_ceo_wall_has_fewer_and_larger_tiles_with_larger_text(lang):
    with Office(**whole_team(of=38)) as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 1200, "snap": "usual"}, {"press": "Escape"}, {"probe": "window.officeA11y.choose('text', 150)", "wait": 300, "snap": "large"}])
    usual, large = (result["snaps"][name]["wall"] for name in ("usual", "large"))
    assert usual["people"] == 38 and usual["besides"] == 0 and large["people"] == 19 and large["besides"] == 19 and clean(result) == []


def test_stop_motion_means_no_frame_in_between():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"probe": "window.officeA11y.choose('still', true)"}, {"click": "#view-toggle", "snap": "down"}, {"control": "developer_idle", "waitPoll": True, "snap": "changed"},
                             {"probe": "(() => { document.querySelector('[data-view=right]').click(); return window.__office.visitor().yaw; })()"}, {"click": "#ceo-go", "snap": "ceo"}])
    s = result["snaps"]
    assert s["down"]["visitor"]["above"] is False and not s["down"]["stats"]["drawing"]
    assert figure(s["changed"], "developer")["phase"] == "still" and figure(s["changed"], "developer")["at"] == "break"
    assert near(result["probes"][1], -0.5236, 0.001) and s["ceo"]["visitor"]["inCeoRoom"] and clean(result) == []


def test_the_large_cursor_is_only_offered_where_there_is_one():
    shown = "[document.querySelector('[data-option=cursor]').checkVisibility(), getComputedStyle(document.querySelector('#scene')).cursor.includes('cursor.png')]"
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#a11y-open"}, pick("cursor"), {"probe": shown}], viewport="1280x800")
    assert result["probes"] == [[True, True]] and result["failed"] == [] and clean(result) == []


# ---- the view buttons (20.7) ----

VIEW = """({ mode: window.__office.viewMode(), at: window.__office.visitor(), names: [...document.querySelectorAll('.view .btn')].filter((b) => b.checkVisibility()).map((b) => b.dataset.view), off: [...document.querySelectorAll('.view .btn')].filter((b) => b.checkVisibility() && b.getAttribute('aria-disabled') === 'true').map((b) => b.dataset.view),
  labels: [...document.querySelectorAll('.view .btn')].filter((b) => b.checkVisibility()).map((b) => b.getAttribute('aria-label')), focus: document.activeElement.dataset.view || document.activeElement.id })"""


# A clock of the test's own: each repeat of a held key comes a thirtieth of a second after the last, however busy the machine is.
HELD = {"probe": "(() => { let now = performance.now(); performance.now = () => now; addEventListener('keydown', () => { now += 1000 / 30; }, true); })()"}


@pytest.mark.parametrize("env", [{}, {"REDUCED": "1"}], ids=["usual", "stopped motion"])
@pytest.mark.parametrize("focus, key", [("#scene", "Shift+ArrowLeft"), ('[data-view="left"]', "Enter")], ids=["the keys", "the button"])
def test_a_held_key_turns_the_view_three_times_a_second_at_most(env, focus, key):
    """Each of the 30 repeats was a turn of 30 degrees over the whole picture (WCAG 2.3.1)."""
    yaw = {"probe": "window.__office.visitor().yaw"}
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}, {"focus": focus}, yaw, HELD, {"repeat": [key, 30]}, {"wait": 1200}, yaw], viewport="640x480", **env)
    before, after = [one for one in result["probes"] if one is not None]
    assert 1 <= round((after - before) / 0.5236, 2) <= 3 and clean(result) == []


def press(way: str, touch: bool = False) -> dict:
    return {"touchEl" if touch else "force": f'[data-view="{way}"]', "wait": 300}


@pytest.mark.parametrize("touch", [True, False], ids=["finger", "mouse"])
def test_one_finger_reaches_every_corner_of_the_plan_and_comes_back(lang, touch):
    steps = [{"goto": "/office"}, {"probe": VIEW}] + [press("in", touch)] * 5 + [{"probe": VIEW}]
    for corner in (("left", "up"), ("right", "up"), ("right", "down"), ("left", "down")):
        steps += [press(way, touch) for way in corner for _ in range(14)] + [{"probe": VIEW}]
    steps += [press("out", touch)] * 6 + [{"probe": VIEW}]
    with Office() as office:
        start, close, *corners, end = office.run(steps, TOUCH="1" if touch else "")["probes"]
    assert start["mode"] == "whole" and start["names"] == ["out", "in"] and start["off"] == ["out"] and start["labels"] == [say("view_further"), say("view_closer")]
    assert close["mode"] == "zoomed" and close["names"] == ["out", "up", "in", "left", "down", "right"] and "in" in close["off"] and close["labels"][1] == say("view_plan_up")
    assert near(close["at"]["y"], start["at"]["y"] / 4, 0.3)
    assert [set(corner["off"]) - {"in"} for corner in corners] == [{"left", "up"}, {"right", "up"}, {"right", "down"}, {"left", "down"}]
    places = {(round(corner["at"]["x"]), round(corner["at"]["z"])) for corner in corners}
    assert len(places) == 4
    assert end["mode"] == "whole" and all(near(end["at"][name], start["at"][name], 0.05) for name in ("x", "y", "z"))


def test_at_eye_level_the_buttons_turn_a_whole_circle_and_look_up_and_down(lang):
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}, {"probe": VIEW}, press("left"), {"probe": VIEW}] + [press("left")] * 11 + [{"probe": VIEW}] + [press("up")] * 4 + [{"probe": VIEW}] + [press("down")] * 7 + [{"probe": VIEW}])
    start, one, round_, up, down = result["probes"]
    assert start["mode"] == "eye" and start["names"] == ["up", "left", "down", "right"] and start["labels"] == [say(k) for k in ("view_look_up", "view_turn_left", "view_look_down", "view_turn_right")]
    assert near(one["at"]["yaw"] - start["at"]["yaw"], 0.5236, 0.001) and near(round_["at"]["yaw"] - start["at"]["yaw"], 6.2832, 0.005)
    assert near(up["at"]["pitch"], 0.349, 0.001) and up["off"] == ["up"] and near(down["at"]["pitch"], -0.611, 0.001) and down["off"] == ["down"]
    assert all(near(start["at"][n], down["at"][n], 0.001) for n in ("x", "y", "z")) and clean(result) == []


def test_the_same_by_keys_and_the_browsers_own_keys_are_left_alone():
    left = """(() => { const e = new KeyboardEvent('keydown', { code: 'ArrowLeft', key: 'ArrowLeft', altKey: true, bubbles: true, cancelable: true }); document.querySelector('#scene').dispatchEvent(e); return e.defaultPrevented; })()"""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"probe": VIEW}, {"focus": "#scene"}, {"press": "+", "wait": 300}, {"press": "=", "wait": 300}, {"probe": VIEW}, {"press": "Shift+ArrowRight", "wait": 300}, {"probe": VIEW}, {"press": ["-", "-"], "wait": 300}, {"probe": VIEW}, {"probe": left},
                             {"click": "#view-toggle", "wait": 1300}, {"focus": "#scene"}, {"probe": VIEW}, {"press": "Shift+ArrowLeft", "wait": 300}, {"press": "Shift+ArrowUp", "wait": 300}, {"probe": VIEW}])
    start, close, moved, back, prevented, eye, turned = result["probes"]
    assert near(close["at"]["y"], start["at"]["y"] / 1.96, 0.3) and abs(moved["at"]["x"] - close["at"]["x"]) + abs(moved["at"]["z"] - close["at"]["z"]) > 1 and back["mode"] == "whole" and prevented is False
    assert near(turned["at"]["yaw"] - eye["at"]["yaw"], 0.5236, 0.001) and near(turned["at"]["pitch"] - eye["at"]["pitch"], 0.1745, 0.001) and near(turned["at"]["x"], eye["at"]["x"], 0.001)


def test_the_focus_stays_in_the_group_when_its_arrows_go():
    with Office() as office:
        result = office.run([{"goto": "/office"}, press("in"), {"probe": "document.querySelector('[data-view=down]').focus()"}, {"probe": VIEW}, {"probe": "document.querySelector('[data-view=out]').click()", "wait": 400}, {"probe": VIEW}])
    before, after = [p for p in result["probes"] if p]
    assert before["focus"] == "down" and after["mode"] == "whole" and after["focus"] == "in"


@pytest.mark.parametrize("viewport", ["320x568", "390x844", "667x331", "844x390", "1280x800"])
@pytest.mark.parametrize("stick", [False, True], ids=["tap", "joysticks"])
def test_the_view_buttons_lie_on_nothing_and_nothing_is_written_under_them(lang, stick, viewport):
    choose = office_tests.STICKS[:4] if stick else [{"goto": "/office"}]
    under = """(() => { const box = document.querySelector('.view'); if (!box.checkVisibility()) { return []; } const r = box.getBoundingClientRect(), W = innerWidth, H = innerHeight;
      return window.__office.figures().filter((f) => f.rect).map((f) => f.rect).concat(window.__office.signs().filter((s) => s.rect).map((s) => s.rect)).filter((q) => { const x = (q.x + 1) / 2 * W, y = (1 - q.y) / 2 * H, w = q.halfWidth * W / 2, h = q.halfHeight * H / 2;
        return x - w < r.right && x + w > r.left && y - h < r.bottom && y + h > r.top; }); })()"""
    with Office(**whole_team()) as office:
        result = office.run([*choose, {"probe": CONTROLS}, {"probe": under}, press("in"), press("in"), {"probe": CONTROLS}, {"probe": under}, {"click": "#view-toggle", "wait": 1300}, {"probe": CONTROLS}, {"probe": under}], viewport=viewport, TOUCH="1")
    above, u1, zoomed, u2, eye, u3 = result["probes"]
    for name, seen in (("above", above), ("zoomed", zoomed), ("eye", eye)):
        assert seen["over"] == [] and seen["out"] == [], (name, seen)
    assert u1 == u2 == u3 == []
    assert {"in", "out"} <= set(above["names"]) and {"left", "right", "up", "down"} <= set(zoomed["names"]) and ({"left", "right"} <= set(eye["names"])) != (stick and "stick" in eye["names"])


def test_journey_making_it_readable(lang):
    """Section 15's new journey: a page without access, 150% and dark; then the list and the office are already so."""
    root = "[document.documentElement.dataset.text, document.documentElement.dataset.contrast, window.officeA11y.holds().still]"
    with Office(view_token="t" * 32, **whole_team()) as office:
        refused = office.run([{"goto": "/", "wait": 300}, {"touchEl": "#a11y-open"}, {"touchEl": '[data-step="1"]'}, {"touchEl": '[data-step="1"]'}, {"touchEl": '[data-step="1"]'}, {"touchEl": '[data-option="contrast"][data-value="dark"]'}, {"probe": root}], TOUCH="1")
    with Office(**whole_team()) as office:
        result = office.run([{"goto": "/office"}, {"touchEl": "#a11y-open", "wait": 700}, {"touchEl": '[data-step="1"]'}, {"touchEl": '[data-option="contrast"][data-value="dark"]'}, {"press": "Escape"}, LIST, {"probe": root}, {"goto": "/office"}, {"touchEl": "#a11y-open", "wait": 700},
                             {"click": '[data-option="still"]'}, {"press": "Escape"}, {"probe": root}, {"probe": "(() => { window.location.hash = '#a-qa-tester'; })()", "wait": 300, "snap": "card"}, {"press": "Escape"}, {"click": "#a11y-open", "wait": 700}, {"click": "#a11y [data-reset]"}, {"probe": root}], TOUCH="1")
    assert refused["probes"] == [["150", "dark", False]]
    probes = [p for p in result["probes"] if p]
    assert probes == [["115", "dark", False], ["115", "dark", True], [None, None, False]] and result["snaps"]["card"]["card"]["id"] == "qa-tester" and clean(result) == []


# ---- the review of the menu (2026-12-30): each of these failed on 7690cfd ----

NOTICES = {"agents": [office_tests.UNREADABLE, office_tests.FAULTY, *whole_team()["agents"]], "tasks": whole_team()["tasks"]}


@pytest.mark.parametrize("choices", ['{"text": 200}', STRONGEST % "light"], ids=["200%", "everything"])
@pytest.mark.parametrize("viewport", ["320x203", "320x225", "320x160"])
def test_e1_at_four_times_zoom_every_button_can_be_reached(lang, viewport, choices):
    """A window of 1280 x 900 at 400% is 320 px wide and about 200 high: "CEO room" stood below its edge and nothing scrolled."""
    with Office(**NOTICES) as office:
        result = office.run([{"goto": "/office"}, keep(choices), {"goto": "/office", "wait": 600}, {"probe": UNREACHED}, {"probe": CONTROLS}, {"focus": "#ceo-go"}, {"click": "#ceo-go", "wait": 900, "snap": "in"}], viewport=viewport)
    _, unreached, controls = result["probes"]
    assert unreached == [] and "ceo-go" in controls["names"] and controls["over"] == []
    assert result["snaps"]["in"]["visitor"]["inCeoRoom"]


REAL_FINGER = pytest.mark.engines("chromium", why="Playwright's WebKit takes no real finger that scrolls; the wheel is checked there")


def reached(one, least):
    """What the runner's step "unreached" found."""
    return one["never"] == [] and one["count"] >= least and one["turns"] >= 1


def by_hand(viewport, by):
    """Focus scrolls also what nobody can scroll by hand: with `overflow-y: hidden` on the rows the test above still passed."""
    with Office(**NOTICES) as office:
        result = office.run([{"goto": "/office"}, keep('{"text": 200}'), {"goto": "/office", "wait": 600}, {"unreached": {"within": ".huds", "want": ".hud .btn, #notices summary", "by": by}}, {"probe": "((room) => [room.hasAttribute('data-scroll'), room.scrollHeight > room.clientHeight + 1])(document.querySelector('.huds'))"}],
                            viewport=viewport, TOUCH="1" if by == "finger" else "")
    found, (scrolls, higher) = result["probes"][-2:]
    assert reached(found, 5), found
    assert scrolls is higher and (higher or viewport != "320x160")       # they scroll where they do not fit: at 203 the shorter Hebrew words do, at 160 nothing does


@pytest.mark.parametrize("viewport", ["320x203", "320x160"])
def test_e1_every_button_is_reached_by_wheel(lang, viewport):
    by_hand(viewport, "wheel")


@REAL_FINGER
@pytest.mark.parametrize("viewport", ["320x203", "320x160"])
def test_e1_every_button_is_reached_by_finger(lang, viewport):
    by_hand(viewport, "finger")


@pytest.mark.parametrize("viewport", ["320x568", "844x340", "640x400", "320x203"])
def test_e2_long_words_break_inside_a_sheet(lang, viewport):
    long = dict(NOTICES, agents=[*NOTICES["agents"], office_tests.agent_file(name="long", role="Accessibilityandcompatibilityspecialist", dept="Yard", state="working", updated=office_tests.iso(-60))])
    wide = "[document.querySelector('dialog[open]').scrollWidth - document.querySelector('dialog[open]').clientWidth, ...[...document.querySelectorAll('dialog[open] h2, dialog[open] .row__link, dialog[open] .btn')].map((e) => e.getBoundingClientRect().right - document.querySelector('dialog[open]').getBoundingClientRect().right), ...[...document.querySelectorAll('dialog[open] h2, dialog[open] .row__link')].map((e) => e.scrollWidth - e.clientWidth)]"
    with Office(**long) as office:
        result = office.run([{"goto": "/office"}, keep('{"text": 200, "spacing": true, "font": true}'), {"goto": "/office", "wait": 600}, {"click": "#a11y-open"}, {"probe": wide}, {"press": "Escape", "wait": 500},
                             {"focus": "#ceo-go"}, {"click": "#ceo-go", "wait": 1200}, {"probe": wide}, {"probe": "(() => { window.location.hash = '#a-long'; })()", "wait": 1000}, {"probe": wide}], viewport=viewport)
    for sheet in (result["probes"][1], result["probes"][2], result["probes"][4]):
        assert max(sheet) <= 1, sheet


@pytest.mark.parametrize("contrast", ["contrast", "still"])
def test_e5_an_option_the_device_has_set_says_why_it_cannot_be_changed(lang, contrast):
    reason = f"[...document.querySelectorAll('#a11y [data-option=\"{contrast}\"]')].map((b) => [b.getAttribute('aria-disabled'), b.hasAttribute('aria-describedby') ? document.getElementById(b.getAttribute('aria-describedby')).textContent : ''])"
    with Office() as office:
        free = office.run([{"goto": "/office"}, {"click": "#a11y-open"}, {"probe": reason}])["probes"][0]
        held = office.run([{"goto": "/office"}, {"click": "#a11y-open"}, {"probe": reason}], REDUCED="1", FORCED="1")["probes"][0]
    assert free and all(one == ["false", ""] for one in free) and held and all(one == ["true", say("a11y_device")] for one in held)


def test_e6_with_forced_colours_a_chosen_option_has_the_thicker_edge():
    edge = "[...document.querySelectorAll('#a11y [data-option=\"links\"], #a11y [data-option=\"font\"]')].map((b) => getComputedStyle(b).borderTopWidth)"
    with Office() as office:
        result = office.run([{"goto": "/office"}, keep('{"contrast": "dark", "links": true}'), {"goto": "/office"}, {"click": "#a11y-open"}, {"probe": edge}], FORCED="1")
    font, links = result["probes"][-1]
    assert float(links[:-2]) >= 3 > float(font[:-2])


@pytest.mark.parametrize("viewport", ["320x568", "844x340"])
def test_e7_no_tag_is_half_under_a_button(lang, viewport):
    with Office(**NOTICES) as office:
        result = office.run([{"goto": "/office"}, keep(STRONGEST % "light"), {"goto": "/office", "wait": 900, "snap": "above"}, {"probe": CONTROL_BOXES}, {"focus": "#view-toggle"}, {"click": "#view-toggle", "wait": 1300, "snap": "eye"}, {"probe": CONTROL_BOXES}], viewport=viewport)
    width, height = map(int, viewport.split("x"))
    for name, controls in zip(("above", "eye"), result["probes"][1:]):
        for one in result["snaps"][name]["figures"]:
            if one["rect"]:
                x, y, w, h = ((one["rect"][k]) for k in ("x", "y", "halfWidth", "halfHeight"))
                l, r, t, b = (x - w + 1) / 2 * width, (x + w + 1) / 2 * width, (1 - y - h) / 2 * height, (1 - y + h) / 2 * height
                assert not [c for c in controls if l < c[1] - 1 and c[0] < r - 1 and t < c[3] - 1 and c[2] < b - 1], (name, one["id"])


CONTROL_BOXES = """[...document.querySelectorAll('.hud .btn, #notices summary, .view .btn')].filter((e) => e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden').map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; })"""


@pytest.mark.parametrize("text", [100, 150, 200])
@pytest.mark.parametrize("viewport", ["390x844", "320x568", "1280x800"])
def test_the_menus_button_stays_at_the_start_of_the_line_beside_a_whole_notice(lang, viewport, text):
    """The notice took a row of its own, cut, and pushed the button to the other side: in English at 100%, in Hebrew at 150%."""
    see = "(() => { const a = document.querySelector('#a11y-open').getBoundingClientRect(), n = document.querySelector('#notices').getBoundingClientRect(), s = document.querySelector('#notices summary'); return { start: document.documentElement.dir === 'rtl' ? innerWidth - a.right : a.left, top: a.top, beside: n.top < a.bottom && a.top < n.bottom, cut: [s.scrollWidth - s.clientWidth, s.scrollHeight - s.clientHeight], out: Math.max(n.right - innerWidth, -n.left) }; })()"
    for board_ in (dict(NOTICES), dict(NOTICES, agents=[office_tests.UNREADABLE, *whole_team()["agents"]])):
        with Office(**board_) as office:
            seen = office.run([{"goto": "/office"}, keep(f'{{"text": {text}}}'), {"goto": "/office", "wait": 600}, {"probe": see}], viewport=viewport)["probes"][-1]
        assert seen["start"] <= 9 and seen["top"] <= 9 and seen["beside"] and max(seen["cut"]) <= 1 and seen["out"] <= 0, seen


def test_the_page_of_a_closed_board_is_whole_and_can_be_adjusted(lang):
    with Office(open_board=False) as office:
        result = office.run([{"goto": "/", "raw": True}, {"probe": "[getComputedStyle(document.querySelector('.btn')).borderTopStyle, document.title]"}, {"click": "#a11y-open", "raw": True}, {"probe": OPEN},
                             {"click": '[data-step="1"]', "raw": True}, {"probe": "document.documentElement.getAttribute('data-text')"}, {"press": "Escape", "raw": True}, {"click": ".lang a:not([aria-current])", "wait": 600, "raw": True}, {"probe": "document.documentElement.lang"}])
    (border, title), opened, size, spoken = result["probes"]
    assert border == "solid" and title != say("app_title") and opened and size == "115" and spoken == ("he" if lang == "en" else "en")


def test_the_words_about_the_keyboard_are_only_there_where_there_may_be_one(lang):
    see = "document.querySelector('.a11y__kept').innerText.trim()"
    with Office() as office:
        mouse = office.run([{"goto": "/office"}, {"click": "#a11y-open"}, {"probe": see}])["probes"][0]
        touch = office.run([{"goto": "/office"}, {"touchEl": "#a11y-open"}, {"probe": see}], TOUCH="1", DPR="3")["probes"][0]
    assert mouse == say("a11y_kept") and "Alt+A" in mouse
    if office_tests.os.environ.get("ENGINE", "chromium") == "chromium":        # (WebKit's test build always reports a mouse)
        assert touch and mouse.startswith(touch) and "Alt" not in touch


@pytest.mark.parametrize("count", [10, 11])
def test_departments_without_a_sign_are_named_in_the_list(count):
    """With more than nine departments the last ones have no block and no sign, and nothing said so."""
    people = [office_tests.agent_file(name=f"p{i:02d}", role=f"תפקיד {i}", dept=f"מחלקה {i + 10}", state="working", task=None, doing="", updated=office_tests.iso(-60)) for i in range(count)]
    with Office(agents=people, tasks=[]) as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "list"}])
    signs = {sign["name"] for sign in result["snaps"]["list"]["signs"]}
    missing = [f"מחלקה {i + 10}" for i in range(count) if f"מחלקה {i + 10}" not in signs]
    assert len(missing) == count - 9
    said = say("office_no_sign" if count == 11 else "office_no_sign_one").replace("{names}", ", ".join(f"\u2067{name}\u2069" for name in missing))
    assert result["snaps"]["list"]["panel"]["note"] == said            # each name keeps its own direction, so the commas stay between them


# ---- the code review (2026-12-30): each of these failed on 7dbfea0 ----

STICKS_SHOWN = "(() => { const c = document.querySelector('#stick'), r = c.getBoundingClientRect(); return c.checkVisibility() && r.width > 0 && r.bottom <= innerHeight + 1; })()"


@pytest.mark.parametrize("viewport", ["750x295", "390x844"])
def test_joysticks_chosen_in_the_first_question_are_there_at_once(lang, viewport):
    """At 750 x 295 the room for them was measured with the question still on the screen, and never again."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300, "snap": "asked"}, {"touchEl": '#move-ask [data-move="stick"]', "wait": 400}, {"probe": STICKS_SHOWN}, {"probe": CONTROLS}], viewport=viewport, TOUCH="1")
    assert result["snaps"]["asked"]["ask"] and result["probes"][0] is True and result["probes"][1]["over"] == [] and result["probes"][1]["out"] == []


@pytest.mark.parametrize("viewport", ["390x664", "667x390", "750x400", "390x844"])
def test_when_the_question_appears_the_buttons_are_fitted_again(lang, viewport):
    """The rows are measured when either of them changes, so the scene keeps its share with the question on it too."""
    share = "[document.querySelector('.hud--top').offsetHeight + document.querySelector('.hud--bottom').offsetHeight, innerHeight, document.querySelector('.huds').style.getPropertyValue('--hud')]"
    with Office() as office:
        result = office.run([{"goto": "/office"}, keep(STRONGEST % "light"), {"goto": "/office", "wait": 600}, {"touchEl": "#view-toggle", "wait": 1500, "snap": "asked"}, {"probe": share}, {"probe": CONTROLS},
                             {"probe": "window.dispatchEvent(new Event('resize'))"}, {"wait": 300}, {"probe": share}], viewport=viewport, TOUCH="1")
    _, before, controls, _, again = result["probes"]
    assert result["snaps"]["asked"]["ask"] and before == again and controls["over"] == [] and controls["out"] == []


def test_after_many_turns_to_the_left_the_person_in_front_is_still_found():
    with Office() as office:
        result = office.run([{"goto": "/office#a-tester", "wait": 1200}, {"press": "Escape"}, {"focus": "#scene"}, {"press": "KeyQ", "snap": "before"}, *[{"probe": "window.__office.turnTo(window.__office.visitor().yaw + Math.PI / 4)"}] * 24, {"press": "KeyQ", "snap": "after"},
                             {"press": "Enter", "wait": 700, "snap": "card"}, {"press": "Escape"}, {"click": "#ceo-go", "wait": 250, "snap": "gliding"}])
    s = result["snaps"]
    assert s["before"]["focused"] == s["after"]["focused"] == "tester" and s["card"]["card"]["id"] == "tester"
    turned = (s["gliding"]["visitor"]["yaw"] - s["after"]["visitor"]["yaw"])
    assert abs(turned) < 3.2                                                  # the shorter way round, not back through every turn


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_opened_notices_keep_the_chosen_size(lang, viewport):
    see = "[document.querySelector('.huds').style.getPropertyValue('--hud'), parseFloat(getComputedStyle(document.querySelector('#banners .banner:not([hidden])')).fontSize), parseFloat(getComputedStyle(document.querySelector('#view-toggle')).fontSize)]"
    with Office(**NOTICES) as office:
        result = office.run([{"goto": "/office"}, keep('{"text": 200}'), {"goto": "/office", "wait": 600}, {"probe": see}, {"click": "#notices summary", "wait": 400}, {"probe": see}], viewport=viewport)
    _, closed, opened = result["probes"]
    assert opened[1] >= 28 and opened[2] == closed[2] and opened[0] == closed[0]          # the words of the notices are 200%, and the buttons did not shrink for them


def test_a_kept_page_shown_again_takes_the_latest_choice():
    """The browser's Back button may show a kept page, which heard nothing of a choice made since."""
    back = "(() => { localStorage.setItem('office-a11y', '{\"text\": 150}'); const before = document.documentElement.getAttribute('data-text'); window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true })); return [before, document.documentElement.getAttribute('data-text')]; })()"
    with Office() as office:
        assert office.run([{"goto": "/office"}, {"probe": back}])["probes"][0] == [None, "150"]


@pytest.mark.parametrize("viewport", ["390x844", "320x400", "1280x800"])
def test_late_and_stuck_people_always_have_a_tag(lang, viewport):
    """Section 20.4. They may be out of the picture at eye level; from above everybody is in it."""
    team = whole_team()
    states = office_tests.states_of(team)
    with Office(**team) as office:
        snap = office.run([{"goto": "/office"}, keep(STRONGEST % "light"), {"goto": "/office", "wait": 900, "snap": "above"}], viewport=viewport)["snaps"]["above"]
    must = [f for f in snap["figures"] if states[f["id"]] == "blocked" or (f["text"] or {}).get("late")]
    assert len(must) >= 2 and all(f["rect"] for f in must), [f["id"] for f in must if not f["rect"]]


def test_a_still_scene_measures_no_text_again():
    """Every tag measured its words in every frame that was drawn."""
    count = "(async () => { const proto = CanvasRenderingContext2D.prototype, real = proto.measureText; let n = 0; proto.measureText = function (text) { n += 1; return real.call(this, text); }; await window.__office.frameTime(20); proto.measureText = real; return n; })()"
    with Office(**whole_team()) as office:
        assert office.run([{"goto": "/office"}, keep('{"text": 150}'), {"goto": "/office", "wait": 800}, {"probe": count}])["probes"][-1] == 0


@pytest.mark.parametrize("viewport", ["320x568", "320x225", "390x664"])
@pytest.mark.parametrize("many", [False, True], ids=["the demo notice", "two notices"])
def test_with_a_notice_open_every_button_can_still_be_reached(lang, many, viewport):
    """An opened notice is as large as the text that was chosen (200%), and pushed the buttons at the bottom out of the
    window, which did not scroll: whether it must was only looked at when the buttons did not fit without the notice."""
    with Office(**(NOTICES if many else whole_team())) as office:
        if not many:
            office.source.mode = "demo"
        result = office.run([{"goto": "/office"}, keep('{"text": 200}'), {"goto": "/office", "wait": 600}, {"focus": "#notices summary"}, {"press": "Enter", "wait": 500}, {"probe": "document.querySelector('#notices').open"}, {"probe": UNREACHED}, {"probe": CONTROLS},
                             {"probe": "[...document.querySelectorAll('#banners .banner')].filter((b) => b.checkVisibility()).map((b) => [b.scrollWidth - b.clientWidth, b.scrollHeight - b.clientHeight, parseFloat(getComputedStyle(b).fontSize)])"},
                             {"focus": "#notices summary"}, {"press": "Enter", "wait": 500}, {"probe": "[document.querySelector('#notices').open, document.querySelector('.huds').scrollHeight - document.querySelector('.huds').clientHeight > 1, document.querySelector('.huds').hasAttribute('data-scroll')]"}], viewport=viewport)
    _, opened, unreached, controls, banners, (still_open, higher, scrolls) = result["probes"]
    assert opened and unreached == [] and controls["over"] == [] and len(banners) == (2 if many else 1)
    assert all(wide <= 1 and tall <= 1 and size >= 28 for wide, tall, size in banners), banners
    assert not still_open and scrolls is higher                               # closed again, the scene takes presses as before


# ---- the performance test of 2026-12-30 ----

@pytest.mark.parametrize("new", [False, True], ids=["today", "new"])
def test_an_option_does_again_only_what_it_touches(monkeypatch, new):
    """Each of them built the whole 3D scene again, a task of about 0.1 s, also the large cursor, which is no matter of the scene."""
    monkeypatch.setitem(office_tests.LOOK, "new", new)
    choices = [("cursor", "true"), ("still", "true"), ("links", "true"), ("spacing", "true"), ("font", "true"), ("text", "150"), ("contrast", "'dark'"), ("cursor", "false"), ("contrast", "''")]
    steps = [{"probe": f"(() => {{ window.officeA11y.choose('{name}', {value}); return new Promise((done) => setTimeout(() => done(window.__office.made()), 400)); }})()"} for name, value in choices]
    seen = "[window.__office.figures().filter((f) => f.rect).length, window.__office.signs().filter((s) => s.shown).length, window.__office.texts().scale]"
    with Office(**whole_team()) as office:
        result = office.run([{"goto": "/office", "waitStill": True}, {"probe": "window.__office.made()"}, *steps[:6], {"probe": seen}, *steps[6:], {"probe": seen}])
    first, *made = [one for one in result["probes"] if isinstance(one, dict)]
    done = [(name, after["scene"] - before["scene"], after["words"] - before["words"]) for (name, _), before, after in zip(choices, [first, *made], made)]
    assert done == [("cursor", 0, 0), ("still", 0, 0), ("links", 0, 1), ("spacing", 0, 1), ("font", 0, 1), ("text", 0, 1), ("contrast", 1, 0), ("cursor", 0, 0), ("contrast", 1, 0)]
    large, dark = [one for one in result["probes"] if isinstance(one, list)]
    assert large == dark and large[0] >= 1 and large[1] >= 1 and large[2] == 1.5 and clean(result) == []       # everything that was written again is there


# ---- the phone review of 2026-12-30 ----

@pytest.mark.parametrize("path", ["/", "/nothing"])
def test_p3_no_button_is_wider_than_a_narrow_page(lang, path):
    """"Accessibility" was 3 to 9 px wider than a page of 320 px, with the text at 200% and wider spacing."""
    probe = "[document.documentElement.scrollWidth - innerWidth, Math.max(...[...document.querySelectorAll('.top__actions .btn')].map((b) => Math.max(b.getBoundingClientRect().right, b.getBoundingClientRect().left + b.scrollWidth))) - innerWidth, Math.min(...[...document.querySelectorAll('.top__actions .btn')].map((b) => b.getBoundingClientRect().left))]"
    with Office(**board()) as office:
        page, right, left = office.run([{"goto": "/office"}, keep('{"text": 200, "spacing": true}'), {"probe": f"(() => {{ location.href = '{path}'; }})()", "wait": 1200}, {"probe": probe}], viewport="320x568", TOUCH="1")["probes"][-1]
    assert page <= 0 and right <= 0 and left >= 0


def test_n1_every_line_of_a_text_in_the_other_language_starts_at_the_pages_side(lang):
    """The browsers may not differ (the phone review), and the side is the page's, like that of the title above it (section 7 of
    the office's spec, and test_names_browser.py for a text of one line)."""
    said = {"en": "כותבת בדיקות לטופס ההזמנה ובודקת שכל השדות נשמרים גם כשחוזרים אחורה", "he": "Writing the tests of the order form and checking that every field is kept on the way back"}[lang]
    probe = "(() => { const text = document.querySelector('.card__doing bdi'), box = text.parentElement.getBoundingClientRect(); return [...text.getClientRects()].map((r) => [r.left - box.left, box.right - r.right]); })()"
    with Office(agents=[agent_file(name="developer", role="Developer", doing=said, updated=iso(-60))], tasks=[]) as office:
        lines = office.run([{"goto": "/office"}, {"probe": "(() => { location.href = '/'; })()", "wait": 1200}, {"probe": probe}], viewport="320x568", TOUCH="1")["probes"][-1]
    assert len(lines) >= 2 and all(abs(left if lang == "en" else right) < 1 for left, right in lines), lines
