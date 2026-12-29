"""The 3D office in a real browser (headless Chromium, the same pinned Playwright as test_browser.py).

Checked here: the scene really draws, everyone stands where the data says, a state change makes a
figure walk and arrive, cards open from a figure and from the panel with the right numbers, the
keyboard alone is enough, both ways of moving work, the fallback without WebGL, reduced motion,
clothing by rank and department, the performance budget, and that nothing reaches the console.
"""
import json
import os
import subprocess
from pathlib import Path

import pytest

from app import strings
from tests.conftest import agent_file, task_file
from tests.test_browser import PLAYWRIGHT, USABLE, FOUND_VERSION, PLAYWRIGHT_VERSION, Server, iso

ROOT = Path(__file__).parent.parent
RUNNER = ROOT / "tests" / "browser" / "office.js"
pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")
BG = [246, 243, 236]          # --bg in the light scheme


def people(**change):
    """Four agents in three departments, one in each kind of place."""
    base = {
        "developer": dict(role="מפתחת", dept="בנייה", state="working", task="T-001", doing="בונה טופס", tokens=200507, actions=18, returns=2,
                          lessons=["להריץ את כל הבדיקות", "לעדכן את התיעוד"]),
        "designer": dict(role="מעצב", dept="בנייה", state="idle", task=None, doing="", tokens=91530, actions=17, returns=1, lessons=[]),
        "tester": dict(role="בודק", dept="ביקורת", state="blocked", task="T-002", doing="מחכה לטופס", tokens=64900, actions=9, returns=0, lessons=[]),
        "manager": dict(role="מנהלת", dept="הנהלה", rank="manager", state="meeting", task=None, doing="בישיבה", tokens=48210, actions=12, returns=0, lessons=[]),
    }
    for name, fields in change.items():
        base[name].update(fields)
    return [agent_file(name=name, updated=iso(-60), **fields) for name, fields in base.items()]


class Office(Server):
    def __init__(self, agents=None, tasks=None, **settings):
        super().__init__(**settings)
        self.source.agents = people() if agents is None else agents
        self.source.tasks = [task_file(name="T-001 טופס הזמנה", owner="developer", deadline=iso(-600), updated=iso(-60)),
                             task_file(name="T-002 בדיקת הטופס", owner="tester", status="blocked", deadline=iso(3600), updated=iso(-60))] if tasks is None else tasks

    def control(self, what: str) -> None:
        if what == "developer_idle":
            self.source.agents = people(developer={"state": "idle"})
        elif what == "designer_working":
            self.source.agents = people(developer={"state": "idle"}, designer={"state": "working"})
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


def test_the_scene_draws_and_everyone_is_where_the_data_says():
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}])
    start = result["snaps"]["start"]
    assert start["canvas"] and not start["skeleton"] and start["no3d"] == ""
    pixels = start["pixels"]
    assert pixels["colours"] >= 12 and pixels["width"] >= 390                  # a real picture, not one flat colour
    assert pixels["top"] == BG                                                 # the sky is exactly the page's --bg
    assert pixels["bottom"] != pixels["top"]
    assert start["stats"]["triangles"] > 500 and start["stats"]["figures"] == 4 and start["stats"]["drawing"] is False
    assert start["stats"]["zones"] == ["ביקורת", "בנייה", "הנהלה"] and start["stats"]["desks"] == 4
    # zone cells in order (1,0), (0,0), (2,0); within בנייה, designer has slot 0 and developer slot 1
    developer, designer, tester, manager = (figure(start, n) for n in ("developer", "designer", "tester", "manager"))
    assert developer["place"] == "seat" and developer["sitting"] and near(developer["x"], 4) and near(developer["z"], 9.45)
    assert tester["place"] == "approach" and not tester["sitting"] and near(tester["x"], 12) and near(tester["z"], 8.9)
    assert designer["place"] == "break" and near(designer["x"], 23) and near(designer["z"], 1.6)        # spot number 0
    assert manager["place"] == "meeting" and near(manager["x"], 11.5) and near(manager["z"], 1.6)       # spot number 2
    assert all(f["phase"] == "still" for f in start["figures"])                # nobody walks in on the first load
    # the developer owns a late task and the tester is blocked: both show their strip from across the office
    assert developer["text"]["strip"] == "באיחור של 10 דקות" and developer["text"]["late"] is True
    assert tester["text"]["strip"] == strings.t("state_blocked")
    assert manager["text"] == {"name": "מנהלת", "second": "בישיבה", "strip": "", "late": False}
    assert designer["text"]["second"] == strings.t("state_idle")              # no doing sentence: the state word
    assert start["visitor"]["x"] == 15 and start["visitor"]["z"] == 23
    assert start["ceo"] == strings.t("office_ceo_go") and start["navList"] == "/" and start["stick"] is False
    assert start["title"] == "(1 באיחור) " + strings.t("office_title") and start["live"] == ""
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
    assert "מפתחת: " + strings.t("state_idle") in moving["live"]               # announced for screen readers
    there = figure(arrived, "developer")
    assert there["phase"] == "still" and there["at"] == "break" and not there["sitting"]
    assert near(there["x"], 24) and near(there["z"], 1.6)                      # break spot number 1
    assert arrived["stats"]["drawing"] is False                                # a still scene draws no frames
    assert figure(result["snaps"]["second"], "designer")["phase"] in ("walk", "up", "down")
    sitter = figure(seated, "designer")
    assert sitter["phase"] == "still" and sitter["at"] == "seat" and sitter["sitting"] and near(sitter["x"], 2) and near(sitter["z"], 9.45)
    assert clean(result) == []


