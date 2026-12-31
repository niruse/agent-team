"""A clear view of the office (docs/office-spec.md, section 22), on the real page: what the controls cover, that nothing lies on
anything else, and that everything can be reached. In both engines."""
import json
from datetime import datetime, timezone

import pytest

from app import sources
from tests import test_office_browser as office_tests
from tests.conftest import agent_file, task_file, quiet_demo
from tests.test_axe_browser import board, faults, keep, lang  # noqa: F401  (`lang`: the page's language, a fixture)
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_office_browser import (  # noqa: F401  (these run once more here, with one menu instead of the rows)
    Office, clean, near, say, whole_team, _spoken,
    test_journey_1_arriving_shows_the_whole_office_from_above, test_journey_2_looking_around_from_above, test_journey_4_walking_to_a_desk_round_whatever_is_in_the_way,
    test_journey_5_opening_a_figures_card_and_closing_it, test_journey_6_going_to_the_ceo_room_and_back, test_journey_7_the_list_of_everyone_in_the_ceo_room,
    test_journey_8_a_card_from_the_list_and_back_to_the_room, test_journey_10_back_to_the_list_page,
    test_the_scene_draws_and_everyone_is_where_the_data_says, test_a_state_change_makes_a_figure_walk_and_arrive, test_an_agent_that_goes_off_walks_out_and_is_removed,
    test_from_above_a_finger_moves_the_plan_like_a_map_and_two_fingers_zoom, test_the_scene_comes_back_after_the_3d_context_is_lost,
    test_f3_a_sheet_that_opens_again_does_not_say_old_news,
)
from tests.test_a11y_browser import (  # noqa: F401
    REAL_FINGER, reached,
    test_another_tab_follows_and_bad_or_blocked_storage_harms_nothing, test_stop_motion_means_no_frame_in_between, test_the_size_buttons_stop_at_the_ends_and_stay_under_the_finger,
)

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")

LOW_ONES = ["852x295", "750x295", "667x331", "844x390", "568x320"]
WINDOWS = LOW_ONES + ["320x568", "390x664", "390x844", "430x834", "768x1024", "1280x295", "1280x800", "320x200"]
BUDGET = {"low": 0.12, "narrow": 0.16, "wide": 0.10}               # written here again: the test does not ask the rule what is right
# What the page's test handle says, beside what the page's own elements say: every thing that can be pressed on the picture.
VIEW = """(() => { const own = [...document.querySelectorAll('button, a[href], input, summary, .pad canvas')].filter((e) => !e.closest('dialog, .to-list, .noscript, #no-3d') && e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden')
    .map((e) => { const r = e.getBoundingClientRect(); return { name: e.id || e.dataset.view || e.className, left: r.left, right: r.right, top: r.top, bottom: r.bottom }; }), sheet = document.querySelector('dialog[open]:not([data-beside])'), box = sheet && sheet.getBoundingClientRect();
  return { ...window.__office.view(), own, text: window.officeA11y.holds().text, width: innerWidth, height: innerHeight, sheet: box && { left: box.left, right: box.right, top: box.top, bottom: box.bottom }, sideways: document.documentElement.scrollWidth - innerWidth }; })()"""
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
    if not v["sheet"] and not v["hidden"] and abs(share - v["share"]) > 0.006:
        out.append(("the rule counts another share", round(share, 3), round(v["share"], 3)))
    middle = {"left": 0.2 * w, "right": 0.8 * w, "top": 0.22 * h, "bottom": h} if kind == "low" else {"left": 0, "right": w, "top": 0.12 * h, "bottom": 0.75 * h}
    moved = [{"walk": "stick", "look": "look-stick"}[name] for name in v["display"]["place"].get("upright" if h > w else "sideways", {})]       # the visitor put it there (22.4)
    out += [("in the middle", c["name"]) for c in v["own"] if c["name"] not in ("a11y-open", "menu-open", *moved) and over(c, middle)]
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
    text = v["text"] / 100                    # a sign stands at its place or a step beside it: no towers, nothing beside the plan, and at eye level none that a wall cuts
    out += [("a sign far from its place", s["id"], round(s["place"]["y"] - s["bottom"])) for s in v["signs"] if not (-36 * text if v["above"] else -2) <= s["place"]["y"] - s["bottom"] <= 36 * text]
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
        shut = {"probe": "(() => { if (!localStorage.getItem('office-display')) { localStorage.setItem('office-display', JSON.stringify({ beside: false })); } })()"}       # (the menu beside the picture has a test of its own)
        result = office.run([{"goto": "/office"}, shut, {"goto": "/office"}, *steps], viewport=viewport, TOUCH="1", **env)
    assert clean(result) == [] and result["failed"] == []
    found = [one for one in result["probes"] if isinstance(one, dict)]
    assert found
    return {n: faults_ for n, one in enumerate(found) if (faults_ := wrong(one, names))}, found, result["probes"]


AT_A_DESK = {"probe": "(() => { location.hash = '#a-one-0'; })()", "wait": 1500}
STATES = [{"probe": VIEW}, {"probe": "(() => { const b = document.querySelector('[data-view=\"in\"]'); if (b && b.checkVisibility()) { b.click(); b.click(); } })()", "wait": 700}, {"probe": VIEW},          # from above, zoomed in
          ENTER, {"probe": VIEW}, AT_A_DESK, {"probe": VIEW}, {"press": "Escape", "wait": 500}, {"probe": VIEW},                 # at the entrance; a card open; at that desk
          {"probe": "(() => { const f = window.__office.figures().filter((one) => one.at === 'break')[0]; if (f) { window.__office.put(f.x - 1, f.z + 4, 0); } })()", "wait": 400}, {"probe": VIEW},          # in the coffee corner
          {"probe": "(() => { document.querySelector('#ceo-go').click(); })()", "wait": 1600}, {"press": "Escape", "wait": 500}, {"probe": VIEW}, {"probe": TWICE}]


# Every window in every state; and of the look, the way of moving and how many people there are, every pair at least once.
MIXES = [("today", "stick", 36, 10), ("new", "tap", 36, 10), ("today", "tap", 10, 0), ("new", "stick", 10, 0), ("new", "stick", 60, 3), ("today", "tap", 60, 3)]


@pytest.mark.parametrize("viewport, mix", [(one, mix) for n, one in enumerate(WINDOWS) for mix in MIXES[n % 2::2]], ids=lambda value: value if isinstance(value, str) else "-".join(map(str, value)))
def test_every_window_in_every_state(monkeypatch, viewport, mix):
    look_, how, people, late = mix
    monkeypatch.setitem(office_tests.LOOK, "new", look_ == "new")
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


menus_by_hand = pytest.mark.parametrize("name, viewport, choice", [(name, *window) for name in ("menu", "a11y") for window in (("320x200", "{}"), ("320x200", '{"text": 200}'), ("320x568", '{"text": 200}'))])


