"""The four sheets on a phone (docs/office-spec.md, section 21), in both engines, in both languages and in both looks."""
import math

import pytest

from tests import test_office_browser as office_tests
from tests.conftest import agent_file
from tests.test_axe_browser import STRONGEST, keep, lang  # noqa: F401  (`lang`: the page's language, a fixture)
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_office_browser import Office, clean, near, people, say

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")

PHONES = ["390x664", "320x568"]
LONG = [f"A lesson that takes a line or two of the card, number {n}" for n in range(14)]
# What an open sheet shows about itself, and where its parts are.
SHEET = """(() => { const sheet = document.querySelector('dialog[open]:not([data-beside])'); if (!sheet) { return null; }
  const at = (e) => { const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, left: r.left, right: r.right, width: r.width, height: r.height }; };
  const seen = (e) => e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden', head = sheet.querySelector('.sheet__head'), rest = sheet.querySelector('.sheet__rest'), tall = sheet.querySelector('[data-tall]');
  const lines = [...sheet.children].filter((e) => e !== head && e !== rest && !e.matches('.sr-only') && seen(e)), words = getComputedStyle(rest, '::after'), line = (e, part) => { const s = getComputedStyle(e, part); return s.content === 'none' || s.content === 'normal' ? 0 : parseFloat(s.borderBlockStartWidth); };
  return { id: sheet.id, more: (sheet.dataset.more || '').split(' ').filter(Boolean), size: sheet.dataset.size, loose: 'loose' in sheet.dataset, box: at(sheet), head: at(head), rest: at(rest), last: Math.max(...lines.map((e) => at(e).bottom)), top: sheet.scrollTop,
    says: rest.textContent || (words.visibility === 'visible' && words.content !== 'none' ? rest.dataset.words : ''), under: line(rest, '::before'), over: line(head, '::after'), mark: line(head, '::before'), focus: document.activeElement.id || document.activeElement.className,
    ring: getComputedStyle(sheet.querySelector('h2')).outlineStyle, close: at(sheet.querySelector('[data-close]')), sideways: sheet.scrollWidth - sheet.clientWidth,
    tall: tall && seen(tall) ? { name: tall.getAttribute('aria-label'), off: tall.getAttribute('aria-disabled') === 'true', arrow: tall.textContent, ...at(tall) } : null }; })()"""
# The visitor, the lens, the picture, and where the person of the open card is on the screen, with the label.
SCENE = """((id) => { const o = window.__office, v = o.visitor(), s = o.slide(), f = o.figures().find((one) => one.id === id), box = document.querySelector('#scene').getBoundingClientRect(), y = (n) => box.top + (1 - n) / 2 * box.height, x = (n) => box.left + (n + 1) / 2 * box.width;
  const head = o.point(f.x, 1.7 - 0.33 * f.sitting, f.z), feet = o.point(f.x, 0, f.z), label = f.rect && (f.tag || f.bubble) ? { top: y(f.rect.y + f.rect.halfHeight), bottom: y(f.rect.y - f.rect.halfHeight), left: x(f.rect.x - f.rect.halfWidth), right: x(f.rect.x + f.rect.halfWidth) } : null;
  const tops = ['#a11y-open', '#menu-open', '#quick'].map((s) => document.querySelector(s)).filter((e) => e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden').map((e) => { const r = e.getBoundingClientRect(); return { left: r.left, right: r.right, bottom: r.bottom }; });
  return { tops, pose: [v.x, v.y, v.z, v.yaw, v.pitch], fov: s.fov, slide: [s.x, s.y], sliding: s.sliding, head, feet, label, rows: getComputedStyle(document.querySelector('.dock')).visibility }; })('%s')"""
TO = "(() => { const s = document.querySelector('dialog[open]:not([data-beside])'); s.scrollTop = %s; })()"
OPEN = {"panel": [{"touchEl": "#ceo-go", "wait": 1300}, {"touchElIf": "#everyone"}], "menu": [{"touchEl": "#menu-open"}],
        "a11y": [{"touchEl": "#a11y-open"}], "card": [{"probe": "(() => { location.hash = '#a-developer'; })()", "wait": 1200}]}


@pytest.fixture(autouse=True)
def _clear_view(monkeypatch):
    """As the office comes: with one menu. With the rows of buttons: the last test."""
    monkeypatch.setitem(office_tests.CLEAR, "on", True)


@pytest.fixture(params=[False, True], ids=["today", "new"])
def look(request):
    office_tests.LOOK["new"] = request.param
    yield request.param
    office_tests.LOOK["new"] = False


def crowd(lessons=LONG):
    more = [agent_file(name=f"more-{n}", role=f"Role {n}", dept="Yard", state="idle", task=None, doing="", updated=iso(-60)) for n in range(12)]
    return people(developer={"lessons": lessons}) + more


def office_with(**settings):
    return Office(agents=crowd(settings.pop("lessons", LONG)), **settings)


def probes(result):
    assert clean(result) == [] and result["failed"] == []
    return [one for one in result["probes"] if one is not None]


# ---- more below, more above ----

