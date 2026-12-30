"""A clear view of the office (docs/office-spec.md, section 22), on the real page: what the controls cover, that nothing lies on
anything else, and that everything can be reached. In both engines; the sweep over every window and state in one of them."""
import json
import os

import pytest

from tests import test_office_browser as office_tests
from tests.conftest import agent_file, task_file
from tests.test_axe_browser import board, faults, keep, lang  # noqa: F401  (`lang`: the page's language, a fixture)
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_office_browser import (  # noqa: F401  (these run once more here, with one menu instead of the rows)
    Office, clean, say, whole_team, _spoken,
    test_journey_1_arriving_shows_the_whole_office_from_above, test_journey_2_looking_around_from_above, test_journey_4_walking_to_a_desk_round_whatever_is_in_the_way,
    test_journey_5_opening_a_figures_card_and_closing_it, test_journey_6_going_to_the_ceo_room_and_back, test_journey_7_the_list_of_everyone_in_the_ceo_room,
    test_journey_8_a_card_from_the_list_and_back_to_the_room, test_journey_10_back_to_the_list_page,
    test_the_scene_draws_and_everyone_is_where_the_data_says, test_a_state_change_makes_a_figure_walk_and_arrive, test_an_agent_that_goes_off_walks_out_and_is_removed,
    test_from_above_a_finger_moves_the_plan_like_a_map_and_two_fingers_zoom, test_the_scene_comes_back_after_the_3d_context_is_lost,
    test_f3_a_sheet_that_opens_again_does_not_say_old_news,
)
from tests.test_a11y_browser import (  # noqa: F401
    test_another_tab_follows_and_bad_or_blocked_storage_harms_nothing, test_stop_motion_means_no_frame_in_between, test_the_size_buttons_stop_at_the_ends_and_stay_under_the_finger,
)

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")

LOW_ONES = ["852x295", "750x295", "667x331", "844x390", "568x320"]
WINDOWS = LOW_ONES + ["320x568", "390x664", "390x844", "430x834", "768x1024", "1280x295", "1280x800", "320x200"]
BUDGET = {"low": 0.12, "narrow": 0.16, "wide": 0.10}               # written here again: the test does not ask the rule what is right
# What the page's test handle says, beside what the page's own elements say: every thing that can be pressed on the picture.
VIEW = """(() => { const own = [...document.querySelectorAll('button, a[href], input, summary, .pad canvas')].filter((e) => !e.closest('dialog, .to-list, .noscript, #no-3d') && e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden')
    .map((e) => { const r = e.getBoundingClientRect(); return { name: e.id || e.dataset.view || e.className, left: r.left, right: r.right, top: r.top, bottom: r.bottom }; }), sheet = document.querySelector('dialog[open]'), box = sheet && sheet.getBoundingClientRect();
  return { ...window.__office.view(), own, width: innerWidth, height: innerHeight, sheet: box && { left: box.left, right: box.right, top: box.top, bottom: box.bottom }, sideways: document.documentElement.scrollWidth - innerWidth }; })()"""
TWICE = "(async () => { const one = JSON.stringify(window.__office.view().controls), step = window.__office.view().step; window.dispatchEvent(new Event('resize')); await new Promise((done) => setTimeout(done, 450)); return [one === JSON.stringify(window.__office.view().controls), step === window.__office.view().step]; })()"
BY_STICK = [{"probe": "(() => { localStorage.setItem('office-move', 'stick'); })()"}, {"goto": "/office"}]
ENTER = {"probe": "(() => { document.querySelector('#view-toggle').click(); })()", "wait": 1300}


@pytest.fixture(autouse=True)
def _clear_view(monkeypatch):
    monkeypatch.setitem(office_tests.CLEAR, "on", True)


@pytest.fixture(params=[False, True], ids=["today", "new"])
def look(request, monkeypatch):
    monkeypatch.setitem(office_tests.LOOK, "new", request.param)
    return request.param


