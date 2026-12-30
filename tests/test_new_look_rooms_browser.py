"""The rooms of the new look (docs/office-spec.md, sections 16.10 and 16.12): the VP's room, the larger break corner,
the hall with its round tables, and that whatever looks solid can be walked round."""
import json
import math
import subprocess
from pathlib import Path

import pytest

from app import sources
from tests.conftest import agent_file
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_office_browser import (LOOK, STICKS, VISIT_ALL, Office, big_board, both_languages, clean, figure, overlapping, near, people,  # noqa: F401
                                       _spoken, rects, say, states_of, whole_team)

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")


@pytest.fixture(autouse=True)
def _new_look(monkeypatch):
    monkeypatch.setitem(LOOK, "new", True)


class Moving(Office):
    """`manager_<state>` changes what the VP is doing."""

    def control(self, what):
        if what.startswith("manager_"):
            self.source.agents = people(manager={"state": what.split("_")[1]})
        else:
            super().control(what)


def test_the_vp_has_a_room_and_is_seen_leaving_it_and_coming_back():
    steps = [{"goto": "/office", "snap": "above"}]
    for state in ("meeting", "idle", "blocked", "working"):
        steps += [{"control": f"manager_{state}", "waitPoll": True, "waitStill": 90000, "snap": state}]
    steps += [{"click": "#view-toggle", "wait": 1300}, {"probe": "window.__office.put(10.5, 5.4, 0)"}, {"tapFigure": "manager", "wait": 800, "snap": "card"}]
    with Moving(agents=people(manager={"state": "working"})) as office:
        result = office.run(steps, viewport="1280x800")
    s = result["snaps"]
    where = {name: figure(s[name], "manager") for name in ("above", "meeting", "idle", "blocked", "working")}
    for name in ("above", "working"):
        assert where[name]["place"] == "seat" and where[name]["sitting"] and near(where[name]["x"], 10.5) and near(where[name]["z"], 1.7), name
    assert where["meeting"]["place"] == "meeting" and 13.1 < where["meeting"]["x"] < 29.9 and where["meeting"]["z"] < 6
    assert where["idle"]["place"] == "break" and where["idle"]["x"] > 32
    assert where["blocked"]["place"] == "approach" and not where["blocked"]["sitting"] and near(where["blocked"]["x"], 10.5) and near(where["blocked"]["z"], 1.15)
    assert any(sign["name"] == say("office_room_vp") and sign["rect"] for sign in s["above"]["signs"])
    assert s["card"]["card"]["id"] == "manager" and clean(result) == []


# The whole plan, asked of the path finder and of what stops the visitor. `free`: every free spot of a 0.7 m grid that a way
# from the entrance does not end at. `through`: every walk of an employee that crosses something solid, the last step onto a
# seat left out, for each place of the break corner, the hall and the VP's room.
WHOLE_PLAN = """(async () => {
  const office = window.__office, at = performance.getEntriesByType('resource').find((r) => r.name.endsWith('/office-look.js')).name, { PLAN } = await import(at);
  office.put(15, 23, 0);
  const out = { spots: 0, free: [], through: [], close: [], lane: [] };
  for (let x = 0.6; x <= 35.4; x += 0.7) { for (let z = 0.6; z <= 23.4; z += 0.7) {
    if (office.stopped(x, z, 0.1)) { continue; }
    out.spots += 1; const way = office.way(x, z), end = way[way.length - 1];
    if (!end || Math.hypot(end.x - x, end.z - z) > 0.35) { out.free.push([x, z]); }
  } }
  const places = [...Array(PLAN.breakRoom).keys()].map((n) => ['break ' + n, PLAN.break(n)]).concat([...Array(PLAN.meetingRoom).keys()].map((n) => ['meeting ' + n, PLAN.meeting(n)]), [['vp at the desk', PLAN.vp(true)], ['vp beside it', PLAN.vp(false)]]);
  places.forEach(([name, place]) => {
    const way = [place.anchor, ...place.steps, place];
    for (let i = 1; i < way.length; i++) {
      const a = way[i - 1], b = way[i], length = Math.hypot(b.x - a.x, b.z - a.z), last = i === way.length - 1 && place.sit;
      for (let d = 0; d <= length; d += 0.05) { if (last && length - d < 0.6) { break; } const t = length ? d / length : 0; if (office.stopped(a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t, -0.15)) { out.through.push([name, i]); break; } }
    }
    places.forEach(([other, two]) => { if (name < other && Math.hypot(place.x - two.x, place.z - two.z) < 0.7 && !(name.startsWith('vp') && other.startsWith('vp'))) { out.close.push([name, other]); } });
  });
  out.places = PLAN.breakRoom;
  for (let z = 1.2; z <= 23; z += 0.2) { for (const x of [30.6, 31, 31.4]) { if (office.stopped(x, z, 0)) { out.lane.push([x, z]); } } }
  for (let n = 0; n < PLAN.breakRoom; n++) { if (PLAN.break(n).x < 32) { out.lane.push(['place', n]); } }
  return out;
})()"""