def test_an_agent_that_goes_off_walks_out_and_is_removed():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"control": "tester_off", "waitPoll": True, "wait": 1000, "snap": "leaving"},
                             {"waitStill": 60000, "snap": "gone"}])
    assert figure(result["snaps"]["leaving"], "tester")["place"] == "leaving"
    assert [f["id"] for f in result["snaps"]["gone"]["figures"]] == ["developer", "manager", "designer"]
    assert result["snaps"]["gone"]["stats"]["desks"] == 4                      # the desk stays, empty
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
        assert card["id"] == "tester" and card["name"] == "בודק" and card["badges"] == [strings.t("state_blocked")], name
        assert card["facts"] == {"tokens": "64,900", "actions": "9", "returns": strings.t("returns_none")}
        assert card["doing"] == "מחכה לטופס" and card["meta"][:2] == [strings.t("rank_worker"), "ביקורת"]
        assert snaps[name]["hash"] == "#a-tester" and snaps[name]["focus"] == "card-h" and snaps[name]["panel"] is None
    assert near(snaps["by_address"]["visitor"]["x"], 12) and near(snaps["by_address"]["visitor"]["z"], 11.4)   # 2.5 m in front of it
    assert snaps["closed"]["card"] is None and snaps["closed"]["hash"] == ""
    assert snaps["closed_again"]["focus"] == "scene"                           # focus goes back to the canvas
    panel = snaps["panel"]["panel"]
    assert [row["id"] for row in panel["rows"]] == ["developer", "tester", "manager", "designer"]     # trouble order
    assert panel["rows"][0]["badges"] == ["באיחור של 10 דקות"] and panel["rows"][1]["badges"] == [strings.t("state_blocked")]
    assert panel["rows"][2]["badges"] == [] and panel["rows"][2]["meta"] == strings.t("state_meeting")
    assert panel["rows"][0]["href"] == "#a-developer" and panel["toggle"] == strings.t("refresh_pause")
    assert snaps["panel"]["visitor"]["inCeoRoom"] and snaps["panel"]["ceo"] == strings.t("office_ceo_back")
    assert snaps["panel"]["focus"] == "panel-h" and snaps["panel"]["card"] is None
    card = snaps["by_row"]["card"]
    assert snaps["by_row"]["panel"] is None                                    # never one sheet on top of the other
    assert card["id"] == "developer" and card["badges"] == ["באיחור של 10 דקות"]
    assert card["facts"] == {"tokens": "200,507", "actions": "18", "returns": "הוחזר 2 פעמים"}
    assert card["lessons"] == ["להריץ את כל הבדיקות", "לעדכן את התיעוד"]
    assert card["tasks"][0].startswith("T-001 טופס הזמנה") and "באיחור של 10 דקות" in card["tasks"][0]
    assert snaps["by_row"]["hash"] == "#a-developer" and not snaps["by_row"]["visitor"]["inCeoRoom"]
    assert snaps["end"]["card"] is None and snaps["end"]["focus"] == "ceo-go" and snaps["end"]["hash"] == ""
    assert clean(result) == []