def crowd(count: int, late: int = 0) -> dict:
    """`count` people in nine departments, of whom `late` are late and every eighth is stuck."""
    states = ["working", "idle", "meeting", "working", "idle", "working", "idle", "blocked"]
    agents = [agent_file(name=f"one-{n}", role=f"Role number {n}", dept=f"Department {n % 9}", state="working" if n < late else states[n % 8], task=f"T-{n:03d}" if n < late else None, doing="A piece of work", updated=iso(-60)) for n in range(count)]
    tasks = [task_file(name=f"T-{n:03d} Something", owner=f"one-{n}", deadline=iso(-600 - n * 60), updated=iso(-60)) for n in range(late)]
    return {"agents": agents, "tasks": tasks}


def covered(boxes: list, width: float, height: float) -> float:
    """The share of the window under these boxes, counted on a grid of 1 px columns; not the way the page counts it."""
    total = 0.0
    for x in range(int(width)):
        spans = sorted((max(0, b["top"]), min(height, b["bottom"])) for b in boxes if b["left"] < x + 0.5 < b["right"])
        reached = 0.0
        for top, bottom in spans:
            total += max(0.0, bottom - max(top, reached)); reached = max(reached, bottom)
    return total / (width * height)


def over(a: dict, b: dict, spare: float = 1.0) -> bool:
    return a["left"] < b["right"] - spare and b["left"] < a["right"] - spare and a["top"] < b["bottom"] - spare and b["top"] < a["bottom"] - spare


def wrong(v: dict, names: bool = True) -> list:
    """Points 1 to 5 of section 22.9 for one moment: everything that is not as it has to be."""
    out, w, h, kind = [], v["width"], v["height"], "low" if v["height"] < 460 else ("narrow" if v["width"] < 900 else "wide")
    share = covered(v["own"], w, h)
    if share > BUDGET[kind] + 0.002:
        out.append(("covered", round(share, 3)))
    if not v["sheet"] and abs(share - v["share"]) > 0.006:
        out.append(("the rule counts another share", round(share, 3), round(v["share"], 3)))
    middle = {"left": 0.2 * w, "right": 0.8 * w, "top": 0.22 * h, "bottom": h} if kind == "low" else {"left": 0, "right": w, "top": 0.12 * h, "bottom": 0.75 * h}
    out += [("in the middle", c["name"]) for c in v["own"] if c["name"] not in ("a11y-open", "menu-open") and over(c, middle)]
    boxes = [(c["name"], c) for c in v["own"]] + [("sheet", v["sheet"])] * bool(v["sheet"])
    written = [("name of " + n["id"], n) for n in v["names"]] + [("sign " + str(n["id"]), n) for n in v["signs"]]
    if v["sheet"]:                            # the accessibility button and the menu's may lie behind a sheet that covers the window
        boxes = [one for one in boxes if one[0] == "sheet" or not over(one[1], v["sheet"])]
    out += [("over one another", a, b) for i, (a, one) in enumerate(boxes) for b, two in boxes[i + 1:] if over(one, two)]
    if names:
        everything = boxes + written
        out += [("written over", a, b) for i, (a, one) in enumerate(everything) for b, two in everything[max(i + 1, len(boxes)):] if over(one, two)]
        depth = {p["id"]: p["face"]["depth"] for p in v["people"]}
        out += [("name over a face", n["id"], p["id"]) for n in v["names"] for p in v["people"] if not n["mark"] and not v["above"] and p["face"]["depth"] > 0.5 and p["id"] != n["id"] and p["face"]["depth"] < depth[n["id"]] and over(n, p["face"], 2)]
    out += [("outside", c["name"]) for c in v["own"] if c["left"] < -1 or c["right"] > w + 1 or c["top"] < -1 or c["bottom"] > h + 1]
    for name in ("a11y-open", "menu-open"):
        box = next((c for c in v["own"] if c["name"] == name), None)
        if box is None or box["right"] - box["left"] < 43.5 or box["bottom"] - box["top"] < 43.5:
            out.append(("missing or small", name))
    seen = lambda p: p["face"]["depth"] > 0.6 and 0 < (p["face"]["left"] + p["face"]["right"]) / 2 < w and 0 < p["face"]["top"] and p["face"]["bottom"] < h and not (v["sheet"] and over(p["face"], v["sheet"]))
    if names and not v["above"]:
        ahead = next((p for p in v["people"] if p["ahead"]), None)
        if ahead is None and any(seen(p) for p in v["people"]):
            out.append(("nobody is ahead",))
        if ahead and seen(ahead):
            out += [("on the person ahead", c["name"], part) for c in v["own"] for part in ("face", "chest") if over(c, ahead[part])]
            if not any(n["id"] == ahead["id"] and not n["mark"] for n in v["names"]):
                out.append(("the person ahead has no name", ahead["id"]))
        said = {n["id"] for n in v["names"]}
        out += [("late or stuck and nothing says so", p["id"]) for p in v["people"] if (p["late"] or p["stuck"]) and seen(p) and p["id"] not in said]
    if v["sideways"] > 0:
        out.append(("wider than the window", v["sideways"]))
    return out