def test_every_free_spot_is_reached_and_no_employee_walks_through_anything():
    with Office(agents=big_board(40, 9)) as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}, {"probe": WHOLE_PLAN}], REDUCED="1")
    found = result["probes"][0]
    assert found["spots"] > 700 and found["free"] == []
    assert found["through"] == [] and found["close"] == []
    assert found["places"] == 72 and found["lane"] == []                       # the passage of the break corner, from end to end


# the two sides of each kind of solid thing of this look: from, to
SIDES = {"the VP's desk, front and back": ([10.5, 4.7], [11.4, 0.7]), "the VP's desk, west and east": ([9.2, 2.4], [12.2, 2.4]),
         "a table of the hall": ([16, 0.6], [16, 5.3]), "the wall between hall and break corner": ([28.3, 5.2], [31, 5.2]), "the glass of the hall": ([18, 5.4], [18, 6.6]),
         "a table of the break corner": ([32.2, 13], [35, 13]), "the CEO's desk": ([5.8, 4], [7.55, 5.4]), "the plant at the entrance": ([1.9, 23.4], [0.6, 22.2]),
         "a department's desks": ([5, 8.4], [5, 12.4])}


def test_a_walk_from_each_side_of_a_solid_thing_to_the_other_arrives():
    steps = [{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}]
    for (ax, az), (bx, bz) in SIDES.values():
        for (x, z), (tx, tz) in (((ax, az), (bx, bz)), ((bx, bz), (ax, az))):
            steps.append({"probe": f"(() => {{ const o = window.__office; o.put({x}, {z}, 0); const way = o.way({tx}, {tz}), end = way[way.length - 1] || {{ x: 99, z: 99 }}; return [o.stopped({x}, {z}, 0), o.stopped({tx}, {tz}, 0), Math.hypot(end.x - {tx}, end.z - {tz})]; }})()"})
    with Office(agents=big_board(40, 9)) as office:
        result = office.run(steps, REDUCED="1")
    for (name, _), (one, two) in zip(SIDES.items(), zip(result["probes"][::2], result["probes"][1::2])):
        for start_blocked, end_blocked, left in (one, two):
            assert not start_blocked and not end_blocked and left < 0.3, (name, one, two)


@pytest.mark.parametrize("goal", [[11.4, 0.7], [31.2, 1.4], [31.2, 23], [21.5, 5.2]], ids=["behind the VP's desk", "break corner north", "break corner south", "the hall"])
def test_the_new_rooms_are_reached_with_the_walking_stick_alone(goal):
    with Office() as office:
        result = office.run([*STICKS, {"stickTo": goal, "snap": "there"}], TOUCH="1")
    there = result["snaps"]["there"]["visitor"]
    assert math.hypot(there["x"] - goal[0], there["z"] - goal[1]) < 0.6, there


def test_thirty_people_on_a_break_have_a_place_each_and_the_sign_counts_them():
    board = whole_team(45 - len(whole_team()["agents"]))
    with Office(**board) as office:
        result = office.run([{"goto": "/office", "snap": "above"}, {"probe": VISIT_ALL}], REDUCED="1")
    snap, states = result["snaps"]["above"], states_of(board)
    resting = [f for f in snap["figures"] if f["place"] == "break"]
    assert len(resting) >= 20 and all(f["x"] > 32.2 for f in resting)
    for i, one in enumerate(resting):
        assert all(math.hypot(one["x"] - two["x"], one["z"] - two["z"]) >= 0.8 for two in resting[i + 1:]), one
    lines = {}
    for one in resting:
        if not one["sitting"]:
            lines[round(one["z"], 1)] = lines.get(round(one["z"], 1), 0) + 1
    assert max(lines.values()) <= 4                                             # groups, not a queue
    sign = next(s for s in snap["signs"] if s["name"] == say("office_room_break"))
    assert sign["text"].endswith(f" {sum(state == 'idle' for state in states.values())}") and sign["rect"]
    assert len(result["probes"][0]) == 45 and [v for v in result["probes"][0] if v["moved"] <= 0.25] == []       # anybody can be visited, and left again


@both_languages
def test_on_a_phone_from_above_a_crowd_is_counted_and_not_named(_spoken):
    """The accessibility and mobile review (B2, M9): forty names over one strip of a phone hid the people and each other."""
    board = whole_team()
    with Office(**board) as office:
        shown = {size: office.run([{"goto": "/office", "snap": "above"}], viewport=size)["snaps"]["above"] for size in ("390x844", "1280x800")}
    states = states_of(board)
    phone = [f["id"] for f in shown["390x844"]["figures"] if f["tag"]]
    assert phone and not [name for name in phone if states[name] == "idle"]
    assert {name for name, state in states.items() if state not in ("idle", "off")} <= set(phone)        # everybody at work, in a meeting or stuck is
    assert [f for f in shown["1280x800"]["figures"] if f["tag"] and states[f["id"]] == "idle"]             # a wide screen has room for some more
    for snap in shown.values():
        assert overlapping(rects(snap) + [sign["rect"] for sign in snap["signs"] if sign["rect"]]) == []