# (In a wide window the menu is no sheet, it stands beside the picture: test_clear_view_browser.py.)
@pytest.mark.parametrize("name, viewport, text", [(name, *window) for name in OPEN for window in (("390x664", 100), ("320x568", 200), ("844x340", 100), ("1280x800", 200)) if (name, window[0]) != ("menu", "1280x800")])
def test_a_sheet_says_whether_there_is_more_and_its_last_line_is_whole(lang, name, viewport, text):
    with office_with() as office:
        top, middle, end = probes(office.run([{"goto": "/office"}, keep('{"text": %d}' % text), {"goto": "/office"}, *OPEN[name], {"probe": SHEET}, {"probe": TO % "(s.scrollHeight - s.clientHeight) / 2", "wait": 200}, {"probe": SHEET},
                                              {"probe": TO % "s.scrollHeight", "wait": 200}, {"probe": SHEET}], viewport=viewport, TOUCH="1"))
    assert top["id"] == name and top["sideways"] <= 0
    if not top["more"]:                                    # all of it is in view: no words, no lines, and the empty foot says that this is the end
        assert end["top"] == 0 and top["says"] == "" and top["under"] == top["over"] == 0 and top["last"] <= top["rest"]["top"] + 1
        return
    assert top["more"] == ["below"] and top["says"] and top["under"] == 1 and top["over"] == 0
    assert (top["says"] == say("sheet_more")) or name == "panel"
    assert middle["more"] == ["below", "above"] and (middle["over"] == 1) is not middle["loose"]
    assert end["more"] == ["above"] and end["says"] == "" and end["under"] == 0 and end["last"] <= end["rest"]["top"] + 1
    assert abs(end["rest"]["height"] - top["rest"]["height"]) < 1 and abs(end["rest"]["bottom"] - end["box"]["bottom"]) <= 2       # nothing jumped
    assert end["rest"]["height"] >= 32 and (end["loose"] or abs(end["head"]["top"] - end["box"]["top"]) <= 2)


def test_new_data_that_makes_a_card_longer_brings_the_sign_and_moves_nothing():
    grow = "(() => { const list = document.querySelector('.card__lessons'); list.hidden = false; for (let n = 0; n < 20; n++) { const li = document.createElement('li'); li.textContent = 'x'; list.append(li); } })()"
    with office_with(lessons=[]) as office:
        before, after = probes(office.run([{"goto": "/office"}, *OPEN["card"], {"probe": SHEET}, {"probe": grow, "wait": 200}, {"probe": SHEET}], TOUCH="1"))
    assert before["more"] == [] and before["tall"]["off"] and after["more"] == ["below"] and not after["tall"]["off"]
    assert after["size"] == before["size"] == "half" and after["top"] == 0


@pytest.mark.parametrize("name", ["a11y", "panel"])
@pytest.mark.parametrize("text", [100, 200])
@pytest.mark.parametrize("viewport", PHONES)
def test_what_has_the_focus_is_under_neither_the_head_nor_the_foot(name, text, viewport):
    walk = """(async () => { const sheet = document.querySelector('dialog[open]:not([data-beside])'), head = sheet.querySelector('.sheet__head'), rest = sheet.querySelector('.sheet__rest'), out = [];
      const all = [...sheet.querySelectorAll('button, a, input')].filter((e) => e.checkVisibility() && !head.contains(e));
      for (const one of all.concat([...all].reverse())) { one.focus(); await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
        const r = one.getBoundingClientRect(), high = 'loose' in sheet.dataset ? sheet.getBoundingClientRect().top : head.getBoundingClientRect().bottom, low = rest.getBoundingClientRect().top;
        if (r.height < low - high && (r.top < high - 1 || r.bottom > low + 1)) { out.push([one.textContent.trim() || one.value, r.top - high, low - r.bottom]); } }
      return [all.length, out]; })()"""
    with office_with() as office:
        count, hidden = probes(office.run([{"goto": "/office"}, keep('{"text": %d}' % text), {"goto": "/office"}, *OPEN[name], {"probe": walk}], viewport=viewport, TOUCH="1"))[0]
    assert count >= 8 and hidden == []


# ---- the two heights ----

def test_the_button_makes_a_sheet_taller_and_smaller_and_each_opening_starts_low(lang, look):
    with office_with() as office:
        found = office.run([{"goto": "/office"}, *OPEN["card"], {"probe": SHEET}, {"touchEl": "#card [data-tall]"}, {"probe": SHEET}, {"touchEl": "#card [data-tall]"}, {"probe": SHEET},
                                                      {"touchEl": "#card [data-tall]"}, {"touchEl": "#card [data-close]"}, *OPEN["card"], {"probe": SHEET}, {"press": "Escape"}, {"probe": "document.querySelector('dialog[open]:not([data-beside])')"}], viewport="390x664", TOUCH="1")["probes"]
    (half, tall, back, again), closed = [one for one in found if one], found[-1]
    assert half["size"] == back["size"] == again["size"] == "half" and tall["size"] == "tall" and closed is None
    assert abs(half["box"]["height"] - 0.58 * 664) <= 2 and abs(tall["box"]["height"] - (664 - 56)) <= 2 and near(back["box"]["height"], half["box"]["height"], 1)
    assert (half["tall"]["name"], half["tall"]["arrow"]) == (say("sheet_taller"), "↑") and (tall["tall"]["name"], tall["tall"]["arrow"]) == (say("sheet_smaller"), "↓")
    assert half["tall"]["width"] >= 44 and half["tall"]["height"] >= 44 and half["mark"] == 4
    before, after = (half["tall"], half["close"]) if lang == "en" else (half["close"], half["tall"])
    assert before["right"] <= after["left"] and abs(before["top"] - after["top"]) <= 1           # side by side, "Close" at the end of the line


