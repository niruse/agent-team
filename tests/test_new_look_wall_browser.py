"""The screen of the CEO's room in the new look (docs/office-spec.md, section 16.14)."""
import json

import pytest

from app.team import LANGS, ROLES
from tests.conftest import agent_file, task_file
from tests.test_axe_browser import keep
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_office_browser import CLEAR, LOOK, SPOKEN, Office, _spoken, both_languages, clean, journey, letters, near, say  # noqa: F401

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")
SCREEN = {"probe": "window.__office.screen_()"}
# (after a card is closed the picture slides back: a tap before that is a tap beside the line)
AT_REST = {"probe": "(async () => { const at = () => JSON.stringify(window.__office.screen_().corners) + window.__office.slide().sliding; let last = '', same = 0; for (let i = 0; i < 100 && same < 4; i++) { await new Promise((done) => setTimeout(done, 50)); const now = at(); same = now === last ? same + 1 : 0; last = now; } })()", "wait": 100}
LONG = {"he": "בודק תאימות של דפדפנים וטלפונים ותיקים", "en": "Older browsers and phones compatibility"}


@pytest.fixture(autouse=True)
def _new_look(monkeypatch):
    monkeypatch.setitem(LOOK, "new", True)


def team(working=5, late=1, stuck=1, free=20, **task):
    """That many people of each kind; each late one owns a late task, each stuck one a blocked task."""
    lang, agents, tasks = SPOKEN["lang"], [], []
    word = {"he": "בונה את הטופס של ההזמנות לפי ההערות של הסקירה האחרונה", "en": "building the order form after the notes of the last review"}[lang]
    kinds = ["late"] * late + ["stuck"] * stuck + ["working"] * working + ["idle"] * free
    for i, kind in enumerate(kinds):
        own = f"T-{i + 1:03d}" if kind in ("late", "stuck", "working") else None
        agents.append(agent_file(name=f"{kind}{i:02d}", role=LONG[lang] if i % 4 == 0 else f"{word.split()[0]} {i}", dept=f"{'מחלקה' if lang == 'he' else 'Team'} {i % 6 + 1}",
                                 state={"late": "working", "stuck": "blocked"}.get(kind, kind), task=own, doing=word if own else "", updated=iso(-60)))
        if own:
            tasks.append(task_file(name=f"{own} {word}", owner=agents[-1]["name"], status="blocked" if kind == "stuck" else "doing", deadline=iso(-600 if kind == "late" else 7200),
                                   started=iso(-1200), estimate_min=60, updated=iso(-60), **task))
    return {"agents": agents, "tasks": tasks}


def words(screen):
    return [one[0] for one in screen["words"]]


def hit(screen, kind, name=None):
    return next(one for one in screen["hits"] if one["kind"] == kind and name in (None, one["id"]))


def middle(box):
    return [(box["left"] + box["right"]) / 2, (box["top"] + box["bottom"]) / 2]


SIZES = [[390, 844], [390, 664], [844, 390], [844, 340], [667, 331], [1280, 800]]
ASK_TAP = {"touchElIf": '#move-ask [data-move="tap"]'}


@pytest.mark.parametrize("sticks", [False, True], ids=["tap", "sticks"])
@both_languages
def test_on_arrival_the_first_part_is_whole_square_and_clear_of_every_control(_spoken, sticks):
    """At every size of the table in 16.14, in one visit: the phone is turned, and a visitor who has not moved is placed again."""
    chosen = [{"click": "#move-open"}, {"click": 'input[name="move"][value="stick"]'}, {"press": "Escape"}] if sticks else []
    steps = [{"goto": "/office"}, *chosen, {"click": "#ceo-go", "wait": 1300}]
    for size in SIZES:
        steps += [{"size": size, "wait": 1200}, SCREEN, {"snap": "x".join(map(str, size))}]
    with Office(**team()) as office:
        result = office.run(steps, TOUCH="1")
    for (width, height), screen in zip(SIZES, result["probes"]):
        snap = result["snaps"][f"{width}x{height}"]
        corners = screen["corners"][:4] if width < 900 else screen["corners"][4:] + screen["corners"][:1] + screen["corners"][2:3]
        left, right, top, bottom = min(c["x"] for c in corners), max(c["x"] for c in corners), min(c["y"] for c in corners), max(c["y"] for c in corners)
        assert snap["visitor"]["inCeoRoom"] and near(snap["visitor"]["yaw"], 0, 0.001) and snap["panel"] is None, (width, height)
        assert -1 <= left and right <= width + 1 and -1 <= top and bottom <= height + 1, (width, height, corners)
        shown = [box for box in snap["sticks"] if box and box["right"] > box["left"]] if snap["stick"] else []
        assert bool(shown) is sticks
        for box in snap["buttons"] + shown:
            assert box["right"] <= left + 1 or box["left"] >= right - 1 or box["bottom"] <= top + 1 or box["top"] >= bottom - 1, (width, height, box, corners)
        for one in screen["hits"]:
            if one["kind"] == "filter" and one["id"] in ("all", "late", "working", "resting"):
                assert one["bottom"] - one["top"] >= 24, (width, height, one)           # large enough for a finger (2.5.8), 44 px on most
        assert (right - left) / (3.2 if width < 900 else 6) >= 90, (width, height)        # at least 90 px for a metre
    assert clean(result) == []