def looked_at(steps, viewport, data=None, names=True, **env):
    with Office(**(data or crowd(36, 3))) as office:
        result = office.run([{"goto": "/office"}, *steps], viewport=viewport, TOUCH="1", **env)
    assert clean(result) == [] and result["failed"] == []
    found = [one for one in result["probes"] if isinstance(one, dict)]
    assert found
    return {n: faults_ for n, one in enumerate(found) if (faults_ := wrong(one, names))}, found, result["probes"]


AT_A_DESK = {"probe": "(() => { location.hash = '#a-one-0'; })()", "wait": 1500}
STATES = [{"probe": VIEW}, {"probe": "(() => { const b = document.querySelector('[data-view=\"in\"]'); if (b && b.checkVisibility()) { b.click(); b.click(); } })()", "wait": 700}, {"probe": VIEW},          # from above, zoomed in
          ENTER, {"probe": VIEW}, AT_A_DESK, {"probe": VIEW}, {"press": "Escape", "wait": 500}, {"probe": VIEW},                 # at the entrance; a card open; at that desk
          {"probe": "(() => { const f = window.__office.figures().filter((one) => one.at === 'break')[0]; if (f) { window.__office.put(f.x - 1, f.z + 4, 0); } })()", "wait": 400}, {"probe": VIEW},          # in the coffee corner
          {"probe": "(() => { document.querySelector('#ceo-go').click(); })()", "wait": 1600}, {"press": "Escape", "wait": 500}, {"probe": VIEW}, {"probe": TWICE}]


@pytest.mark.parametrize("people, late", [(10, 0), (36, 10), (60, 3)])
@pytest.mark.parametrize("how", ["stick", "tap"])
@pytest.mark.parametrize("viewport", WINDOWS)
def test_every_window_in_every_state(look, viewport, how, people, late):
    if os.environ.get("ENGINE") == "webkit":
        pytest.skip("this sweep runs in one engine; the windows of phones in both are below")
    faults_, _, probes = looked_at((BY_STICK if how == "stick" else []) + STATES, viewport, crowd(people, late))
    assert faults_ == {} and probes[-1] == [True, True]


@pytest.mark.parametrize("text", [100, 200])
@pytest.mark.parametrize("viewport", LOW_ONES)
def test_a_phone_held_sideways_in_both_languages_and_with_large_text(lang, viewport, text):
    faults_, _, _ = looked_at([keep('{"text": %d}' % text), *BY_STICK, {"probe": VIEW}, ENTER, {"probe": VIEW}, AT_A_DESK, {"press": "Escape", "wait": 500}, {"probe": VIEW}], viewport)
    assert faults_ == {}


