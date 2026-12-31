"""The 3D office in a real browser (headless Chromium, the same pinned Playwright as test_browser.py).

Checked here: the scene really draws, everyone stands where the data says, a state change makes a
figure walk and arrive, cards open from a figure and from the panel with the right numbers, the
keyboard alone is enough, both ways of moving work, the fallback without WebGL, reduced motion,
clothing by rank and department, the performance budget, and that nothing reaches the console.
"""
import json
import math
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app import sources, strings, team
from tests.conftest import he, agent_file, task_file, quiet_demo
from tests.test_browser import PLAYWRIGHT, USABLE, FOUND_VERSION, PLAYWRIGHT_VERSION, Server, iso

ROOT = Path(__file__).parent.parent
RUNNER = ROOT / "tests" / "browser" / "office.js"
pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")
BG = [246, 243, 236]          # --bg in the light scheme


def people(**change):
    """Four agents in three departments, one in each kind of place."""
    base = {
        "developer": dict(role="מפתח", dept="בנייה", state="working", task="T-001", doing="בונה טופס", tokens=200507, actions=18, returns=2,
                          lessons=["להריץ את כל הבדיקות", "לעדכן את התיעוד"]),
        "designer": dict(role="מעצב", dept="בנייה", state="idle", task=None, doing="", tokens=91530, actions=17, returns=1, lessons=[]),
        "tester": dict(role="בודק", dept="ביקורת", state="blocked", task="T-002", doing="מחכה לטופס", tokens=64900, actions=9, returns=0, lessons=[]),
        "manager": dict(role="סמנכ״ל", dept="הנהלה", rank="manager", state="meeting", task=None, doing="בישיבה", tokens=48210, actions=12, returns=0, lessons=[]),
    }
    for name, fields in change.items():
        base[name].update(fields)
    return [agent_file(name=name, updated=iso(-60), **fields) for name, fields in base.items()]


# Which language the page of a test is in. Hebrew, as when these tests were written, except where a test is
# marked `both_languages`: the user journeys, and the tests whose subject has a left and a right.
SPOKEN = {"lang": "he"}


@pytest.fixture
def _spoken(request):
    SPOKEN["lang"] = request.param
    yield request.param
    SPOKEN["lang"] = "he"


LOOK = {"new": False}       # tests/test_new_look_browser.py runs a part of this file with the new look switched on
CLEAR = {"on": False}       # these tests know the rows of buttons (FEATURE_CLEAR_VIEW off); tests/test_clear_view_browser.py runs a part of them with one menu



def by_look(today, new):
    """Where the two looks of the office differ on purpose (spec sections 16.12 and 16.14), a test names both."""
    return new if LOOK["new"] else today


# the first two places of the break corner, and the third of the meeting
def break_place(n):
    return by_look([(22.6, 1.6), (23.45, 1.6)], [(33.6, 4.65), (34.45, 5.5)])[n]


# in the new look the button to the CEO room brings the screen, and the list has a button of its own there
def open_the_list(touch=True):
    return by_look([], [{"touchEl" if touch else "click": "#everyone"}])


@pytest.fixture(params=["", "DejaVu Sans"], ids=["these letters", "wide letters"])
def letters(request, monkeypatch):
    """The narrowest cases are looked at twice: in the letters of this machine, and in wide ones that every machine of ours
    has. A visitor may have any, and what fits here by two pixels does not fit there (the first run on GitHub, 2026-12-30)."""
    monkeypatch.setenv("LETTERS", request.param)
    return request.param


both_languages = pytest.mark.parametrize("_spoken", ["en", "he"], indirect=True)


def say(key: str) -> str:
    return strings.t(key, SPOKEN["lang"])


class Office(Server):
    def __init__(self, agents=None, tasks=None, **settings):
        super().__init__(**{"default_lang": SPOKEN["lang"], "feature_new_look": LOOK["new"], "feature_clear_view": CLEAR["on"], **settings})
        self.source.agents = people() if agents is None else agents
        self.source.tasks = [task_file(name="T-001 טופס הזמנה", owner="developer", deadline=iso(-600), updated=iso(-60)),
                             task_file(name="T-002 בדיקת הטופס", owner="tester", status="blocked", deadline=iso(3600), updated=iso(-60))] if tasks is None else tasks

    def control(self, what: str) -> None:
        if what == "developer_idle":
            self.source.agents = people(developer={"state": "idle"})
        elif what == "designer_working":
            self.source.agents = people(developer={"state": "idle"}, designer={"state": "working"})
        elif what == "developer_working":
            self.source.agents = people()
        elif what == "tester_off":
            self.source.agents = people(tester={"state": "off"})
        else:
            super().control(what)

    def run(self, steps, viewport="390x844", **env):
        full = {**os.environ, "PLAYWRIGHT_PATH": PLAYWRIGHT, "VIEWPORT": viewport, "SCHEME": "light", **env}
        done = subprocess.run(["node", str(RUNNER), f"http://127.0.0.1:{self.port}", json.dumps(steps)],
                              capture_output=True, text=True, timeout=240, env=full)
        assert done.returncode == 0, done.stderr[-2500:]
        return json.loads(done.stdout.strip().splitlines()[-1])


def figure(snap, name):
    return next(f for f in snap["figures"] if f["id"] == name)


def clean(result):
    """Console lines that matter: everything except the driver's note about the test's own pixel read."""
    return [line for line in result["console"] if "ReadPixels" not in line]


def near(a, b, tolerance=0.02):
    return abs(a - b) <= tolerance


# How often the page asked for a frame in four seconds in which nothing happens. (Not whether one is waiting at one moment: the page
# draws again 0.25 and 1 second after the first picture, and once after each look at the board, every 5 seconds.)
FRAMES_AT_REST = "new Promise((done) => { const real = window.requestAnimationFrame.bind(window); let asked = 0; window.requestAnimationFrame = (draw) => { asked += 1; return real(draw); }; setTimeout(() => { window.requestAnimationFrame = real; done(asked); }, 4000); })"


def test_the_scene_draws_and_everyone_is_where_the_data_says():
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"wait": 1500}, {"probe": FRAMES_AT_REST}])
    start = result["snaps"]["start"]
    assert start["canvas"] and not start["skeleton"] and start["no3d"] == ""
    pixels = start["pixels"]
    assert pixels["colours"] >= 12 and pixels["width"] >= 390                  # a real picture, not one flat colour
    assert pixels["top"] == BG                                                 # the sky is exactly the page's --bg
    assert pixels["middle"] != pixels["top"]                                   # the floor plan, in the middle of the view
    assert start["stats"]["triangles"] > 500 and start["stats"]["figures"] == 4
    assert result["probes"] and result["probes"][-1] <= 2                      # at rest: at most the frame after a look at the board, and never one after another
    assert start["stats"]["zones"] == by_look(["ביקורת", "פיתוח", "הנהלה"], ["ביקורת", "פיתוח"]) and start["stats"]["desks"] == by_look(4, 3)      # the VP has a room in the new look
    # zone cells in order (1,0), (0,0), (2,0); within פיתוח (written "בנייה" on this old board), designer has slot 0 and developer slot 1
    developer, designer, tester, manager = (figure(start, n) for n in ("developer", "designer", "tester", "manager"))
    assert developer["place"] == "seat" and developer["sitting"] and near(developer["x"], 4) and near(developer["z"], 9.45)
    assert tester["place"] == "approach" and not tester["sitting"] and near(tester["x"], 12) and near(tester["z"], 8.9)
    assert designer["place"] == "break" and near(designer["x"], break_place(0)[0]) and near(designer["z"], break_place(0)[1])        # spot number 0
    assert manager["place"] == "meeting" and near(manager["x"], by_look(11.5, 16)) and near(manager["z"], by_look(1.6, 4.45))       # spot number 2; round the tables the first chair that is free
    assert all(f["phase"] == "still" for f in start["figures"])                # nobody walks in on the first load
    # the developer owns a late task and the tester is blocked: both show their strip from across the office
    assert developer["text"]["strip"] == "באיחור של 10 דקות" and developer["text"]["late"] is True
    assert tester["text"]["strip"] == he("state_blocked")
    assert manager["text"] == {"name": "סמנכ״ל", "second": "בישיבה", "strip": "", "late": False}
    assert designer["text"]["second"] == he("state_idle")              # no doing sentence: the state word
    assert start["visitor"]["above"] is True                                    # the opening view is from above
    assert all(f["inView"] and f["tag"] for f in start["figures"])             # everyone in view, each with a name tag
    assert start["ceo"] == he("office_ceo_go") and start["navList"] == "/" and start["stick"] is False
    assert start["viewButton"] == he("office_view_walk") and start["notices"]["visible"] is False
    assert start["title"] == "(1 באיחור) " + he("office_title") and start["live"] == ""
    assert start["overflow"] == 0 and clean(result) == [] and result["failed"] == []


def test_a_state_change_makes_a_figure_walk_and_arrive():
    with Office() as office:
        result = office.run([
            {"goto": "/office", "snap": "start"},
            {"control": "developer_idle", "waitPoll": True, "wait": 1500, "snap": "moving"},
            {"waitStill": 60000, "snap": "arrived"},
            {"control": "designer_working", "waitPoll": True, "wait": 1200, "snap": "second"},
            {"waitStill": 60000, "snap": "seated"},
        ])
    moving, arrived, seated = (result["snaps"][k] for k in ("moving", "arrived", "seated"))
    walker = figure(moving, "developer")
    assert walker["phase"] in ("up", "walk") and walker["place"] == "break" and walker["at"] == "seat"
    assert not near(walker["z"], 9.45, 0.2) or not near(walker["x"], 4, 0.2)   # it has left the chair and is on its way
    assert moving["stats"]["drawing"] is True
    assert "מפתח: " + he("state_idle") in moving["live"]               # announced for screen readers
    there = figure(arrived, "developer")
    assert there["phase"] == "still" and there["at"] == "break" and there["sitting"] is by_look(False, True)      # the new look has stools
    assert near(there["x"], break_place(1)[0]) and near(there["z"], break_place(1)[1])      # break spot number 1
    assert arrived["stats"]["drawing"] is False                                # a still scene draws no frames
    assert figure(result["snaps"]["second"], "designer")["phase"] in ("walk", "up", "down")
    sitter = figure(seated, "designer")
    assert sitter["phase"] == "still" and sitter["at"] == "seat" and sitter["sitting"] and near(sitter["x"], 2) and near(sitter["z"], 9.45)
    assert clean(result) == []


def test_a_refresh_does_not_send_somebody_who_is_walking_back_to_the_aisle():
    """Each refresh of the data (every five seconds) made a new route from the aisle, although the place was the same:
    somebody already in the room turned round, went out and came in again, until the 60 second limit put them down."""
    watch = """(async () => { const out = [], from = performance.now();
      while (performance.now() - from < 45000) { const f = window.__office.figures().find((one) => one.id === 'developer'); out.push([f.x, f.z]); if (f.phase === 'still') { break; } await new Promise((done) => setTimeout(done, 100)); }
      return out; })()"""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"control": "developer_idle", "waitPoll": True}, {"probe": watch}])
    way = result["probes"][0]
    walked = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(way, way[1:]))
    assert near(way[-1][0], break_place(1)[0]) and near(way[-1][1], break_place(1)[1]) and walked < by_look(36, 50), walked


def test_an_agent_that_goes_off_walks_out_and_is_removed():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"control": "tester_off", "waitPoll": True, "wait": 1000, "snap": "leaving"},
                             {"waitStill": 60000, "snap": "gone"}])
    assert figure(result["snaps"]["leaving"], "tester")["place"] == "leaving"
    assert [f["id"] for f in result["snaps"]["gone"]["figures"]] == ["developer", "manager", "designer"]
    assert result["snaps"]["gone"]["stats"]["desks"] == by_look(4, 3)          # the desk stays, empty
    assert clean(result) == []


def test_a_figure_and_a_panel_row_both_open_the_right_card():
    with Office() as office:
        result = office.run([
            {"goto": "/office#a-tester", "wait": 900, "snap": "by_address"},
            {"press": "Escape", "snap": "closed"},
            {"tapFigure": "tester", "snap": "by_tap"},
            {"press": "Escape", "snap": "closed_again"},
            {"click": "#ceo-go", "wait": 900, "snap": "panel"},
            {"click": '.row[data-id="developer"] .row__link', "wait": 900, "snap": "by_row"},
            {"press": "Escape", "snap": "end"},
        ])
    snaps = result["snaps"]
    for name in ("by_address", "by_tap"):
        card = snaps[name]["card"]
        assert card["id"] == "tester" and card["name"] == "בודק" and card["badges"] == [he("state_blocked")], name
        assert card["facts"] == {"tokens": "64,900", "actions": "9", "returns": he("returns_none")}
        assert card["doing"] == "מחכה לטופס" and card["meta"][:2] == [he("rank_worker"), "ביקורת"]
        assert snaps[name]["hash"] == "#a-tester" and snaps[name]["focus"] == "card-h" and snaps[name]["panel"] is None
    assert near(snaps["by_address"]["visitor"]["x"], 12) and near(snaps["by_address"]["visitor"]["z"], 11.4)   # 2.5 m in front of it
    assert snaps["closed"]["card"] is None and snaps["closed"]["hash"] == ""
    assert snaps["closed_again"]["focus"] == "scene"                           # focus goes back to the canvas
    panel = snaps["panel"]["panel"]
    assert [row["id"] for row in panel["rows"]] == ["developer", "tester", "manager", "designer"]     # trouble order
    assert panel["rows"][0]["badges"] == ["באיחור של 10 דקות"] and panel["rows"][1]["badges"] == [he("state_blocked")]
    assert panel["rows"][2]["badges"] == [] and panel["rows"][2]["meta"] == he("state_meeting")
    assert panel["rows"][0]["href"] == "#a-developer" and panel["toggle"] == he("refresh_pause")
    assert snaps["panel"]["visitor"]["inCeoRoom"] and snaps["panel"]["ceo"] == he("office_ceo_back")
    assert snaps["panel"]["focus"] == "panel-h" and snaps["panel"]["card"] is None
    card = snaps["by_row"]["card"]
    assert snaps["by_row"]["panel"] is None                                    # never one sheet on top of the other
    assert card["id"] == "developer" and card["badges"] == ["באיחור של 10 דקות"]
    assert card["facts"] == {"tokens": "200,507", "actions": "18", "returns": "הוחזר פעמיים"}
    assert card["lessons"] == ["להריץ את כל הבדיקות", "לעדכן את התיעוד"]
    assert card["tasks"][0].startswith("T-001 טופס הזמנה") and "באיחור של 10 דקות" in card["tasks"][0]
    assert snaps["by_row"]["hash"] == "#a-developer" and not snaps["by_row"]["visitor"]["inCeoRoom"]
    assert snaps["end"]["card"] is None and snaps["end"]["focus"] == "ceo-go" and snaps["end"]["hash"] == ""
    assert clean(result) == []