def test_the_same_with_the_keyboard_alone():
    with office_with() as office:
        opened, tall, half, closed = office.run([{"goto": "/office"}, {"focus": "#a11y-open"}, {"press": "Enter", "wait": 700}, {"probe": SHEET}, {"press": ["Tab", "Enter"], "wait": 300}, {"probe": SHEET}, {"press": "Space", "wait": 300}, {"probe": SHEET},
                                                 {"press": "Escape"}, {"probe": "document.activeElement.id"}], viewport="320x568")["probes"]
    assert opened["ring"] != "none" and opened["focus"] == "a11y-h" and (tall["size"], half["size"]) == ("tall", "half") and closed == "a11y-open"


def test_the_ring_is_not_there_for_a_finger():
    with office_with() as office:
        assert probes(office.run([{"goto": "/office"}, *OPEN["menu"], {"probe": SHEET}], TOUCH="1"))[0]["ring"] == "none"


def test_a_short_sheet_has_no_sign_and_its_button_waits():
    with office_with(feature_clear_view=False) as office:
        before, after = probes(office.run([{"goto": "/office"}, {"touchEl": "#move-open"}, {"probe": SHEET}, {"force": "#settings [data-tall]"}, {"probe": SHEET}], TOUCH="1"))
    assert before["more"] == [] and before["tall"]["off"] and after["size"] == "half" and near(after["box"]["height"], before["box"]["height"], 1)


@pytest.mark.parametrize("page", ["/office", "/"])
def test_with_large_text_the_menu_opens_high_and_all_of_it_is_reached(lang, page):
    last = "(() => { const e = document.querySelector('#a11y [data-reset]'); e.scrollIntoView({ block: 'nearest' }); const r = e.getBoundingClientRect(), rest = document.querySelector('#a11y .sheet__rest').getBoundingClientRect(); return [r.top, r.bottom, rest.top]; })()"
    with office_with() as office:
        sheet, (top, bottom, foot) = probes(office.run([{"goto": "/office"}, keep(STRONGEST % "dark"), {"goto": "/office"}, *([] if page == "/office" else [{"probe": "(() => { location.href = '/'; })()", "wait": 1200}]), *OPEN["a11y"], {"probe": SHEET}, {"probe": last}], viewport="320x568", TOUCH="1"))
    strip = 68 if page == "/office" else 56               # above it the larger buttons of the picture stay whole (section 21.5)
    assert sheet["size"] == "tall" and abs(sheet["box"]["height"] - (568 - strip)) <= 2 and 0 < top < bottom <= foot + 1 and sheet["sideways"] <= 0 and sheet["under"] == 2


def test_the_page_behind_the_menu_stays_where_it_is():
    with office_with() as office:
        assert probes(office.run([{"goto": "/office"}, {"probe": "(() => { location.href = '/'; })()", "wait": 1200}, *OPEN["a11y"], {"probe": "getComputedStyle(document.documentElement).overflowY + ' ' + getComputedStyle(document.querySelector('#a11y')).overscrollBehaviorY"},
                                  {"touchEl": "#a11y [data-close]"}, {"probe": "getComputedStyle(document.documentElement).overflowY"}], TOUCH="1")) == ["hidden contain", "visible"]


@pytest.mark.parametrize("name, viewport, width", [(name, *window) for name in OPEN for window in (("1280x800", 380), ("844x340", 320)) if (name, window[0]) != ("menu", "1280x800")])
def test_a_column_is_as_it_was_with_the_signs_and_nothing_else(lang, name, viewport, width):
    with office_with() as office:
        sheet = probes(office.run([{"goto": "/office"}, *OPEN[name], {"probe": SHEET}], viewport=viewport, TOUCH="1"))[0]
    across, high = map(int, viewport.split("x"))
    assert (sheet["box"]["left"], sheet["box"]["top"], sheet["box"]["width"], sheet["box"]["height"]) == (across - width if lang == "en" else 0, 0, width, high)
    assert sheet["tall"] is None and sheet["mark"] == 0