def menu_by_hand(name, viewport, choice, by):
    """Not by focus, which scrolls also what nobody can scroll by hand."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, {"click": f"#{'menu-open' if name == 'menu' else 'a11y-open'}", "wait": 800}, {"unreached": {"within": f"#{name}", "want": "button, a, input", "by": by}}],
                            viewport=viewport, TOUCH="1" if by == "finger" else "")
    assert reached(result["probes"][-1], 8), result["probes"][-1]


@menus_by_hand
def test_everything_in_a_menu_is_reached_by_wheel(name, viewport, choice):
    menu_by_hand(name, viewport, choice, "wheel")


@REAL_FINGER
@menus_by_hand
def test_everything_in_a_menu_is_reached_by_finger(name, viewport, choice):
    menu_by_hand(name, viewport, choice, "finger")


@pytest.mark.parametrize("sticks", [False, True], ids=["tap", "joysticks"])
def test_at_400_percent_zooming_and_turning_stand_in_the_menu(lang, sticks):
    """There is no room for their buttons on the picture then, and dragging must not be the only way (WCAG 2.5.7)."""
    group = """[document.querySelector('#menu-turn').checkVisibility(), document.querySelector('#view-buttons').checkVisibility(), [...document.querySelectorAll('#menu-turn button')].filter((b) => b.checkVisibility()).map((b) => [b.dataset.turn, b.textContent, b.getAttribute('aria-disabled')]), ((l, r) => l.checkVisibility() && l.getBoundingClientRect().left > r.getBoundingClientRect().left)(document.querySelector('[data-turn="left"]'), document.querySelector('[data-turn="right"]'))]"""
    at = "[window.__office.visitor().y, window.__office.visitor().yaw]"
    with Office() as office:
        result = office.run([{"goto": "/office"}, *(BY_STICK if sticks else []), {"touchEl": "#menu-open"}, {"probe": group}, {"probe": at}, {"touchEl": '[data-turn="in"]', "wait": 500}, {"probe": at}, {"probe": group}, {"press": "Escape", "wait": 300},
                             ENTER, {"probe": at}, {"touchEl": "#menu-open"}, {"probe": group}, {"touchEl": '[data-turn="left"]', "wait": 500}, {"probe": at}, {"size": [390, 664]}, {"wait": 500}, {"probe": group}], viewport="320x200", TOUCH="1")
    whole, before, closer, zoomed, there, eye, turned, larger = [one for one in result["probes"] if one is not None]
    assert [one[3] for one in (zoomed, eye)] == [False, False]                      # "left" is not at the right of "right", in Hebrew either
    assert whole[:3] == [True, False, [["in", say("view_closer"), "false"], ["out", say("view_further"), "true"]]] and closer[0] < before[0] - 1
    assert {way for way, *_ in zoomed[2]} == {"in", "out", "left", "right", "up", "down"}
    assert [(way, words) for way, words, _ in eye[2]] == [("left", say("view_turn_left")), ("right", say("view_turn_right")), ("up", say("view_look_up")), ("down", say("view_look_down"))]
    assert 0.4 < turned[1] - there[1] < 0.7 and larger[0] is False and clean(result) == []


@pytest.mark.parametrize("sticks", [False, True], ids=["tap", "joysticks"])
@pytest.mark.parametrize("viewport", ["844x340", "390x664"])
def test_many_stuck_people_have_no_tag_on_another(look, viewport, sticks):
    """On a crowded board at 844x340 their tags covered one another (accessibility review)."""
    data = crowd(40, 4)
    for n, one in enumerate(data["agents"]):
        if n >= 4 and n % 5 < 3:
            fields = json.loads(one["description"]); fields["state"] = "blocked"; one["description"] = json.dumps(fields, ensure_ascii=False)
    faults_, found, _ = looked_at((BY_STICK if sticks else []) + STATES[:5], viewport, data)
    assert faults_ == {} and len(found) == 3 and all(sum(p["stuck"] for p in one["people"]) >= 10 for one in found[:1])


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
        result = office.run([{"goto": "/office"}, {"probe": "[document.querySelector('#menu-open').getAttribute('aria-label'), document.querySelector('.menu__count').textContent, document.querySelector('#alert').checkVisibility()]"}, {"touchEl": "#menu-open"}, {"probe": "document.querySelector('#notices-open').textContent"}, {"touchEl": "#notices-open"}, {"probe": "[...document.querySelectorAll('#banners .banner')].filter((b) => b.checkVisibility()).map((b) => b.dataset.banner)"}], TOUCH="1")
    assert result["probes"] == [[say("menu_one"), "1", False], say("notices_one"), ["demo"]]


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


# ---- what a visitor sets himself ----

PLACES = "Object.fromEntries(window.__office.view().controls.map((c) => [c.name, [Math.round(c.left), Math.round(c.right - c.left)]]))"
KEPT = "JSON.parse(localStorage.getItem('office-display') || '{}')"


def choose(**settings):
    return [{"touchEl": f'#menu input[name="{name}"][value="{value}"]'} for name, value in settings.items()]


def test_journey_making_it_mine(lang, look):
    """The menu, the left hand, small joysticks, few names; still so after a reload; and back."""
    with Office(**crowd(36)) as office:
        result = office.run([{"goto": "/office"}, *BY_STICK, ENTER, {"probe": PLACES}, {"touchEl": "#menu-open"}, *choose(hand="left", size="small", strength="full", names="few"), {"probe": KEPT}, {"touchEl": "#menu [data-close]"}, {"probe": PLACES},
                             {"goto": "/office"}, ENTER, {"probe": PLACES}, {"probe": "window.__office.view().names.length"}, {"probe": "[...document.querySelectorAll('#menu input:checked')].map((i) => i.value)"},
                             {"touchEl": "#menu-open"}, {"touchEl": "#display-reset"}, {"probe": KEPT}, {"probe": "[...document.querySelectorAll('#menu input:checked')].map((i) => i.value)"}, {"wait": 200}, {"probe": "document.querySelector('#menu .sheet__live').textContent"}], TOUCH="1")
    before, kept, after, again, names, chosen, cleared, first, said = [one for one in result["probes"] if one is not None]
    assert before["walk"][0] < before["look"][0] and before["walk"][1] == 124                       # walking on the left, until somebody says otherwise
    assert after["walk"][0] > after["look"][0] and after["walk"][1] == after["look"][1] == 96 and again == after
    assert {name: kept[name] for name in ("hand", "size", "strength", "names")} == {"hand": "left", "size": "small", "strength": "full", "names": "few"} and 1 <= names <= 3
    assert chosen == ["stick", "left", "small", "full", "few"] and first == ["tap", "right", "medium", "outline", "auto"] and cleared["hand"] == "right" and clean(result) == []
    with Office() as office:                              # and the direction of dragging, which stands in the same group of the menu
        turned = "[document.querySelector('#drag-invert').checked, localStorage.getItem('office-drag'), window.__office.stats().invert]"
        assert office.run([{"goto": "/office"}, {"touchEl": "#drag-invert"}, {"probe": turned}, {"touchEl": "#display-reset"}, {"probe": turned}], TOUCH="1")["probes"] == [[True, "invert", True], [False, None, False]]
    assert said == say("display_was_reset")                                        # not "all options": the accessibility choices stay


@pytest.mark.parametrize("how", ["stick", "tap"])
def test_the_left_hand_moves_what_moves_the_visitor_and_nothing_else(lang, how):
    with Office() as office:
        result = office.run([{"goto": "/office"}, *(BY_STICK if how == "stick" else []), ENTER, {"probe": PLACES}, {"touchEl": "#menu-open"}, *choose(hand="left"), {"touchEl": "#menu [data-close]"}, {"probe": PLACES}, {"probe": VIEW}], TOUCH="1")
    before, after, view = [one for one in result["probes"] if one is not None]
    moved = {name for name in before if before[name] != after[name]}
    assert moved == {name for name in before if name in ("walk", "look") or name.startswith("view-")} and moved and wrong(view) == []


@pytest.mark.parametrize("size, hand, viewport", [("small", "left", "852x295"), ("large", "right", "852x295"), ("large", "left", "568x320"), ("large", "left", "390x664"), ("small", "right", "320x568"), ("large", "right", "1280x800"), ("large", "left", "1280x295")])
@pytest.mark.parametrize("text", [100, 150, 200])
def test_the_budget_holds_for_every_size_and_hand(look, size, hand, viewport, text):
    kept = {"probe": f"(() => {{ localStorage.setItem('office-display', JSON.stringify({{ size: '{size}', hand: '{hand}', beside: false }})); }})()"}
    faults_, found, _ = looked_at([kept, keep('{"text": %d}' % text), *BY_STICK, {"probe": VIEW}, ENTER, {"probe": VIEW}], viewport)
    assert faults_ == {} and all(one["display"]["size"] == size and one["display"]["hand"] == hand for one in found)


@pytest.mark.parametrize("names", ["all", "few", "trouble"])
@pytest.mark.parametrize("viewport", ["390x844", "852x295", "1280x800"])
def test_the_setting_of_the_names(names, viewport):
    kept = {"probe": f"(() => {{ localStorage.setItem('office-display', JSON.stringify({{ names: '{names}', beside: false }})); }})()"}
    faults_, found, _ = looked_at([ENTER, {"probe": VIEW}, kept, {"goto": "/office"}, ENTER, {"probe": VIEW}], viewport, crowd(36, 3))
    auto, chosen = found
    named = [{n["id"] for n in one["names"] if not n["mark"]} for one in found]
    assert faults_ == {}
    if names == "all":
        assert len(named[1]) >= len(named[0])
    if names == "few":
        assert 1 <= len(named[1]) <= max(1, len(named[0]))
    if names == "trouble":
        assert named[1] <= {p["id"] for p in chosen["people"] if p["ahead"] or p["late"] or p["stuck"]}


@pytest.mark.parametrize("back", ["press", "key"])
def test_journey_a_clean_picture(lang, look, back):
    """Hide everything, look round, one press or any key: all is back, and the menu has not opened."""
    with Office(**crowd(36)) as office:
        result = office.run([{"goto": "/office"}, *BY_STICK, ENTER, {"probe": VIEW}, {"touchEl": "#menu-open"}, {"touchEl": "#hide-all"}, {"probe": VIEW}, {"probe": "[document.querySelector('#menu-open').getAttribute('aria-label'), document.activeElement.id, window.__office.visitor().yaw]"},
                             {"touchDrag": [300, 400, -150, 0]}, {"probe": "window.__office.visitor().yaw"}, {"touchEl": "#menu-open"} if back == "press" else {"press": "Enter"}, {"wait": 500}, {"probe": VIEW}, {"probe": "[(document.querySelector('dialog[open]') || {}).id || '', localStorage.getItem('office-display') || '']"},
                             {"touchEl": "#menu-open"}, {"touchEl": "#hide-all"}, {"goto": "/office"}, {"probe": VIEW}], TOUCH="1")
    before, bare, (name, focus, yaw), turned, after, (sheet, kept), reloaded = [one for one in result["probes"] if one is not None]
    assert [c["name"] for c in bare["own"]] == ["menu-open"] and bare["names"] == bare["signs"] == [] and name == say("show_controls") and focus == "menu-open"
    assert abs(turned - yaw) > 0.3                                                 # dragging went on
    assert {c["name"] for c in after["own"]} == {c["name"] for c in before["own"]} and after["names"] and sheet == "" and "hidden" not in kept
    assert len(reloaded["own"]) >= 4 and wrong(after) == [] and clean(result) == []


def test_an_alert_shows_also_when_everything_is_hidden():
    with Office() as office:
        view = office.run([{"goto": "/office"}, {"touchEl": "#menu-open"}, {"touchEl": "#hide-all"}, {"control": "500"}, {"waitPoll": True}, {"wait": 400}, {"probe": VIEW}], TOUCH="1")["probes"][-1]
    assert [c["name"] for c in view["own"]] == ["menu-open", "alert"]


# ---- walking ----

def push(ms: int, name: str) -> dict:
    """Hold the walking joystick forward for so long, and look at the quick button while it is held."""
    return {"probe": f"""(async () => {{ const pad = document.querySelector('#stick'), r = pad.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, quick = document.querySelector('#quick'), seen = [];
      const send = (type, dy) => pad.dispatchEvent(new PointerEvent(type, {{ pointerId: 7, isPrimary: true, bubbles: true, cancelable: true, clientX: x, clientY: y + dy }}));
      const wait = (t) => new Promise((done) => setTimeout(done, t)), look = () => Number(getComputedStyle(quick).opacity);
      send('pointerdown', 0); send('pointermove', -30); await wait(200); seen.push(look()); await wait({ms}); seen.push(look());
      {name}
      send('pointerup', 0); await wait(450); seen.push(look()); return seen; }})()"""}


def test_journey_walking_with_a_clear_view(look):
    """Sideways with joysticks: the quick button steps back while the visitor walks and is there again when they stop; and it is a button all the while."""
    top = "document.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: 400, clientY: 10 })); await wait(300); seen.push(look()); await wait(900); seen.push(look());"
    with Office() as office:
        result = office.run([{"goto": "/office"}, *BY_STICK, {"probe": "(() => { document.querySelector('#scene').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); })()"}, ENTER, push(900, ""), push(900, top),
                             {"press": "Shift"}, {"probe": "(() => { document.querySelector('#quick').focus(); })()"}, push(900, ""), {"touchEl": "#quick", "wait": 1300}, {"probe": "window.__office.visitor().above"}], viewport="852x295", TOUCH="1")
    walked, touched, focused, above = [one for one in result["probes"] if one is not None]
    assert walked == [1, 0, 1]
    assert touched[:2] == [1, 0] and touched[2:4] == [1, 1] and touched[-1] == 1          # a touch at the top brings it back, until the next walk
    assert focused == [1, 1, 1] and above is True


@pytest.mark.parametrize("choice", ['{"still": true}', '{"contrast": "dark"}', '{"text": 130}'])
def test_nothing_steps_back_for_whoever_needs_a_steady_picture(choice):
    with Office() as office:
        seen = [one for one in office.run([{"goto": "/office"}, keep(choice), *BY_STICK, ENTER, push(900, "")], viewport="852x295", TOUCH="1")["probes"] if one is not None][0]
    assert seen == [1, 1, 1]


def test_whoever_comes_for_the_first_time_is_told_how_to_walk_until_the_first_walk(lang, look):
    told = "[document.querySelector('#walk-hint').checkVisibility(), document.querySelector('#walk-hint').textContent]"
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"probe": told}, {"touchEl": "#quick", "wait": 1300}, {"probe": told}, {"probe": VIEW}, {"touchEl": "#quick", "wait": 1300}, {"touchEl": "#quick", "wait": 1300}, {"probe": told}, {"touchFloor": [15, 19], "wait": 1500}, {"probe": told},
                             {"goto": "/office"}, {"touchEl": "#quick", "wait": 1300}, {"probe": told}], TOUCH="1")
    above, first, view, again, walked, later = result["probes"]
    assert [above[0], first[0], again[0], walked[0], later[0]] == [False, True, True, False, False] and first[1] == say("walk_hint") and wrong(view) == []


def test_opening_the_menu_is_an_answer_too_and_joysticks_need_no_hint():
    told = "document.querySelector('#walk-hint').checkVisibility()"
    with Office() as office:
        assert office.run([{"goto": "/office"}, {"touchEl": "#quick", "wait": 1300}, {"touchEl": "#menu-open"}, {"press": "Escape", "wait": 300}, {"probe": told}], TOUCH="1")["probes"] == [False]
        assert office.run([{"goto": "/office"}, *BY_STICK, {"touchEl": "#quick", "wait": 1300}, {"probe": told}], TOUCH="1")["probes"][-1] is False


# ---- the menu beside the picture ----

BESIDE = "(() => { const box = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.right, r.width]; }, m = document.querySelector('#menu'); return { open: m.open, modal: m.matches(':modal'), menu: box('#menu'), stage: box('#stage'), scene: box('#scene'), focus: document.activeElement.id || document.activeElement.tagName, expanded: document.querySelector('#menu-open').getAttribute('aria-expanded') }; })()"


def test_in_a_wide_window_the_menu_stands_beside_the_picture_and_the_choice_is_kept(lang, look):
    # (today's look opens the list in the CEO room, and Escape closes that. The new one opens nothing, the focus is still in the menu, and there Escape closes the menu: test_escape_closes_the_menu_beside_the_picture_too)
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"probe": BESIDE}, {"probe": VIEW}, {"click": "#ceo-go", "wait": 1500}, *([] if look else [{"press": "Escape", "wait": 400}]), {"probe": BESIDE}, {"click": "#menu [data-fold]", "wait": 500}, {"probe": BESIDE}, {"probe": VIEW}, {"goto": "/office"}, {"probe": BESIDE},
                             {"click": "#menu-open", "wait": 500}, {"probe": BESIDE}, {"size": [1000, 800]}, {"wait": 400}, {"probe": BESIDE}, {"size": [1280, 800]}, {"wait": 400}, {"probe": BESIDE}], viewport="1280x800")
    first, view, used, closed, bare, reloaded, again, narrow, wide = result["probes"]
    menu, stage = ([980, 1280, 300], [0, 980, 980]) if lang == "en" else ([0, 300, 300], [300, 1280, 980])
    for one in (first, used, again, wide):
        assert one["open"] and not one["modal"] and one["menu"] == menu and one["stage"] == one["scene"] == stage and one["expanded"] == "true"
    assert first["focus"] == "BODY" and again["focus"] == "menu-h" and closed["focus"] == "menu-open"
    for one in (closed, reloaded, narrow):
        assert not one["open"] and one["stage"][2] == one["scene"][2] and one["stage"][0] == 0
    assert narrow["expanded"] is None and closed["expanded"] == "false"
    left, width = view["area"]["left"], view["area"]["width"]
    inside = [{**c, "left": c["left"] - left, "right": c["right"] - left} for c in view["own"]]
    assert covered(inside, width, 800) <= 0.10 and all(0 <= c["left"] and c["right"] <= width for c in inside) and wrong(bare) == [] and clean(result) == []


# ---- the two journeys whose first version knows the question on the picture ----

def test_journey_3_entering_at_eye_level_and_looking_around(lang, look):
    s = office_tests.journey([{"goto": "/office"}, {"touchEl": "#quick", "wait": 1300, "snap": "in"}, {"touchDrag": [300, 400, -200, 0], "snap": "left"}, {"touchDrag": [100, 400, 200, 40], "snap": "right"}, {"touchEl": "#quick", "wait": 1300, "snap": "up"}])
    turn, v = office_tests.turn, s["in"]["visitor"]
    assert not v["above"] and abs(v["z"] - 23) < 0.05 and s["in"]["move"] == "tap" and s["in"]["ask"] is False and s["in"]["viewButton"] == say("office_view_over")
    assert abs(turn(s["in"], s["left"]) - 0.873) < 0.06 and abs(turn(s["left"], s["right"]) + 0.873) < 0.06 and s["up"]["visitor"]["above"]


def test_journey_9_changing_how_to_move_and_using_both_joysticks(lang, look):
    s = office_tests.journey([{"goto": "/office"}, {"touchEl": "#quick", "wait": 1300}, {"touchEl": 'input[name="move"][value="stick"]'}, {"touchEl": "#drag-invert", "snap": "set"}, {"touchEl": "#menu [data-close]", "snap": "sticks"},
                              {"dragEl": ["#look-stick", -40, 0, 500], "snap": "looked"}, {"dragEl": ["#stick", 0, -40, 700], "snap": "walked"}, {"touchEl": 'input[name="move"][value="tap"]'}, {"touchEl": "#menu [data-close]", "snap": "tap"}])
    assert s["set"]["settings"] and s["set"]["move"] == "stick" and s["set"]["dragInvert"] is True and s["sticks"]["stick"] and s["sticks"]["lookStick"] and not s["sticks"]["settings"]
    before, after = s["looked"]["visitor"], s["walked"]["visitor"]
    assert 0.5 < office_tests.turn(s["sticks"], s["looked"]) < 1.7
    assert (before["x"] - after["x"]) ** 2 + (before["z"] - after["z"]) ** 2 > 1.4 and not s["tap"]["stick"] and s["tap"]["move"] == "tap"


# ---- the phone review of the release before (2026-12-30) ----

def full_demo():
    """The demo board with everybody on it, on a quiet day: the break corner is as full as it gets."""
    files = quiet_demo(datetime.now(timezone.utc), office_tests.SPOKEN["lang"])
    return {"agents": files["agents"], "tasks": files["tasks"]}


# For each person: how near to the line of sight somebody else stands who is nearer to the visitor.
IN_FRONT = """(async () => { const pause = (ms) => new Promise((done) => setTimeout(done, ms)), out = [], card = document.querySelector('#card');
  for (const { id } of window.__office.figures()) { location.hash = '#a-' + id; for (let i = 0; i < 100 && !(card.open && card.dataset.id === id); i++) { await pause(20); } await pause(60);
    const v = window.__office.visitor(), all = window.__office.figures(), who = all.find((f) => f.id === id), dx = who.x - v.x, dz = who.z - v.z, long = dx * dx + dz * dz;
    const nearest = Math.min(9, ...all.filter((f) => f.id !== id).map((f) => { const along = ((f.x - v.x) * dx + (f.z - v.z) * dz) / long; return along > 0 && along < 1 ? Math.hypot(v.x + along * dx - f.x, v.z + along * dz - f.z) : 9; }));
    out.push([id, nearest, Math.sqrt(long), Math.abs(Math.sin(v.yaw - Math.atan2(v.x - who.x, v.z - who.z)))]); card.close(); await pause(60); }
  return { all: out }; })()"""


def test_p1_nobody_stands_in_front_of_whoever_is_visited(look):
    with Office(**full_demo()) as office:
        everybody = office.run([{"goto": "/office"}, {"wait": 500}, {"probe": IN_FRONT}], viewport="396x690", TOUCH="1", REDUCED="1")["probes"][-1]["all"]
    assert len(everybody) >= 30 and all(aside < 0.01 for *_, aside in everybody)       # (the visitor did go to each of them, and looks at them)
    assert [one for one in everybody if one[1] < 0.3 or one[2] < 0.95] == []            # a body is 0.28 m to each side


@pytest.mark.parametrize("viewport", ["396x690", "750x295"])
def test_p1_after_the_card_is_closed_the_middle_of_the_picture_is_still_that_person(lang, look, viewport):
    """Somebody else stood right in front, and a tap on the middle opened their card."""
    with Office(**full_demo()) as office:
        middle = [int(n) // 2 for n in viewport.split("x")]
        s = office.run([{"goto": "/office#a-network-specialist"}, {"wait": 1200, "snap": "card"}, {"press": "Escape", "wait": 600}, {"touch": middle, "wait": 700, "snap": "again"}], viewport=viewport, TOUCH="1")["snaps"]
    assert s["card"]["card"]["id"] == "network-specialist" and s["again"]["card"] and s["again"]["card"]["id"] == "network-specialist"


@pytest.mark.parametrize("clear", [True, False], ids=["menu", "rows"])
def test_p2_no_name_is_drawn_without_a_place_after_the_text_grows(look, clear):
    """New tags stood at the corner of the plan until the next frame, and there was none until a reload."""
    with Office(**whole_team(), feature_clear_view=clear) as office:
        result = office.run([{"goto": "/office"}] + [step for size in (150, 200, 115) for step in ({"probe": f"(() => {{ window.officeA11y.choose('text', {size}); return new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => done(window.__office.stray())))); }})()"}, {"wait": 300}, {"probe": "window.__office.stray()"})], viewport="396x690", TOUCH="1")
    assert result["probes"] == [[]] * 6


@pytest.mark.parametrize("choice", ['{"text": 200}', '{"text": 200, "spacing": true}'])
@pytest.mark.parametrize("sheet", ["panel", "menu", "a11y", "card"])
def test_p4_the_title_of_a_sheet_covers_none_of_its_buttons(lang, sheet, choice):
    press = {"panel": {"touchEl": "#everyone"}, "menu": {"touchEl": "#menu-open"}, "a11y": {"touchEl": "#a11y-open"}, "card": {"probe": "(() => { location.hash = '#a-accessibility-and-privacy'; })()", "wait": 1200}}[sheet]
    parts = "(() => { const s = document.querySelector('dialog[open]'), box = (e) => { const r = e.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }; }, h = s.querySelector('h2'), range = document.createRange(); range.selectNodeContents(h); return [[...range.getClientRects()].map((r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom })), [...s.querySelectorAll('.sheet__head button')].filter((b) => b.checkVisibility()).map(box), s.scrollWidth - s.clientWidth]; })()"
    with Office(**whole_team()) as office:
        title, buttons, sideways = [one for one in office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, press, {"probe": parts}], viewport="320x568", TOUCH="1")["probes"] if one][-1]
    assert title and buttons and sideways <= 0 and [(a, b) for a in title for b in buttons if over(a, b)] == []
    assert all(0 <= one["left"] and one["right"] <= 320 for one in title + buttons)


def test_sideways_from_above_the_plan_fills_the_picture(look):
    """In the new look it took under a third of the width, turned, with room for rows of buttons that are not there."""
    with Office(**whole_team()) as office:
        corners = office.run([{"goto": "/office"}, {"wait": 500}, {"probe": "window.__office.planCorners()"}], viewport="852x295", TOUCH="1")["probes"][-1]
    xs, ys = [one["x"] for one in corners], [one["y"] for one in corners]
    assert (max(xs) - min(xs)) / 2 >= (0.6 if look else 0.45) and (max(ys) - min(ys)) / 2 >= 0.7 and max(map(abs, xs + ys)) <= 1


@pytest.mark.parametrize("name", ["menu", "a11y", "panel", "card"])
@pytest.mark.parametrize("viewport, choice", [("750x295", "{}"), ("750x295", '{"text": 200, "spacing": true}'), ("1280x800", '{"text": 150, "spacing": true}'), ("1280x800", '{"text": 200, "spacing": true}'), ("320x568", '{"text": 200, "spacing": true}')])
def test_close_stays_in_reach_however_far_a_sheet_is_scrolled(lang, name, viewport, choice):
    """With large text the head of a sheet scrolled away, and "Close" with it."""
    press = {"panel": {"touchEl": "#everyone"}, "menu": {"touchEl": "#menu-open"}, "a11y": {"touchEl": "#a11y-open"}, "card": {"probe": "(() => { location.hash = '#a-accessibility-and-privacy'; })()", "wait": 1200}}[name]
    seen = """(async () => { const s = document.querySelector('dialog[open]:not([data-beside])'); if (!s) { return null; } const out = [], b = s.querySelector('[data-close]');
      for (const part of [0, 0.5, 1]) { s.scrollTop = part * (s.scrollHeight - s.clientHeight); await new Promise((done) => setTimeout(done, 120)); const r = b.getBoundingClientRect(), at = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
        out.push([r.top >= -1 && r.bottom <= innerHeight + 1 && r.left >= -1 && r.right <= innerWidth + 1 && b.contains(at), 'loose' in s.dataset]); } return { out, sideways: s.scrollWidth - s.clientWidth }; })()"""
    with Office(**whole_team()) as office:
        result = office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, press, {"probe": seen}], viewport=viewport, TOUCH="1")
    if viewport == "1280x800" and name == "menu":
        return                                             # (there it stands beside the picture, and the arrow in its head closes it)
    found = result["probes"][-1]
    assert [one[0] for one in found["out"]] == [True] * 3 and len({one[1] for one in found["out"]}) == 1 and found["sideways"] <= 0, found


def test_the_hint_how_to_walk_does_not_lie_on_the_person_of_a_card(look):
    """Seen on a picture at 200%: straight to a person by the address, and the hint covered the face and the name."""
    look_ = "(() => ({ hint: getComputedStyle(document.querySelector('#walk-hint')).visibility, there: !document.querySelector('#walk-hint').hidden }))()"
    with Office(**whole_team()) as office:
        carded, view, closed = office.run([{"goto": "/office"}, keep('{"text": 200, "spacing": true}'), {"goto": "/office"}, {"probe": "(() => { location.hash = '#a-backend-developer'; })()", "wait": 1500}, {"probe": look_}, {"probe": VIEW}, {"press": "Escape", "wait": 400}, {"probe": look_}], viewport="320x568", TOUCH="1")["probes"][-3:]
    ahead = next(one for one in view["people"] if one["ahead"])
    assert carded == {"hint": "hidden", "there": True} and closed == {"hint": "visible", "there": True}
    assert any(one["id"] == "backend-developer" and not one["mark"] for one in view["names"]) and not over(ahead["face"], view["sheet"])


def test_a_change_of_language_leaves_the_visitor_where_they_stand():
    where = "(({ x, z, yaw, above }) => [x, z, yaw, above])(window.__office.visitor())"
    press = {"probe": "(() => { document.querySelector('.lang__option[lang=\"he\"]').click(); })()", "wait": 2500}
    with Office() as office:
        before, _, after, _, again = office.run([{"goto": "/office"}, ENTER, {"probe": "(() => { window.__office.put(12, 14, 1); })()", "wait": 300}, {"probe": where}, press, {"probe": where}, {"probe": "sessionStorage.length"}, {"goto": "/office"}, {"probe": where}], TOUCH="1")["probes"][2:]
    assert before[:3] == after[:3] and after[3] is False and again[3] is True


@pytest.mark.parametrize("viewport", ["390x664", "390x844", "320x568"])
@pytest.mark.parametrize("sticks", [True, False], ids=["joysticks", "tap"])
def test_upright_from_above_no_control_lies_on_anybody(look, viewport, sticks):
    """The buttons, and then the joystick, lay on the people in the coffee corner (usability review, L3)."""
    with Office(**whole_team()) as office:
        seen = office.run([{"goto": "/office"}, *(BY_STICK if sticks else []), {"wait": 500}, {"probe": VIEW}, {"probe": "window.__office.planCorners()"}], viewport=viewport, TOUCH="1")["probes"]
    view, corners = seen[-2:]
    assert view["people"] and [(c["name"], p["id"]) for c in view["own"] for p in view["people"] if over(c, p["face"]) or over(c, p["chest"])] == []
    assert max(abs(one["x"]) for one in corners) <= 1 and (max(one["x"] for one in corners) - min(one["x"] for one in corners)) / 2 >= 0.8       # and the plan still fills the width (0.85 on the smallest phone with joysticks, 0.97 elsewhere)


def test_the_hint_how_to_walk_does_not_lie_on_the_ceos_wall(look):
    with Office(**whole_team()) as office:
        there, outside = office.run([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 1400}, {"press": "Escape", "wait": 700}, {"probe": "[window.__office.visitor().inCeoRoom, document.querySelector('#walk-hint').hidden]"}, {"probe": "(() => { window.__office.put(15, 20, 0); })()", "wait": 400},
                                     {"probe": "document.querySelector('#walk-hint').hidden"}], viewport="750x295", TOUCH="1")["probes"][::2]
    assert there == [True, True] and outside is False


def test_no_name_is_cut_by_the_menu_once_it_is_open(look):
    """Seen on a picture: the names stayed where they were until something else moved."""
    with Office(**whole_team()) as office:
        shown = office.run([{"goto": "/office"}, *BY_STICK, ENTER, {"probe": "document.querySelector('#menu-open').click()", "wait": 500}, {"probe": VIEW}], viewport="852x295", TOUCH="1")["probes"][-1]
    assert shown["sheet"] and shown["names"] and [one["id"] for one in shown["names"] + shown["signs"] if over(one, shown["sheet"])] == []


def test_p5_joysticks_without_room_are_said_where_they_are_chosen(lang):
    told = "[document.querySelector('#no-stick-room').checkVisibility(), document.querySelector('#no-stick-room').textContent]"
    with Office() as office:
        low = office.run([{"goto": "/office"}, {"touchEl": "#menu-open"}, {"probe": told}, {"touchEl": '#menu input[name="move"][value="stick"]'}, {"probe": told}, {"wait": 300}, {"probe": "document.querySelector('#menu .sheet__live').textContent"}, {"size": [390, 664]}, {"wait": 400}, {"probe": told}], viewport="320x200", TOUCH="1")["probes"]
    assert low[0][0] is False and low[1] == [True, say("stick_no_room")] and say("stick_no_room").rstrip(".") in low[2] and low[3][0] is False


# ---- the usability review of the new look (2026-12-30) ----

NEEDY = """(() => { const o = window.__office, v = o.view(); return { ...v, hits: v.people.filter((p) => p.late || p.stuck).map((p) => { const at = o.screen(p.id), on = document.elementFromPoint(at.x, at.y); return [p.id, on && on.id === 'scene' ? o.under(at.x, at.y) : 'a control']; }) }; })()"""


@pytest.mark.parametrize("viewport", ["360x740", "390x664", "390x844", "320x568", "750x295", "844x390", "1280x800"])
@pytest.mark.parametrize("many", [False, True], ids=["the demo", "a crowd"])
def test_m1_whoever_is_late_or_stuck_is_seen_and_tapped_from_above(look, viewport, many):
    """A neighbour's tag lay on two of six of them, and a tap on the figure opened the neighbour's card."""
    with Office(**(crowd(36, 8) if many else full_demo())) as office:
        seen = office.run([{"goto": "/office", "waitStill": True}, {"wait": 1100}, {"probe": NEEDY}], viewport=viewport, TOUCH="1")["probes"][-1]
    assert len(seen["hits"]) >= (10 if many else 2) and [one for one in seen["hits"] if one[0] != one[1]] == []
    covered_ = [(n["id"], p["id"]) for p in seen["people"] if p["late"] or p["stuck"] for n in seen["names"] if n["id"] != p["id"] and (over(n, p["face"]) or over(n, p["chest"]))]
    assert covered_ == []


@pytest.mark.parametrize("viewport", ["360x740", "390x664", "320x568", "750x295", "1280x800"])
def test_a_tap_on_a_figure_from_above_is_that_person_seated_or_standing(look, viewport):
    """At 360 px wide a tap on somebody seated walked to the desk: a sign lay there (DevOps, 2026-12-30). Everybody, but for whom
    somebody else's tag or figure is seen in the same place."""
    probe = """(() => { const o = window.__office, v = o.view(), all = o.figures().filter((f) => f.text).map((f) => ({ id: f.id, sits: f.sitting, ...o.screen(f.id) }));
      return all.map((one) => { const on = document.elementFromPoint(one.x, one.y); return { id: one.id, sits: one.sits, got: o.under(one.x, one.y), beside: o.under(one.x + 5, one.y + 3), hid: !(on && on.id === 'scene') || v.names.some((n) => n.id !== one.id && n.left < one.x + 6 && n.right > one.x - 6 && n.top < one.y + 4 && n.bottom > one.y - 4) || all.some((two) => two.id !== one.id && Math.hypot(two.x - one.x, two.y - one.y) < 16) }; }); })()"""
    with Office(**whole_team()) as office:
        result = office.run([{"goto": "/office", "waitStill": True}, {"wait": 1100}, {"probe": probe}], viewport=viewport, TOUCH="1")
        everybody = result["probes"][-1]
        seen = [one for one in everybody if not one["hid"]]
        assert [one for one in seen if one["got"] != one["id"] or one["beside"] != one["id"]] == []
        seated = next(one["id"] for one in seen if one["sits"])
        card = office.run([{"goto": "/office", "waitStill": True}, {"wait": 1100}, {"touchFigure": seated, "snap": "card"}], viewport=viewport, TOUCH="1")["snaps"]["card"]
    assert sum(one["sits"] for one in seen) >= 3 and card["card"]["id"] == seated and card["visitor"]["above"]