def test_the_keyboard_alone_reaches_the_panel_a_card_and_back():
    with Office() as office:
        result = office.run([
            {"goto": "/office"},
            {"press": "Tab", "snap": "first"},
            {"press": ["Tab"] * 9, "snap": "on_canvas"},                            # the page's buttons first, then the scene (section 20.1)
            {"hold": ["ArrowUp", 1000], "snap": "walked"},
            {"hold": ["ArrowLeft", 500], "snap": "turned"},
            {"press": ["Shift+Tab"] * 5, "snap": "on_button"},
            {"press": "Enter", "wait": 900, "snap": "panel"},
            {"press": ["Tab"] * 3, "snap": "on_row"},                                # past the sheet's height and "Close" (section 21.5)
            {"press": "Enter", "wait": 900, "snap": "card"},
            {"press": "Escape", "snap": "back"},
            {"focus": "#scene"}, {"press": "KeyQ", "snap": "facing"},
            {"press": "Enter", "snap": "card_by_enter"},
            {"press": "Escape", "snap": "end"},
        ])
    snaps = result["snaps"]
    assert snaps["first"]["focus"] == "a11y-open" and snaps["on_canvas"]["focus"] == "scene"
    assert snaps["walked"]["visitor"]["above"] is False                        # the first step walks in at the entrance
    assert snaps["walked"]["visitor"]["z"] < 21 and near(snaps["walked"]["visitor"]["x"], 15, 0.05)       # about 3 m forward
    assert 0.5 < snaps["turned"]["visitor"]["yaw"] < 1.1                                                   # about 45 degrees to the left
    assert snaps["on_button"]["focus"] == "ceo-go"
    assert snaps["panel"]["panel"] is not None and snaps["panel"]["focus"] == "panel-h"
    assert snaps["on_row"]["focusRow"] == "developer"
    assert snaps["card"]["card"]["id"] == "developer" and snaps["card"]["focus"] == "card-h"
    assert snaps["back"]["card"] is None and snaps["back"]["focus"] == "ceo-go"
    assert snaps["facing"]["focused"] == "developer"                           # the one the outline is drawn on
    assert snaps["card_by_enter"]["card"]["id"] == "developer"
    assert snaps["end"]["focus"] == "scene" and clean(result) == []


def test_both_ways_of_moving_work_and_the_choice_is_remembered():
    with Office() as office:
        result = office.run([
            {"goto": "/office", "snap": "start"},
            {"tapFloor": [15, 14], "wait": 1000, "snap": "down"},                # from above, a tap goes down to that spot
            {"turnTo": 0},                                                        # face north
            {"tapFloor": [15, 3], "waitStill": 20000, "snap": "tapped"},         # at eye level, a tap walks there (through the door)
            {"click": "#move-open", "snap": "sheet"}, {"click": 'input[name="move"][value="stick"]', "snap": "chosen"},
            {"press": "Escape", "snap": "closed"},
            {"tapFloor": [15, 1], "wait": 1200, "snap": "tap_ignored"},
            {"dragEl": ["#stick", 0, -40, 1000], "snap": "pushed"},
            {"goto": "/office", "snap": "reloaded"},
            {"click": "#move-open"}, {"click": 'input[name="move"][value="tap"]', "snap": "tap_again"},
        ], TOUCH="1")
    snaps = result["snaps"]
    assert snaps["start"]["move"] == "tap" and snaps["start"]["stick"] is False and snaps["start"]["stats"]["mode"] == "tap"
    assert snaps["start"]["moveButton"] == he("move_setting") + ": " + he("move_tap")      # on the scene, saying what is chosen (O8)
    down = snaps["down"]["visitor"]
    assert down["above"] is False and near(down["x"], 15, 0.1) and near(down["z"], 14, 0.1) and near(down["y"], 1.6)
    assert sum(f["inView"] for f in snaps["down"]["figures"]) >= 1             # facing into the office, at people (review X4)
    assert near(snaps["tapped"]["visitor"]["z"], 3, 0.1) and near(snaps["tapped"]["visitor"]["x"], 15, 0.1)
    assert snaps["sheet"]["settings"] is True and snaps["sheet"]["panel"] is None and snaps["sheet"]["focus"] == "settings-h"
    assert not snaps["sheet"]["visitor"]["inCeoRoom"]                          # reached without going through the CEO room
    assert snaps["chosen"]["move"] == "stick" and snaps["chosen"]["stats"]["mode"] == "stick" and snaps["chosen"]["stick"] is True
    assert snaps["closed"]["settings"] is False and snaps["closed"]["focus"] == "move-open"
    assert snaps["closed"]["moveButton"] == he("move_setting") + ": " + he("move_stick")
    assert near(snaps["tap_ignored"]["visitor"]["z"], 3, 0.1)                  # with the joystick chosen a floor tap does not walk
    assert snaps["pushed"]["visitor"]["z"] < 2                                 # the stick pushed forward walks forward
    assert snaps["reloaded"]["move"] == "stick" and snaps["reloaded"]["stick"] is True      # remembered on the device
    assert snaps["tap_again"]["move"] == "tap" and snaps["tap_again"]["stick"] is False     # and it takes effect at once
    assert clean(result) == []


def test_without_webgl_there_is_one_plain_line_and_a_link():
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"click": "#nav-list", "wait": 500, "snap": "list"}], NOWEBGL="1")
    start = result["snaps"]["start"]
    assert start["no3d"] == he("office_no_3d") + " " + he("nav_list") and start["no3dLink"] == "/"
    assert start["canvas"] is False and start["skeleton"] is False and start["ceo"] is None and start["figures"] is None
    assert start["viewButton"] == "" and start["moveButton"] == ""             # nothing on the page that needs the scene
    assert "script" not in start["banners"] and clean(result) == []           # a missing WebGL is not a fault of the page
    assert result["snaps"]["list"]["path"] == "/" and result["snaps"]["list"]["title"].endswith(he("app_title"))   # the link works


def test_reduced_motion_is_honoured():
    with Office() as office:
        result = office.run([
            {"goto": "/office"},
            {"control": "developer_idle", "waitPoll": True, "snap": "changed"},
            {"click": "#ceo-go", "snap": "ceo"},
        ], REDUCED="1")
    moved = figure(result["snaps"]["changed"], "developer")
    assert moved["phase"] == "still" and moved["at"] == "break" and near(moved["x"], break_place(1)[0]) and near(moved["z"], break_place(1)[1])   # there at once
    assert result["snaps"]["changed"]["stats"]["drawing"] is False
    assert result["snaps"]["ceo"]["visitor"]["inCeoRoom"] is True and by_look(2, 1.5) < result["snaps"]["ceo"]["visitor"]["z"] < 5.7 and result["snaps"]["ceo"]["visitor"]["x"] > by_look(6, 4)   # a cut, not a glide
    assert clean(result) == []


def test_clothes_tell_rank_and_department_apart():
    with Office() as office:
        result = office.run([{"goto": "/office#a-manager", "wait": 900, "snap": "manager"}])
    snap = result["snaps"]["manager"]
    looks = {f["id"]: f["look"] for f in snap["figures"]}
    assert looks["manager"]["manager"] is True and not any(looks[n]["manager"] for n in ("developer", "designer", "tester"))
    assert looks["developer"]["dept"] == looks["designer"]["dept"]            # one department, one top colour and emblem
    assert len({looks[n]["dept"] for n in ("developer", "tester", "manager")}) == 3
    assert snap["card"]["meta"][:3] == [he("state_meeting"), he("rank_manager"), "הנהלה"]   # and in words on the card
    assert clean(result) == []


def big_board(count=28, departments=9):
    states = ["working", "working", "working", "blocked", "idle", "meeting", "working"]
    return [agent_file(name=f"agent{i:02d}", role=f"תפקיד {i}", dept=f"מחלקה {i % departments + 1}", state=states[i % len(states)],
                       rank="manager" if i % 7 == 0 else "worker", task=None, doing="עובד על משימה ארוכה מאוד שצריך לקצר", updated=iso(-60),
                       tokens=1000 * i, actions=i, returns=i % 3, lessons=[]) for i in range(count)]


@pytest.mark.parametrize("count, departments", [(4, 3), (28, 9)])
def test_the_scene_stays_inside_its_budget(count, departments):
    agents = None if count == 4 else big_board(count, departments)
    with Office(agents=agents) as office:
        result = office.run([{"goto": "/office", "frameTime": 60, "snap": "start"}])
    stats = result["snaps"]["start"]["stats"]
    assert stats["figures"] == count and len(stats["zones"]) == departments and stats["notShown"] == 0
    assert stats["triangles"] <= 30000 and stats["calls"] <= 220, stats
    assert result["frameTime"] < 33, result["frameTime"]                       # at least 30 frames a second
    print(f"\nBUDGET agents={count} triangles={stats['triangles']} calls={stats['calls']} frame_ms={result['frameTime']:.2f}")
    assert clean(result) == []


def test_more_agents_than_the_cap_are_listed_but_not_drawn():
    with Office(agents=big_board(60, 9)) as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "panel"}])
    snap = result["snaps"]["panel"]
    assert snap["stats"]["figures"] == 40 and snap["stats"]["notShown"] > 0
    assert snap["panel"]["note"] == he("office_not_shown").replace("{n}", str(snap["stats"]["notShown"]))
    assert len(snap["panel"]["rows"]) == 60 and clean(result) == []


# --- the fourth review: O1 to O5, O8, O10, and the two things it asked to be tested -----------------

def rects(snap):
    return [f["rect"] for f in snap["figures"] if f["rect"]]


def overlapping(boxes):
    return [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:]
            if abs(a["x"] - b["x"]) < a["halfWidth"] + b["halfWidth"] - 1e-6 and abs(a["y"] - b["y"]) < a["halfHeight"] + b["halfHeight"] - 1e-6]


def inside(box):
    return abs(box["x"]) + box["halfWidth"] <= 1.0001 and box["y"] + box["halfHeight"] <= 1.0001 and box["y"] - box["halfHeight"] >= -1.0001


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_o1_the_opening_view_shows_where_everyone_is(viewport):
    with Office(agents=big_board(10, 4)) as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"click": "#view-toggle", "wait": 900, "snap": "walking"},
                             {"click": "#view-toggle", "wait": 900, "snap": "up_again"}], viewport=viewport)
    start = result["snaps"]["start"]
    assert start["visitor"]["above"] is True and len(start["figures"]) == 10
    assert sum(f["inView"] for f in start["figures"]) == 10                    # all ten, whole, none cut by an edge
    labels = rects(start)
    assert len(labels) == 10 and all(inside(box) for box in labels)            # each named, no label cropped
    assert overlapping(labels) == []
    xs = [f["rect"]["x"] for f in start["figures"]]; ys = [f["rect"]["y"] for f in start["figures"]]
    assert max(max(xs) - min(xs), max(ys) - min(ys)) >= 0.7                    # the team fills the view, not a corner of it
    assert all(f["tag"] for f in start["figures"])
    walking = result["snaps"]["walking"]
    assert walking["visitor"]["above"] is False and near(walking["visitor"]["x"], 15) and near(walking["visitor"]["z"], 23)
    assert walking["viewButton"] == he("office_view_over")
    assert result["snaps"]["up_again"]["visitor"]["above"] is True and result["snaps"]["up_again"]["viewButton"] == he("office_view_walk")
    assert clean(result) == []


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_o2_labels_are_not_cropped_and_do_not_cover_each_other(viewport):
    crowd = [agent_file(name=f"p{i}", role=f"תפקיד ארוך מספר {i}", dept="בנייה", state="idle", task=None, doing="", updated=iso(-60)) for i in range(6)]
    with Office(agents=crowd, tasks=[]) as office:        # six people one metre apart in the break corner
        result = office.run([{"goto": "/office#a-p2", "wait": 900}, {"press": "Escape", "snap": "close"},
                             {"focus": "#scene"}, {"hold": ["ArrowDown", 1500], "snap": "far"}], viewport=viewport)
    for name in ("close", "far"):
        snap = result["snaps"][name]
        labels = rects(snap)
        assert len(labels) >= (1 if name == "close" else 3), name
        assert all(inside(box) for box in labels), name
        assert overlapping(labels) == [], name
    far = result["snaps"]["far"]
    assert any(f["tag"] for f in far["figures"]) or len(rects(far)) == 6       # beyond the nearest, a name tag instead of nothing
    assert clean(result) == []


def test_o2_a_far_figure_has_a_name_tag_with_its_trouble_in_words():
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}])
    start = result["snaps"]["start"]
    assert all(f["tag"] and not f["bubble"] for f in start["figures"])        # from above everyone is far: tags, all of them
    assert figure(start, "developer")["text"]["late"] is True


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_o3_signs_are_upright_and_readable(viewport):
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "above"}, {"click": "#view-toggle", "wait": 900, "snap": "eye"}], viewport=viewport)
    for name in ("above", "eye"):
        signs = result["snaps"][name]["signs"]
        assert len(signs) == 6                                                 # three zones and three rooms
        assert all(sign["px"] >= 17.5 for sign in signs), name                 # never smaller than 18 px high
    assert sum(sign["shown"] for sign in result["snaps"]["above"]["signs"]) == 6
    assert sum(sign["shown"] for sign in result["snaps"]["eye"]["signs"]) >= 2      # from the entrance, at eye height
    assert "PlaneGeometry(4, 0.8)" not in (ROOT / "app" / "static" / "office.js").read_text(encoding="utf-8")   # nothing flat on the floor


@both_languages
def test_o4_on_a_phone_the_first_wall_tiles_are_readable_above_the_sheet(_spoken):
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "ceo"}])
    snap = result["snaps"]["ceo"]
    tile, sheet = snap["wall"]["tile"], snap["panelBox"]
    assert sheet["top"] >= 0.4 * 844                                           # the sheet leaves the upper part free
    assert 0 <= tile["x"] <= 390 and 60 <= tile["y"] <= sheet["top"] - 10      # the first tile (the late one) is above it, below the top row
    assert snap["wall"]["tileHeight"] >= 40                                    # large enough to read
    for row in snap["wall"]["edges"]:                                          # review U4: two whole tiles a row, the third not in view at all
        assert 0 <= row["second"] and row["east"] <= 390 and row["third"] <= 0, row
    assert snap["notices"]["height"] <= 48


@both_languages
def test_o4_on_a_desktop_the_sheet_covers_no_tile(_spoken):
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "ceo"}], viewport="1280x800")
    snap = result["snaps"]["ceo"]
    sheet = snap["panelBox"]
    assert sheet["right"] - sheet["left"] <= 381 and (sheet["left"] == 0 if SPOKEN["lang"] == "he" else sheet["right"] == 1280)        # the column is at the inline end (the left, in Hebrew)
    column = sheet["right"] if SPOKEN["lang"] == "he" else 1280 - sheet["left"]      # the wall is measured from the column's side in both
    assert snap["wall"]["west"]["x"] >= column + 8                             # the whole wall is clear of it
    assert snap["wall"]["east"]["x"] <= 1280 and snap["wall"]["tileHeight"] >= 30