@pytest.mark.parametrize("env", [{"FORCED": "1"}, {"contrast": "light"}, {"contrast": "dark"}])
@pytest.mark.parametrize("name", OPEN)
def test_words_lines_and_the_arrow_are_seen_in_strong_colours(name, env):
    env = dict(env)
    choice = env.pop("contrast", None)
    tones = """(() => { const sheet = document.querySelector('dialog[open]:not([data-beside])'), of = (e, part) => getComputedStyle(e, part), ground = of(sheet).backgroundColor, rest = sheet.querySelector('.sheet__rest'), head = sheet.querySelector('.sheet__head');
      return [ground, of(rest, '::after').color, of(rest, '::before').borderBlockStartColor, of(head, '::after').color, of(head, '::after').borderBlockStartColor, of(sheet.querySelector('[data-tall]')).color]; })()"""
    with office_with() as office:
        sheet, (ground, *drawn) = probes(office.run([{"goto": "/office"}, keep('{"contrast": "%s"}' % choice if choice else "{}"), {"goto": "/office"}, *OPEN[name], {"probe": TO % "5", "wait": 200}, {"probe": SHEET}, {"probe": tones}], viewport="320x568", TOUCH="1", **env))
    if "above" in sheet["more"]:
        assert all(tone != ground for tone in drawn) and (choice is None or sheet["under"] == sheet["over"] == 2)


# ---- the person above the card ----

def beside(result, name="developer"):
    """The sheet and the scene after each step that asked for both."""
    found = probes(result)
    return list(zip(found[::2], found[1::2]))


def both(name="developer"):
    return [{"probe": SHEET}, {"probe": SCENE % name}]


def above_the_card(sheet, scene, edge=2):
    assert scene["label"] is None or scene["label"]["top"] >= 8 - edge, scene
    assert 0 < scene["head"]["y"] < sheet["box"]["top"] and (scene["label"] is None or scene["label"]["bottom"] <= sheet["box"]["top"]), scene
    # As much of the body as there is room for: either the feet are clear, or the label is already at the top. The top is right
    # under the buttons where the label is wide enough to meet them (section 21.12), and otherwise the edge of the picture.
    if scene["label"] and scene["feet"]["y"] > sheet["box"]["top"] - 8 + edge:
        met = [one["bottom"] + 6 for one in scene["tops"] if one["left"] - 4 < scene["label"]["right"] and one["right"] + 4 > scene["label"]["left"]]
        assert scene["label"]["top"] <= max([8 + 30, *met]) + edge, scene


def same_place(one, other):
    return all(near(a, b, 1e-6) for a, b in zip(one["pose"], other["pose"])) and one["fov"] == other["fov"]


@pytest.mark.parametrize("viewport", ["430x834", *PHONES])
@pytest.mark.parametrize("who", ["developer", "tester"])            # one late, one stuck
@pytest.mark.parametrize("lessons", [[], LONG], ids=["short", "long"])
def test_the_person_and_the_label_stand_above_the_card(look, lessons, who, viewport):
    with office_with(lessons=lessons) as office:
        sheet, scene = beside(office.run([{"goto": "/office"}, {"probe": f"(() => {{ location.hash = '#a-{who}'; }})()", "wait": 1500}, *both(who)], viewport=viewport, TOUCH="1"))[0]
    above_the_card(sheet, scene)
    assert scene["slide"][0] == 0 and scene["slide"][1] >= 0 and not scene["sliding"] and scene["rows"] == "hidden"


@pytest.mark.parametrize("above", [True, False], ids=["from above", "at eye level"])
def test_only_the_picture_moves_and_closing_brings_it_back(lang, look, above):
    there = [{"goto": "/office"}] + ([] if above else [{"probe": "(() => { const f = window.__office.figures().find((one) => one.id === 'developer'); window.__office.put(f.x, f.z + 3, 0, -0.2); })()", "wait": 400}])
    with office_with() as office:
        result = office.run([*there, {"probe": SCENE % "developer"}, {"touchFigure": "developer", "wait": 800}, {"probe": SHEET}, {"probe": SCENE % "developer"}, {"touchEl": "#card [data-tall]", "wait": 400}, {"probe": SCENE % "developer"},
                             {"control": "developer_idle"}, {"waitPoll": True}, {"wait": 1500}, {"probe": SCENE % "developer"}, {"touchEl": "#card [data-close]", "wait": 600}, {"probe": SCENE % "developer"}], viewport="390x664", TOUCH="1")
    before, sheet, opened, taller, walked, closed = probes(result)
    above_the_card(sheet, opened)
    assert before["slide"] == closed["slide"] == [0, 0] and all(same_place(before, one) for one in (opened, taller, walked, closed))
    assert opened["slide"] == taller["slide"] == walked["slide"] and closed["rows"] == "visible"


def test_from_the_list_to_a_person_is_one_movement(look):
    watch = "(() => { window.__seen = []; const see = () => { const s = window.__office.slide(), v = window.__office.visitor(); window.__seen.push([performance.now(), s.y, v.x, v.z]); if (window.__seen.length < 90) { requestAnimationFrame(see); } }; requestAnimationFrame(see); })()"
    with office_with() as office:
        result = office.run([{"goto": "/office"}, *OPEN["panel"], {"probe": watch}, {"touchEl": '.row[data-id="developer"] .row__link', "wait": 1500}, {"probe": "window.__seen"}, *both()], viewport="390x664", TOUCH="1")
    seen, sheet, scene = probes(result)
    above_the_card(sheet, scene)
    last = lambda column: max(at for (at, *one), (_, *two) in zip(seen[1:], seen) if one[column] != two[column])
    assert scene["slide"][1] == 0 or abs(last(0) - last(2)) < 60                    # both end together