@pytest.mark.parametrize("viewport", ["390x664", "750x295", "1280x800"])
def test_a_tag_far_from_somebody_late_or_stuck_has_a_line_to_them(viewport):
    with Office(**crowd(36, 10)) as office:
        seen = office.run([{"goto": "/office", "waitStill": True}, {"wait": 1100}, {"probe": VIEW}], viewport=viewport, TOUCH="1")["probes"][-1]
    people_ = {p["id"]: p for p in seen["people"] if p["late"] or p["stuck"]}
    tags = [n for n in seen["names"] if n["id"] in people_ and not n["mark"] and not n["full"]]
    far = lambda n: max(0, people_[n["id"]]["face"]["top"] - n["bottom"], n["top"] - people_[n["id"]]["face"]["bottom"])
    assert tags and [n["id"] for n in tags if far(n) > 1.6 * (n["bottom"] - n["top"]) and not n["lead"]] == []
    assert [n["id"] for n in tags if far(n) < 0.3 * (n["bottom"] - n["top"]) and n["left"] < people_[n["id"]]["face"]["right"] and n["right"] > people_[n["id"]]["face"]["left"] and n["lead"]] == []
    assert not any(n["lead"] for n in seen["names"] if n["id"] not in people_)


@pytest.mark.parametrize("letters", ["", "DejaVu Sans"], ids=["these letters", "wide letters"])
def test_m2_in_a_low_window_the_list_shows_two_people_whole_at_once(lang, look, letters):
    """Head, two rows of filters and the foot left room for one."""
    boxes = "(() => { const box = (e) => { const r = e.getBoundingClientRect(); return [r.top, r.bottom, r.width]; }; return { rows: [...document.querySelectorAll('#panel .row')].slice(0, 2).map(box), foot: box(document.querySelector('#panel .sheet__rest'))[0], show: [...document.querySelectorAll('.show label')].map(box) }; })()"
    with Office(**whole_team()) as office:
        seen = office.run([{"goto": "/office"}, {"touchEl": "#everyone"}, {"probe": boxes}], viewport="750x295", TOUCH="1", LETTERS=letters)["probes"][-1]
    assert len(seen["rows"]) == 2 and seen["rows"][1][1] <= seen["foot"] + 2, seen
    assert all(bottom - top >= 44 for top, bottom, _ in seen["rows"])
    assert not look or (len(seen["show"]) == 4 and len({round(top) for top, _, _ in seen["show"]}) == 1 and all(bottom - top >= 43.5 and wide >= 43.5 for top, bottom, wide in seen["show"]))