def test_the_keyboard_alone_reaches_the_panel_a_card_and_back():
    with Office() as office:
        result = office.run([
            {"goto": "/office"},
            {"press": "Tab", "snap": "on_canvas"},
            {"hold": ["ArrowUp", 1000], "snap": "walked"},
            {"hold": ["ArrowLeft", 500], "snap": "turned"},
            {"press": ["Tab", "Tab"], "snap": "on_button"},
            {"press": "Enter", "wait": 900, "snap": "panel"},
            {"press": ["Tab", "Tab"], "snap": "on_row"},
            {"press": "Enter", "wait": 900, "snap": "card"},
            {"press": "Escape", "snap": "back"},
            {"focus": "#scene"}, {"press": "KeyQ", "snap": "facing"},
            {"press": "Enter", "snap": "card_by_enter"},
            {"press": "Escape", "snap": "end"},
        ])
    snaps = result["snaps"]
    assert snaps["on_canvas"]["focus"] == "scene"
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
            {"tapFloor": [15, 20], "waitStill": 20000, "snap": "tapped"},
            {"click": "#ceo-go", "wait": 900}, {"click": 'input[name="move"][value="stick"]', "snap": "chosen"},
            {"press": "Escape"}, {"click": "#ceo-go", "wait": 900, "snap": "returned"},
            {"tapFloor": [15, 17], "wait": 1200, "snap": "tap_ignored"},
            {"dragEl": ["#stick", 0, -40, 1000], "snap": "pushed"},
            {"goto": "/office", "snap": "reloaded"},
            {"click": "#ceo-go", "wait": 900}, {"click": 'input[name="move"][value="tap"]', "snap": "tap_again"},
        ], TOUCH="1")
    snaps = result["snaps"]
    assert snaps["start"]["move"] == "tap" and snaps["start"]["stick"] is False and snaps["start"]["stats"]["mode"] == "tap"
    assert near(snaps["tapped"]["visitor"]["z"], 20, 0.1) and near(snaps["tapped"]["visitor"]["x"], 15, 0.1)   # walked to the tapped point
    assert snaps["chosen"]["move"] == "stick" and snaps["chosen"]["stats"]["mode"] == "stick" and snaps["chosen"]["stick"] is True
    assert near(snaps["returned"]["visitor"]["z"], 20, 0.1)                    # back where it stood before the CEO room
    assert near(snaps["tap_ignored"]["visitor"]["z"], 20, 0.1)                 # with the joystick chosen a floor tap does not walk
    assert snaps["pushed"]["visitor"]["z"] < 18.5                              # the stick pushed forward walks forward
    assert snaps["reloaded"]["move"] == "stick" and snaps["reloaded"]["stick"] is True      # remembered on the device
    assert snaps["tap_again"]["move"] == "tap" and snaps["tap_again"]["stick"] is False     # and it takes effect at once
    assert clean(result) == []


def test_without_webgl_there_is_one_plain_line_and_a_link():
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"click": "#nav-list", "wait": 500, "snap": "list"}], NOWEBGL="1")
    start = result["snaps"]["start"]
    assert start["no3d"] == strings.t("office_no_3d") + " " + strings.t("nav_list") and start["no3dLink"] == "/"
    assert start["canvas"] is False and start["skeleton"] is False and start["ceo"] is None and start["figures"] is None
    assert "script" not in start["banners"] and clean(result) == []           # a missing WebGL is not a fault of the page
    assert result["snaps"]["list"]["path"] == "/" and result["snaps"]["list"]["title"].endswith(strings.t("app_title"))   # the link works


def test_reduced_motion_is_honoured():
    with Office() as office:
        result = office.run([
            {"goto": "/office"},
            {"control": "developer_idle", "waitPoll": True, "snap": "changed"},
            {"click": "#ceo-go", "snap": "ceo"},
        ], REDUCED="1")
    moved = figure(result["snaps"]["changed"], "developer")
    assert moved["phase"] == "still" and moved["at"] == "break" and near(moved["x"], 24) and near(moved["z"], 1.6)   # there at once
    assert result["snaps"]["changed"]["stats"]["drawing"] is False
    assert result["snaps"]["ceo"]["visitor"]["inCeoRoom"] is True and near(result["snaps"]["ceo"]["visitor"]["z"], 4.6)   # a cut, not a glide
    assert clean(result) == []


def test_clothes_tell_rank_and_department_apart():
    with Office() as office:
        result = office.run([{"goto": "/office#a-manager", "wait": 900, "snap": "manager"}])
    snap = result["snaps"]["manager"]
    looks = {f["id"]: f["look"] for f in snap["figures"]}
    assert looks["manager"]["manager"] is True and not any(looks[n]["manager"] for n in ("developer", "designer", "tester"))
    assert looks["developer"]["dept"] == looks["designer"]["dept"]            # one department, one top colour and emblem
    assert len({looks[n]["dept"] for n in ("developer", "tester", "manager")}) == 3
    assert snap["card"]["meta"][:3] == [strings.t("state_meeting"), strings.t("rank_manager"), "הנהלה"]   # and in words on the card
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
    assert snap["panel"]["note"] == strings.t("office_not_shown").replace("{n}", str(snap["stats"]["notShown"]))
    assert len(snap["panel"]["rows"]) == 60 and clean(result) == []