def test_a_phone_held_sideways_slides_the_picture_away_from_the_column(lang, look):
    with office_with() as office:
        sheet, scene = beside(office.run([{"goto": "/office"}, *OPEN["card"], *both()], viewport="844x390", TOUCH="1"))[0]
    left, right = (0, sheet["box"]["left"]) if lang == "en" else (sheet["box"]["right"], 844)
    assert left <= scene["head"]["x"] <= right and scene["rows"] == "hidden" and scene["slide"][1] == 0
    if scene["label"]:
        assert left - 1 <= scene["label"]["left"] and scene["label"]["right"] <= right + 1


def test_turning_the_phone_with_a_card_open_works_it_out_again(look):
    with office_with() as office:
        first, second, third = beside(office.run([{"goto": "/office"}, *OPEN["card"], *both(), {"size": [844, 390]}, *both(), {"size": [390, 844]}, *both()], viewport="390x844", TOUCH="1"))
    above_the_card(*first); above_the_card(*third)
    assert second[1]["slide"][1] == 0 and all(near(a, b, 1.5) for a, b in zip(first[1]["slide"], third[1]["slide"]))


def test_a_wide_window_slides_nothing(look):
    with office_with() as office:
        assert beside(office.run([{"goto": "/office"}, *OPEN["card"], *both()], viewport="1280x800"))[0][1]["slide"] == [0, 0]


@pytest.mark.parametrize("env, choice", [({"REDUCED": "1"}, "{}"), ({}, '{"still": true}')], ids=["system", "menu"])
def test_with_motion_stopped_there_is_no_frame_in_between(look, env, choice):
    watch = "(() => { window.__seen = []; const see = () => { window.__seen.push([window.__office.slide().y, document.querySelector('#card').getBoundingClientRect().height]); if (window.__seen.length < 80) { requestAnimationFrame(see); } }; requestAnimationFrame(see); })()"
    with office_with() as office:
        seen = probes(office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, {"probe": watch}, *OPEN["card"], {"touchEl": "#card [data-tall]", "wait": 400}, {"probe": "window.__seen"}], viewport="390x664", TOUCH="1", **env))[0]
    assert len({round(y, 3) for y, _ in seen}) <= 2 and len({round(high) for _, high in seen}) <= 3


@pytest.mark.parametrize("clear", [True, False], ids=["menu", "rows"])
def test_switched_off_a_card_is_as_before_with_the_signs(look, clear):
    with office_with(feature_tall_sheets=False, feature_clear_view=clear) as office:
        sheet, scene = beside(office.run([{"goto": "/office"}, *OPEN["card"], *both()], viewport="390x664", TOUCH="1"))[0]
    assert sheet["tall"] is None and sheet["mark"] == 0 and sheet["more"] == ["below"] and sheet["says"] == say("sheet_more")
    assert scene["slide"] == [0, 0] and scene["rows"] == ("hidden" if clear else "visible") and abs(sheet["box"]["height"] - 0.58 * 664) <= 2


# ---- the X (the operator on his iPhone, 2026-12-30) ----

X = """(() => { const sheet = document.querySelector('dialog[open]:not([data-beside])'); if (!sheet) { return null; } const x = sheet.querySelector('[data-close]'), r = x.getBoundingClientRect(), box = sheet.getBoundingClientRect(), h = sheet.querySelector('h2');
  const text = document.createRange(); text.selectNodeContents(h); const lines = [...text.getClientRects()].filter((one) => one.width > 0), at = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2), tone = getComputedStyle(x), sign = getComputedStyle(x.querySelector('path'));
  return { x: (r.left + r.right) / 2, y: (r.top + r.bottom) / 2, size: [r.width, r.height], end: getComputedStyle(sheet).direction === 'rtl' ? r.left - box.left : box.right - r.right - (sheet.offsetWidth - sheet.clientWidth), top: r.top - box.top, free: x.contains(at), name: x.getAttribute('aria-label'), tip: x.title, words: x.textContent.trim(),
    sign: [x.querySelector('svg').getBoundingClientRect().width, sign.stroke, tone.backgroundColor], over: lines.filter((one) => one.left < r.right - 1 && one.right > r.left + 1 && one.top < r.bottom - 1 && one.bottom > r.top + 1).length, lines: new Set(lines.map((one) => Math.round(one.top / 8))).size, scrolled: sheet.scrollTop, sideways: sheet.scrollWidth - sheet.clientWidth }; })()"""
SHUT = "document.querySelector('dialog[open]:not([data-beside])') === null"
SEES = [("390x664", "{}"), ("844x390", "{}"), ("1280x800", "{}"), ("320x568", '{"text": 200, "spacing": true, "contrast": "dark"}'), ("750x295", '{"text": 200}')]