@both_languages
def test_every_filter_by_tap_and_the_list_shows_the_same_choice(_spoken):
    board = team(working=3, late=1, stuck=1, free=4)
    with Office(**board) as office:
        start = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 1300}, SCREEN])["probes"][0]
        steps, chosen = [{"goto": "/office"}, {"click": "#ceo-go", "wait": 1300}], {"late": 2, "working": 4, "resting": 5, "all": 9}
        for name in chosen:
            steps += [{"touch": middle(hit(start, "filter", name))}, SCREEN, {"probe": "location.search"}, {"click": "#everyone"},
                      {"probe": "[...document.querySelectorAll('#panel .row')].map((r) => r.dataset.id)"}, {"probe": "(document.querySelector('input[name=show]:checked') || {}).value"}, {"press": "Escape", "wait": 900}]
        result = office.run(steps, TOUCH="1")
    assert words(start).count("✓ " + say("wall_all")) == 1 and start["showing"] == "all"
    for i, (name, count) in enumerate(chosen.items()):
        screen, address, rows, radio = result["probes"][i * 4:i * 4 + 4]
        assert screen["showing"] == name and "✓ " + say({"all": "wall_all", "late": "wall_needs", "working": "wall_working", "resting": "wall_resting"}[name]) in words(screen)
        assert address == ("" if name == "all" else f"?show={name}") and radio == name and len(rows) == count, (name, rows)
        assert say("wall_n_stuck_one") in words(screen) and any(word.startswith(("1 ", "אחד")) for word in words(screen))        # the counts stay whatever is chosen
    assert clean(result) == []


def test_the_choice_by_keyboard_is_remembered_on_the_device_and_the_address_wins():
    with Office(**team(working=3, free=4)) as office:
        result = office.run([
            {"goto": "/office"}, {"click": "#ceo-go", "wait": 1300}, {"click": "#everyone"}, {"focus": 'input[name="show"][value="all"]'}, {"press": ["ArrowDown", "ArrowDown"]}, SCREEN,
            {"goto": "/office?lang=he", "wait": 300}, {"click": "#ceo-go", "wait": 1300}, SCREEN,
            {"goto": "/office?show=late", "wait": 300}, {"click": "#ceo-go", "wait": 1300}, SCREEN,
            {"goto": "/office?show=nonsense", "wait": 300}, {"click": "#ceo-go", "wait": 1300}, SCREEN])
    assert [screen["showing"] for screen in result["probes"]] == ["working", "working", "late", "all"] and clean(result) == []


def test_a_tap_on_a_person_opens_their_card_and_and_more_chooses_a_filter():
    board = team(working=9, late=3, stuck=1, free=8)
    with Office(**board) as office:
        there = [{"goto": "/office?show=all"}, {"click": "#ceo-go", "wait": 1300}]
        start = office.run([*there, SCREEN], viewport="1280x800")["probes"][0]
        people = [one for one in start["hits"] if one["kind"] == "person"]
        mores = [one for one in start["hits"] if one["kind"] == "filter"][4:]
        steps = [*there]
        for one in people:
            steps += [{"touch": middle(one), "snap": one["id"]}, {"press": "Escape"}, AT_REST]       # closed, the visitor still stands before the screen
        for i, one in enumerate(mores):
            steps += [{"goto": "/office?show=all"}, {"click": "#ceo-go", "wait": 1300}, {"touch": middle(one)}, SCREEN]
        steps += [{"goto": "/office?show=all"}, {"click": "#ceo-go", "wait": 1300}, {"touch": middle(hit(start, "free"))}, SCREEN, {"snap": "free"}]
        result = office.run(steps, viewport="1280x800", TOUCH="1")
    result["probes"] = [one for one in result["probes"] if one is not None]
    assert people[0]["id"].startswith("late") and len(people) == 1 + 1 + 4                     # the large card, one bubble over the button to everybody, four rows and "and n more"
    assert [one["id"] for one in people] == [(result["snaps"][one["id"]]["card"] or {}).get("id") for one in people]
    assert [one["id"] for one in mores] == ["late", "working"] == [screen["showing"] for screen in result["probes"][:2]]
    assert result["probes"][2]["showing"] == "resting" and len(result["snaps"]["free"]["panel"]["rows"]) == 9
    assert clean(result) == []


@pytest.mark.parametrize("expected, card_says, wall_says", [
    (3600, "wall_finish", "wall_finish"), (-300, "wall_finish_unknown", "wall_finish_unknown"), (None, "wall_finish", "wall_finish")], ids=["ahead", "past", "missing"])