def test_m3_the_menu_opens_on_its_actions_and_the_notices_are_one_line(lang):
    """Sideways with two notices all its actions were under the edge."""
    seen = """(() => { const box = (e) => { const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom }; }, menu = document.querySelector('#menu'), shown = [...menu.querySelectorAll('.banner')].filter((b) => b.checkVisibility());
      return { line: document.querySelector('#notices-open').textContent, open: document.querySelector('#notices-open').getAttribute('aria-expanded'), first: ['#view-toggle', '#ceo-go'].map((s) => box(document.querySelector(s))), foot: box(menu.querySelector('.sheet__rest')).top, shown: shown.map((b) => [b.dataset.banner, b.dataset.alert || '', getComputedStyle(b, '::before').content, b.innerText.trim()]) }; })()"""
    team = whole_team()
    team["agents"] = team["agents"] + [office_tests.UNREADABLE, office_tests.FAULTY]
    with Office(**team) as office:
        two, opened, alert, pressed = [one for one in office.run([{"goto": "/office"}, {"touchEl": "#menu-open"}, {"probe": seen}, {"touchEl": "#notices-open"}, {"probe": seen}, {"press": "Escape", "wait": 300}, {"control": "500"}, {"waitPoll": True}, {"wait": 400},
                                                                  {"touchEl": "#menu-open"}, {"probe": seen}, {"press": "Escape", "wait": 300}, {"touchEl": "#alert"}, {"probe": seen}], viewport="750x295", TOUCH="1")["probes"] if one]
    count = say("notices_count")
    assert two["line"] == count.replace("{n}", "2") and two["open"] == "false" and two["shown"] == []
    assert opened["open"] == "true" and {one[0] for one in opened["shown"]} == {"problems", "faults"} and all(len(one[3]) > 10 for one in opened["shown"])
    words = say("banner_offline").split(":")[0]
    assert alert["line"] == count.replace("{n}", "3") and [one[:2] for one in alert["shown"]] == [["offline", words]] and words in alert["shown"][0][2]
    for one in (two, alert):                                                       # and the first row of actions is whole above the foot
        assert all(box["bottom"] <= one["foot"] + 1 for box in one["first"]), one
    assert pressed["open"] == "true" and len(pressed["shown"]) == 3                 # whoever pressed the alert came to read it