@pytest.mark.parametrize("choice", ['{"contrast": "dark", "text": 150}', '{"spacing": true}', '{"contrast": "light", "spacing": true, "text": 200, "links": true, "font": true}'])
@pytest.mark.parametrize("viewport", ["750x295", "320x568", "768x1024"])
def test_with_a_contrast_set_and_with_spacing(lang, viewport, choice):
    faults_, _, _ = looked_at([keep(choice), *BY_STICK, ENTER, {"probe": VIEW}], viewport, names=False)
    assert faults_ == {}


# ---- the menu ----

def test_everything_is_two_presses_away(lang, look):
    """From the picture: Menu, then the thing itself. The quick button is one."""
    where = "[window.__office.visitor().above, window.__office.visitor().inCeoRoom, (document.querySelector('dialog[open]') || {}).id || '', location.pathname]"
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"touchEl": "#quick", "wait": 1300}, {"probe": where}, {"touchEl": "#menu-open"}, {"probe": where}, {"touchEl": "#view-toggle", "wait": 1300}, {"probe": where}, {"touchEl": "#menu-open"}, {"touchEl": "#ceo-go", "wait": 1500}, {"probe": where}, {"press": "Escape"},
                             {"touchEl": "#menu-open"}, {"touchEl": "#everyone"}, {"probe": where}, {"press": "Escape", "wait": 300}, {"probe": "document.activeElement.id"}, {"touchEl": "#menu-open"}, {"touchEl": "#menu-a11y"}, {"probe": where}, {"press": "Escape", "wait": 300}, {"probe": "document.activeElement.id"},
                             {"touchEl": "#menu-open"}, {"touchEl": "#nav-list", "wait": 1000}, {"probe": "location.pathname"}], TOUCH="1")
    entered, menu, back, ceo, everyone, focus, a11y, focus2, page = result["probes"]
    assert entered == [False, False, "", "/office"] and menu[2] == "menu" and back == [True, False, "", "/office"]
    assert ceo[:2] == [False, True] and ceo[2] == ("" if look else "panel") and everyone[2] == "panel" and focus == "menu-open"
    assert a11y[2] == "a11y" and focus2 == "a11y-open" and page == "/" and clean(result) == []


def test_the_language_is_changed_in_the_menu(lang):
    other = "he" if lang == "en" else "en"
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"touchEl": "#menu-open"}, {"touchEl": f'#menu .lang__option[lang="{other}"]', "wait": 1500}, {"probe": "[document.documentElement.lang, location.pathname, document.querySelector('#menu').open]"}], TOUCH="1")
    assert result["probes"] == [[other, "/office", False]]


def test_the_order_of_tab(lang):
    with Office() as office:
        result = office.run([{"goto": "/office"}] + [step for _ in range(5) for step in ({"press": "Tab"}, {"probe": "[document.activeElement.id || document.activeElement.className, document.activeElement.getBoundingClientRect().width >= 44]"})])
    assert [name.split()[-1] for name, _ in result["probes"]] == ["a11y-open", "to-list", "menu-open", "quick", "scene"] and all(large for _, large in result["probes"])


def test_the_menu_has_the_number_of_the_notices_and_their_words(lang):
    with Office() as office:
        office.source.mode = "demo"
        result = office.run([{"goto": "/office"}, {"probe": "[document.querySelector('#menu-open').getAttribute('aria-label'), document.querySelector('.menu__count').textContent, document.querySelector('#alert').checkVisibility()]"}, {"touchEl": "#menu-open"}, {"probe": "[...document.querySelectorAll('#banners .banner')].filter((b) => b.checkVisibility()).map((b) => b.dataset.banner)"}], TOUCH="1")
    assert result["probes"] == [[say("menu_one"), "1", False], ["demo"]]