def test_o5_notices_are_one_compact_line_that_opens_on_demand():
    broken = people(tester={"tokens": "many"}) + [{"name": "ghost", "description": "not json"}]
    with Office(agents=broken) as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"click": "#notices summary", "snap": "open"}])
    start, opened = result["snaps"]["start"], result["snaps"]["open"]
    # review U5: a count and the first notice's own words, not the same two opening words twice
    said = he("notices_count").replace("{n}", "2") + " · " + he("banner_problems_one").split(": ", 1)[1]
    assert start["notices"]["visible"] and start["notices"]["open"] is False and start["notices"]["summary"] == said
    assert start["notices"]["height"] <= 48 and start["notices"]["full"] == []         # one line; the full text is not on the scene
    assert opened["notices"]["open"] is True and len(opened["notices"]["full"]) == 2
    assert opened["notices"]["full"][0] == he("banner_problems_one")
    assert clean(result) == []


def luminance(colour):
    channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_o10_floor_walls_and_desks_are_clearly_different_tones(scheme):
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}], SCHEME=scheme)
    floor, wall, desk = result["snaps"]["start"]["tones"]
    assert contrast(floor, wall) >= 1.6 and contrast(wall, desk) >= 1.4 and contrast(floor, desk) >= 2.4, (floor, wall, desk)
    assert result["snaps"]["start"]["pixels"]["colours"] >= 12


def test_the_scene_comes_back_after_the_3d_context_is_lost():
    """A phone drops the context when the tab is in the background; coming back must not show a blank office."""
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "before"}, {"loseContext": 500, "wait": 300, "snap": "lost"},
                             {"wait": 1500, "snap": "after"}, {"click": "#ceo-go", "wait": 900, "snap": "still_works"}])
    before, lost, after = (result["snaps"][k] for k in ("before", "lost", "after"))
    assert lost["stats"]["lost"] is True and lost["no3d"] == ""                # not given up on yet
    assert after["stats"]["lost"] is False and after["stats"]["restored"] == 1
    assert after["canvas"] is True and after["no3d"] == "" and "script" not in after["banners"]
    assert after["pixels"]["colours"] >= 12 and after["pixels"]["top"] == BG   # a real picture again
    assert [f["id"] for f in after["figures"]] == [f["id"] for f in before["figures"]]
    assert all(f["inView"] and f["tag"] for f in after["figures"]) and after["visitor"]["above"] is True      # the view is kept
    assert (result["snaps"]["still_works"]["panel"] is not None) is by_look(True, False) and result["snaps"]["still_works"]["visitor"]["inCeoRoom"]
    assert [line for line in clean(result) if "CONTEXT_LOST" not in line and "context lost" not in line.lower()] == []


def test_a_context_that_does_not_come_back_gives_the_plain_line():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"loseContext": False, "wait": 3600, "snap": "gone"}])
    gone = result["snaps"]["gone"]
    assert gone["no3d"] == he("office_no_3d") + " " + he("nav_list") and gone["canvas"] is False and gone["ceo"] is None


def test_new_data_in_the_middle_of_a_walk_reroutes_the_figure():
    with Office() as office:
        result = office.run([
            {"goto": "/office"},
            {"control": "developer_idle", "waitPoll": True, "wait": 2500, "snap": "leaving"},
            {"control": "developer_working", "waitPoll": True, "wait": 600, "snap": "turned_back"},
            {"waitStill": 60000, "snap": "seated"},
        ])
    leaving, back, seated = (figure(result["snaps"][k], "developer") for k in ("leaving", "turned_back", "seated"))
    assert leaving["phase"] == "walk" and leaving["place"] == "break"
    assert back["place"] == "seat" and back["phase"] in ("walk", "down")       # it did not go on to the break corner first
    assert back["z"] > 7.5                                                     # still in the desk area, not in the rooms
    assert seated["phase"] == "still" and seated["at"] == "seat" and seated["sitting"] and near(seated["x"], 4) and near(seated["z"], 9.45)
    assert clean(result) == []


# ---- the fifth review ----

@pytest.mark.parametrize("where", ["above", "eye"])
def test_u1_a_touch_tap_on_a_figure_opens_its_card_and_it_stays_open(where):
    """A real touch: pointer events and then the click that the browser sends after them."""
    enter = [] if where == "above" else [{"touchEl": "#view-toggle", "wait": 1500}, {"tapFloor": [12.5, 13], "waitStill": 20000}]      # walk to 4 m from the figure
    with Office() as office:
        result = office.run([{"goto": "/office"}, *enter, {"snap": "before"}, {"touchFigure": "tester", "wait": 800, "snap": "tapped"},
                             {"touch": [195, 100], "snap": "outside"}], TOUCH="1")
    snaps = result["snaps"]
    assert snaps["before"]["visitor"]["above"] is (where == "above") and snaps["before"]["card"] is None
    assert snaps["tapped"]["card"] and snaps["tapped"]["card"]["id"] == "tester" and snaps["tapped"]["hash"] == "#a-tester"
    assert snaps["outside"]["card"] is None                                   # a tap outside the open card still closes it
    assert clean(result) == []


@both_languages
def test_u1_every_sheet_opened_by_touch_stays_open(_spoken):
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 900, "snap": "panel"},
                             {"touchEl": '.row[data-id="developer"] .row__link', "snap": "card"}, {"touch": [195, 60], "snap": "closed"},
                             {"touchEl": "#move-open", "snap": "settings"}, {"touch": [195, 60], "snap": "closed2"}], TOUCH="1")
    snaps = result["snaps"]
    assert snaps["panel"]["panel"] is not None
    assert snaps["card"]["card"]["id"] == "developer" and snaps["card"]["panel"] is None
    assert snaps["closed"]["card"] is None
    assert snaps["settings"]["settings"] is True and snaps["closed2"]["settings"] is False


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_u3_at_eye_level_signs_are_whole_capped_and_cover_nothing(viewport):
    with Office(agents=big_board(12, 4)) as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1200, "snap": "entrance"},
                             {"tapFloor": [15, 16], "waitStill": 20000, "snap": "inside"},
                             {"focus": "#scene"}, {"hold": ["ArrowLeft", 500], "snap": "turned"}, {"hold": ["ArrowLeft", 700], "snap": "turned_more"},
                             {"hold": ["ArrowUp", 1500], "snap": "walked"}], viewport=viewport)
    seen = 0
    for name, snap in result["snaps"].items():
        assert snap["visitor"]["above"] is False, name
        signs = [sign["rect"] for sign in snap["signs"] if sign["rect"]]
        seen += len(signs)
        assert all(sign["px"] <= 40.5 for sign in snap["signs"]), name         # a near sign is not drawn huge
        assert all(inside(box) for box in signs), name                         # whole: no sign crosses the top or a side
        assert overlapping(signs + rects(snap)) == [], name                    # no sign over a sign or over a figure's label
        assert all(inside(box) for box in rects(snap)), name                   # and no fragment of a label at an edge
    assert seen >= 6


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_u6_the_opening_view_frames_the_whole_plan(viewport):
    with Office(agents=big_board(10, 4)) as office:
        result = office.run([{"goto": "/office", "snap": "start"}], viewport=viewport)
    start = result["snaps"]["start"]
    corners = start["planCorners"]
    assert all(abs(c["x"]) <= 1 and abs(c["y"]) <= 1 for c in corners), corners     # no corner of the plan is cut
    width = max(c["x"] for c in corners) - min(c["x"] for c in corners); height = max(c["y"] for c in corners) - min(c["y"] for c in corners)
    assert width >= 1.7 or height >= 1.2                                              # it fills the screen one way or the other
    assert max(c["y"] for c in corners) >= 0.3 and min(c["y"] for c in corners) <= -0.3    # and sits in the middle, not in a corner
    assert sum(f["inView"] for f in start["figures"]) == 10


# ---- dragging, after the operator tried it on a real phone ----

def turn(before, after):
    return (after["visitor"]["yaw"] - before["visitor"]["yaw"] + math.pi * 3) % (math.pi * 2) - math.pi


@pytest.mark.parametrize("how, viewport", [("touchDrag", "390x844"), ("mouseDrag", "1280x800")])
def test_at_eye_level_the_view_turns_toward_the_drag(how, viewport):
    """The operator's report, 2026-12-29: a drag turned the view the other way. Fails on 5d8f8e9 by its first assertion for
    the finger (the view turned right). The mouse case passes there: the mouse already turned this way, and the
    report was about a finger; it is here so that the two stay the same."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300, "snap": "start"},
                             {how: [195, 300, -120, 0], "snap": "left"}, {how: [195, 300, 0, 100], "snap": "down"}],
                            viewport=viewport, TOUCH="1" if how == "touchDrag" else "0")
    s = result["snaps"]
    # a positive yaw is a turn to the left (the left arrow key does the same): 120 px at a quarter of a degree a pixel
    assert near(turn(s["start"], s["left"]), math.radians(30), 0.05)                     # drag left: the visitor looks left
    assert s["down"]["visitor"]["pitch"] < s["left"]["visitor"]["pitch"] - 0.2           # drag down: the visitor looks down
    assert clean(result) == []


@pytest.mark.parametrize("how, viewport", [("touchDrag", "390x844"), ("mouseDrag", "1280x800")])
def test_the_invert_setting_flips_the_drag_and_is_remembered(how, viewport):
    """The setting did not exist in 5d8f8e9, so this cannot fail there by its own assertion: it stops at the missing checkbox."""
    with Office() as office:
        result = office.run([
            {"goto": "/office"}, {"click": "#view-toggle", "wait": 1300, "snap": "start"},
            {"click": "#move-open"}, {"click": "#drag-invert", "snap": "set"}, {"press": "Escape"},
            {how: [195, 300, -120, 0], "snap": "left_inverted"}, {how: [195, 300, 0, 100], "snap": "down_inverted"},
            {"goto": "/office"}, {"click": "#view-toggle", "wait": 1300, "snap": "reloaded"},
            {how: [195, 300, -120, 0], "snap": "left_after_reload"},
        ], viewport=viewport, TOUCH="1" if how == "touchDrag" else "0")
    s = result["snaps"]
    assert s["start"]["dragInvert"] is False and s["start"]["stats"]["invert"] is False and s["set"]["dragInvert"] is True
    assert near(turn(s["set"], s["left_inverted"]), -math.radians(30), 0.05)             # inverted: the scene goes with the finger
    assert s["down_inverted"]["visitor"]["pitch"] > s["left_inverted"]["visitor"]["pitch"] + 0.2
    assert s["reloaded"]["dragInvert"] is True and s["reloaded"]["stats"]["invert"] is True       # remembered on the device
    assert near(turn(s["reloaded"], s["left_after_reload"]), -math.radians(30), 0.05)
    assert clean(result) == []


def plan_x(snap):
    return sum(c["x"] for c in snap["planCorners"]) / 4


def plan_y(snap):
    return sum(c["y"] for c in snap["planCorners"]) / 4


def test_from_above_a_finger_moves_the_plan_like_a_map_and_two_fingers_zoom():
    with Office() as office:
        result = office.run([
            {"goto": "/office", "snap": "start"},
            {"touchDrag": [195, 420, -60, 0], "snap": "left"}, {"touchDrag": [195, 420, 0, 80], "snap": "down"},
            {"pinch": [195, 420, 80, 240], "snap": "closer"}, {"pinch": [195, 420, 240, 80], "snap": "back"},
            {"touchFigure": "tester", "wait": 600, "snap": "card"}, {"press": "Escape"},
            {"click": "#move-open"}, {"click": "#drag-invert"}, {"press": "Escape"},
            {"touchDrag": [195, 420, -60, 0], "snap": "left_inverted"},
        ], TOUCH="1")
    s = result["snaps"]
    assert all(s[name]["visitor"]["above"] for name in ("start", "left", "down", "closer", "back", "left_inverted"))
    assert near(plan_x(s["left"]) - plan_x(s["start"]), -60 / 195, 0.06)            # the plan went 60 px left with the finger
    assert near(plan_y(s["down"]) - plan_y(s["left"]), -80 / 422, 0.06)             # and 80 px down (down the screen is a smaller y)
    assert near(turn(s["start"], s["down"]), 0, 0.001)                              # a drag from above never turns the view
    assert s["closer"]["visitor"]["y"] < 0.5 * s["down"]["visitor"]["y"]            # fingers apart: closer
    assert near(s["back"]["visitor"]["y"], s["down"]["visitor"]["y"], 0.15 * s["down"]["visitor"]["y"])
    assert s["card"]["card"] and s["card"]["card"]["id"] == "tester"                # a tap still opens a card after all that
    assert plan_x(s["left_inverted"]) > plan_x(s["back"]) + 0.2                     # inverted: the plan goes the other way
    assert clean(result) == []


def test_the_joystick_is_relative_to_where_the_visitor_looks():
    with Office() as office:
        result = office.run([
            {"goto": "/office"}, {"click": "#move-open"}, {"click": 'input[name="move"][value="stick"]'}, {"press": "Escape"},
            {"click": "#view-toggle", "wait": 1200}, {"focus": "#scene"}, {"hold": ["ArrowLeft", 1000], "snap": "west"},      # a quarter turn left: facing west
            {"dragEl": ["#stick", 0, -40, 800], "snap": "forward"}, {"dragEl": ["#stick", 40, 0, 800], "snap": "right"},
        ], TOUCH="1")
    s = result["snaps"]
    west, forward, right = s["west"]["visitor"], s["forward"]["visitor"], s["right"]["visitor"]
    assert near(west["yaw"], math.pi / 2, 0.2)
    assert forward["x"] < west["x"] - 1.5 and abs(forward["z"] - west["z"]) < 0.6       # up on the stick: forward, which is now west
    assert right["z"] < forward["z"] - 1.5 and abs(right["x"] - forward["x"]) < 0.6     # right on the stick: to the visitor's right, which is north


# ---- the operator's own phone, 2026-12-29: each thing reported there has a test that fails on the code as it was ----

def px(rect, screen):
    """A label's box in pixels: left, right, top, bottom."""
    w, h = screen["width"], screen["height"]
    return {"left": (rect["x"] - rect["halfWidth"] + 1) / 2 * w, "right": (rect["x"] + rect["halfWidth"] + 1) / 2 * w,
            "top": (1 - rect["y"] - rect["halfHeight"]) / 2 * h, "bottom": (1 - rect["y"] + rect["halfHeight"]) / 2 * h}


ASK_TAP = {"touchElIf": '#move-ask [data-move="tap"]'}       # the question exists only since the phone fix; answered when it is there