WORD = """(() => { const b = document.querySelector('#quick'), w = b.querySelector('.hud__word'), r = w.getBoundingClientRect(), box = b.getBoundingClientRect(); return { word: w.checkVisibility() ? w.textContent : '', inside: r.width === 0 || (r.left >= box.left && r.right <= box.right && r.top >= box.top - 1 && r.bottom <= box.bottom + 1), high: box.height, right: Math.max(box.right - innerWidth, -box.left) }; })()"""


@pytest.mark.parametrize("viewport, choice", [("390x664", "{}"), ("430x834", "{}"), ("320x568", "{}"), ("320x568", '{"text": 200}'), ("390x664", '{"text": 200, "spacing": true}')])
@pytest.mark.parametrize("sticks", [False, True], ids=["tap", "joysticks"])
def test_m4_on_an_upright_phone_the_quick_button_has_its_word(lang, viewport, choice, sticks):
    """Its sign alone was taken for "sign in"."""
    with Office(**whole_team()) as office:
        above, view, inside = [one for one in office.run([{"goto": "/office"}, keep(choice), {"goto": "/office"}, *(BY_STICK if sticks else []), {"probe": WORD}, {"probe": VIEW}, {"touchEl": "#quick", "wait": 1300}, {"probe": WORD}], viewport=viewport, TOUCH="1")["probes"] if one]
    for one, key in ((above, "office_view_walk"), (inside, "office_view_over")):
        assert one["word"] == say(key) and one["inside"] and one["right"] <= 0 and one["high"] <= 66, one
    assert wrong(view) == []


def test_m4_sideways_the_word_is_there_until_the_button_was_pressed_once(lang):
    with Office(**whole_team()) as office:
        first, view, pressed, later, reset = [one for one in office.run([{"goto": "/office"}, {"probe": WORD}, {"probe": VIEW}, {"touchEl": "#quick", "wait": 1300}, {"probe": WORD}, {"goto": "/office"}, {"probe": WORD}, {"touchEl": "#menu-open"}, {"touchEl": "#display-reset"}, {"touchEl": "#menu [data-close]"}, {"probe": WORD}],
                                                                        viewport="750x295", TOUCH="1")["probes"] if one]
    assert first["word"] == say("office_view_walk") and first["inside"] and wrong(view) == [] and pressed["word"] == later["word"] == reset["word"] == ""