def x_is_right(one, large):
    assert one["free"] and one["over"] == 0 and one["sideways"] <= 0, one                           # it can be pressed, and lies on no word of the title
    assert min(one["size"]) >= (56 if large else 44) - 0.5 and one["end"] <= 17 and -1 <= one["top"] <= 14, one       # large enough, and always in the corner
    assert one["name"] == one["tip"] == say("card_close") and one["words"] == ""
    assert one["sign"][0] >= (32 if large else 24) - 0.5 and one["sign"][1] != one["sign"][2], one


@pytest.mark.parametrize("name, viewport, choice", [(name, *see) for name in OPEN for see in SEES if (name, see[0]) != ("menu", "1280x800")])
def test_the_x_closes_every_sheet_from_the_same_corner_before_and_after_scrolling(lang, name, viewport, choice):
    """The word "Close" stood wherever the title left room for it, and he missed an X. Pressed by touch, at the top and at the end."""
    with office_with() as office:
        def seen(*steps):
            return probes(office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, *OPEN[name], *steps, {"probe": X}], viewport=viewport, TOUCH="1"))[-1]
        end = {"probe": TO % "s.scrollHeight", "wait": 300}
        first, last = seen(), seen(end)
        shut = [office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, *OPEN[name], *steps, {"touch": [one["x"], one["y"]]}, {"probe": SHUT}], viewport=viewport, TOUCH="1")["probes"][-1] for steps, one in (([], first), ([end], last))]
    large = '"text": 200' in choice
    x_is_right(first, large); x_is_right(last, large)
    assert shut == [True, True] and abs(first["x"] - last["x"]) < 1 and abs(first["y"] - last["y"]) <= 5


def test_the_x_of_the_accessibility_menu_on_the_list_page(lang):
    with office_with() as office:
        listed = [{"goto": "/office"}, {"probe": "(() => { location.href = '/'; })()", "wait": 1200}, {"touchEl": "#a11y-open"}]
        one = probes(office.run([*listed, {"probe": X}], viewport="390x664", TOUCH="1"))[-1]
        assert office.run([*listed, {"touch": [one["x"], one["y"]]}, {"probe": SHUT}], viewport="390x664", TOUCH="1")["probes"][-1] is True
    x_is_right(one, False)


def test_a_title_is_not_pushed_to_two_lines_by_the_x_and_the_x_is_seen_in_forced_colours():
    long = people(developer={"role": "Backend developer"})
    with Office(agents=long) as office:
        sideways = probes(office.run([{"goto": "/office"}, *OPEN["card"], {"probe": X}], viewport="844x390", TOUCH="1"))[-1]
        forced = probes(office.run([{"goto": "/office"}, *OPEN["card"], {"probe": X}], viewport="390x664", TOUCH="1", FORCED="1"))[-1]
    assert sideways["lines"] == 1 and forced["free"] and forced["sign"][1] != forced["sign"][2]


# ---- a title beside the buttons, or under them ----

TITLE = """(() => { const h = document.querySelector('dialog[open]:not([data-beside]) h2'), one = document.createRange(), broken = [], walk = document.createTreeWalker(h, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) { for (const m of n.data.matchAll(/[^\\s-]+/g)) { one.setStart(n, m.index); one.setEnd(n, m.index + m[0].length); if (new Set([...one.getClientRects()].map((r) => Math.round(r.top))).size > 1 && [...one.getClientRects()].reduce((all, r) => all + r.width, 0) <= h.clientWidth) { broken.push(m[0]); } } }
  one.selectNodeContents(h); const x = document.querySelector('dialog[open]:not([data-beside]) .sheet__buttons').getBoundingClientRect(), lines = [...one.getClientRects()].filter((r) => r.width);
  return { broken, over: lines.some((r) => r.left < x.right && r.right > x.left && r.top < x.bottom - 1 && r.bottom > x.top + 1), beside: lines.some((r) => r.top < x.bottom - 1) }; })()"""


@pytest.mark.parametrize("name", OPEN)
@pytest.mark.parametrize("viewport, text", [("320x568", 200), ("360x740", 200), ("390x664", 100)])
def test_no_word_of_a_title_that_fits_a_line_is_broken_and_none_lies_under_the_buttons(lang, name, viewport, text):
    with office_with() as office:
        title = probes(office.run([{"goto": "/office"}, keep('{"text": %d}' % text), {"goto": "/office"}, *OPEN[name], {"probe": TITLE}], viewport=viewport, TOUCH="1", LETTERS="DejaVu Sans"))[-1]
    assert title["broken"] == [] and not title["over"]
    if text == 100:                                        # only a word that has no room goes below: an ordinary title stays on the line of its buttons
        assert title["beside"]


# ---- the sheet follows the finger on its head (21.5) ----

NOW = """(() => { const s = document.querySelector('dialog[open]:not([data-beside])'); if (!s) { return { shut: true }; } const r = s.getBoundingClientRect();
  return { shut: false, size: s.dataset.size, top: r.top, height: r.height, scroll: s.scrollTop, style: s.style.maxBlockSize + s.style.minBlockSize + s.style.translate, drag: 'drag' in s.dataset, zoom: visualViewport.scale }; })()"""