def desk_route():
    """Where the operator stood: at eye level south of the developer's desk, looking north at the CEO room's door.
    Rule 17: built only from what the page of 5d8f8e9 already had (the view button, a tap on the floor, the arrow
    keys for turning), so that a test using it fails on that code by its own assertion and not on the way there."""
    return [{"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300}, ASK_TAP,
            {"touchFloor": [13, 14.5], "waitStill": 20000}, {"focus": "#scene"}, {"hold": ["ArrowLeft", 1000]},
            {"touchFloor": [4.6, 14.5], "waitStill": 20000}, {"focus": "#scene"}, {"hold": ["ArrowRight", 1000]}]


def at_the_desk():
    """The same place, reached by touch alone (for the journeys)."""
    return [{"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300}, {"touchEl": '#move-ask [data-move="tap"]'},
            {"touchFloor": [13, 14.5], "waitStill": 20000}, {"touchDrag": [370, 400, -330, 0]},
            {"touchFloor": [4.6, 14.5], "waitStill": 20000}, {"touchDrag": [30, 400, 330, 0]}]


@pytest.mark.parametrize("gap", [450, 700, 1000])
@both_languages
def test_two_taps_on_the_ceo_room_button_still_end_in_the_room_with_the_list(_spoken, gap):
    """The seventh review's X1, and very likely what the operator did: the button, and the same place again a moment
    later because nothing seemed to happen. The second tap chose the row that had risen under the finger, opened
    that employee's card and took the visitor out of the room. Fails on 5d8f8e9 and on 87a2401 by its own assertion."""
    with Office(agents=big_board(12, 4)) as office:       # twelve employees, as in the review: the list reaches down to where the button is
        result = office.run([{"goto": "/office"}, {"doubleTouch": ["#ceo-go", gap], "wait": 900, "waitStill": 20000, "snap": "after"}], TOUCH="1")
    after = result["snaps"]["after"]
    assert after["card"] is None and after["hash"] == ""
    assert after["visitor"]["inCeoRoom"] is True and after["panel"] is not None and len(after["panel"]["rows"]) >= 4
    assert clean(result) == []


@both_languages
def test_nothing_of_the_list_can_be_pressed_where_the_button_that_opened_it_was(_spoken):
    with Office(agents=big_board(12, 4)) as office:
        result = office.run([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 1500, "snap": "list"},
                             {"probe": "(() => { const b = document.querySelector('#ceo-go').getBoundingClientRect(); const hit = []; for (let x = b.left + 4; x < b.right; x += 12) { for (let y = b.top + 4; y < b.bottom; y += 8) { const el = document.elementFromPoint(x, y); if (el && el.closest('a, button, input, summary, label')) { hit.push(el.tagName); } } } return hit; })()"},
                             {"touchEl": "#ceo-go", "raw": True, "wait": 900, "snap": "again"}], TOUCH="1")
    assert result["probes"][0] == []                                           # only the sheet's empty strip is over the button
    assert result["snaps"]["again"]["panel"] is not None and result["snaps"]["again"]["card"] is None and result["snaps"]["again"]["visitor"]["inCeoRoom"]


@pytest.mark.parametrize("gap", [200, 450])
def test_two_taps_on_the_view_button_go_down_once(gap):
    """Review X6: the second tap came while the visitor was still gliding down, and took them straight back up."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"doubleTouch": ["#view-toggle", gap], "wait": 700, "waitStill": 20000, "snap": "after"}], TOUCH="1")
    assert result["snaps"]["after"]["visitor"]["above"] is False


@pytest.mark.parametrize("where", ["above", "eye"])
def test_the_ceo_room_button_pressed_by_touch_takes_the_visitor_there_and_opens_the_list(where):
    """A guard, not a reproduction: in Chromium a plain touch press of this button worked before the phone fix too
    (it passes on 5d8f8e9). What the operator hit is reproduced by the two-taps test above, the quick-drag test
    below and the walk through the door; whether any of them is what Safari did is not known."""
    enter = [] if where == "above" else [{"touchEl": "#view-toggle", "wait": 1300}]
    with Office() as office:
        result = office.run([{"goto": "/office"}, *enter, {"snap": "before"}, {"touchEl": "#ceo-go", "wait": 1300, "snap": "there"},
                             {"touchEl": "#panel [data-close]", "snap": "closed"}, {"touchEl": "#ceo-go", "wait": 1300, "snap": "back"}], TOUCH="1")
    s = result["snaps"]
    assert s["before"]["visitor"]["inCeoRoom"] is False and s["before"]["visitor"]["above"] is (where == "above")
    assert s["there"]["visitor"]["inCeoRoom"] is True and s["there"]["panel"] and len(s["there"]["panel"]["rows"]) == 4
    assert s["closed"]["panel"] is None and s["closed"]["visitor"]["inCeoRoom"] is True      # closing the list does not throw the visitor out
    assert s["back"]["visitor"]["inCeoRoom"] is False and s["back"]["visitor"]["above"] is (where == "above")
    assert clean(result) == []


@pytest.mark.parametrize("button, check", [("#ceo-go", lambda snap: snap["visitor"]["inCeoRoom"] and snap["panel"] is not None),
                                           ("#view-toggle", lambda snap: snap["visitor"]["above"]),
                                           ("#move-open", lambda snap: snap["settings"] is True)])
def test_a_button_pressed_right_after_a_quick_drag_still_acts(button, check):
    """Looking around with a flick and then pressing a button: the browser swallowed that tap's click, and nothing happened."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300}, ASK_TAP,
                             {"touchDrag": [100, 400, 200, 40]}, {"touchEl": button, "wait": 1300, "snap": "pressed"}], TOUCH="1")
    assert check(result["snaps"]["pressed"])
    assert clean(result) == []


def test_two_clicks_for_one_press_do_not_throw_the_visitor_out_of_the_ceo_room():
    """What a touch screen may do: one press, two clicks. With reduced motion the jump is instant, so the second click found the visitor already in the room and took them out again."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 500}, {"twice": "#ceo-go", "wait": 600, "snap": "there"}], REDUCED="1")
    there = result["snaps"]["there"]
    assert there["visitor"]["inCeoRoom"] is True and there["panel"] is not None


def test_a_tap_on_the_floor_of_the_ceo_room_walks_in_through_the_door():
    """The default way of moving. The walk used to be a straight line, which stopped at the first wall."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300}, ASK_TAP,
                             {"touchFloor": [15, 16], "waitStill": 20000}, {"focus": "#scene"}, {"hold": ["ArrowLeft", 850]},
                             {"touchFloor": [7, 14.5], "waitStill": 20000}, {"focus": "#scene"}, {"hold": ["ArrowRight", 850], "snap": "outside"},
                             {"touchFloor": [4, 3], "waitStill": 30000, "snap": "in"}], TOUCH="1")
    s = result["snaps"]
    assert s["outside"]["visitor"]["inCeoRoom"] is False and near(s["outside"]["visitor"]["x"], 7, 0.3) and near(s["outside"]["visitor"]["z"], 14.5, 0.3)
    assert s["in"]["visitor"]["inCeoRoom"] is True and near(s["in"]["visitor"]["x"], 4, 0.8) and near(s["in"]["visitor"]["z"], 3, 0.8)     # 11 m away, round a desk and through the door
    assert clean(result) == []


@pytest.mark.parametrize("where", ["above", "eye"])
def test_a_tap_on_a_rooms_sign_goes_into_that_room(where):
    start = [{"goto": "/office"}] if where == "above" else desk_route()
    with Office() as office:
        result = office.run([*start, {"snap": "before"}, {"touchSign": he("office_ceo_go"), "wait": 1300, "waitStill": 30000, "snap": "in"}], TOUCH="1")
    s = result["snaps"]
    assert s["before"]["visitor"]["inCeoRoom"] is False
    assert s["in"]["visitor"]["inCeoRoom"] is True and s["in"]["card"] is None
    assert clean(result) == []


@pytest.mark.parametrize("viewport", ["390x844", "430x932"])
@both_languages
def test_signs_and_labels_stay_clear_of_the_pages_own_buttons(_spoken, viewport):
    with Office() as office:
        office.source.mode = "demo"                    # with the demo notice, as the operator saw it
        result = office.run([*desk_route(), {"snap": "desk"}, {"touchFloor": [4.6, 11], "waitStill": 20000, "snap": "closer"},
                             {"touchDrag": [195, 400, 0, 120], "snap": "looking_up"}], viewport=viewport, TOUCH="1")
    seen = 0
    for name, snap in result["snaps"].items():
        boxes = [px(sign["rect"], snap["screen"]) for sign in snap["signs"] if sign["rect"]] + [px(rect, snap["screen"]) for rect in rects(snap)]
        seen += len(boxes)
        for box in boxes:
            assert box["top"] >= snap["hud"]["top"] and box["bottom"] <= snap["hud"]["bottom"], (name, box, snap["hud"])
            assert box["bottom"] - box["top"] <= 110, (name, box)
        assert all(sign["px"] <= 30.5 for sign in snap["signs"]), name
    assert seen >= 4


# How wide the longest line of the developer's bubble is, measured here and not by the page: the late strip, the name, what they do.
LONGEST = """(() => { const text = window.__office.figures().find((f) => f.id === 'developer').text, ctx = document.createElement('canvas').getContext('2d'), family = getComputedStyle(document.documentElement).getPropertyValue('--font');
  return Math.max(...[['700 28px ', text.strip], ['600 36px ', text.name], ['400 28px ', text.second]].map(([font, words]) => { ctx.font = font + family; return ctx.measureText(words).width; })); })()"""


@both_languages
def test_a_bubble_is_as_large_as_its_text_and_sits_over_its_figure(_spoken, letters):
    """The operator's screenshot: a bubble almost as wide as the screen, half empty, far from its figure."""
    with Office() as office:
        result = office.run([*desk_route(), {"touchFloor": [4.6, 12.3], "waitStill": 20000, "snap": "near"}, {"probe": LONGEST}], TOUCH="1")
    snap = result["snaps"]["near"]
    developer = figure(snap, "developer")
    assert developer["bubble"] and developer["rect"]
    box, body = px(developer["rect"], snap["screen"]), snap["screens"]["developer"]
    assert box["right"] - box["left"] <= 0.62 * snap["screen"]["width"]             # not almost the whole width of the screen
    assert (box["right"] - box["left"]) / (box["bottom"] - box["top"]) <= 2.3       # "מפתח" / "בונה טופס" and the late strip: no empty half
    assert abs((box["left"] + box["right"]) / 2 - body["x"]) <= 0.5 * (box["right"] - box["left"]) + 1      # over the figure, not beside it
    assert abs(developer["box"]["w"] - (result["probes"][0] + 48)) <= 2 and developer["box"]["h"] <= 150      # its longest line and the edges, in any letters


@pytest.mark.parametrize("viewport", ["390x844", "430x932", "1280x800"])
@both_languages
def test_the_demo_notice_is_a_short_whole_label(_spoken, viewport):
    with Office() as office:
        office.source.mode = "demo"
        result = office.run([{"goto": "/office", "snap": "above"}, {"click": "#view-toggle", "wait": 1300, "snap": "eye"}], viewport=viewport)
    for name, snap in result["snaps"].items():
        notices = snap["notices"]
        assert notices["visible"] and notices["summary"] == say("banner_demo").split(":")[0], name
        assert notices["cut"] is False and notices["height"] <= 48, name               # whole, on one line
        assert snap["overflow"] <= 0, name


def test_the_screen_wall_is_not_drawn_from_where_it_cannot_be_read():
    with Office() as office:
        result = office.run([*desk_route(), {"snap": "far"}, {"touchEl": "#ceo-go", "wait": 1300, "snap": "in"}], TOUCH="1")
    assert result["snaps"]["far"]["wall"].get("shown") is False and result["snaps"]["in"]["wall"].get("shown") is True


def test_the_looking_joystick_turns_the_view_and_the_walking_one_follows_it():
    """The operator's report, 2026-12-29: there was no joystick for looking around. It did not exist in 5d8f8e9, so this
    cannot fail there by its own assertion: it stops at the question that offers the joysticks."""
    with Office() as office:
        result = office.run([
            {"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300, "snap": "asked"},
            {"touchEl": '#move-ask [data-move="stick"]', "snap": "chosen"},
            {"dragEl": ["#look-stick", 40, 0, 600], "snap": "right"}, {"dragEl": ["#look-stick", -40, 0, 1600], "snap": "left"},
            {"dragEl": ["#look-stick", 0, -40, 3000], "snap": "up"}, {"dragEl": ["#look-stick", 0, 40, 4000], "snap": "down"},
            {"dragEl": ["#stick", 0, -40, 800], "snap": "forward"},
            {"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300, "snap": "reloaded"},
        ], TOUCH="1")
    s = result["snaps"]
    assert s["asked"]["ask"] is True and s["asked"]["stick"] is False and s["asked"]["lookStick"] is False     # the question, the first time
    assert s["chosen"]["ask"] is False and s["chosen"]["stick"] is True and s["chosen"]["lookStick"] is True
    walk, look = s["chosen"]["sticks"]
    first, second = sorted((walk, look), key=lambda pad: pad["left"])
    assert first["left"] >= 0 and first["right"] <= 160 and second["left"] >= 230 and second["right"] <= 390   # one in each bottom corner
    for pad in (walk, look):                                                                                   # clear of every button
        assert all(pad["right"] <= b["left"] or pad["left"] >= b["right"] or pad["bottom"] <= b["top"] or pad["top"] >= b["bottom"] for b in s["chosen"]["buttons"])
    assert walk["right"] <= look["left"]                                                                        # walking on the left, looking on the right (review X5)
    assert s["chosen"]["padWords"] == [he("stick_walk_word"), he("stick_look_word")]
    assert -1.7 < turn(s["chosen"], s["right"]) < -0.6          # right for 0.6 s at a quarter turn a second: about 0.94, more when the machine is busy
    assert 0.9 < turn(s["right"], s["left"]) < 3.0              # and back past the start to the left
    assert near(s["up"]["visitor"]["pitch"], math.radians(20), 0.01) and near(s["down"]["visitor"]["pitch"], math.radians(-35), 0.01)   # held: stops at the limits
    before, after = s["down"]["visitor"], s["forward"]["visitor"]
    moved = (after["x"] - before["x"], after["z"] - before["z"])
    ahead = (-math.sin(before["yaw"]), -math.cos(before["yaw"]))
    assert moved[0] * ahead[0] + moved[1] * ahead[1] > 1.5 and abs(moved[0] * ahead[1] - moved[1] * ahead[0]) < 0.5      # forward is where the visitor now looks
    assert s["reloaded"]["ask"] is False and s["reloaded"]["stick"] is True and s["reloaded"]["lookStick"] is True     # asked once, remembered
    assert clean(result) == []


def test_from_above_the_looking_joystick_moves_over_the_plan():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#move-open"}, {"click": 'input[name="move"][value="stick"]'}, {"press": "Escape", "snap": "start"},
                             {"dragEl": ["#look-stick", 40, 0, 500], "snap": "right"}], TOUCH="1")
    s = result["snaps"]
    assert s["right"]["visitor"]["above"] is True and plan_x(s["right"]) < plan_x(s["start"]) - 0.3      # looking further right: the plan slides left


# ---- the user journeys of docs/office-spec.md section 15, each walked end to end by touch at 390x844 (rule 15) ----

def journey(steps, **settings):
    with Office(**settings) as office:
        result = office.run(steps, TOUCH="1")
    assert clean(result) == [] and result["failed"] == []
    return result["snaps"]


@both_languages
def test_journey_1_arriving_shows_the_whole_office_from_above(_spoken):
    s = journey([{"goto": "/office", "snap": "start"}])["start"]
    assert s["canvas"] and s["visitor"]["above"] and all(f["inView"] and f["tag"] for f in s["figures"])
    assert s["viewButton"] == say("office_view_walk") and s["ceo"] == say("office_ceo_go") and s["ask"] is False and s["overflow"] <= 0