def test_the_finish_is_said_honestly_on_the_wall_and_on_the_card(expected, card_says, wall_says):
    """`expected` ahead is shown; past, nobody has renewed it and the time is not known; missing, it is the start and the estimate."""
    board = team(working=1, free=2, stuck=0, **({} if expected is None else {"expected": iso(expected)}))
    with Office(**board) as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 1300}, SCREEN, {"goto": "/office#a-late00", "wait": 1200, "snap": "card"}])
    lead = {key: say(key).split("{")[0] for key in ("wall_finish", "wall_finish_unknown")}
    assert any(word.startswith(lead[wall_says]) for word in words(result["probes"][0])), words(result["probes"][0])
    assert lead[card_says] in result["snaps"]["card"]["card"]["tasks"][0]


@pytest.mark.parametrize("kind", [dict(working=0, late=0, stuck=0, free=4), dict(working=1, late=0, stuck=0, free=35), dict(working=4, late=1, stuck=0, free=31), dict(working=11, late=1, stuck=3, free=30)],
                         ids=["nobody at work", "one", "five", "twelve and four in need"])
@pytest.mark.parametrize("choices", ["{}", '{"text": 200, "spacing": true, "font": true}'], ids=["usual", "large"])
@both_languages
def test_no_word_runs_out_of_the_screen_or_over_another(_spoken, choices, kind):
    """Also with the menu's largest text (section 20.4: on the screen at most 1.5 times larger) and its spacing."""
    steps = [{"goto": "/office"}, {"probe": f"(() => {{ localStorage.setItem('office-a11y', '{choices}'); }})()"}, {"goto": "/office"}, {"click": "#ceo-go", "wait": 1300}, SCREEN]
    for name in ("late", "working", "resting"):
        steps += [{"goto": f"/office?show={name}"}, {"click": "#ceo-go", "wait": 1300}, SCREEN]
    steps += [{"goto": "/office?show=all"}, {"click": "#ceo-go", "wait": 1300}, {"focus": "#scene"}, {"press": "PageDown", "wait": 200}, SCREEN, {"press": "PageDown", "wait": 200}, SCREEN]       # and the pages of everybody
    with Office(**team(**kind)) as office:
        result = office.run(steps, viewport="1280x800")
    rtl = SPOKEN["lang"] == "he"
    screens = result["probes"][1:]
    for screen in screens:
        rows = [(text, start - wide if rtl else start, start if rtl else start + wide, y) for text, start, y, wide in screen["words"]]
        assert rows and all(left >= -1 and right <= 2049 and 0 < y < 683 for _, left, right, y in rows), screen["showing"]
        for i, (text, left, right, y) in enumerate(rows):
            for other, left2, right2, y2 in rows[i + 1:]:
                assert abs(y - y2) >= 24 or right <= left2 + 2 or right2 <= left + 2, (screen["showing"], text, other)
    first = words(screens[0])
    assert (say("wall_calm").split()[0] in " ".join(first)) is (kind["late"] + kind["stuck"] == 0)
    if choices == "{}" or kind["working"] + kind["late"] == 0:               # (in large text the sentence stands on the second part, over who is free)
        assert (say("wall_nobody").split()[-1] in " ".join(first)) is (kind["working"] + kind["late"] == 0)


def test_the_picture_is_drawn_again_only_when_a_word_on_it_changes():
    with Office(**team()) as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 1300}, SCREEN, *[{"waitPoll": True}] * 4, SCREEN], viewport="1280x800")
    assert result["probes"][0]["drawn"] == result["probes"][1]["drawn"]


@both_languages
def test_the_button_brings_the_screen_and_the_list_has_its_own(_spoken):
    s = journey([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 1300, "snap": "room"}, {"touchEl": "#everyone", "snap": "list"}, {"press": "Escape", "snap": "closed"},
                 {"touchEl": "#ceo-go", "wait": 1300, "snap": "back"}])
    assert s["room"]["panel"] is None and s["room"]["viewButton"] == "" and s["room"]["ceo"] == say("office_ceo_back")
    assert s["list"]["panel"] and s["list"]["focus"] == "panel-h" and s["closed"]["panel"] is None and s["closed"]["focus"] == "everyone"
    assert s["back"]["visitor"]["inCeoRoom"] is False and s["back"]["viewButton"] != ""


# ---- with one menu instead of the rows of buttons (section 22) ----

# What is on the picture, each with its place, and the picture's own place: in a wide window the menu stands beside it.
ON_PICTURE = """(() => { const box = (e) => { const r = e.getBoundingClientRect(); return { name: e.id || e.dataset.view, left: r.left, right: r.right, top: r.top, bottom: r.bottom }; };
  const parts = [...document.querySelectorAll('#a11y-open, #menu-open, #alert, #quick, #walk-hint, #stick, #look-stick, [data-view]')].filter((e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden');
  return { parts: parts.map(box), picture: box(document.querySelector('#scene')), sheet: Boolean(document.querySelector('dialog[open]:not([data-beside])')) }; })()"""


@pytest.fixture
def _one_menu(monkeypatch):
    monkeypatch.setitem(CLEAR, "on", True)