FINGER = pytest.mark.engines("chromium", why="only Chromium lets a test put down a real finger; the mouse does the same steps there")
HALF, TALL = 0.58 * 664, 664 - 56


def pull(by, name="card", slow=True, **more):
    """The head by `by` px, down is more than 0. Slowly and with a rest, so that it is no flick; or quickly and let go at once."""
    return {"pull": {"on": f"#{name} h2", "by": by, "ms": 240 if slow else 0, "rest": 250 if slow else 0, "probe": NOW, **more}}


def pulled(*steps, name="card", env=None, choice="{}", **settings):
    with office_with(**settings) as office:
        return probes(office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, *OPEN[name], {"probe": NOW}, *[one for step in steps for one in (step, {"probe": NOW})]], viewport="390x664", TOUCH="1", **(env or {})))[-1 - 2 * len(steps):]


def the_sheet_follows_the_hand_and_one_pull_is_one_step(name, mouse):
    start, up, tall, down, half, less, back, away, shut = pulled(pull(-140, name, mouse=mouse), pull(400, name, mouse=mouse), pull(60, name, mouse=mouse), pull(200, name, mouse=mouse), name=name)
    assert start["size"] == "half" and abs(start["height"] - HALF) <= 2
    assert abs(start["top"] - up["top"] - 132) <= 2 and up["drag"]                                       # 140 without the 8 px that tell a pull from a press
    assert tall["size"] == "tall" and abs(tall["height"] - TALL) <= 2
    assert not down["shut"] and near(down["height"], start["height"], 2) and near(down["top"], start["top"], 2)      # however far: it stops at half
    assert half["size"] == "half" and near(half["top"], start["top"], 1)
    assert abs(less["top"] - start["top"] - 52) <= 2 and near(back["top"], start["top"], 1) and back["size"] == "half"        # less than 30% of the height
    assert abs(away["top"] - start["top"] - 192) <= 2 and shut["shut"]
    assert all(one["style"] == "" and not one["drag"] for one in (tall, half, back))                      # nothing of the pull is left on it


@pytest.mark.parametrize("name", ["card", "panel"])
def test_the_sheet_follows_the_hand_and_one_pull_is_one_step_by_mouse(lang, name):
    the_sheet_follows_the_hand_and_one_pull_is_one_step(name, mouse=True)


@FINGER
@pytest.mark.parametrize("name", ["card", "panel"])
def test_the_sheet_follows_the_hand_and_one_pull_is_one_step_by_finger(lang, name):
    the_sheet_follows_the_hand_and_one_pull_is_one_step(name, mouse=False)


def a_small_pull_up_goes_back_and_a_flick_is_enough(mouse):
    start, _, back, _, tall, _, half, _, shut = pulled(pull(-60, mouse=mouse), pull(-76, slow=False, mouse=mouse), pull(76, slow=False, mouse=mouse), pull(100, slow=False, mouse=mouse))
    assert back["size"] == "half" and near(back["top"], start["top"], 1)               # a third of the way is 74 px, and 30% of the height 115: each flick below stays under both
    assert tall["size"] == "tall" and half["size"] == "half" and shut["shut"]


def test_a_small_pull_up_goes_back_and_a_flick_is_enough_by_mouse():
    a_small_pull_up_goes_back_and_a_flick_is_enough(mouse=True)


@FINGER
def test_a_small_pull_up_goes_back_and_a_flick_is_enough_by_finger():
    a_small_pull_up_goes_back_and_a_flick_is_enough(mouse=False)


def with_nothing_more_to_show_it_gives_a_little_and_comes_back(mouse):
    start, _, tall, more, after = pulled(pull(-200, mouse=mouse), pull(-50, mouse=mouse))
    assert start["size"] == "half" and abs(tall["top"] - more["top"] - 24) <= 1 and near(after["top"], tall["top"], 1) and after["size"] == "tall"


def test_with_nothing_more_to_show_it_gives_a_little_and_comes_back_by_mouse():
    with_nothing_more_to_show_it_gives_a_little_and_comes_back(mouse=True)


@FINGER
def test_with_nothing_more_to_show_it_gives_a_little_and_comes_back_by_finger():
    with_nothing_more_to_show_it_gives_a_little_and_comes_back(mouse=False)


def less_than_eight_pixels_and_a_pull_from_a_button_move_nothing(mouse):
    start, still, after, button, end = pulled(pull(6, mouse=mouse), {"pull": {"on": "#card [data-tall]", "by": 150, "ms": 240, "rest": 250, "probe": NOW, "mouse": mouse}})
    assert all(near(one["top"], start["top"], 0.5) and one["size"] == "half" and not one["drag"] for one in (still, after, button, end))


def test_less_than_eight_pixels_and_a_pull_from_a_button_move_nothing_by_mouse():
    less_than_eight_pixels_and_a_pull_from_a_button_move_nothing(mouse=True)