@both_languages
def test_journey_2_looking_around_from_above(_spoken):
    s = journey([{"goto": "/office", "snap": "start"}, {"touchDrag": [250, 420, -80, 60], "snap": "moved"}, {"pinch": [195, 420, 80, 170], "snap": "closer"},
                 {"touchFigure": "manager", "wait": 600, "snap": "card"}, {"touchEl": "#card [data-close]", "snap": "closed"}])
    assert plan_x(s["moved"]) < plan_x(s["start"]) - 0.2 and plan_y(s["moved"]) < plan_y(s["start"]) - 0.05
    assert s["closer"]["visitor"]["y"] < 0.6 * s["moved"]["visitor"]["y"] and s["closer"]["visitor"]["above"]
    assert s["card"]["card"]["id"] == "manager" and s["closed"]["card"] is None and s["closed"]["visitor"]["above"]


@both_languages
def test_journey_3_entering_at_eye_level_and_looking_around(_spoken):
    s = journey([{"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300, "snap": "in"}, {"touchEl": '#move-ask [data-move="tap"]', "snap": "chosen"},
                 {"touchDrag": [300, 400, -200, 0], "snap": "left"}, {"touchDrag": [100, 400, 200, 40], "snap": "right"}, {"touchEl": "#view-toggle", "wait": 1300, "snap": "up"}])
    v = s["in"]["visitor"]
    assert not v["above"] and near(v["x"], 15) and near(v["z"], 23) and near(v["yaw"], 0) and s["in"]["ask"] and s["in"]["viewButton"] == say("office_view_over")
    assert s["chosen"]["ask"] is False and s["chosen"]["move"] == "tap"
    assert near(turn(s["chosen"], s["left"]), math.radians(50), 0.06) and near(turn(s["left"], s["right"]), -math.radians(50), 0.06)
    assert s["right"]["visitor"]["pitch"] < s["left"]["visitor"]["pitch"] and s["up"]["visitor"]["above"]


@both_languages
def test_journey_4_walking_to_a_desk_round_whatever_is_in_the_way(_spoken):
    s = journey([*at_the_desk(), {"snap": "aisle"}, {"touchFloor": [4.6, 12.3], "waitStill": 20000, "snap": "desk"}])
    assert near(s["aisle"]["visitor"]["x"], 4.6, 0.3) and near(s["aisle"]["visitor"]["z"], 14.5, 0.3)      # along the aisle, two taps and a look to each side
    v = s["desk"]["visitor"]
    assert near(v["x"], 4.6, 0.4) and near(v["z"], 12.3, 0.4)                       # beside the developer's desk
    assert figure(s["desk"], "developer")["rect"] is not None                        # and the developer is in view, labelled


@both_languages
def test_journey_5_opening_a_figures_card_and_closing_it(_spoken):
    s = journey([*at_the_desk(), {"touchFloor": [4.6, 12.3], "waitStill": 20000}, {"touchFigure": "developer", "wait": 700, "snap": "card"},
                 {"touchEl": "#card [data-close]", "snap": "closed"}, {"touchFigure": "developer", "wait": 700}, {"touch": [195, 90], "snap": "outside"}])
    card = s["card"]["card"]
    assert card["id"] == "developer" and card["name"] == {"en": "Developer", "he": "מפתח"}[SPOKEN["lang"]] and card["facts"]["tokens"] == "200,507" and len(card["lessons"]) == 2
    assert s["card"]["hash"] == "#a-developer" and s["closed"]["card"] is None and s["closed"]["hash"] == "" and s["outside"]["card"] is None


@both_languages
def test_journey_6_going_to_the_ceo_room_and_back(_spoken):
    s = journey([*at_the_desk(), {"snap": "desk"}, {"touchEl": "#ceo-go", "wait": 1300, "snap": "room"},
                 *by_look([{"touchEl": "#panel [data-close]"}], []), {"snap": "looking"}, {"touchEl": "#ceo-go", "wait": 1300, "snap": "back"}])
    assert s["room"]["visitor"]["inCeoRoom"] and bool(s["room"]["panel"]) is by_look(True, False) and s["room"]["wall"]["shown"]
    assert s["looking"]["panel"] is None and s["looking"]["ceo"] == say("office_ceo_back") and s["looking"]["visitor"]["inCeoRoom"]
    back, desk = s["back"]["visitor"], s["desk"]["visitor"]
    assert not back["inCeoRoom"] and near(back["x"], desk["x"], 0.1) and near(back["z"], desk["z"], 0.1) and s["back"]["ceo"] == say("office_ceo_go")


@both_languages
def test_journey_7_the_list_of_everyone_in_the_ceo_room(_spoken):
    s = journey([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 1300}, *open_the_list(), {"snap": "list"}])["list"]
    assert [row["id"] for row in s["panel"]["rows"]] == ["developer", "tester", "manager", "designer"]       # the ones in trouble first
    assert s["focus"] == "panel-h" and s["panelBox"]["top"] >= 0.4 * 844 and (LOOK["new"] or s["wall"]["tile"]["y"] < s["panelBox"]["top"])


@both_languages
def test_journey_8_a_card_from_the_list_and_back_to_the_room(_spoken):
    s = journey([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 1300}, *open_the_list(), {"touchEl": '.row[data-id="tester"] .row__link', "snap": "card"},
                 {"touchEl": "#card [data-close]", "snap": "closed"}, {"touchEl": "#ceo-go", "wait": 1300, "snap": "left"}])
    assert s["card"]["card"]["id"] == "tester" and s["card"]["panel"] is None
    there, who = s["card"]["visitor"], figure(s["card"], "tester")
    assert not there["inCeoRoom"] and math.hypot(there["x"] - who["x"], there["z"] - who["z"]) < 4      # the visitor now stands by that employee
    assert s["closed"]["card"] is None and s["left"]["visitor"]["inCeoRoom"] and bool(s["left"]["panel"]) is by_look(True, False)     # and the button goes back to the room and its list


@both_languages
def test_journey_9_changing_how_to_move_and_using_both_joysticks(_spoken):
    s = journey([{"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300}, {"touchEl": "#move-open", "snap": "sheet"},
                 {"touchEl": 'input[name="move"][value="stick"]'}, {"touchEl": "#drag-invert", "snap": "set"}, {"touchEl": "#settings [data-close]", "snap": "sticks"},
                 {"dragEl": ["#look-stick", -40, 0, 500], "snap": "looked"}, {"dragEl": ["#stick", 0, -40, 700], "snap": "walked"},
                 {"touchEl": "#move-open"}, {"touchEl": 'input[name="move"][value="tap"]'}, {"touchEl": "#settings [data-close]", "snap": "tap_again"}])
    assert s["sheet"]["settings"] and s["set"]["move"] == "stick" and s["set"]["dragInvert"] is True
    assert s["sticks"]["settings"] is False and s["sticks"]["stick"] and s["sticks"]["lookStick"] and s["sticks"]["moveButton"].endswith(say("move_stick"))
    assert 0.5 < turn(s["sticks"], s["looked"]) < 1.5                                # the looking stick, pushed left
    before, after = s["looked"]["visitor"], s["walked"]["visitor"]
    assert (after["x"] - before["x"]) * -math.sin(before["yaw"]) + (after["z"] - before["z"]) * -math.cos(before["yaw"]) > 1.2      # the walking stick, forward
    assert s["tap_again"]["stick"] is False and s["tap_again"]["lookStick"] is False and s["tap_again"]["move"] == "tap"


@both_languages
def test_journey_10_back_to_the_list_page(_spoken):
    s = journey([{"goto": "/office"}, {"touchEl": "#view-toggle", "wait": 1300}, {"touchEl": "#nav-list", "wait": 800, "snap": "list"}])["list"]
    assert s["path"] == "/" and s["title"].endswith(say("app_title"))


# ---- the seventh review ----

@pytest.mark.parametrize("spot", [[7, 10.5], [13, 10.5], [27, 10.5], [4, 1.6], [24, 0.8]])
def test_from_above_a_tap_on_a_desk_goes_down_beside_it(spot):
    """Review X2: a desk block, the CEO desk, the counter. The tap did nothing."""
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"tapFloor": spot, "wait": 1300, "snap": "down"}], TOUCH="1")
    start, down = result["snaps"]["start"]["visitor"], result["snaps"]["down"]["visitor"]
    assert start["above"] is True and down["above"] is False and near(down["y"], 1.6)
    assert math.hypot(down["x"] - spot[0], down["z"] - spot[1]) <= 3.2         # beside it (a tap that lands on the department's sign goes to its aisle)


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_after_going_down_from_above_someone_is_in_view(viewport):
    """Review X4: the view kept the direction the plan was seen from, which on an upright phone is a blank outer wall."""
    for spot in ([15, 14], [25, 20], [5, 20]):
        with Office() as office:
            result = office.run([{"goto": "/office"}, {"tapFloor": spot, "wait": 1300, "snap": "down"}], viewport=viewport)
        down = result["snaps"]["down"]
        assert down["visitor"]["above"] is False and sum(f["inView"] for f in down["figures"]) >= 1, spot


def test_the_wheel_zooms_from_above_at_least_two_and_a_half_times():
    """Review X7."""
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, *[{"wheel": [640, 400, -100]}] * 8, {"snap": "in"}, *[{"wheel": [640, 400, 100]}] * 10, {"snap": "out"}], viewport="1280x800")
    s = result["snaps"]
    assert s["in"]["visitor"]["above"] and s["in"]["visitor"]["y"] <= s["start"]["visitor"]["y"] / 2.5
    assert s["start"]["visitor"]["y"] * 0.95 <= s["out"]["visitor"]["y"] <= s["start"]["visitor"]["y"] * 1.11


def test_a_card_opened_by_a_tap_stays_open_when_its_close_button_comes_up_under_the_finger():
    """Standing by the developer's desk on a phone, the figure is where the card's close button will be. The tap
    opened the card and the click that the same touch sends closed it at once. Built from what 5d8f8e9 had."""
    with Office() as office:
        result = office.run([*desk_route(), {"touchFloor": [4.6, 12.3], "waitStill": 20000, "snap": "near"},
                             {"touchFigure": "developer", "wait": 800, "snap": "card"}], TOUCH="1")
    s = result["snaps"]
    assert s["near"]["card"] is None and near(s["near"]["visitor"]["z"], 12.3, 0.4)
    assert s["card"]["card"] is not None and s["card"]["card"]["id"] == "developer" and s["card"]["hash"] == "#a-developer"


# ---- the eighth review's lows ----

@both_languages
def test_y1_a_short_phone_says_how_much_of_the_list_is_below_and_keeps_the_tiles_under_the_buttons(_spoken):
    with Office(agents=big_board(12, 4)) as office:
        office.source.mode = "demo"                    # the notice makes the top row two rows high on a phone
        result = office.run([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 1500, "snap": "list"},
                             {"probe": "(() => { const p = document.querySelector('#panel'); p.scrollTop = p.scrollHeight; return p.scrollTop; })()", "wait": 300, "snap": "end"}],
                            viewport="390x664", TOUCH="1")
    s = result["snaps"]["list"]
    hidden = 12 - s["rowsShown"]
    assert 1 <= s["rowsShown"] < 12 and s["below"] == say("panel_below").replace("{n}", str(hidden))      # "8 more below", not a blank strip
    top_of_tiles = s["wall"]["tile"]["y"] - s["wall"]["tileHeight"] / 2
    assert top_of_tiles >= s["hud"]["top"] and s["wall"]["tile"]["y"] + s["wall"]["tileHeight"] / 2 <= s["panelBox"]["top"]     # whole, between the buttons and the sheet
    assert result["snaps"]["end"]["below"] == ""                               # at the end of the list the strip says nothing


def test_y2_a_sheet_is_dimmed_while_it_takes_no_press():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "raw": True, "snap": "at_once"}, {"wait": 900, "snap": "ready"}])
    assert result["snaps"]["at_once"]["quiet"] is True and result["snaps"]["ready"]["quiet"] is False


@pytest.mark.parametrize("viewport", ["1280x800", "1024x600", "390x844"])
def test_y3_the_zoom_stays_between_the_whole_plan_and_four_times_closer(viewport):
    x, y = [int(n) // 2 for n in viewport.split("x")]
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, *[{"wheel": [x, y, -100]}] * 14, {"snap": "in"}, {"wheel": [x, y, -100], "snap": "one_more"},
                             *[{"wheel": [x, y, 100]}] * 16, {"snap": "out"}, {"wheel": [x, y, 100], "snap": "out_more"}], viewport=viewport)
    s = {name: snap["visitor"] for name, snap in result["snaps"].items()}
    assert all(v["above"] for v in s.values())
    assert near(s["in"]["y"], s["start"]["y"] / 4, 0.05 * s["start"]["y"]) and near(s["one_more"]["y"], s["in"]["y"], 0.001)       # four times, and no jump past it
    assert near(s["out"]["y"], s["start"]["y"], 0.01 * s["start"]["y"]) and near(s["out_more"]["y"], s["out"]["y"], 0.001)        # back to the opening view exactly


@pytest.mark.parametrize("gap", [550, 600, 700, 800])
def test_y4_a_second_tap_at_the_end_of_the_glide_is_ignored_in_every_browser(gap):
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"doubleTouch": ["#view-toggle", gap], "wait": 700, "waitStill": 20000, "snap": "after"}], TOUCH="1")
    assert result["snaps"]["after"]["visitor"]["above"] is False


# ---- the operator's phone again: a finger held on a joystick selected its word and brought up the system's menu ----

STICKS = [{"goto": "/office"}, {"click": "#move-open"}, {"click": 'input[name="move"][value="stick"]'}, {"press": "Escape"},
          {"click": "#view-toggle", "wait": 1300}]


def test_nothing_on_the_scene_can_be_selected_or_long_pressed():
    """Fails on c955fb5 by its first assertion: there the scene's parts had `user-select: auto` and nothing stopped
    `selectstart` or `contextmenu`. (`-webkit-touch-callout` exists only on an iPhone; neither test engine reports
    it, so its presence is checked in the stylesheet, in tests/test_office.py.)"""
    with Office() as office:
        result = office.run([*STICKS, {"snap": "sticks"}, {"click": "#ceo-go", "wait": 900, "snap": "list"}], TOUCH="1")
    styles, prevented = result["snaps"]["sticks"]["styles"], result["snaps"]["sticks"]["prevented"]
    for part in ("scene", "stick", "pad", "word", "ceo", "move"):
        assert styles[part]["select"] == "none", part                           # no text selection by a held finger
    assert styles["scene"]["touch"] == "none" and styles["stick"]["touch"] == "none" and styles["pad"]["touch"] == "none"
    assert styles["ceo"]["touch"] == "manipulation" and styles["move"]["touch"] == "manipulation"      # no double-tap zoom on a button
    assert styles["word"]["pointer"] == "none"                                  # the word is not a target of its own
    for part in ("scene", "stick", "word", "ceo"):
        assert prevented[part] == [True, True], part                            # selectstart and contextmenu go nowhere
    assert result["snaps"]["list"]["styles"]["row"]["select"] != "none"        # the text of a sheet can still be selected