@pytest.mark.parametrize("move", ["never asked", "tap", "stick"])
@both_languages
def test_with_one_menu_the_screen_is_whole_and_clear_on_arrival_at_every_size(_spoken, _one_menu, move):
    """The table of 16.14 once more, from the menu's button and with the controls of section 22, and a phone that is turned.
    Whoever comes for the first time is told how to walk only outside this room: the line would lie on the screen."""
    steps = [{"goto": "/office"}, {"probe": f"localStorage.setItem('office-move', '{move}')" if move != "never asked" else "1"}, {"goto": "/office", "wait": 300}, {"click": "#ceo-go", "wait": 1500}]
    for size in SIZES:
        steps += [{"size": size, "wait": 1500}, SCREEN, {"probe": ON_PICTURE}, {"snap": "x".join(map(str, size))}]
    with Office(**team()) as office:
        result = office.run(steps, TOUCH="1")
    probes = result["probes"][1:]
    for i, (width, height) in enumerate(SIZES):
        screen, seen, snap = probes[2 * i], probes[2 * i + 1], result["snaps"][f"{width}x{height}"]
        picture = seen["picture"]
        whole = picture["right"] - picture["left"] >= 900 and height >= 460                  # there both parts are shown, else the first
        corners = screen["corners"][4:] + [screen["corners"][0], screen["corners"][2]] if whole else screen["corners"][:4]
        left, right, top, bottom = min(c["x"] for c in corners), max(c["x"] for c in corners), min(c["y"] for c in corners), max(c["y"] for c in corners)
        assert snap["visitor"]["inCeoRoom"] and near(snap["visitor"]["yaw"], 0, 0.001) and not seen["sheet"], (width, height)
        assert picture["left"] - 1 <= left and right <= picture["right"] + 1 and picture["top"] - 1 <= top and bottom <= picture["bottom"] + 1, (width, height, corners, picture)
        names = {part["name"] for part in seen["parts"]}
        assert {"a11y-open", "menu-open"} <= names and ("stick" in names) is (move == "stick"), (width, height, names)
        for part in seen["parts"]:
            assert part["right"] <= left + 1 or part["left"] >= right - 1 or part["bottom"] <= top + 1 or part["top"] >= bottom - 1, (width, height, part, corners)
        assert (right - left) / (6 if whole else 3.2) >= 90, (width, height)
        assert all(one["bottom"] - one["top"] >= 24 for one in screen["hits"] if one["kind"] == "filter"), (width, height)
    assert clean(result) == []


@both_languages
def test_with_one_menu_the_list_opens_from_it_and_the_way_back_works_at_once(_spoken, _one_menu):
    s = journey([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 1500, "snap": "room"}, {"touchEl": "#everyone", "snap": "list"}, {"press": "Escape", "snap": "closed"}, {"touchEl": "#ceo-go", "wait": 1500, "snap": "back"}])
    assert s["room"]["visitor"]["inCeoRoom"] and s["room"]["panel"] is None and not s["room"]["settings"] and s["room"]["ceo"] == say("office_ceo_back")
    assert s["list"]["panel"] and s["closed"]["panel"] is None and s["closed"]["focus"] == "menu-open"
    assert s["back"]["visitor"]["inCeoRoom"] is False and not s["back"]["settings"]


@pytest.mark.parametrize("viewport", ["390x844", "844x390", "1280x800"])
def test_with_one_menu_a_tap_on_the_screen_chooses_a_filter_and_opens_a_card(_one_menu, viewport):
    there = [{"goto": "/office?show=all"}, {"click": "#ceo-go", "wait": 1500}]
    with Office(**team()) as office:
        start = office.run([*there, SCREEN], viewport=viewport, TOUCH="1")["probes"][0]
        person = hit(start, "person")
        result = office.run([*there, {"touch": middle(hit(start, "filter", "working"))}, SCREEN, {"touch": middle(hit(start, "filter", "all"))}, SCREEN, {"touch": middle(person), "wait": 700, "snap": "card"}], viewport=viewport, TOUCH="1")
    assert [screen["showing"] for screen in result["probes"]] == ["working", "all"] and result["snaps"]["card"]["card"]["id"] == person["id"] and clean(result) == []


# ---- everybody on the screen, page by page (the operator, 2026-12-30: "to see everybody there too") ----

TURN = {"probe": "window.__office.screen_()"}
WHERE = [("390x844", 6), ("750x295", 12), ("1280x800", 18)]