def test_escape_closes_the_menu_beside_the_picture_too():
    state = "[document.querySelector('#menu').open, document.activeElement.id]"
    with Office() as office:
        seen = office.run([{"goto": "/office"}, {"press": "Escape"}, {"probe": state}, {"focus": "#menu-open"}, {"press": "Enter", "wait": 400}, {"probe": state}, {"press": "Enter", "wait": 400}, {"probe": state}, {"press": ["Tab", "Tab"]}, {"press": "Escape", "wait": 300}, {"probe": state}], viewport="1280x800")["probes"]
    assert seen[0][0] is True and seen[1] == [False, "menu-open"] and seen[2] == [True, "menu-h"] and seen[3] == [False, "menu-open"]       # (from the scene Escape does nothing to it)


@pytest.mark.parametrize("viewport", ["390x664", "320x568", "750x295", "1280x800"])
def test_from_above_a_sign_stands_over_its_own_room_or_waits(lang, look, viewport):
    """The coffee corner's stood beside other departments' desks."""
    with Office(**whole_team()) as office:
        signs = office.run([{"goto": "/office", "waitStill": True}, {"wait": 1100}, {"probe": VIEW}], viewport=viewport, TOUCH="1")["probes"][-1]["signs"]
    assert len(signs) >= 5
    for one in signs:
        if one["area"]:
            xs, ys, x, y = [p[0] for p in one["area"]], [p[1] for p in one["area"]], (one["left"] + one["right"]) / 2, (one["top"] + one["bottom"]) / 2
            assert min(xs) - 1 <= x <= max(xs) + 1 and min(ys) - 1 <= y <= max(ys) + 1, one
    assert not look or all(one["area"] for one in signs)


@pytest.mark.parametrize("viewport, menu", [("1280x800", "open"), ("1280x800", "closed"), ("1024x768", "closed"), ("750x295", "closed"), ("568x320", "closed")])
def test_the_whole_plan_stands_straight_uses_the_room_and_lies_under_no_button(look, viewport, menu):
    """It stood crooked with wide margins, and sideways the greyed "−" lay on its corner."""
    kept = {"probe": f"(() => {{ localStorage.setItem('office-display', JSON.stringify({{ beside: {str(menu == 'open').lower()} }})); }})()"}
    with Office(**whole_team()) as office:
        view, corners, mode = office.run([{"goto": "/office"}, kept, {"goto": "/office", "waitStill": True}, {"wait": 1100}, {"probe": VIEW}, {"probe": "window.__office.planCorners()"}, {"probe": "window.__office.viewMode()"}], viewport=viewport, TOUCH="1")["probes"][-3:]
    w, h, left = view["area"]["width"], view["area"]["height"], view["area"]["left"]
    back, front = corners[:2], corners[2:]
    assert mode == "whole" and abs(back[0]["y"] - back[1]["y"]) < 0.01 and abs(front[0]["y"] - front[1]["y"]) < 0.01
    ends = sorted(left + (one["x"] + 1) / 2 * w for one in front)
    assert ends[0] >= left - 1 and ends[1] <= left + w + 1 and (ends[1] - ends[0]) / w >= (0.85 if h >= 460 else 0.55)
    foot = (1 - front[0]["y"]) / 2 * h
    assert [c["name"] for c in view["own"] if c["name"] not in ("a11y-open", "menu-open", "quick") and c["top"] < foot - 1 and c["left"] < ends[1] - 1 and c["right"] > ends[0] + 1] == []


def test_the_words_of_whoever_is_visited_can_be_read_and_a_long_sentence_is_cut(lang, look):
    long = {"en": "Writing the tests of the order form, checking that every field is kept on the way back, and asking the designer about the long names in the list", "he": "כותבת את הבדיקות של טופס ההזמנה, בודקת שכל השדות נשמרים גם כשחוזרים אחורה, ושואלת את העיצוב על השמות הארוכים שברשימה"}[lang]
    data = {"agents": [agent_file(name="writer", role="A person", dept="Yard", state="working", task=None, doing=long, updated=iso(-60))], "tasks": []}
    with Office(**data) as office:
        seen = [one for one in office.run([{"goto": "/office"}, {"probe": "(() => { location.hash = '#a-writer'; })()", "wait": 1500}, {"probe": VIEW}, {"press": "Escape", "wait": 500}, {"probe": VIEW}], viewport="390x664", TOUCH="1")["probes"] if one]
    for one in seen:
        name = next(n for n in one["names"] if n["id"] == "writer")
        assert name["full"] and name["letters"] >= 12.5 and name["left"] >= 0 and name["right"] <= 390, name
    assert seen[1]["people"] and wrong(seen[1]) == []


# ---- pages for the checker ----

@pytest.mark.parametrize("viewport", ["390x844", "750x295", "1280x800"])
def test_no_fault_for_the_accessibility_checker(lang, look, viewport):
    steps = [{"goto": "/office", "axe": "from above"}, {"click": "#menu-open", "axe": "menu"}, {"press": "Escape"}, {"click": "#quick", "wait": 1300, "axe": "eye level"}, *BY_STICK, {"click": "#quick", "wait": 1300, "axe": "joysticks"}]
    with Office(**board()) as office:
        assert faults(office.run(steps, viewport=viewport)) == {}


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_without_3d_the_menu_still_leads_everywhere_else(lang, viewport):
    with Office() as office:
        result = office.run([{"goto": "/office"}, *([{"click": "#menu-open"}] if viewport == "390x844" else [{"click": "#menu [data-fold]"}, {"click": "#menu-open"}]), {"probe": "[...document.querySelectorAll('#menu button, #menu a')].filter((e) => e.checkVisibility()).map((e) => e.id || e.className)"}, {"probe": "document.querySelector('#quick').checkVisibility()"}], viewport=viewport, NOWEBGL="1")
    shown, quick = result["probes"]
    assert "nav-list" in shown and "menu-a11y" in shown and "view-toggle" not in shown and "ceo-go" not in shown and quick is False


# ---- the joysticks: at the bottom to start with, and where the visitor puts them (22.4) ----

STICKS = """(() => { const at = (q) => { const e = document.querySelector(q), r = e && e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden' ? e.getBoundingClientRect() : null; return r && r.width ? { left: r.left, right: r.right, top: r.top, bottom: r.bottom } : null; };
  const bar = document.querySelector('.placing__bar'), stage = at('#stage');
  return { walk: at('#stick'), look: at('#look-stick'), wide: stage.right, high: innerHeight, bar: at('.placing__bar'), open: document.querySelector('#placing').open, handles: [at('[data-stick="walk"]'), at('[data-stick="look"]')], says: document.querySelector('#placing .sheet__live').textContent,
    buttons: [...bar.querySelectorAll('button')].map((b) => { const r = b.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }; }), kept: (JSON.parse(localStorage.getItem('office-display') || '{}').place) || {}, focus: document.activeElement.id || document.activeElement.dataset.place || document.activeElement.dataset.stick || '' }; })()"""
FOUR = ["390x664", "390x844", "750x295", "844x390"]
MOVING = [{"touchEl": "#place-sticks", "wait": 400}]


def placed(*steps, viewport="390x664", choice=None, enter=True, **env):
    with Office() as office:
        result = office.run([{"goto": "/office"}, *([keep(choice)] if choice else []), *BY_STICK, *([ENTER] if enter else []), *steps], viewport=viewport, TOUCH="1", **env)
    assert clean(result) == [] and result["failed"] == []
    return [one for one in result["probes"] if one is not None]


def at_the_foot(box, high):
    return abs(high - box["bottom"] - 8) <= 1


def carry(name, dx, dy, **more):
    """One joystick carried by hand; the step looks while it is still held."""
    return {"pull": {"on": f'[data-stick="{name}"]', "y": 40, "by": dy, "across": dx, "ms": 200, "mouse": True, "probe": STICKS, **more}}