@pytest.mark.parametrize("start", [[0, 0], [0, 78]])
def test_a_finger_held_on_the_walking_stick_or_on_its_word_walks_and_selects_nothing(start):
    """[0, 78] is the word under the stick, where the operator's thumb rested: the hold selected the word and the
    stick did not move. Fails on c955fb5 for the word (it was not part of the stick)."""
    with Office() as office:
        result = office.run([*STICKS, {"snap": "before"},
                             {"fingerHold": {"on": "#stick", "from": start, "to": [0, -40], "ms": 1500}, "snap": "after"}], TOUCH="1")
    before, after = result["snaps"]["before"]["visitor"], result["snaps"]["after"]["visitor"]
    assert result["snaps"]["after"]["selection"] == ""
    assert before["z"] - after["z"] > 2.5 and abs(after["x"] - before["x"]) < 0.5      # 1.5 s forward from the entrance, facing north
    assert result["snaps"]["after"]["stats"]["push"] == [0, 0]                         # at rest again once the finger lifted
    assert clean(result) == []


def test_a_cancelled_touch_puts_the_stick_to_rest_and_the_next_hold_works():
    with Office() as office:
        result = office.run([*STICKS, {"fingerHold": {"on": "#stick", "from": [0, 0], "to": [0, -40], "ms": 500, "cancel": True}, "snap": "cancelled"},
                             {"wait": 600, "snap": "later"},
                             {"fingerHold": {"on": "#stick", "from": [0, 0], "to": [0, -40], "ms": 800}, "snap": "again"}], TOUCH="1")
    s = result["snaps"]
    assert s["cancelled"]["stats"]["push"] == [0, 0]
    assert near(s["later"]["visitor"]["z"], s["cancelled"]["visitor"]["z"], 0.05)      # not walking on by itself
    assert s["later"]["visitor"]["z"] - s["again"]["visitor"]["z"] > 1.2               # and the stick is not dead


def test_a_long_press_on_the_scene_selects_nothing():
    with Office() as office:
        result = office.run([*STICKS, {"fingerHold": {"on": "#scene", "from": [0, -60], "to": [0, -60], "ms": 1200}, "snap": "held"}], TOUCH="1")
    assert result["snaps"]["held"]["selection"] == "" and result["snaps"]["held"]["card"] is None


# ---- the operator's phone: open floor beside the desks that could not be walked on ----

@pytest.mark.parametrize("count, departments", [(4, 3), (10, 4), (12, 4), (28, 9)])
def test_what_stops_the_visitor_is_exactly_what_is_drawn(count, departments):
    """The drawn boxes are read back from the meshes; a grid of points 0.25 m apart over the whole plan is free to
    stand on exactly where nothing drawn is within the visitor's radius. The check is new, so on c955fb5 this stops
    at the missing check; the walk below is what fails there by its own assertion."""
    with Office(agents=None if count == 4 else big_board(count, departments)) as office:
        result = office.run([{"goto": "/office"}, {"probe": "window.__office.walkCheck(0.25)"}])
    check = result["probes"][0]
    assert check["points"] > 10000 and check["drawn"] >= 20
    assert check["blockedWithNothingDrawn"] == []          # nothing invisible stops the visitor
    assert check["freeInsideSomethingDrawn"] == []         # and nothing drawn can be walked through


PLACES = {"the floor beside the developer's desks (the operator's spot)": [7, 10.5], "the CEO room": [4, 4.3], "the meeting hall": [15, 3],
          "the break corner": [26, 3], "in front of the first department": [5, 8.5], "in front of the second": [15, 8.5],
          "in front of the third": [25, 8.5], "behind the desks": [15, 13]}
NEW_PLACES = {"the meeting hall": [21.5, 5.2], "the break corner": [31.2, 3]}       # where the new look has them (section 16.12)


@pytest.mark.parametrize("place", list(PLACES))
def test_every_room_and_department_is_reached_from_the_entrance_with_the_walking_stick_alone(place):
    """On c955fb5 the first of these fails by its own assertion: the stick stops at the edge of the department's block."""
    x, z = by_look(PLACES, {**PLACES, **NEW_PLACES})[place]
    with Office() as office:
        result = office.run([*STICKS, {"stickTo": [x, z], "snap": "there"}, {"probe": f"window.__office.way({x}, {z}).length"}], TOUCH="1")
    there = result["snaps"]["there"]["visitor"]
    assert math.hypot(there["x"] - x, there["z"] - z) < 0.6, there
    assert clean(result) == []


@pytest.mark.parametrize("place", list(PLACES))
def test_tap_to_walk_has_a_way_from_the_entrance_to_every_room_and_department(place):
    x, z = by_look(PLACES, {**PLACES, **NEW_PLACES})[place]
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300},
                             {"probe": f"(() => {{ const way = window.__office.way({x}, {z}); const end = way[way.length - 1]; return end ? Math.hypot(end.x - {x}, end.z - {z}) : null; }})()"}])
    assert result["probes"][0] is not None and result["probes"][0] < 0.3


def test_pushing_the_stick_into_a_wall_slides_along_it():
    with Office() as office:
        result = office.run([*STICKS, {"snap": "start"}, {"dragEl": ["#stick", 28, 28, 1200], "snap": "pushed"}], TOUCH="1")      # back and to the right, into the south wall
    start, pushed = result["snaps"]["start"]["visitor"], result["snaps"]["pushed"]["visitor"]
    assert pushed["x"] - start["x"] > 1.5 and abs(pushed["z"] - start["z"]) < 0.8      # stopped by the wall one way, still moving the other


# ---- the ninth review ----

# Made touch events (both engines take them): a finger on the walking stick whose end is never reported.
LOST_FINGER = """(() => {
  const pad = document.querySelector('#stick').parentElement, box = document.querySelector('#stick').getBoundingClientRect();
  const x = box.left + box.width / 2, y = box.top + box.height / 2;
  window.__finger = (kind, id, dy, on) => {
    const point = { identifier: id, clientX: x, clientY: y + dy, target: pad }, over = kind === 'end';
    const touch = new Event('touch' + kind, { bubbles: true, cancelable: true });
    Object.defineProperties(touch, { touches: { value: over ? [] : [point] }, changedTouches: { value: [point] }, targetTouches: { value: over ? [] : [point] } });
    const name = { start: 'pointerdown', move: 'pointermove', end: 'pointerup' }[kind];
    pad.dispatchEvent(new PointerEvent(name, { pointerId: 700 + id, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y + dy, bubbles: true, cancelable: true }));
    pad.dispatchEvent(touch);
  };
  window.__finger('start', 5, 0); window.__finger('move', 5, -36);
  return window.__office.stats().push;
})()"""


@pytest.mark.parametrize("next_id", [5, 6])
def test_z1_a_new_press_frees_a_stick_whose_last_touch_never_ended(next_id):
    """The next finger may carry the lost one's number (Chromium counts from 0 again) or a new one (an iPhone).
    With a new number it fails on 90ad552: the old finger was still remembered and the visitor walked on alone.
    With the same number the old code recovered too; that case is here as a guard."""
    with Office() as office:
        result = office.run([*STICKS, {"probe": LOST_FINGER, "wait": 300, "snap": "lost"},
                             {"probe": f"(() => {{ window.__finger('start', {next_id}, -20); window.__finger('end', {next_id}, -20); return window.__office.stats().push; }})()", "snap": "pressed"},
                             {"wait": 700, "snap": "later"}], TOUCH="1")
    s = result["snaps"]
    assert result["probes"][0][1] < -0.9                                        # pushed, as by a real finger
    assert s["pressed"]["stats"]["push"] == [0, 0]
    assert near(s["later"]["visitor"]["z"], s["pressed"]["visitor"]["z"], 0.05)      # and the visitor does not walk on alone


@pytest.mark.parametrize("away", ["window.dispatchEvent(new Event('blur'))", "window.dispatchEvent(new Event('pagehide'))",
                                  "Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange'))"])
def test_z1_both_sticks_rest_when_the_visitor_leaves_the_page_in_mid_hold(away):
    with Office() as office:
        result = office.run([*STICKS, {"probe": LOST_FINGER, "wait": 200},
                             {"probe": f"(() => {{ {away}; delete document.hidden; return window.__office.stats().push; }})()", "snap": "away"}, {"wait": 700, "snap": "back"}], TOUCH="1")
    assert result["probes"][0][1] < -0.9 and result["probes"][1] == [0, 0]
    assert near(result["snaps"]["back"]["visitor"]["z"], result["snaps"]["away"]["visitor"]["z"], 0.05)


def test_z1_a_touch_on_the_scene_leaves_nothing_to_the_browser_and_still_taps():
    with Office() as office:
        result = office.run([{"goto": "/office"},
                             {"probe": "(() => { const e = new Event('touchstart', { bubbles: true, cancelable: true }); document.querySelector('#scene').dispatchEvent(e); return e.defaultPrevented; })()"},
                             {"touchFigure": "tester", "wait": 900, "snap": "card"}], TOUCH="1")
    assert result["probes"][0] is True                                          # no magnifier on an iPhone
    assert result["snaps"]["card"]["card"]["id"] == "tester"                    # and a tap is still a tap


# Every employee in turn, as from the list: open the card, close it, and try to walk away with the keys.
VISIT_ALL = """(async () => {
  const pause = (ms) => new Promise((done) => window.setTimeout(done, ms)), out = [], scene = document.querySelector('#scene');
  const key = (type, code) => scene.dispatchEvent(new KeyboardEvent(type, { code, key: code, bubbles: true }));
  for (const who of window.__office.figures().map((f) => f.id)) {
    window.location.hash = '#a-' + who; await pause(120);
    document.querySelector('#card').close(); scene.focus(); await pause(60);
    const at = window.__office.visitor(), figure = window.__office.figures().find((f) => f.id === who);
    let moved = 0;
    for (const code of ['KeyS', 'KeyA', 'KeyD', 'KeyW']) {
      const before = window.__office.visitor();
      key('keydown', code); await pause(180); key('keyup', code);
      const after = window.__office.visitor();
      moved = Math.max(moved, Math.hypot(after.x - before.x, after.z - before.z));
      if (moved > 0.25) { break; }
    }
    out.push({ who, moved, away: Math.hypot(at.x - figure.x, at.z - figure.z), above: at.above, x: at.x, z: at.z });
  }
  return out;
})()"""


@pytest.mark.parametrize("count, departments", [(4, 3), (10, 4), (12, 4), (28, 4), (28, 9)])
def test_z2_after_visiting_any_employee_the_visitor_can_walk_away(count, departments):
    """Fails on 90ad552 where a department has a second row of desks: the visitor was put down inside a chair."""
    with Office(agents=None if count == 4 else big_board(count, departments)) as office:
        result = office.run([{"goto": "/office"}, {"probe": VISIT_ALL}], viewport="1280x800", REDUCED="1")
    visits = result["probes"][0]
    assert len(visits) == count
    assert [v for v in visits if v["moved"] <= 0.25] == []                      # stuck
    assert [v for v in visits if v["above"] or not 1.3 <= v["away"] <= 4.5] == []      # beside the employee, not on them and not elsewhere


def test_z3_the_office_is_on_the_screen_without_touching_anything(tmp_path):
    """What a camera would see about a second after opening, on a screen with a phone's pixel density: the floor and
    the walls. Fails on 90ad552 in WebKit: the first picture was drawn as its canvas appeared and was never shown,
    so the office stayed empty until the next poll drew it again, five seconds later or more."""
    from tests.test_no_private_data import png_pixels
    shot = tmp_path / "opening.png"
    with Office() as office:
        office.run([{"goto": "/office", "wait": 700, "shot": str(shot)}], TOUCH="1", DPR="3")
    data = shot.read_bytes()
    raw, bytes_per = png_pixels(data), 4 if data[25] == 6 else 3
    stride = 390 * 3 * bytes_per + 1
    seen = {raw[y * stride + 1 + x * bytes_per: y * stride + 1 + x * bytes_per + 3] for y in range(780, 1860, 9) for x in range(60, 1110, 11)}
    assert len(seen) >= 12                                      # (rows as they are stored in the file: an empty sky has two or three)


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
@pytest.mark.parametrize("board", ["four", "twelve", "all in the meeting"])
def test_z6_from_the_entrance_no_sign_hides_a_persons_head(board, viewport):
    """Fails on 90ad552 on a desktop with ten people in the meeting hall: a department's sign in front of it hid four of them."""
    hall = [agent_file(name=f"m{i}", role=f"תפקיד {i}", dept=["הנהלה", "בנייה", "ביקורת", "עיצוב"][i % 4], state="meeting", task=None, doing="", updated=iso(-60)) for i in range(10)]
    with Office(agents={"four": None, "twelve": big_board(12, 4), "all in the meeting": hall}[board]) as office:
        snap = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300, "snap": "eye"}], viewport=viewport)["snaps"]["eye"]
    signs = [px(sign["rect"], snap["screen"]) for sign in snap["signs"] if sign["rect"]]
    assert len(signs) >= 1
    for figure_ in snap["figures"]:
        middle, over = snap["screens"][figure_["id"]], figure_["at2"]          # the body at 1 m, and just above the head at 1.85 m
        x, y = middle["x"], over["y"] + 0.35 * (middle["y"] - over["y"])       # the head, at about 1.55 m
        assert not [box for box in signs if box["left"] <= x <= box["right"] and box["top"] <= y <= box["bottom"]], figure_["id"]


# ---- the whole team in the office (T-026): the demo board, and the same board with nine more people ----

PRESENT = [role for role in sources.DEMO_TEAM if team.COMPUTER.get(role) != "all" and role != team.PARALLEL]       # a role that waits for a computer is off (rule 21), and so is the coordinator (PARALLEL_WORK)


def whole_team(extra=0, of=None):
    """The demo board on a quiet day, whatever its size, in the language of the test; `extra` more people who are free,
    or, when it is less than nothing, so many fewer. `of`: only so many of the team, before anybody is added, for what
    depends on the number. Left out are always those on a break who joined last."""
    board = quiet_demo(datetime.now(timezone.utc), SPOKEN["lang"])
    board["agents"] = [a for a in board["agents"] if a["name"] in PRESENT]
    fewer = (len(PRESENT) - of if of is not None else 0) + max(0, -extra)
    if fewer:
        free = [a["name"] for a in board["agents"] if json.loads(a["description"])["state"] == "idle"][-fewer:]
        assert len(free) == fewer
        board["agents"] = [a for a in board["agents"] if a["name"] not in free]
    more = [agent_file(name=f"extra-{i}", role=f"{say('state_idle')} {i}", dept=json.loads(board["agents"][-1]["description"])["dept"],
                       state="idle", task=None, doing="", updated=iso(-60)) for i in range(extra)]
    return {"agents": board["agents"] + more, "tasks": board["tasks"]}


TO_45 = 45 - len(PRESENT)
sizes = pytest.mark.parametrize("extra", [0, TO_45], ids=["the team", "45 people"])


def states_of(board):
    return {a["name"]: json.loads(a["description"])["state"] for a in board["agents"]}


