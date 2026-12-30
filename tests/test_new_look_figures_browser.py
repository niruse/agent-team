"""The figures of the new look (docs/office-spec.md, section 16.5): whole near by, simple far away, sixty at most."""
import json

import pytest

from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE
from tests.test_office_browser import LOOK, Office, clean, figure, near, states_of, whole_team

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")


@pytest.fixture(autouse=True)
def _new_look(monkeypatch):
    monkeypatch.setitem(LOOK, "new", True)


def crowd(people):
    return whole_team(people - len(whole_team()["agents"]))


def stand(x, z, yaw, pitch=-0.12):
    return {"probe": f"window.__office.put({x}, {z}, {yaw}, {pitch})"}


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_sixty_people_from_everywhere_stay_inside_the_budget(scheme):
    spots = {"in the crowd": (31.2, 12.5, -1.6), "along the crowd": (31.2, 1, 3.14), "the south of it": (31.2, 23, 0.1), "the entrance": (15, 23, 0), "the CEO's room": (4, 4.2, 0), "the hall": (21.5, 5.4, 0)}
    steps = [{"goto": "/office", "frameTime": 40, "snap": "above"}, {"click": "#view-toggle", "wait": 1300}]
    for name, (x, z, yaw) in spots.items():
        steps += [stand(x, z, yaw), {"wait": 300, "snap": name}]
    with Office(**crowd(60)) as office:
        result = office.run(steps, viewport="1280x800", SCHEME=scheme)
    seen = {name: (snap["stats"]["triangles"], snap["stats"]["calls"], sum(f["whole"] for f in snap["figures"])) for name, snap in result["snaps"].items()}
    print("\nSIXTY", scheme, json.dumps(seen), result["frameTime"])
    assert all(snap["stats"]["figures"] == 60 for snap in result["snaps"].values())
    assert all(triangles <= 30000 and calls <= 220 and whole <= 24 for triangles, calls, whole in seen.values()), seen
    assert seen["above"][2] == 0 and seen["in the crowd"][2] >= 8 and result["frameTime"] < 33 and clean(result) == []


def test_near_is_whole_far_is_simple_and_nobody_flickers_at_the_border():
    """The developer sits at (4, 9.45): whole from 8 m on, simple again only beyond 9 m."""
    steps = [{"goto": "/office"}, {"click": "#view-toggle", "wait": 1300}]
    for z in (18.6, 18.0, 17.3, 18.2, 18.6):
        steps += [stand(4, z, 0), {"wait": 200, "snap": str(len(steps))}]
    with Office() as office:
        result = office.run(steps)
    assert [figure(snap, "developer")["whole"] for snap in result["snaps"].values()] == [False, False, True, True, False]
    places = {(round(figure(snap, "developer")["x"], 3), round(figure(snap, "developer")["z"], 3), figure(snap, "developer")["sitting"]) for snap in result["snaps"].values()}
    assert len(places) == 1


def test_late_and_blocked_have_a_ring_only_with_their_words_and_a_cup_is_held_on_a_break():
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "above"}, {"control": "developer_idle", "waitPoll": True, "wait": 1200, "snap": "walking"}, {"waitStill": 60000, "snap": "arrived"}])
    above, walking, arrived = (result["snaps"][k] for k in ("above", "walking", "arrived"))
    assert {f["id"]: f["ring"] for f in above["figures"]} == {"developer": "late", "tester": "block", "designer": "", "manager": ""}
    assert all(f["tag"] or f["bubble"] for snap in result["snaps"].values() for f in snap["figures"] if f["ring"])
    assert figure(above, "designer")["cup"] and not figure(above, "developer")["cup"]
    assert figure(walking, "developer")["whole"] and not figure(walking, "developer")["cup"]          # whoever moves has moving legs, also from above
    assert figure(arrived, "developer")["cup"] and not figure(arrived, "developer")["whole"]


def test_the_visited_person_is_whole_and_beyond_sixty_only_free_people_are_left_out():
    board = crowd(65)
    with Office(**board) as office:
        result = office.run([{"goto": "/office", "snap": "above"}, {"probe": "(() => { window.location.hash = '#a-extra-3'; })()", "wait": 1200, "snap": "visit"}, {"press": "Escape"}, {"click": "#ceo-go", "wait": 1300}, {"click": "#everyone", "snap": "list"}])
    snaps, states = result["snaps"], states_of(board)
    drawn = {f["id"] for f in snaps["above"]["figures"]}
    assert len(drawn) == 60 and all(states[name] == "idle" for name in set(states) - drawn if states[name] != "off")
    if "extra-3" in drawn:
        assert figure(snaps["visit"], "extra-3")["whole"]
    assert len(snaps["list"]["panel"]["rows"]) == sum(state != "off" for state in states.values())
    sign = next(s for s in snaps["above"]["signs"] if s["room"] == "break") if "room" in snaps["above"]["signs"][0] else None
    assert sign is None or sign["text"].endswith(f" {sum(state == 'idle' for state in states.values())}")