@pytest.mark.parametrize("hand", ["right", "left"])
@pytest.mark.parametrize("viewport", FOUR)
def test_the_joysticks_stand_at_the_bottom_in_the_corners(look, viewport, hand):
    """As a first visitor finds them: chosen in the menu, with the demo's notices, at eye level and from above."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"touchEl": '#move-setting input[value="stick"]'}, {"touchEl": f'input[name="hand"][value="{hand}"]'}, {"touchEl": "#menu [data-close]", "wait": 300}, {"probe": STICKS}, ENTER, {"probe": STICKS}], viewport=viewport, TOUCH="1")
    above, inside = result["probes"][0], result["probes"][-1]
    assert clean(result) == [] and at_the_foot(above["walk"], above["high"]) and at_the_foot(inside["walk"], inside["high"]) and at_the_foot(inside["look"], inside["high"])
    first, second = (inside["walk"], inside["look"]) if hand == "right" else (inside["look"], inside["walk"])
    assert abs(first["left"] - 8) <= 1 and abs(inside["wide"] - second["right"] - 8) <= 1 and inside["kept"] == {}


def test_journey_moving_the_joysticks(lang, look):
    """Carried up, still there after a reload; the phone turned: at the foot, for that is another place; turned back: there again; and the reset brings the corners back."""
    held, let_go, done, reloaded, sideways, back, reset = placed(*MOVING, carry("walk", 60, -200, after=STICKS), {"touchEl": '[data-place="done"]', "wait": 300}, {"probe": STICKS}, {"goto": "/office"}, ENTER, {"probe": STICKS}, {"size": [844, 390]}, {"wait": 500}, {"probe": STICKS},
                                                                 {"size": [390, 664]}, {"wait": 500}, {"probe": STICKS}, {"touchEl": "#display-reset"}, {"touchEl": '#move-setting input[value="stick"]'}, {"touchEl": "#menu [data-close]", "wait": 300}, {"probe": STICKS})
    assert held["open"] and abs(held["high"] - held["walk"]["bottom"] - 208) <= 2 and abs(held["walk"]["left"] - 68) <= 2 and at_the_foot(held["look"], 664)
    assert near(held["handles"][0]["top"], held["walk"]["top"], 1) and not done["open"] and done["focus"] == "menu-open"
    for one in (done, reloaded, back):
        assert near(one["walk"]["top"], let_go["walk"]["top"], 2) and near(one["walk"]["left"], let_go["walk"]["left"], 2)
    assert at_the_foot(sideways["walk"], 390) and list(back["kept"]) == ["upright"]
    assert at_the_foot(reset["walk"], 664) and abs(reset["walk"]["left"] - 8) <= 1 and reset["kept"] == {}


@REAL_FINGER
def test_the_joysticks_are_carried_by_a_real_finger():
    held, let_go = placed(*MOVING, carry("look", -40, -150, mouse=False, rest=150, after=STICKS))
    assert abs(held["high"] - held["look"]["bottom"] - 158) <= 2 and near(let_go["look"]["top"], held["look"]["top"], 1) and let_go["kept"]["upright"].keys() == {"look"}


@pytest.mark.parametrize("viewport", FOUR)
def test_without_a_drag_by_the_buttons_by_a_tap_and_by_keys(lang, viewport):
    width, height = map(int, viewport.split("x"))
    first, up, down, foot, tapped, keys, closed = placed(*MOVING, {"probe": STICKS}, {"touchEl": '[data-place="higher"]'}, {"touchEl": '[data-place="higher"]'}, {"probe": STICKS}, {"touchEl": '[data-place="lower"]'}, {"probe": STICKS}, {"touchEl": '[data-place="bottom"]'}, {"probe": STICKS},
                                                         {"touch": [width * 0.35, height * 0.7]}, {"probe": STICKS}, {"focus": '[data-stick="look"]'}, {"press": ["ArrowUp", "ArrowUp", "ArrowLeft"]}, {"probe": STICKS}, {"press": "Escape", "wait": 300}, {"probe": STICKS}, viewport=viewport)
    assert first["focus"] == "placing-h" and first["walk"]["top"] - up["walk"]["top"] > 25 and near(up["walk"]["top"], up["look"]["top"], 1) and up["says"].strip()
    assert up["walk"]["top"] < down["walk"]["top"] < first["walk"]["top"] and near(foot["walk"]["top"], first["walk"]["top"], 1) and foot["kept"] == {}
    middle = [(tapped["walk"]["left"] + tapped["walk"]["right"]) / 2, (tapped["walk"]["top"] + tapped["walk"]["bottom"]) / 2]
    assert abs(middle[0] - width * 0.35) <= 2 and abs(middle[1] - height * 0.7) <= 40 and at_the_foot(tapped["look"], height)       # (in a low window half a joystick above the edge)
    assert near(tapped["look"]["top"] - keys["look"]["top"], 32, 1) and near(tapped["look"]["left"] - keys["look"]["left"], 16, 1)
    assert not closed["open"] and near(closed["look"]["top"], keys["look"]["top"], 1) and closed["focus"] == "menu-open"


def test_an_arrow_key_says_the_value_that_changed(lang):
    """Up says how high, a side says how far from the left: one short line, each number worked out here from where the joystick stands."""
    up, side = placed(*MOVING, {"focus": '[data-stick="look"]'}, {"press": ["ArrowUp", "ArrowUp"]}, {"probe": STICKS}, {"press": ["ArrowLeft", "ArrowLeft", "ArrowLeft"]}, {"probe": STICKS})
    for one, name in ((up, "place_height"), (side, "place_side")):
        box = one["look"]
        size = box["right"] - box["left"]
        share = (one["high"] - 8 - box["bottom"]) / (one["high"] - 16 - size) if name == "place_height" else (box["left"] - 8) / (one["wide"] - 16 - size)
        assert one["says"] == say(name).replace("{n}", str(round(share * 100))), name
    assert side["says"] != up["says"]


def test_outside_that_mode_no_tap_and_no_drag_moves_them():
    box = "#stick"
    before, _, after = placed({"probe": STICKS}, {"touchEl": box}, {"pull": {"on": box, "y": 40, "by": -120, "ms": 200, "rest": 200, "mouse": True, "probe": STICKS}}, {"probe": STICKS})
    assert before["walk"] == after["walk"] and before["look"] == after["look"] and after["kept"] == {}


@pytest.mark.parametrize("viewport, choice", [("390x664", "{}"), ("750x295", "{}"), ("320x568", '{"text": 200, "spacing": true}'), ("1280x800", "{}")])
def test_a_joystick_carried_onto_something_stands_beside_it(viewport, choice):
    """Onto the menu's corner, over the other joystick and out of the window: always whole, inside, and on nothing."""
    width, height = map(int, viewport.split("x"))
    found = placed(*MOVING, carry("walk", 20, -height), carry("walk", width - 200, height), carry("look", width, height), {"probe": STICKS}, {"touchEl": '[data-place="done"]', "wait": 300}, *([{"click": "#menu [data-fold]", "wait": 500}] if width >= 1200 else []), {"probe": VIEW}, viewport=viewport, choice=choice)
    for one in found[:-1]:
        for box in (one["walk"], one["look"]):
            assert box["left"] >= 7 and box["right"] <= one["wide"] - 7 and box["top"] >= 7 and box["bottom"] <= height - 7 and not over(box, one["bar"])
        assert not over(one["walk"], one["look"]) and all(b["left"] >= 0 and b["right"] <= one["wide"] and b["bottom"] <= one["bar"]["bottom"] and b["bottom"] - b["top"] >= 43.5 for b in one["buttons"])
    assert wrong(found[-1], names=choice == "{}") == []


@pytest.mark.parametrize("size", [[320, 568], [844, 340], [430, 834], [390, 664]])
def test_a_kept_place_fits_every_window_and_tags_go_round_it(look, size):
    """In the middle of the picture, with ten people late: no tag lies under a joystick, and nobody late is without one."""
    place = json.dumps({"place": {turned: {"walk": [0.3, 0.55], "look": [1, 0.6]} for turned in ("upright", "sideways")}})
    with Office(**crowd(36, 10)) as office:
        result = office.run([{"goto": "/office"}, {"probe": f"(() => {{ localStorage.setItem('office-display', {json.dumps(place)}); }})()"}, *BY_STICK, {"probe": VIEW}, ENTER, {"probe": VIEW}], viewport="x".join(map(str, size)), TOUCH="1")
    above, inside = [one for one in result["probes"] if one is not None]
    assert clean(result) == [] and wrong(inside) == [] and inside["display"]["place"]["upright"]["walk"] == [0.3, 0.55]
    assert [one for one in wrong(above) if one[0] != "late or stuck and nothing says so"] == []
    stick = next(c for c in inside["own"] if c["name"] == "stick")
    assert size[1] - stick["bottom"] > 60 or size[1] < 460


def test_the_other_hand_changes_the_places_too():
    place = json.dumps({"place": {"upright": {"walk": [0, 0.5]}}})
    one, other = placed({"probe": f"(() => {{ localStorage.setItem('office-display', {json.dumps(place)}); }})()"}, {"goto": "/office"}, ENTER, {"probe": STICKS}, {"touchEl": 'input[name="hand"][value="left"]'}, {"touchEl": "#menu [data-close]", "wait": 300}, {"probe": STICKS})
    assert near(one["walk"]["top"], other["look"]["top"], 1) and near(one["walk"]["left"], other["look"]["left"], 1) and at_the_foot(other["walk"], 664) and other["kept"] == {"upright": {"look": [0, 0.5]}}


def test_turning_the_phone_while_a_joystick_is_moved():
    """The bar stays, the other place is shown, its buttons know it, and no tag lies under the bar."""
    low = "document.querySelector('[data-place=lower]').getAttribute('aria-disabled')"
    under = "(() => { const bar = document.querySelector('.placing__bar').getBoundingClientRect(); return window.__office.view().names.filter((n) => n.top < bar.bottom - 1).map((n) => n.id); })()"
    up, may, turned, may_not, names = placed(*MOVING, {"touchEl": '[data-place="higher"]'}, {"probe": STICKS}, {"probe": low}, {"size": [844, 390]}, {"wait": 500}, {"probe": STICKS}, {"probe": low}, {"probe": under}, choice='{"text": 150}')
    assert up["open"] and turned["open"] and may == "false" and may_not == "true" and at_the_foot(turned["walk"], 390) and list(turned["kept"]) == ["upright"] and names == []


@pytest.mark.parametrize("viewport", ["390x844", "750x295"])
def test_no_fault_for_the_accessibility_checker_while_the_joysticks_are_moved(lang, viewport):
    with Office() as office:
        result = office.run([{"goto": "/office"}, *BY_STICK, ENTER, *MOVING, {"axe": "moving"}], viewport=viewport, TOUCH="1")
    assert faults(result) == {} and clean(result) == []


# ---- what usability found on 89e2627 ----

@pytest.mark.parametrize("viewport", ["390x664", "750x295", "1280x800"])
def test_n1_the_menu_opens_at_its_top_and_the_message_is_in_sight(viewport):
    """Read to its end, closed, and opened again: by the menu's button, and by "!" once the connection is lost."""
    end = {"probe": "(() => { const m = document.querySelector('#menu'); m.scrollTop = m.scrollHeight; return m.scrollTop; })()"}
    top = {"probe": "(() => { const m = document.querySelector('#menu'), box = m.getBoundingClientRect(), one = [...m.querySelectorAll('.banner[data-alert]')].find((b) => b.checkVisibility()), r = one && one.getBoundingClientRect(); return { open: m.open, at: m.scrollTop, message: r && r.height > 0 ? r.top >= box.top && r.bottom <= box.bottom : null }; })()"}
    shut = {"click": "#menu [data-fold]" if viewport == "1280x800" else "#menu [data-close]", "wait": 400}
    opened = [] if viewport == "1280x800" else [{"click": "#menu-open", "wait": 700}]
    with Office() as office:
        result = office.run([{"goto": "/office"}, *opened, end, shut, {"click": "#menu-open", "wait": 700}, top, end, shut, {"control": "500"}, {"waitPoll": True}, {"wait": 400}, {"click": "#alert", "wait": 700}, top], viewport=viewport)
    read, again, read_again, alert = result["probes"]
    assert read > 30 and read_again > 30 and again["open"] and again["at"] == 0
    assert alert["open"] and alert["at"] == 0 and alert["message"] is True