@sizes
def test_the_break_corner_takes_everybody_who_is_free_and_keeps_a_way_through(extra):
    board = whole_team(extra)
    with Office(**board) as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"probe": "window.__office.walkCheck(0.5)"}])
    snap, states = result["snaps"]["start"], states_of(board)
    resting = [f for f in snap["figures"] if f["place"] == "break"]
    drawn = min(sum(state == "idle" for state in states.values()), 40 - sum(state != "idle" for state in states.values()))
    assert len(resting) == drawn >= 20
    for i, one in enumerate(resting):
        assert all(math.hypot(one["x"] - two["x"], one["z"] - two["z"]) >= 0.8 for two in resting[i + 1:]), one      # nobody inside another
        assert 22.05 + 0.3 <= one["x"] <= 29.95 - 0.3 and 0.8 + 0.3 <= one["z"] <= 5.95 - 0.3, one                    # nor in a wall or the counter
        assert abs(one["x"] - 26) >= 0.6, one                                                                       # a way 1.2 m wide or more to the counter
    assert result["probes"][0]["freeInsideSomethingDrawn"] == []


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
@sizes
@both_languages
def test_names_stay_readable_with_a_crowd_on_a_break(_spoken, extra, viewport):
    """From above and from the entrance: no label covers another, everybody who is late, blocked, working or in the small
    meeting is named, somebody on a break only right over their own head, and the sign says how many are there."""
    board = whole_team(extra)
    with Office(**board) as office:
        result = office.run([{"goto": "/office", "snap": "above"}, {"click": "#view-toggle", "wait": 1300, "snap": "entrance"}], viewport=viewport)
    states = states_of(board)
    free = sum(state == "idle" for state in states.values())
    for name, snap in result["snaps"].items():
        height = snap["screen"]["height"]
        labels = [f["rect"] for f in snap["figures"] if f["rect"]] + [sign["rect"] for sign in snap["signs"] if sign["rect"]]
        assert overlapping(labels) == [], name
        for f in snap["figures"]:
            if states[f["id"]] != "idle" and f["inView"]:
                assert f["rect"], (name, f["id"])
            if states[f["id"]] == "idle" and f["tag"] and name == "above":
                foot = (1 - f["rect"]["y"] + f["rect"]["halfHeight"]) / 2 * height
                assert abs(foot - f["at2"]["y"]) <= 25, (name, f["id"])
    signs = {sign["name"]: sign for sign in result["snaps"]["above"]["signs"]}
    assert signs[say("office_room_break")]["text"].endswith(f" {free}") and signs[say("office_room_break")]["rect"]
    assert signs[say("office_room_meeting")]["text"].endswith(" 3")
    assert clean(result) == []


def test_somebody_on_a_break_is_named_when_the_visitor_comes_to_them():
    board = whole_team()
    free = [name for name, state in states_of(board).items() if state == "idle"]
    steps = [{"goto": "/office"}]
    for name in free:
        steps += [{"probe": f"(() => {{ window.location.hash = '#a-{name}'; }})()", "wait": 150}, {"press": "Escape", "wait": 100, "snap": name}]
    with Office(**board) as office:
        result = office.run(steps, REDUCED="1")
    drawn = {f["id"] for f in result["snaps"][free[0]]["figures"]}
    assert len(drawn) == min(by_look(40, 60), len(PRESENT))       # the others are in the list only
    free = [name for name in free if name in drawn]
    assert len(free) >= 20 and [name for name in free if not figure(result["snaps"][name], name)["rect"]] == []
    crowd = result["snaps"][free[0]]["figures"]
    for name in free:                                   # and the visitor is not put down inside a colleague
        at = result["snaps"][name]["visitor"]
        assert min(math.hypot(at["x"] - f["x"], at["z"] - f["z"]) for f in crowd) >= 0.49, name


@sizes
def test_the_budget_holds_for_the_whole_team(extra):
    with Office(**whole_team(extra)) as office:
        result = office.run([{"goto": "/office", "frameTime": 60, "snap": "start"}])
    stats = result["snaps"]["start"]["stats"]
    assert stats["figures"] == min(by_look(40, 60), len(PRESENT) + extra)       # (the new look's lighter figures allow 60: section 16.5)
    assert stats["triangles"] <= 30000 and stats["calls"] <= 220, stats
    assert result["frameTime"] < 33, result["frameTime"]
    print(f"\nBUDGET whole team +{extra}: triangles={stats['triangles']} calls={stats['calls']} frame_ms={result['frameTime']:.2f}")


@sizes
def test_z2_after_visiting_anybody_of_the_whole_team_the_visitor_can_walk_away(extra):
    with Office(**whole_team(extra)) as office:
        result = office.run([{"goto": "/office"}, {"probe": VISIT_ALL}], viewport="1280x800", REDUCED="1")
    visits = result["probes"][0]
    assert len(visits) == min(by_look(40, 60), len(PRESENT) + extra)
    assert [v for v in visits if v["moved"] <= 0.25] == []
    assert [v for v in visits if v["above"] or not 1.3 <= v["away"] <= 6] == []


@both_languages
def test_with_45_people_only_those_on_a_break_are_counted_instead_of_drawn(_spoken):
    board = whole_team(7, of=38)                                                              # twelve of them in one department: ten blocks of desks
    states = states_of(board)
    with Office(**board) as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "panel"}])
    snap = result["snaps"]["panel"]
    drawn = {f["id"] for f in snap["figures"]}
    assert len(drawn) == 40 and {name for name, state in states.items() if state != "idle"} <= drawn
    note, no_sign = snap["panel"]["note"].split(" · ")
    assert note == say("office_more_break").replace("{n}", "5")
    assert no_sign.startswith(say("office_no_sign_one").split("{")[0])                     # so many people take ten blocks, and there are nine
    rows = [states[row["id"]] for row in snap["panel"]["rows"]]
    assert len(rows) == 45 and rows[:2] == ["working", "blocked"] and snap["panel"]["rows"][0]["badges"]      # the late one, the blocked one
    assert rows[2:] == ["working"] * 7 + ["meeting"] * 3 + ["idle"] * 33
    assert snap["wall"]["people"] == 41 and snap["wall"]["besides"] == 4                    # 42 tiles: 41 people and "and 4 more"


@sizes
@both_languages
def test_every_name_on_the_screen_wall_stays_inside_its_tile(_spoken, extra):
    with Office(**whole_team(extra)) as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900}, {"probe": "window.__office.wallGaps()"}])
    assert result["probes"][0] == []


def test_somebody_who_works_is_in_the_office_however_many_departments_there_are():
    """Nine blocks of desks for fourteen departments: the ones left over sit at free desks elsewhere."""
    with Office(agents=[a for a in big_board(28, 14)]) as office:
        result = office.run([{"goto": "/office", "snap": "start"}])
    snap = result["snaps"]["start"]
    assert snap["stats"]["figures"] == 28 and snap["stats"]["notShown"] == 0
    seats = [(round(f["x"], 2), round(f["z"], 2)) for f in snap["figures"] if f["sitting"]]
    assert len(seats) == len(set(seats)) == 16


# Every person in turn: visit them as from the list, close the card, then press on them on the scene. The press is a real
# pointer event at the middle of what is drawn of them. `where`: how high on the body, in metres above their floor.
TAP_ALL = """(async (where) => {
  const pause = (ms) => new Promise((done) => window.setTimeout(done, ms)), out = [], scene = document.querySelector('#scene'), card = document.querySelector('#card');
  let n = 1;
  for (const who of window.__office.figures().map((f) => f.id)) {
    window.location.hash = '#a-' + who; await pause(120);
    card.close(); await pause(500);                                  // (past the moment in which a second press is ignored)
    const figure = window.__office.figures().find((f) => f.id === who), at = window.__office.point(figure.x, where - (figure.sitting ? 0.33 : 0), figure.z), before = window.__office.visitor();
    const event = (type) => new PointerEvent(type, { pointerId: 40 + n, pointerType: 'touch', isPrimary: true, clientX: at.x, clientY: at.y, bubbles: true, cancelable: true });
    scene.dispatchEvent(event('pointerdown')); scene.dispatchEvent(event('pointerup')); n += 1; await pause(250);
    const after = window.__office.visitor();
    out.push({ who, opened: card.open ? card.getAttribute('data-id') : null, walked: window.__office.stats().walking || Math.hypot(after.x - before.x, after.z - before.z) > 0.02 });
    if (card.open) { card.close(); } await pause(60);
  }
  return out;
})(%s)"""


@pytest.mark.parametrize("where", [1.5, 1.05], ids=["head", "chest"])
@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
@sizes
def test_a_tap_on_the_person_just_visited_opens_that_persons_card(extra, viewport, where):
    """The tester, 2026-12-29, on 6c85fef: of the 36 people 16 opened a neighbour's card and 2 opened none and walked away."""
    with Office(**whole_team(extra)) as office:
        result = office.run([{"goto": "/office"}, {"probe": TAP_ALL % where}], viewport=viewport, TOUCH="1", REDUCED="1")
    taps = result["probes"][0]
    assert len(taps) == min(40, len(PRESENT) + extra)
    assert [tap for tap in taps if tap["opened"] != tap["who"] or tap["walked"]] == []


@both_languages
def test_a_real_touch_on_people_in_the_crowd_opens_their_own_cards(_spoken):
    """The same by the browser's own touch, in both languages (names and signs have other sizes and places in each)."""
    board = whole_team(of=38)                     # everybody has a figure, in the look that draws 40 too
    chosen = ["sales", "librarian", "devops", "manager", "backend-developer", "accessibility-and-privacy"]
    steps = [{"goto": "/office"}]
    for who in chosen:
        steps += [{"probe": f"(() => {{ window.location.hash = '#a-{who}'; }})()", "wait": 200}, {"press": "Escape", "wait": 700},
                  {"touchFigure": who, "wait": 300, "snap": who}, {"press": "Escape", "wait": 500}]
    with Office(**board) as office:
        result = office.run(steps, TOUCH="1", REDUCED="1")
    assert {who: (result["snaps"][who]["card"] or {}).get("id") for who in chosen} == {who: who for who in chosen}


def test_somebody_alone_is_easy_to_press_and_the_floor_beside_them_is_still_the_floor():
    """At eye level a finger 18 px beside the middle of somebody small and far away still opens the card; a metre away it walks."""
    far = [agent_file(name=name, role=name, dept="בנייה", state="off", task=None, doing="", updated=iso(-60)) for name in ("a1", "a2", "a3", "a4")] + [
        agent_file(name="alone", role="לבד", dept="בנייה", state="working", task=None, doing="", updated=iso(-60))]      # the second row of desks, 12 m from the entrance
    probe = """(async () => {
      const f = window.__office.figures()[0], scene = document.querySelector('#scene'), at = window.__office.point(f.x, 0.9, f.z);
      const press = (x, y) => ['pointerdown', 'pointerup'].forEach((type) => scene.dispatchEvent(new PointerEvent(type, { pointerId: 77, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, bubbles: true })));
      press(at.x + 18, at.y); await new Promise((done) => setTimeout(done, 300));
      return document.querySelector('#card').open ? document.querySelector('#card').getAttribute('data-id') : null;
    })()"""
    with Office(agents=far) as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}, {"probe": probe}, {"press": "Escape", "wait": 500, "snap": "before"},
                             {"touchFloor": [15, 19], "wait": 1500, "snap": "after"}], TOUCH="1")
    assert result["probes"][0] == "alone"
    before, after = result["snaps"]["before"]["visitor"], result["snaps"]["after"]["visitor"]
    assert result["snaps"]["after"]["card"] is None and before["z"] - after["z"] > 1.5


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_somebody_visited_in_a_narrow_place_is_in_view_from_head_to_feet(viewport):
    """The tenth review, A3: three people were visited from so near that their feet were below the view or behind the buttons."""
    names = ["architect", "code-reviewers", "infrastructure-specialist", "sales"]
    steps = [{"goto": "/office"}]
    for name in names:
        steps += [{"probe": f"(() => {{ window.location.hash = '#a-{name}'; }})()", "wait": 200}, {"press": "Escape", "wait": 200, "snap": name},
                  {"probe": f"(() => {{ const f = window.__office.figures().find((one) => one.id === '{name}'); return window.__office.point(f.x, 0, f.z).y; }})()"}]
    with Office(**whole_team(of=38)) as office:
        result = office.run(steps, viewport=viewport, REDUCED="1")
    feet = result["probes"][1::2]
    for name, y in zip(names, feet):
        snap = result["snaps"][name]
        assert figure(snap, name)["inView"], name
        assert y <= snap["hud"]["bottom"], (name, y, snap["hud"]["bottom"])


@pytest.mark.parametrize("viewport", ["320x568", "390x844", "1280x800"])
def test_h1_the_row_that_has_the_focus_is_never_under_the_strip_at_the_foot_of_the_list(viewport):
    """The accessibility review of 098020f: 7 of 36 rows at 390x844 and 12 at 320x568 were hidden while they had the focus."""
    walk = """(async () => {
      const strip = document.querySelector('#panel .sheet__rest'), sheet = document.querySelector('#panel'), out = [];
      const links = [...sheet.querySelectorAll('.row__link')];
      for (const link of links.concat([...links].reverse())) {
        link.focus(); await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
        const row = link.closest('.row').getBoundingClientRect(), box = sheet.getBoundingClientRect(), bar = strip.getBoundingClientRect();
        const floor = bar.height ? Math.min(bar.top, box.bottom) : box.bottom;
        if (row.bottom > floor + 1 || row.top < box.top - 1) { out.push([link.textContent, Math.round(row.bottom - floor), Math.round(row.top - box.top)]); }
      }
      return [links.length, out];
    })()"""
    with Office(**whole_team()) as office:
        count, hidden = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 1000}, {"probe": walk}], viewport=viewport)["probes"][0]
    assert count == len(PRESENT) and hidden == []


# ---- buttons that share the screen: 400% zoom (accessibility review, WCAG 1.4.10) and a phone held sideways (mobile review, M2) ----

CUT_WORDS = """[...document.querySelectorAll('.hud .btn, .hud .lang a')].filter((e) => e.getClientRects().length && e.scrollWidth > e.clientWidth + 1).map((e) => e.textContent)"""
BOXES = """(() => {
  const box = (sel) => { const el = document.querySelector(sel); if (!el || !el.getClientRects().length) { return null; } const r = el.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }; };
  return Object.fromEntries(Object.entries({ lang: '.lang', notice: '#banners', summary: '#notices summary', walk: '#stick', look: '#look-stick', walkWord: '.pad span', lookWord: '.pad:last-child span',
    view: '#view-toggle', ceo: '#ceo-go', list: '#nav-list', move: '#move-open' }).map(([name, sel]) => [name, box(sel)]));
})()"""
UNREADABLE, FAULTY = {"name": "Not An Id!", "description": "x"}, agent_file(name="faulty", role="x", dept="בנייה", tokens="many")


def lies_on(a, b):
    return bool(a and b) and a["left"] < b["right"] - 0.5 and b["left"] < a["right"] - 0.5 and a["top"] < b["bottom"] - 0.5 and b["top"] < a["bottom"] - 0.5