@pytest.mark.parametrize("viewport, where", [("390x844", "box"), ("568x320", "menu"), ("320x200", "menu")])
def test_an_alert_is_said_on_the_picture_and_makes_nothing_smaller(lang, viewport, where):
    state = "[window.__office.view().step, window.__office.view().alert, document.querySelector('#menu-open').getAttribute('aria-label'), document.querySelector('.menu__count').textContent, document.querySelector('#alert').getAttribute('aria-label')]"
    with Office() as office:
        before, after, view = office.run([*[{"goto": "/office"}], *BY_STICK, ENTER, {"probe": state}, {"control": "500"}, {"waitPoll": True}, {"wait": 400}, {"probe": state}, {"probe": VIEW}], viewport=viewport, TOUCH="1")["probes"][-3:]
    words = say("banner_offline").split(":")[0]
    assert before[1] == "" and after[:2] == [before[0], where] and wrong(view) == []
    assert (after[4] == words) if where == "box" else (after[2] == say("menu_alert").replace("{alert}", words) and after[3] == "!")


# ---- the joysticks ----

def test_a_joystick_is_seen_through_until_it_is_touched(look):
    middle = "(() => { const c = document.querySelector('#stick'), at = c.getContext('2d').getImageData(Math.round(c.width * 0.25), Math.round(c.height * 0.5), 1, 1).data; return at[3]; })()"
    ring = "(() => { const c = document.querySelector('#stick'), row = c.getContext('2d').getImageData(0, Math.round(c.height / 2), Math.round(c.width * 0.12), 1).data, out = []; for (let i = 0; i < row.length; i += 4) { if (row[i + 3] > 200) { out.push(row[i] + row[i + 1] + row[i + 2]); } } return [Math.min(...out), Math.max(...out)]; })()"
    with Office() as office:
        result = office.run([{"goto": "/office"}, *BY_STICK, ENTER, {"probe": middle}, {"probe": ring}, {"probe": "(() => { const p = document.querySelector('#stick'), r = p.getBoundingClientRect(); p.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 5, isPrimary: true, bubbles: true, cancelable: true, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 })); })()"},
                             {"probe": middle}, {"probe": "(() => { document.querySelector('#stick').dispatchEvent(new PointerEvent('pointerup', { pointerId: 5, isPrimary: true, bubbles: true })); })()"}, {"probe": middle}, {"wait": 500}, {"probe": middle},
                             {"probe": "(() => { window.officeA11y.choose('still', true); })()", "wait": 200}, {"probe": middle}], TOUCH="1")
    rest, (dark, light), held, leaving, after, steady = [one for one in result["probes"] if one is not None]
    assert rest == 0 and held > 200 and leaving > 200 and after == 0 and 100 <= steady <= 160
    assert dark < 120 and light > 700                                             # light beside dark, so it is seen on any floor


def test_from_above_the_buttons_take_the_place_of_the_looking_joystick(look):
    with Office() as office:
        result = office.run([{"goto": "/office"}, *BY_STICK, {"probe": VIEW}, ENTER, {"probe": VIEW}], TOUCH="1")
    above, eye = [{c["name"] for c in one["own"]} for one in result["probes"] if one]
    assert {"stick", "in", "out"} <= above and "look-stick" not in above and {"stick", "look-stick"} <= eye and not {"in", "left"} & eye


# ---- pages for the checker ----

@pytest.mark.parametrize("viewport", ["390x844", "750x295", "1280x800"])
def test_no_fault_for_the_accessibility_checker(lang, look, viewport):
    steps = [{"goto": "/office", "axe": "from above"}, {"click": "#menu-open", "axe": "menu"}, {"press": "Escape"}, {"click": "#quick", "wait": 1300, "axe": "eye level"}, *BY_STICK, {"click": "#quick", "wait": 1300, "axe": "joysticks"}]
    with Office(**board()) as office:
        assert faults(office.run(steps, viewport=viewport)) == {}


def test_without_3d_the_menu_still_leads_everywhere_else(lang):
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#menu-open"}, {"probe": "[...document.querySelectorAll('#menu button, #menu a')].filter((e) => e.checkVisibility()).map((e) => e.id || e.className)"}, {"probe": "document.querySelector('#quick').checkVisibility()"}], NOWEBGL="1")
    shown, quick = result["probes"]
    assert "nav-list" in shown and "menu-a11y" in shown and "view-toggle" not in shown and "ceo-go" not in shown and quick is False
