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


def test_the_scene_draws_and_everyone_is_where_the_data_says():
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}])
    start = result["snaps"]["start"]
    assert start["canvas"] and not start["skeleton"] and start["no3d"] == ""
    pixels = start["pixels"]
    assert pixels["colours"] >= 12 and pixels["width"] >= 390                  # a real picture, not one flat colour
    assert pixels["top"] == BG                                                 # the sky is exactly the page's --bg
    assert pixels["middle"] != pixels["top"]                                   # the floor plan, in the middle of the view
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
    assert start["visitor"]["above"] is True                                    # the opening view is from above
    assert all(f["inView"] and f["tag"] for f in start["figures"])             # everyone in view, each with a name tag
    assert start["ceo"] == strings.t("office_ceo_go") and start["navList"] == "/" and start["stick"] is False
    assert start["viewButton"] == strings.t("office_view_walk") and start["notices"]["visible"] is False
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
            {"press": ["Tab", "Tab", "Tab", "Tab"], "snap": "on_button"},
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
            {"tapFloor": [15, 8], "wait": 1000, "snap": "down"},                 # from above, a tap goes down to that spot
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
    assert snaps["start"]["moveButton"] == strings.t("move_setting") + ": " + strings.t("move_tap")      # on the scene, saying what is chosen (O8)
    down = snaps["down"]["visitor"]
    assert down["above"] is False and near(down["x"], 15, 0.1) and near(down["z"], 8, 0.1) and near(down["y"], 1.6)
    assert near(snaps["tapped"]["visitor"]["z"], 3, 0.1) and near(snaps["tapped"]["visitor"]["x"], 15, 0.1)
    assert snaps["sheet"]["settings"] is True and snaps["sheet"]["panel"] is None and snaps["sheet"]["focus"] == "settings-h"
    assert not snaps["sheet"]["visitor"]["inCeoRoom"]                          # reached without going through the CEO room
    assert snaps["chosen"]["move"] == "stick" and snaps["chosen"]["stats"]["mode"] == "stick" and snaps["chosen"]["stick"] is True
    assert snaps["closed"]["settings"] is False and snaps["closed"]["focus"] == "move-open"
    assert snaps["closed"]["moveButton"] == strings.t("move_setting") + ": " + strings.t("move_stick")
    assert near(snaps["tap_ignored"]["visitor"]["z"], 3, 0.1)                  # with the joystick chosen a floor tap does not walk
    assert snaps["pushed"]["visitor"]["z"] < 2                                 # the stick pushed forward walks forward
    assert snaps["reloaded"]["move"] == "stick" and snaps["reloaded"]["stick"] is True      # remembered on the device
    assert snaps["tap_again"]["move"] == "tap" and snaps["tap_again"]["stick"] is False     # and it takes effect at once
    assert clean(result) == []


def test_without_webgl_there_is_one_plain_line_and_a_link():
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"click": "#nav-list", "wait": 500, "snap": "list"}], NOWEBGL="1")
    start = result["snaps"]["start"]
    assert start["no3d"] == strings.t("office_no_3d") + " " + strings.t("nav_list") and start["no3dLink"] == "/"
    assert start["canvas"] is False and start["skeleton"] is False and start["ceo"] is None and start["figures"] is None
    assert start["viewButton"] == "" and start["moveButton"] == ""             # nothing on the page that needs the scene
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
    assert result["snaps"]["ceo"]["visitor"]["inCeoRoom"] is True and 2 < result["snaps"]["ceo"]["visitor"]["z"] < 5 and result["snaps"]["ceo"]["visitor"]["x"] > 6   # a cut, not a glide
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
    assert walking["viewButton"] == strings.t("office_view_over")
    assert result["snaps"]["up_again"]["visitor"]["above"] is True and result["snaps"]["up_again"]["viewButton"] == strings.t("office_view_walk")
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


def test_o4_on_a_phone_the_first_wall_tiles_are_readable_above_the_sheet():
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


def test_o4_on_a_desktop_the_sheet_covers_no_tile():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "ceo"}], viewport="1280x800")
    snap = result["snaps"]["ceo"]
    sheet = snap["panelBox"]
    assert sheet["right"] - sheet["left"] <= 381 and sheet["left"] == 0        # the column is at the inline end (the left, in Hebrew)
    assert snap["wall"]["west"]["x"] >= sheet["right"] + 8                     # the whole wall is clear of it
    assert snap["wall"]["east"]["x"] <= 1280 and snap["wall"]["tileHeight"] >= 30


def test_o5_notices_are_one_compact_line_that_opens_on_demand():
    broken = people(tester={"tokens": "many"}) + [{"name": "ghost", "description": "not json"}]
    with Office(agents=broken) as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"click": "#notices summary", "snap": "open"}])
    start, opened = result["snaps"]["start"], result["snaps"]["open"]
    # review U5: a count and the first notice's own words, not the same two opening words twice
    said = strings.t("notices_count").replace("{n}", "2") + " · " + strings.t("banner_problems_one").split(": ", 1)[1]
    assert start["notices"]["visible"] and start["notices"]["open"] is False and start["notices"]["summary"] == said
    assert start["notices"]["height"] <= 48 and start["notices"]["full"] == []         # one line; the full text is not on the scene
    assert opened["notices"]["open"] is True and len(opened["notices"]["full"]) == 2
    assert opened["notices"]["full"][0] == strings.t("banner_problems_one")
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
    assert result["snaps"]["still_works"]["panel"] is not None and result["snaps"]["still_works"]["visitor"]["inCeoRoom"]
    assert [line for line in clean(result) if "CONTEXT_LOST" not in line and "context lost" not in line.lower()] == []


def test_a_context_that_does_not_come_back_gives_the_plain_line():
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"loseContext": False, "wait": 3600, "snap": "gone"}])
    gone = result["snaps"]["gone"]
    assert gone["no3d"] == strings.t("office_no_3d") + " " + strings.t("nav_list") and gone["canvas"] is False and gone["ceo"] is None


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


def test_u1_every_sheet_opened_by_touch_stays_open():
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