# Every control of the office that cannot be brought into the window: scrolled to, as the keyboard does, it must be whole.
# (WebKit scrolls to what has the focus a moment later and not at once, so each is looked at after a moment.)
UNREACHED = """(async () => { const out = [];
  for (const e of [...document.querySelectorAll('.hud .btn, #notices summary')].filter((one) => one.checkVisibility())) {
    e.focus(); await new Promise((done) => setTimeout(done, 300));
    const r = e.getBoundingClientRect(), at = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    if (r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1 || !(at && (at === e || e.contains(at)))) { out.push(e.id || e.textContent.trim()); }
  }
  document.activeElement.blur(); document.querySelector('.huds').scrollTop = 0; await new Promise((done) => setTimeout(done, 100));
  return out; })()"""


def in_the_window(box, width, height, scrolls):
    """Whole in the window; or, where the letters are so wide that the rows need more height than there is, below its edge
    while the buttons scroll. (That each is then really reached is what UNREACHED looks at.)"""
    return box["left"] >= 0 and box["right"] <= width and box["top"] >= 0 and (box["bottom"] <= height or scrolls)


SCROLLS = {"probe": "document.querySelector('.huds').hasAttribute('data-scroll')"}


@pytest.mark.parametrize("touch", ["", "1"], ids=["mouse", "touch"])
@pytest.mark.parametrize("notices", [1, 2])
@both_languages
def test_at_400_percent_zoom_no_button_covers_another(_spoken, letters, notices, touch):
    """A window of 1280x812 at 400% is 320x203 for the page."""
    with Office(tasks=[], agents=people() + [UNREADABLE, FAULTY][:notices]) as office:
        look = [{"probe": BOXES}, SCROLLS, {"probe": UNREACHED}]
        result = office.run([{"goto": "/office"}, *look, {"click": "#view-toggle", "wait": 1300}, *look, {"click": "#notices summary"}, *look,
                             {"click": "#notices summary"}, {"probe": CUT_WORDS}, {"click": "#nav-list", "wait": 500}, {"probe": "location.pathname"}], viewport="320x203", TOUCH=touch)
    *looks, cut, path = result["probes"]
    assert cut == [] and path == "/"                                        # and "List view" really takes the press
    for boxes, scrolls, unreached in zip(looks[::3], looks[1::3], looks[2::3]):
        assert unreached == []
        shown = {name: box for name, box in boxes.items() if box and name != "notice"}
        assert {"lang", "summary", "list", "move"} <= set(shown)
        for name, box in shown.items():
            assert in_the_window(box, 320, 203, scrolls), (name, box)
            assert [other for other in shown if other != name and lies_on(box, shown[other])] == [], name
    assert looks[0]["view"] and looks[3]["ceo"] and looks[6]["notice"]


@pytest.mark.parametrize("viewport", ["750x295", "750x375"])
@both_languages
def test_m2_no_notice_pushes_a_button_under_a_joystick(_spoken, viewport):
    """It took no press at all: a second notice was enough, for example a lost connection on top of a faulty field."""
    with Office(tasks=[], agents=whole_team()["agents"] + [UNREADABLE]) as office:
        result = office.run([*STICKS, {"probe": BOXES}, {"control": "500"}, {"waitPoll": True}, {"probe": BOXES}, {"touchEl": "#notices summary"}, {"probe": BOXES}, {"touchEl": "#notices summary"}, {"probe": BOXES}, {"probe": CUT_WORDS}],
                            viewport=viewport, TOUCH="1")
    assert result["probes"].pop() == []                                     # no button is squeezed below its own words
    one, two, opened, closed = result["probes"]
    assert opened["notice"] and closed["walk"] and closed["look"]       # (while the notice is open the joysticks may wait)
    for boxes in result["probes"]:
        for button in ("lang", "list", "move", "summary", "view", "ceo"):
            for pad in ("walk", "look", "walkWord", "lookWord"):
                assert not lies_on(boxes[button], boxes[pad]), (button, pad)
        assert boxes["lang"] == one["lang"]                                 # it stays where it is
    for name in ("walk", "look", "lang", "list", "view", "ceo"):
        assert not lies_on(opened["notice"], opened[name]), name


@pytest.mark.parametrize("sheet, steps", [("panel", [{"click": "#ceo-go", "wait": 900}]), ("settings", [{"click": "#move-open", "wait": 700}]),
                                          ("card", [{"probe": "(() => { window.location.hash = '#a-tester'; })()", "wait": 900}])])
@both_languages
def test_m5_news_are_heard_while_a_sheet_is_open(_spoken, sheet, steps):
    """An open sheet puts the rest of the page out of a screen reader's reach, and with it the only place that spoke."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, *steps, {"control": "500"}, {"waitPoll": True}, {"wait": 300}, {"probe": "(() => { const open = document.querySelector('dialog[open]'); return [open.id, open.querySelector('.sheet__live').textContent, open.querySelector('.sheet__live').getAttribute('aria-live')]; })()"}])
    assert result["probes"][-1] == [sheet, say("banner_offline").rstrip("."), "polite"]


# ---- the first mobile review: M4, M5 and M7 (M2 is above) ----

@pytest.mark.parametrize("first, then", [((396, 690), (750, 295)), ((750, 295), (396, 690))], ids=["to sideways", "to upright"])
@both_languages
def test_m4_a_turned_phone_shows_the_plan_and_the_ceo_wall_framed_for_the_new_way(_spoken, first, then):
    """After the turn the visitor stands exactly where the page puts them when it is opened that way round."""
    board, size = whole_team(), lambda way: f"{way[0]}x{way[1]}"
    with Office(**board) as office:
        turned = office.run([{"goto": "/office"}, {"size": then, "snap": "above"}, {"click": "#ceo-go", "wait": 1200}, {"size": first, "wait": 300}, {"size": then, "wait": 300, "snap": "ceo"},
                             {"press": "Escape"}, {"size": first, "wait": 300}, {"click": "#ceo-go", "wait": 1200, "snap": "back"}], viewport=size(first), TOUCH="1")["snaps"]
        there = office.run([{"goto": "/office", "snap": "above"}, {"click": "#ceo-go", "wait": 1200, "snap": "ceo"}], viewport=size(then), TOUCH="1")["snaps"]
        home = office.run([{"goto": "/office", "snap": "above"}], viewport=size(first), TOUCH="1")["snaps"]
    assert all(abs(c["x"]) <= 1 and abs(c["y"]) <= 1 for c in turned["above"]["planCorners"])
    for got, wanted in ((turned["above"], there["above"]), (turned["ceo"], there["ceo"]), (turned["back"], home["above"])):
        for name in ("x", "y", "z", "pitch"):
            assert near(got["visitor"][name], wanted["visitor"][name], 0.05), (name, got["visitor"], wanted["visitor"])
        assert abs(math.sin((got["visitor"]["yaw"] - wanted["visitor"]["yaw"]) / 2)) < 0.01


def test_m4_turning_the_phone_does_not_move_a_visitor_who_walked_somewhere():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}, {"focus": "#scene"}, {"hold": ["w", 900], "snap": "before"}, {"size": (750, 375), "snap": "after"}], viewport="390x844", TOUCH="1")
    before, after = result["snaps"]["before"]["visitor"], result["snaps"]["after"]["visitor"]
    assert before["z"] < 22 and all(near(before[name], after[name]) for name in ("x", "y", "z", "yaw", "pitch"))


@pytest.mark.parametrize("viewport", ["750x295", "844x390"])
def test_m5_a_slow_second_tap_on_the_ceo_room_button_leaves_the_list_open(viewport):
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"probe": BOXES}, {"touchEl": "#ceo-go", "wait": 350}], viewport=viewport, TOUCH="1")
        button = result["probes"][0]["ceo"]
        spot = [(button["left"] + button["right"]) / 2, (button["top"] + button["bottom"]) / 2]
        result = office.run([{"goto": "/office"}, {"touchEl": "#ceo-go", "wait": 200}, {"touch": spot, "snap": "second"}, {"wait": 1500}, {"touch": [spot[0], 100], "snap": "outside"}], viewport=viewport, TOUCH="1")
    s = result["snaps"]
    assert s["second"]["panel"] and s["second"]["visitor"]["inCeoRoom"] is True
    assert s["outside"]["panel"] is None                                         # a tap outside still closes it


@pytest.mark.parametrize("viewport, text", [("320x568", ""), ("396x690", "130%"), ("320x700", "130%"), ("390x844", "")])
@both_languages
def test_m7_the_joysticks_and_their_words_stand_clear_of_the_buttons_under_them(_spoken, viewport, text):
    larger = [{"probe": f"(() => {{ document.documentElement.style.fontSize = '{text}'; }})()", "wait": 200}] if text else []
    with Office() as office:
        result = office.run([*STICKS, *larger, {"probe": BOXES}], viewport=viewport, TOUCH="1")
    boxes = result["probes"][-1]
    for pad in ("walk", "look", "walkWord", "lookWord"):
        assert boxes[pad], pad
        for button in ("view", "ceo", "list", "lang"):
            assert not lies_on(boxes[pad], boxes[button]), (pad, button, boxes)


# ---- the accessibility review of 926351b ----

@pytest.mark.parametrize("viewport", ["667x375", "640x406"])
@both_languages
def test_f1_with_text_at_200_percent_nothing_of_the_top_row_leaves_a_phone_held_sideways(_spoken, viewport):
    width, height = map(int, viewport.split("x"))
    with Office(tasks=[], agents=people() + [UNREADABLE, FAULTY]) as office:
        result = office.run([{"goto": "/office"}, {"probe": "(() => { document.documentElement.style.fontSize = '200%'; })()", "wait": 400}, {"probe": BOXES}, {"probe": CUT_WORDS}], viewport=viewport, TOUCH="1")
    boxes = result["probes"][1]
    for name in ("summary", "move", "list", "lang"):
        assert boxes[name]["left"] >= 0 and boxes[name]["right"] <= width and boxes[name]["top"] >= 0, (name, boxes[name])
        assert [other for other in ("summary", "move", "list", "lang") if other != name and lies_on(boxes[name], boxes[other])] == [], name
    assert result["probes"][2] == []


def test_f3_a_sheet_that_opens_again_does_not_say_old_news():
    said = "(() => [...document.querySelectorAll('.sheet__live')].map((e) => e.textContent))()"
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900}, {"control": "500"}, {"waitPoll": True}, {"wait": 300}, {"probe": said}, {"press": "Escape", "wait": 200}, {"probe": said}])
    assert he("banner_offline").rstrip(".") in result["probes"][0] and set(result["probes"][1]) == {""}


@pytest.mark.parametrize("viewport, sticks", [("320x203", False), ("568x232", False), ("652x257", False), ("320x568", True), ("750x295", True), ("390x844", True)])
@both_languages
def test_f2_joysticks_cover_nothing_and_wait_where_there_is_no_room(_spoken, letters, viewport, sticks):
    width, height = map(int, viewport.split("x"))
    with Office(tasks=[], agents=people() + [UNREADABLE]) as office:
        result = office.run([*STICKS, {"wait": 300}, {"probe": BOXES}, SCROLLS, {"probe": UNREACHED}, {"snap": "before"}, {"touchFloor": [15, 19], "wait": 1500, "snap": "after"}], viewport=viewport, TOUCH="1")
    boxes, scrolls, unreached = result["probes"]
    assert bool(boxes["walk"]) is sticks and bool(boxes["look"]) is sticks and unreached == [] and (not scrolls or viewport == "320x203")
    buttons = {name: boxes[name] for name in ("summary", "move", "list", "lang", "view", "ceo")}
    for name, box in buttons.items():
        assert in_the_window(box, width, height, scrolls), (name, box)
        assert [pad for pad in ("walk", "look", "walkWord", "lookWord") if lies_on(box, boxes[pad])] == [], name
    moved = result["snaps"]["before"]["visitor"]["z"] - result["snaps"]["after"]["visitor"]["z"]
    assert (moved > 0.5) is (not sticks) or viewport == "320x203"          # without them a tap on the floor walks


@pytest.mark.parametrize("viewport", ["320x265", "360x300", "390x370", "320x568", "750x295"])
@both_languages
def test_f4_the_question_how_to_move_never_pushes_a_button_out(_spoken, viewport):
    width, height = map(int, viewport.split("x"))
    with Office() as office:
        boxes = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}, {"probe": BOXES}], viewport=viewport, TOUCH="1")["probes"][0]
    for name in ("move", "list", "lang", "view", "ceo"):
        assert boxes[name]["top"] >= 0 and boxes[name]["bottom"] <= height and boxes[name]["right"] <= width, (name, boxes[name])
        assert [other for other in ("move", "list", "lang", "view", "ceo") if other != name and lies_on(boxes[name], boxes[other])] == [], name


@pytest.mark.parametrize("viewport", ["568x232", "652x257"])
@both_languages
def test_n4_the_opened_notice_is_wide_enough_to_read_on_a_very_low_page(_spoken, viewport):
    width, height = map(int, viewport.split("x"))
    with Office(tasks=[], agents=people() + [UNREADABLE, FAULTY]) as office:
        boxes = office.run([*STICKS, {"click": "#notices summary", "wait": 300}, {"probe": BOXES}], viewport=viewport, TOUCH="1")["probes"][0]
    notice = boxes["notice"]
    assert notice["right"] - notice["left"] >= width * 0.8 and notice["bottom"] <= height
    assert [name for name in ("move", "list", "lang", "view", "ceo", "walk", "look") if lies_on(notice, boxes[name])] == []


def test_ids_that_are_words_of_the_language_itself_break_neither_page():
    """The penetration test (2026-12-30): one record named `constructor` stopped the office for everybody. A plain `{}` already
    has something under these names, so whatever is kept by an id of the board is kept where nothing is."""
    strange = ["constructor", "__proto__", "toString", "valueOf", "hasownproperty"]
    agents = people() + [agent_file(name=name, role=f"Role {i}", dept=name, state=state, task=None, doing="", updated=iso(-60)) for i, (name, state) in enumerate(zip(strange, ["working", "idle", "working", "idle", "meeting"]))]
    tasks = [task_file(name=name, owner=strange[0], deadline=iso(3), updated=iso(-60)) for name in strange]
    look = "[[...document.querySelectorAll('.banner')].filter((b) => b.checkVisibility() && b.dataset.banner === 'script').length, document.querySelectorAll('#agents-list > li').length, document.querySelectorAll('#tasks-list > li').length]"
    with Office(agents=agents, tasks=tasks) as office:
        result = office.run([{"goto": "/office"}, {"waitPoll": True}, {"click": "#ceo-go", "wait": 900}, *open_the_list(False), {"waitPoll": True, "snap": "list"}, {"press": "Escape"},
                             {"probe": "(() => { window.location.href = '/'; })()", "wait": 1200}, {"probe": look}, {"wait": 6000}, {"probe": look}])
    snap = result["snaps"]["list"]
    assert "script" not in snap["banners"] and {row["id"] for row in snap["panel"]["rows"]} == {"developer", "designer", "tester", "manager", *strange}
    assert {f["id"] for f in snap["figures"]} == {"developer", "designer", "tester", "manager", "constructor", "hasownproperty"}      # (the others are no valid ids: listed as unreadable, not drawn)
    assert result["probes"][1] == result["probes"][2] == [0, 9, 5] and clean(result) == []