def seen_pages(office, viewport, many, step, **env):
    """The screen after each tap on its own button, from the overview to the last page: where the button stands is read from the page before."""
    there = [{"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}]
    start, pages = office.run([*there, TURN], viewport=viewport, TOUCH="1", **env)["probes"][-1], -(-many // step)
    first = office.run([*there, {"touch": middle(hit(start, "page", "everybody"))}, TURN], viewport=viewport, TOUCH="1", **env)["probes"][-1]
    if pages == 1:
        return start, [first], None
    onward = {"touch": middle(hit(first, "page", "next"))}       # (the button stands in the same place on every page)
    result = office.run([*there, {"touch": middle(hit(start, "page", "everybody"))}, TURN, *[one for _ in range(pages - 1) for one in (onward, TURN)], {"touch": middle(hit(first, "page", "back"))}, TURN, {"probe": ON_PICTURE},
                         {"touchEl": "#everyone"}, {"touchEl": "#panel-more"}, {"probe": "[...document.querySelectorAll('#panel .row')].map((r) => r.dataset.id)"}], viewport=viewport, TOUCH="1", **env)
    assert clean(result) == []
    return start, result["probes"][:pages], result["probes"][pages:]


@pytest.mark.parametrize("many", [7, 30, 60])
@pytest.mark.parametrize("viewport, step", WHERE)
@both_languages
def test_everybody_is_seen_on_the_screen_page_by_page_in_the_order_of_the_list(_spoken, _one_menu, viewport, step, many):
    """Only what the visitor sees from where they arrive counts: whole in the picture, free of the controls, and large enough to read and to press."""
    board = team(working=3, late=1, stuck=1, free=many - 6)
    board["agents"].append(agent_file(name="away", role="Away", dept="Team 1", state="off", task=None, doing="", updated=iso(-60)))
    width, height = map(int, viewport.split("x"))
    with Office(**board) as office:
        start, pages, after = seen_pages(office, viewport, many, step)
    assert any(word.endswith(f"· {many}") for word in words(start)) and len(start["everybody"]) == many
    seen = []
    for i, page in enumerate(pages):
        edges = [corner["x"] for corner in (page["corners"] if step > 6 else page["corners"][:4])]       # (on a phone the first part: of the second a piece may be seen, under the buttons)
        counted = page["everybody"][page["from"]:page["from"] + step]                                                     # (a column under a button is drawn, and not counted)
        people = [one for one in page["hits"] if one["kind"] == "person" and one["id"] in counted and one["left"] >= max(0, min(edges)) - 1 and one["right"] <= min(width, max(edges)) + 1]
        seen += [one["id"] for one in people]
        assert all(one["bottom"] - one["top"] >= 24 and one["top"] >= 0 and one["bottom"] <= height for one in people), (viewport, i)
        left = many - min(many, (i + 1) * step)
        nexts = [one for one in page["hits"] if one["kind"] == "page" and one["id"] == "next"]
        assert len(nexts) == (1 if left else 0) and (not left or (say("wall_page_next_one") if left == 1 else say("wall_page_next").replace("{n}", str(left))) in words(page))
        assert all(one["bottom"] - one["top"] >= 30 for one in page["hits"] if one["kind"] == "page")
        if after:
            for part in after[1]["parts"]:
                assert all(part["right"] <= one["left"] + 1 or part["left"] >= one["right"] - 1 or part["bottom"] <= one["top"] + 1 or part["top"] >= one["bottom"] - 1 for one in people + nexts), (part, i)
    assert seen == start["everybody"] and seen[0].startswith("late") and seen[1].startswith("stuck") and seen[-1] == "away"
    if after:
        assert after[0]["from"] == max(-1, (len(pages) - 2) * step) and after[2] == seen                                  # back is one page back; and the list says the same


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_a_tap_near_the_edge_of_a_line_opens_that_person_and_the_page_stays(_one_menu, viewport):
    there = [{"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, {"press": ["PageDown", "PageDown"], "wait": 200}]
    width = int(viewport.split("x")[0])
    with Office(**team(free=40)) as office:
        page = office.run([*there, TURN], viewport=viewport, TOUCH="1")["probes"][-1]
        people = [one for one in page["hits"] if one["kind"] == "person" and one["left"] >= 0 and one["right"] <= width][:6]
        spots = [(one["left"] + 4, one["top"] + 3) if i % 2 else (one["right"] - 4, one["bottom"] - 3) for i, one in enumerate(people)]
        steps = [one for i, spot in enumerate(spots) for one in ({"touch": spot, "wait": 700, "snap": str(i)}, {"press": "Escape", "wait": 300}, AT_REST)]
        result = office.run([*there, *steps, TURN], viewport=viewport, TOUCH="1")
    assert [(result["snaps"][str(i)]["card"] or {}).get("id") for i in range(6)] == [one["id"] for one in people]
    assert result["probes"][-1]["from"] == page["from"] > 0 and clean(result) == []


@pytest.mark.parametrize("env", [{}, {"REDUCED": "1"}], ids=["usual", "no motion"])
@both_languages
def test_the_pages_by_keyboard_are_said_aloud(_spoken, _one_menu, env):
    heard = "document.querySelector('#live').textContent"
    with Office(**team(free=40)) as office:
        result = office.run([{"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, {"press": "PageDown", "wait": 300}, TURN, {"probe": heard}, {"press": "PageDown", "wait": 300}, TURN, {"probe": heard},
                             {"press": ["PageUp", "PageUp", "PageUp"], "wait": 300}, TURN, {"probe": heard}], viewport="390x844", **env)
    one, said, two, said_two, back, said_back = result["probes"]
    plain = lambda text: text.replace("\u200e", "")
    assert (one["from"], two["from"], back["from"]) == (0, 6, -1) and clean(result) == []
    assert say("wall_range_said").replace("{range}", "1–6").replace("{n}", "47") in plain(said) and say("wall_range_said").replace("{range}", "7–12").replace("{n}", "47") in plain(said_two)
    assert said_back.endswith(say("wall_overview_said"))       # (going back to the overview said nothing: the last thing heard was a page that is not there any more)


def test_turning_the_phone_keeps_the_first_person_and_a_filter_brings_the_overview_back(_one_menu):
    with Office(**team(free=40)) as office:
        result = office.run([{"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, {"press": ["PageDown", "PageDown"], "wait": 200}, TURN, {"size": [844, 390]}, {"wait": 1200}, TURN, {"size": [1280, 800]}, {"wait": 1200}, TURN], viewport="390x844", TOUCH="1")
        upright, sideways, wide = result["probes"]
        again = office.run([{"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, {"press": "PageDown", "wait": 200}, {"touch": middle(hit(upright, "filter", "working"))}, TURN, {"touch": middle(hit(upright, "filter", "all"))}, TURN], viewport="390x844", TOUCH="1")
    assert upright["from"] == sideways["from"] == wide["from"] == 6 and [hit(one, "page", "next")["kind"] for one in (upright, sideways, wide)] == ["page"] * 3
    assert say("wall_page_next").replace("{n}", "35") in words(upright) and say("wall_page_next").replace("{n}", "23") in words(wide)
    assert [(one["showing"], one["from"]) for one in again["probes"]] == [("working", -1), ("all", -1)] and clean(again) == []


@pytest.mark.parametrize("viewport, step", [("390x844", 6), ("1280x800", 18)])
@both_languages
def test_on_the_pages_of_everybody_every_role_is_whole(_spoken, _one_menu, letters, viewport, step):
    """"Mobile…" beside "In a meeting": the pages are there to show everybody (the translator, 2026-12-31). Every role of the team in every state."""
    names = [pair[LANGS.index(SPOKEN["lang"])] for _, pair in ROLES.values()]
    pages = -(-len(names) // step)
    for state in ("meeting", "blocked", "nonsense", "late"):
        agents = [agent_file(name=f"a-{i}", role=name, dept="D", state="working" if state == "late" else state, task=f"T-9{i:02}", doing="", updated=iso(-60)) for i, name in enumerate(names)]
        tasks = [task_file(name=f"T-9{i:02} x", owner=f"a-{i}", deadline=iso(-600), updated=iso(-60)) for i in range(len(names))] if state == "late" else []
        with Office(agents=agents, tasks=tasks) as office:
            screens = office.run([{"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, *[one for _ in range(pages) for one in ({"press": "PageDown", "wait": 100}, TURN)]], viewport=viewport)["probes"]
        seen = []
        for screen in screens:
            assert [text for text in words(screen) if "…" in text] == [], state
            seen.append(" ".join(words(screen)))
            rows = {}
            for text, start, y, wide in screen["words"]:       # nothing is written over anything on the same line
                rows.setdefault(round(y), []).append((start - wide, start) if SPOKEN["lang"] == "he" else (start, start + wide))
            for row in rows.values():
                row.sort()
                assert all(one[1] <= two[0] + 1 for one, two in zip(row, row[1:])), (state, row)
        # a role in two lines is written with the state beside its second line: the pieces follow one another
        assert len(screens) == pages and all(any(name in text for text in seen) for name in names), (state, [name for name in names if not any(name in text for text in seen)])


# Every text drawn on a canvas that has one of these pieces in it, drawn once more: how much of the piece's ink is not where it is when the
# piece is drawn alone from left to right, at the place where it belongs (0: the same picture). The string is no answer: only the picture is.
DRAWN = """(() => { const real = CanvasRenderingContext2D.prototype.fillText; window.drawn = {};
  const ink = (font, width, draw) => { const c = document.createElement('canvas'); c.width = Math.ceil(width); c.height = 120; const x = c.getContext('2d'); x.font = font; x.textBaseline = 'middle'; draw(x); const d = x.getImageData(0, 0, c.width, 120).data; return Array.from({ length: c.width * 120 }, (_, i) => d[i * 4 + 3]); };
  CanvasRenderingContext2D.prototype.fillText = function (text, ...rest) {
    for (const piece of %s) { if (this.direction !== 'rtl' || !text.includes(piece)) { continue; }
      const font = this.font.replace(/[0-9.]+px/, '40px'), probe = document.createElement('canvas').getContext('2d'); probe.font = font; const wide = probe.measureText(piece).width, way = 'rtl', whole = probe.measureText(text).width;
      const now = ink(font, wide, (x) => { x.direction = way; x.textAlign = 'left'; real.call(x, text, wide - whole, 60); }), right = ink(font, wide, (x) => { x.direction = 'ltr'; x.textAlign = 'left'; real.call(x, piece, 0, 60); });
      const off = now.reduce((sum, a, i) => sum + Math.abs(a - right[i]), 0) / right.reduce((sum, a) => sum + a, 0); if (!(piece in window.drawn) || window.drawn[piece] <= off) { window.drawn[piece] = off; } }
    return real.call(this, text, ...rest); }; })()"""


def test_what_is_read_from_left_to_right_is_drawn_so_in_a_hebrew_line(_one_menu, monkeypatch):
    """WebKit drew the range of the page backwards, "18–13 מתוך 47" (the translator, 2026-12-31); and the last bracket of a name went to its front."""
    monkeypatch.setitem(SPOKEN, "lang", "he")
    board = team(free=40)
    other = lambda state: agent_file(name="other", role="QA (2)", dept="Team 1", state=state, task=None, doing="", updated=iso(-60))

    class Changing(Office):
        def control(self, what):
            if what != "stuck": return super().control(what)
            self.source.agents = board["agents"] + [other("blocked")]       # from now on the word for stuck follows the name in the tag

    with Changing(agents=board["agents"] + [other("working")], tasks=board["tasks"]) as office:
        result = office.run([{"goto": "/office?show=all"}, {"probe": DRAWN % '["13–18", "QA (2)"]'}, {"control": "stuck", "waitPoll": True, "wait": 500}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, {"press": ["PageDown"] * 3, "wait": 300}, {"probe": "window.drawn"}], viewport="390x844")
    drawn = result["probes"][-1]       # (the name in the tag over the head, where the word for stuck follows it)
    assert set(drawn) == {"13–18", "QA (2)"} and max(drawn.values()) < 0.02, drawn


PAUSED = {"probe": "(() => { localStorage.setItem('board-refresh-paused', '1'); })()"}       # (each look at the board draws once more: without it nothing hides a missing picture)


@pytest.mark.parametrize("what", ["pages", "filters"])
def test_what_was_pressed_on_the_screen_is_seen_at_once(_one_menu, what):
    """WebKit showed the old page for up to 4.5 seconds after a press on "39 more", so it was pressed again and a page was passed over (the mobile
    tester, 2026-12-31). What is on the screen 0.5 s after each press must be what is there once more pictures were drawn, and not what was before."""
    with Office(**team(free=40)) as office:
        there = [{"goto": "/office"}, PAUSED, {"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"wait": 2500}]
        start = office.run([*there, TURN], viewport="396x690", TOUCH="1", DPR="2")["probes"][-1]
        page = office.run([*there, {"touch": middle(hit(start, "page", "everybody"))}, {"wait": 1500}, TURN], viewport="396x690", TOUCH="1", DPR="2")["probes"][-1]
        spots = [middle(hit(start, "page", "everybody")), *[middle(hit(page, "page", "next"))] * 4] if what == "pages" else [middle(hit(start, "filter", one)) for one in ("working", "resting", "all", "late", "working")]
        part = {"digest": [0, 200, 396, 330]}
        looks = [one for spot in spots for one in ({"touch": spot}, part, {"probe": "window.dispatchEvent(new Event('pageshow'))"}, {"wait": 900}, part)]
        found = [one for one in office.run([*there, part, *looks], viewport="396x690", TOUCH="1", DPR="2")["probes"] if isinstance(one, str)]
    assert len(found) == 1 + 2 * len(spots)
    late = [i // 2 for i in range(1, len(found), 2) if found[i] == found[i - 1] or found[i] != found[i + 1]]
    assert late == [], f"{len(late)} of {len(spots)} presses were not seen after 0.5 s"


@pytest.mark.parametrize("name", ["next", "back"])
def test_a_finger_just_under_a_page_button_turns_the_page_and_walks_nowhere(_one_menu, name):
    """10 px under "33 more" is under the edge of the screen's picture: the visitor walked into the wall (the mobile tester, 2026-12-31)."""
    there = [{"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, {"press": ["PageDown", "PageDown"], "wait": 300}]
    with Office(**team(free=40)) as office:
        page = office.run([*there, TURN], viewport="396x690", TOUCH="1")["probes"][-1]
        button = hit(page, "page", name)
        result = office.run([*there, {"snap": "before"}, {"touch": [(button["left"] + button["right"]) / 2, button["bottom"] + 10], "wait": 900}, TURN, {"snap": "after"}], viewport="396x690", TOUCH="1")
    before, after = (result["snaps"][one]["visitor"] for one in ("before", "after"))
    assert page["from"] == 6 and result["probes"][-1]["from"] == (12 if name == "next" else 0)
    assert abs(before["x"] - after["x"]) < 0.01 and abs(before["z"] - after["z"]) < 0.01


def test_a_name_of_another_direction_keeps_its_parts_in_order(_one_menu, monkeypatch):
    """A Hebrew name with Latin letters in it came out with its parts swapped on the English page, in the tag where "Stuck" follows it (the translator, 2026-12-31)."""
    monkeypatch.setitem(SPOKEN, "lang", "en")
    name, board = "בודק QA ראשי", team(free=3)
    other = lambda state: agent_file(name="other", role=name, dept="Team 1", state=state, task=None, doing="", updated=iso(-60))

    class Changing(Office):
        def control(self, what):
            if what != "stuck": return super().control(what)
            self.source.agents = board["agents"] + [other("blocked")]

    with Changing(agents=board["agents"] + [other("working")], tasks=board["tasks"]) as office:
        result = office.run([{"goto": "/office"}, {"probe": DRAWN.replace("!== 'rtl'", "!== 'ltr'").replace("way = 'rtl'", "way = 'ltr'").replace("wide - whole, 60", "0, 60").replace("x.direction = 'ltr'", "x.direction = 'rtl'") % json.dumps([name])},
                             {"control": "stuck", "waitPoll": True, "wait": 500}, {"probe": "window.drawn"}], viewport="390x844")
    assert result["probes"][-1] and max(result["probes"][-1].values()) < 0.02, result["probes"][-1]


@pytest.mark.parametrize("text", [100, 200])
@both_languages
def test_every_count_is_on_the_screen(_spoken, _one_menu, letters, text):
    """The last one was left out without a word when it had no room: "2 לא פעילים", in the usual letters (the reviews of 0d3de4f)."""
    kinds = {"late": 12, "stuck": 11, "working": 13, "meeting": 10, "free": 12, "off": 11, "unreadable": 10}
    state = {"late": "working", "stuck": "blocked", "free": "idle"}
    agents = [agent_file(name=f"{kind}{i}", role=f"{kind} {i}", dept="D", state=state.get(kind, kind), task=f"T-{i:03}" if kind == "late" else None, doing="", updated=iso(-60)) for kind, n in kinds.items() if kind != "unreadable" for i in range(n)]
    agents += [{"name": f"Not An Id {i}!", "description": "x"} for i in range(kinds["unreadable"])]
    tasks = [task_file(name=f"T-{i:03} x", owner=f"late{i}", deadline=iso(-600), updated=iso(-60)) for i in range(kinds["late"])]
    with Office(agents=agents, tasks=tasks) as office:
        probes = office.run([{"goto": "/office"}, keep('{"text": %d}' % text), {"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, SCREEN, *([{"focus": "#scene"}, {"press": "PageDown", "wait": 200}, SCREEN] if text == 100 else [])], viewport="1280x800")["probes"]
    kinds["working"] += kinds["late"]                                  # (who is late is at work as well)
    for screen in [one for one in probes if one]:
        want = [say("wall_n_" + kind).replace("{n}", str(n)) for kind, n in kinds.items()]
        assert [one for one in want if one not in words(screen)] == []
        rows = {}
        for one, start, y, wide in screen["words"]:
            rows.setdefault(round(y), []).append((start - wide, start) if SPOKEN["lang"] == "he" else (start, start + wide))
        for row in rows.values():
            row.sort()
            assert all(one[1] <= two[0] + 1 for one, two in zip(row, row[1:])), row


@pytest.mark.parametrize("viewport", ["667x331", "750x295", "844x340", "844x390", "390x844"])
@pytest.mark.parametrize("env", [{}, {"way": "stick"}], ids=["tap", "joysticks"])
@both_languages
def test_the_page_counts_whom_the_visitor_sees(_spoken, _one_menu, viewport, env):
    """Sideways a column of the second part is wholly in view beside the first, and the page said "1-6" over twelve people (the reviews of 0d3de4f)."""
    width, height = map(int, viewport.split("x"))
    boxes = "[...document.querySelectorAll('#a11y-open, #menu-open, #quick, #alert, #view-buttons .btn, #stick, #look-stick')].filter((e) => e.checkVisibility({ visibilityProperty: true })).map((e) => e.getBoundingClientRect()).map((r) => [r.left, r.right, r.top, r.bottom])"
    with Office(**team(free=40)) as office:
        first = [{"goto": "/office"}, {"probe": "(() => { localStorage.setItem('office-move', 'stick'); })()"}] if env else []
        page, controls = [one for one in office.run([*first, {"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, {"press": "PageDown", "wait": 300}, TURN, {"probe": boxes}], viewport=viewport, TOUCH="1")["probes"] if one]
    people = [one for one in page["hits"] if one["kind"] == "person"]
    seen = [one["id"] for one in people if one["left"] >= -1 and one["right"] <= width + 1 and one["top"] >= -1 and one["bottom"] <= height + 1
            and not any(left < one["right"] - 1 and right > one["left"] + 1 and top < one["bottom"] - 1 and bottom > one["top"] + 1 for left, right, top, bottom in controls)]
    step = next(one["to"] for one in page["hits"] if one["kind"] == "page" and one["id"] == "next")
    assert step in (6, 12, 18) and set(page["everybody"][:step]) <= set(seen), (step, len(seen))       # whoever is counted is seen, whole
    second, columns = people[6:], []                                                                     # and a column that is seen whole is counted
    columns = [[one["id"] for one in second[i::2]] for i in range(2)]
    whole = next((i for i, column in enumerate(columns) if not set(column) <= set(seen)), len(columns))
    assert step == 6 + 6 * whole, (step, whole)