def test_more_departments_than_blocks_share_one_and_everybody_at_work_has_a_desk():
    board = [agent_file(name=f"w{i:02d}", role=f"תפקיד {i}", dept=f"מחלקה {i % 12 + 1}", state="working", task=None, doing="", updated=iso(-60)) for i in range(36)]
    with Office(agents=board, tasks=[]) as office:
        result = office.run([{"goto": "/office", "snap": "above"}, {"probe": "window.__office.walkCheck(0.5)"}], viewport="1280x800")
    snap = result["snaps"]["above"]
    seats = {(round(f["x"], 2), round(f["z"], 2)) for f in snap["figures"]}
    assert len(seats) == 36 and all(f["place"] == "seat" for f in snap["figures"])
    assert sorted(snap["stats"]["zones"]) == sorted(f"מחלקה {n}" for n in range(1, 13)) and snap["stats"]["desks"] == 36
    assert {sign["name"] for sign in snap["signs"]} >= {f"מחלקה {n}" for n in range(1, 13)}                # each with a sign of its own
    assert result["probes"][0]["freeInsideSomethingDrawn"] == [] and result["probes"][0]["blockedWithNothingDrawn"] == []


def test_a_walk_that_ends_with_the_back_to_somebody_turns_to_them():
    """Review B1: walking past a desk ended with nobody in the picture."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}, {"probe": "window.__office.put(4.8, 8.3, Math.PI)"}, {"wait": 200, "snap": "before"},
                             {"tapFloor": [5.4, 11.4], "waitStill": 20000, "wait": 600, "snap": "there"}])
    there = result["snaps"]["there"]
    assert near(there["visitor"]["z"], 11.4, 0.4) and figure(there, "developer")["inView"], there["visitor"]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_full_office_stays_inside_the_budget_wherever_one_looks(scheme):
    spots = {"the crowd": (31, 8, -1.7), "along the crowd": (31, 1, 3.14), "the entrance": (15, 23, 0), "the CEO's room": (4, 4.2, 0), "the hall": (21.5, 5.4, 0)}
    steps = [{"goto": "/office", "snap": "above"}, {"click": "#view-toggle", "wait": 1300}]
    for name, (x, z, yaw) in spots.items():
        steps += [{"probe": f"window.__office.put({x}, {z}, {yaw})"}, {"wait": 300, "snap": name}]
    with Office(**whole_team(9)) as office:
        result = office.run(steps, viewport="1280x800", SCHEME=scheme)
    seen = {name: (snap["stats"]["triangles"], snap["stats"]["calls"]) for name, snap in result["snaps"].items()}
    print("\nBUDGET", scheme, json.dumps(seen))
    assert all(triangles <= 30000 and calls <= 220 for triangles, calls in seen.values()), seen
    assert sources.DEMO_TEAM and clean(result) == []


GROUPS = """
const { PLAN } = await import(process.argv[1]);
const people = [...Array(60).keys()].map((k) => { const { x, z, face, steps } = PLAN.break(k + 12), middle = steps[steps.length - 1]; return { x, z, face, middle }; });
console.log(JSON.stringify(people));
"""


def test_people_on_a_break_stand_in_small_groups_and_not_in_rows():
    """The shapes on the floor, asked of the plan itself (section 16.12); needs node, no browser."""
    plan = (Path(__file__).resolve().parent.parent / "app" / "static" / "office-look.js").as_uri()
    spots = json.loads(subprocess.run(["node", "--input-type=module", "-e", GROUPS, plan], capture_output=True, text=True, timeout=60, check=True).stdout)
    groups = {}
    for n, spot in enumerate(spots):
        groups.setdefault((spot["middle"]["x"], spot["middle"]["z"]), []).append(n)
        to_middle = math.atan2(spot["middle"]["x"] - spot["x"], spot["middle"]["z"] - spot["z"])
        assert abs(math.remainder(spot["face"] - to_middle, 2 * math.pi)) < 0.01, n
    assert {len(group) for group in groups.values()} == {2, 3, 4}
    assert all(math.dist((a["x"], a["z"]), (b["x"], b["z"])) >= 0.84 for i, a in enumerate(spots) for b in spots[:i])
    first = {n: middle for middle, group in groups.items() for n in group if n < 36}
    assert all(math.dist((spots[a]["x"], spots[a]["z"]), (spots[b]["x"], spots[b]["z"])) >= 1.4 for a in first for b in first if first[a] != first[b])
    lines = {axis: max(sum(abs(a[axis] - b[axis]) < 0.05 for b in spots) for a in spots) for axis in ("x", "z")}
    assert lines["x"] <= 9 and lines["z"] <= 5, lines                          # the old grid had 15 in one line along the room
    facing = {round(spot["face"] % (2 * math.pi) / (math.pi / 4)) % 8 for spot in spots}
    assert len(facing) == 8                                                     # every way round