@pytest.mark.parametrize("viewport", ["375x667", "390x844", "750x295"])
@pytest.mark.parametrize("to", ["he", "en"])
@pytest.mark.parametrize("sticks", [False, True], ids=["tap", "joysticks"])
def test_n2_another_language_before_the_ceos_screen_is_as_on_arrival(monkeypatch, viewport, to, sticks):
    """The same page, the same filter: the visitor stands where somebody stands who arrives in that language."""
    monkeypatch.setitem(office_tests.LOOK, "new", True)
    other = "en" if to == "he" else "he"
    pose = {"probe": "(({ x, z, yaw, pitch }) => [x, z, yaw, pitch])(window.__office.visitor())"}
    late = {"probe": "(() => { const s = window.__office.screen_(), one = s.hits.find((h) => h.kind === 'person'); return { showing: s.showing, id: one.id, left: one.left, right: one.right, top: one.top, bottom: one.bottom, wide: innerWidth, high: innerHeight }; })()"}
    press = {"probe": f"(() => {{ document.querySelector('.lang__option[lang=\"{to}\"]').click(); }})()", "wait": 3000}
    arrive = [{"click": "#ceo-go", "wait": 1500}]
    with Office() as office:
        result = office.run([{"goto": f"/office?lang={to}"}, *(BY_STICK if sticks else []), {"goto": f"/office?lang={to}&show=late"}, *arrive, pose, {"goto": f"/office?lang={other}&show=late"}, *arrive, press, pose, late], viewport=viewport, TOUCH="1")
    arrived, _, changed, card = result["probes"][-4:]
    assert all(near(a, b, 0.02) for a, b in zip(arrived, changed)), (arrived, changed)
    assert card["showing"] == "late" and card["left"] >= 0 and card["right"] <= card["wide"] and card["top"] >= 0 and card["bottom"] <= card["high"]


@pytest.mark.parametrize("viewport", ["667x331", "568x320", "750x295"])
def test_n3_every_arrow_stands_on_its_own_side(lang, viewport):
    with Office() as office:
        seen = [one for one in office.run([{"goto": "/office"}, ENTER, {"probe": VIEW}], viewport=viewport, TOUCH="1")["probes"] if one][-1]
    at = {c["name"]: ((c["left"] + c["right"]) / 2, (c["top"] + c["bottom"]) / 2) for c in seen["own"]}
    assert at["left"][0] < at["up"][0] < at["right"][0] and near(at["up"][0], at["down"][0], 1) and at["up"][1] < at["down"][1] and near(at["left"][1], at["right"][1], 1)
    assert wrong(seen) == []


@pytest.mark.parametrize("how", ["pulled", "x", "key"])
def test_n6_the_focus_comes_back_without_a_frame_for_a_finger_and_with_one_for_a_key(how):
    ring = {"probe": "(() => { const e = document.activeElement, s = getComputedStyle(e); return [e.id, s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0]; })()"}
    close = {"pulled": {"pull": {"on": "#card h2", "by": 220, "ms": 240, "rest": 250, "mouse": True}}, "x": {"touchEl": "#card [data-close]"}, "key": {"press": "Escape"}}[how]
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"touchFigure": "developer", "wait": 700}, {"probe": "document.querySelector('#card').open"}, close, {"wait": 500}, {"probe": "document.querySelector('#card').open"}, ring, {"press": "Tab"}, {"press": "Shift+Tab"}, ring], viewport="390x664", TOUCH="1")
    opened, still_open, back, later = result["probes"]
    assert opened and not still_open and back == ["scene", how == "key"] and later == ["scene", True]


@pytest.mark.parametrize("hand", ["right", "left"])
@pytest.mark.parametrize("viewport", ["390x664", "750x295"])
def test_n7_a_tap_moves_the_joystick_of_its_own_half(viewport, hand):
    """Also where the other one is nearer: first the joystick of a half is carried away from the place that is tapped."""
    width, height = map(int, viewport.split("x"))
    at_left, at_right = ("walk", "look") if hand == "right" else ("look", "walk")
    kept = json.dumps({"hand": hand, "place": {turned: {at_left: [0, 0], at_right: [0.62, 0]} for turned in ("upright", "sideways")}})
    spot = [width * 0.47, height * 0.72]                        # in the left half, and nearer to the joystick of the right half
    before, after = placed({"probe": f"(() => {{ localStorage.setItem('office-display', {json.dumps(kept)}); }})()"}, {"goto": "/office"}, ENTER, *MOVING, {"probe": STICKS}, {"touch": spot}, {"probe": STICKS}, viewport=viewport)
    middle = lambda box: (box["left"] + box["right"]) / 2
    assert abs(middle(before[at_right]) - spot[0]) < abs(middle(before[at_left]) - spot[0])          # (so "the nearer one" would have moved the other)
    assert middle(after[at_left]) > middle(before[at_left]) + 40 and near(after[at_right]["left"], before[at_right]["left"], 1)


@pytest.mark.parametrize("switch", ["clear_view", "tall_sheets", "view_buttons"])
@pytest.mark.parametrize("page", ["/office", "/"])
def test_an_open_page_loads_again_when_a_switch_is_turned_off(page, switch):
    """The page as it is open, and then an answer in which that one part is off: the page starts afresh, once."""
    expected = page == "/office" or switch == "tall_sheets"       # the list page has neither of the other two: nothing to load again for
    off = "(() => { window.__mark = 1; const real = window.fetch; window.fetch = (...all) => real(...all).then(async (r) => { const data = await r.json(); data.features['%s'] = false; return new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } }); }); })()" % switch
    with Office() as office:
        mark = office.run([{"goto": "/office"}, {"probe": f"(() => {{ location.href = '{page}'; }})()", "wait": 1500}, {"probe": off}, {"waitPoll": True}, {"wait": 2500}, {"probe": "window.__mark === undefined"}])["probes"][-1]
    assert mark is expected


@pytest.mark.parametrize("sticks", [False, True], ids=["tap", "joysticks"])
@pytest.mark.parametrize("viewport, choice", [("320x568", "{}"), ("320x568", '{"text": 200, "spacing": true}'), ("390x844", "{}"), ("568x320", '{"text": 200}'), ("750x295", "{}"), ("1280x800", "{}")])
def test_the_demo_says_so_on_the_picture_and_the_word_lies_on_nothing(lang, viewport, choice, sticks):
    sign = "(() => { const e = document.querySelector('#demo-sign'), r = e.getBoundingClientRect(); return { seen: e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden', text: e.textContent, press: getComputedStyle(e).pointerEvents, left: r.left, right: r.right, top: r.top, bottom: r.bottom }; })()"
    hide = {"probe": "(() => { document.querySelector('#hide-all').click(); })()", "wait": 400}
    with Office(**whole_team()) as office:
        office.source.mode = "demo"
        found = [one for one in office.run([{"goto": "/office"}, keep(choice), *(BY_STICK if sticks else [{"goto": "/office"}]), {"probe": sign}, {"probe": VIEW}, ENTER, {"probe": sign}, {"probe": VIEW}, hide, {"probe": sign}], viewport=viewport, TOUCH="1")["probes"] if one]
        office.source.mode = "drive"
        live = office.run([{"goto": "/office"}, {"probe": sign}], viewport=viewport)["probes"][-1]
    above, view, eye, view_eye, hidden = found[-5:]
    for one, seen in ((above, view), (eye, view_eye)):
        assert one["seen"] and one["text"] == say("demo_sign") and one["press"] == "none" and one["left"] >= 0 and one["right"] <= seen["width"] and one["top"] >= 0 and one["bottom"] <= seen["height"]
        assert [str(c.get("name") or c.get("id")) for c in seen["own"] + seen["names"] + seen["signs"] if over(one, c)] == []
    assert not hidden["seen"] and not live["seen"]


@pytest.mark.parametrize("letters", ["", "DejaVu Sans"], ids=["these letters", "wide letters"])
@pytest.mark.parametrize("viewport, choice, place", [("320x568", '{"text": 200, "spacing": true}', None), ("320x568", '{"text": 200, "spacing": true}', [0.5, 0]), ("390x844", "{}", [0.5, 0]), ("750x295", "{}", [0.5, 1])])
def test_the_word_demo_gives_way_to_a_joystick(monkeypatch, viewport, choice, place, letters):
    """In wide letters it lay on one (run 9); and a joystick may be moved to where it stands. In English, where the word is wider."""
    monkeypatch.setitem(office_tests.SPOKEN, "lang", "en")
    kept = json.dumps({"place": {turned: {"walk": place} for turned in ("upright", "sideways")}} if place else {})
    sign = "(() => { const e = document.querySelector('#demo-sign'), r = e.getBoundingClientRect(); return { seen: e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden', left: r.left, right: r.right, top: r.top, bottom: r.bottom }; })()"
    with Office(**whole_team()) as office:
        office.source.mode = "demo"
        found = [one for one in office.run([{"goto": "/office"}, keep(choice), {"probe": f"(() => {{ localStorage.setItem('office-display', {json.dumps(kept)}); }})()"}, *BY_STICK, {"probe": sign}, {"probe": VIEW}, ENTER, {"probe": sign}, {"probe": VIEW}], viewport=viewport, TOUCH="1", LETTERS=letters)["probes"] if one]
    for word, seen in ((found[0], found[1]), (found[2], found[3])):
        assert word["seen"] and word["left"] >= 0 and word["right"] <= seen["width"] and word["top"] >= 0 and word["bottom"] <= seen["height"]
        assert [c["name"] for c in seen["own"] if over(word, c)] == []


def test_the_word_demo_gives_way_while_a_joystick_is_carried_over_it():
    """Not only when it is let go."""
    both = """(() => { const box = (q) => { const e = document.querySelector(q), r = e.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, seen: e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden' }; }; return { word: box('#demo-sign'), stick: box('#stick') }; })()"""
    with Office() as office:
        office.source.mode = "demo"
        first, held = [one for one in office.run([{"goto": "/office"}, *BY_STICK, ENTER, *MOVING, {"probe": both}, carry("walk", 130, 1, rest=150, probe=both)], viewport="390x844", TOUCH="1")["probes"] if one]
    assert first["word"]["seen"] and held["word"]["seen"] and over(held["stick"], {**first["word"]}) and not over(held["stick"], held["word"])