@FINGER
def test_less_than_eight_pixels_and_a_pull_from_a_button_move_nothing_by_finger():
    less_than_eight_pixels_and_a_pull_from_a_button_move_nothing(mouse=False)


@pytest.mark.parametrize("env, choice", [({"REDUCED": "1"}, "{}"), ({}, '{"still": true}')], ids=["system", "menu"])
def test_with_motion_stopped_it_still_follows_and_settles_at_once(env, choice):
    with office_with() as office:
        start, up, let_go, tall, _, half, down, gone, shut = probes(office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, *OPEN["card"], {"probe": NOW}, pull(-140, mouse=True, after=NOW), {"probe": NOW}, pull(200, mouse=True), {"probe": NOW},
                                                                                pull(200, mouse=True, after=NOW), {"probe": NOW}], viewport="390x664", TOUCH="1", **env))[-9:]
    assert abs(start["top"] - up["top"] - 132) <= 2
    assert let_go["size"] == "tall" and near(let_go["top"], tall["top"], 0.5) and let_go["style"] == ""
    assert half["size"] == "half" and not down["shut"] and gone["shut"] and shut["shut"]


@FINGER
@pytest.mark.parametrize("more", [{"cancel": True}, {"second": True}], ids=["taken away", "second finger"])
@pytest.mark.parametrize("by", [-140, 200])
def test_a_touch_taken_away_and_a_second_finger_give_the_height_back(by, more):
    start, _, after = pulled(pull(by, **more))
    assert not after["shut"] and after["size"] == "half" and near(after["top"], start["top"], 1) and after["style"] == ""


@FINGER
@pytest.mark.parametrize("name", ["card", "panel"])
def test_a_finger_on_the_content_only_scrolls_and_never_closes(name):
    content = lambda by: {"pull": {"on": f"#{name} .sheet__rest", "y": -150 if by < 0 else -200, "by": by, "ms": 240, "rest": 100, "probe": NOW}}
    start, _, top, _, scrolled, _, back = pulled(content(250), content(-120), content(60), name=name)
    assert all(not one["shut"] and one["size"] == "half" and near(one["top"], start["top"], 0.5) for one in (top, scrolled, back))
    assert top["scroll"] == 0 and scrolled["scroll"] > 60 and back["scroll"] < scrolled["scroll"]


def test_a_pull_begun_in_the_quiet_time_moves_nothing():
    quiet = {"probe": "(() => { document.querySelector('#card').classList.add('sheet--quiet'); return null; })()"}
    with office_with() as office:
        start, _, after = probes(office.run([{"goto": "/office"}, *OPEN["card"], {"probe": NOW}, quiet, pull(200, mouse=True), {"probe": NOW}], viewport="390x664", TOUCH="1"))[-3:]
    assert not after["shut"] and near(after["top"], start["top"], 0.5)


@pytest.mark.parametrize("viewport", ["844x390", "1280x800"])
def test_a_column_is_not_pulled(viewport):
    with office_with() as office:
        start, held, after = probes(office.run([{"goto": "/office"}, *OPEN["card"], {"probe": NOW}, pull(150, mouse=True), {"probe": NOW}], viewport=viewport))[-3:]
    assert start == held == after


def test_the_menu_of_the_list_page_is_pulled_down_to_close_and_gives_the_focus_back():
    with office_with() as office:
        there = office.run([{"goto": "/office"}, {"probe": "(() => { location.href = '/'; })()", "wait": 1200}, {"touchEl": "#a11y-open", "wait": 300}, pull(250, "a11y", mouse=True), {"probe": NOW}, {"probe": "document.activeElement.id"}], viewport="390x664", TOUCH="1")
    held, after, focus = probes(there)[-3:]
    assert not held["shut"] and after["shut"] and focus == "a11y-open"


def test_the_title_can_be_selected_by_a_double_click_and_not_while_the_sheet_moves():
    """The rule for every sheet: its text can be selected. The drag had taken that from the title for good (run 8)."""
    state = "[getSelection().toString().trim(), ['#card', '#card .sheet__head', '#card-h', '#card-h bdi'].some((q) => { const c = getComputedStyle(document.querySelector(q)); return (c.userSelect || c.webkitUserSelect) === 'none'; }) ? 'none' : 'free']"       # (WebKit does not say on a part what holds on the whole)
    at = "(() => { const r = document.querySelector('#card-h bdi').getBoundingClientRect(); return [r.left + 20, r.top + r.height / 2]; })()"
    with office_with() as office:
        spot = office.run([{"goto": "/office"}, *OPEN["card"], {"probe": at}], viewport="390x664")["probes"][-1]
        quiet, held, after, chosen = office.run([{"goto": "/office"}, *OPEN["card"], {"probe": state}, {"pull": {"on": "#card h2", "by": -50, "ms": 240, "rest": 250, "mouse": True, "probe": state, "after": state}}, {"wait": 300},
                                                 {"doubleClick": spot}, {"probe": state}], viewport="390x664")["probes"][-4:]
    assert quiet[0] == held[0] == after[0] == "" and quiet[1] != "none" and held[1] == "none" and after[1] != "none"
    assert chosen[0]
