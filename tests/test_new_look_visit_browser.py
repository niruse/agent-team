"""Visiting somebody and standing in the room, in the new look (docs/office-spec.md, sections 16.5 and 16.8)."""
import math

import pytest

from tests.test_axe_browser import lang  # noqa: F401  (`lang`: the page's language, a fixture)
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE
from tests.test_office_browser import CLEAR, LOOK, Office, agent_file, clean, iso, task_file, whole_team

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")
SCREENS = pytest.mark.parametrize("viewport", ["390x844", "750x295", "1280x800"])


@pytest.fixture(autouse=True)
def new_look(monkeypatch):
    monkeypatch.setitem(LOOK, "new", True)
    monkeypatch.setitem(CLEAR, "on", True)


# Goes to everybody at a desk; for each: from which side the visitor looks, how far, where the face looks, and where the face, the
# hands and the words are on the screen, with the card open and closed.
VISITS = """(async () => { const pause = (ms) => new Promise((done) => setTimeout(done, ms)), out = [], card = document.querySelector('#card');
  const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  const turn = (a) => Math.atan2(Math.sin(a), Math.cos(a)), one = (id) => window.__office.figures().find((f) => f.id === id);
  const see = (id) => { const f = one(id), [face, left, right] = window.__office.points([[f.x, 1.54 - 0.33 * f.sitting, f.z], ...[0.2, -0.2].map((s) => [f.x + Math.sin(f.facing) * 0.5 + Math.cos(f.facing) * s, 0.85, f.z + Math.cos(f.facing) * 0.5 - Math.sin(f.facing) * s])]);
    const r = f.rect && { left: (f.rect.x - f.rect.halfWidth + 1) / 2 * innerWidth, right: (f.rect.x + f.rect.halfWidth + 1) / 2 * innerWidth, top: (1 - f.rect.y - f.rect.halfHeight) / 2 * innerHeight, bottom: (1 - f.rect.y + f.rect.halfHeight) / 2 * innerHeight };
    const sheet = card.open ? (({ left, right, top, bottom }) => ({ left, right, top, bottom }))(card.getBoundingClientRect()) : null, on = (p, b) => Boolean(b) && p.x > b.left && p.x < b.right && p.y > b.top && p.y < b.bottom;
    const inside = (p) => !p.behind && p.x > 0 && p.x < innerWidth && p.y > 0 && p.y < innerHeight;
    return { named: Boolean(r), face: inside(face) && !on(face, r) && !on(face, sheet), hands: [left, right].filter((p) => inside(p) && !on(p, sheet)).length }; };
  for (const { id, place } of window.__office.figures()) { if (!['seat', 'approach', 'vp'].includes(place)) { continue; }
    location.hash = '#a-' + id; for (let i = 0; i < 100 && !(card.open && card.dataset.id === id); i++) { await pause(20); } await pause(350); await frame();
    const f = one(id), v = window.__office.visitor(), toward = Math.atan2(v.x - f.x, v.z - f.z), open = see(id);
    card.close(); await pause(350); await frame();
    out.push({ id, place, sitting: f.sitting, away: Math.hypot(v.x - f.x, v.z - f.z), aside: Math.abs(turn(toward - f.facing)), turned: Math.abs(turn(toward - f.looks)), open, shut: see(id) }); }
  return { all: out }; })()"""


@SCREENS
def test_somebody_at_a_desk_is_visited_from_the_side_with_the_face_and_the_hands_in_view(lang, viewport):  # noqa: F811
    """From the front there was the back of a black monitor and a small head over it (the usability review of 2026-12-30)."""
    with Office(**whole_team()) as office:
        result = office.run([{"goto": "/office"}, {"probe": VISITS}], viewport=viewport, REDUCED="1")
    seen = result["probes"][0]["all"]
    assert len(seen) >= 8 and any(not one["sitting"] for one in seen) and clean(result) == []
    for one in seen:
        assert 1.15 <= one["away"] <= 2.45 and one["aside"] <= math.radians(101), one            # beside them, not behind them and not behind the screens
        assert one["turned"] <= math.radians(32), one                                             # they look up at the visitor
        assert one["open"]["face"] and one["shut"]["face"] and one["shut"]["named"], one           # neither the words nor the card lie on the face
        assert one["shut"]["hands"] >= 1 or not one["sitting"], one


def test_the_head_turns_back_when_the_visitor_goes():
    steps = [{"goto": "/office"}, {"probe": "(() => { location.hash = '#a-frontend-developer'; })()", "wait": 900}, {"press": "Escape", "wait": 400, "snap": "there"}, {"probe": "window.__office.put(15, 21, 0, -0.1)", "wait": 300, "snap": "gone"}, {"probe": "(() => { location.hash = '#a-backend-developer'; })()", "wait": 900, "snap": "next"}]
    with Office(**whole_team()) as office:
        snaps = office.run(steps, viewport="390x844")["snaps"]
    off = lambda name, who: abs(math.remainder(next(f["looks"] - f["facing"] for f in snaps[name]["figures"] if f["id"] == who), 2 * math.pi))
    assert off("there", "frontend-developer") > 0.5 and off("gone", "frontend-developer") == 0
    assert off("next", "frontend-developer") == 0 and off("next", "backend-developer") > 0.5


@SCREENS
def test_at_eye_level_the_room_and_not_the_sky_fills_the_picture(viewport):
    """On an upright phone the upper 35 to 40% was empty, over walls as high as a waist."""
    with Office(**whole_team()) as office:
        result = office.run([{"goto": "/office"}, {"probe": "window.__office.tonesAt([[18, 2.8, 0.1, 1]])"}, {"click": "#quick", "wait": 1300, "snap": "eye"},
                             {"probe": "window.__office.points([[18, 3, 0.1]])"}, {"probe": "window.__office.tonesAt([[18.6, 2.8, 0.1, 1]])"}], viewport=viewport, SCHEME="dark")
    above, points, tones = result["probes"]
    height = int(viewport.split("x")[1])
    dark_wall = lambda tone: min(tone) > 90                                       # the pale wall, against the evening behind it
    assert dark_wall(tones[0]) and not dark_wall(above[0]), (above, tones)       # the high walls are there at eye level, and not from above
    assert points[0]["y"] <= (0.3 if viewport == "390x844" else 0.36) * height, points
    assert abs(result["snaps"]["eye"]["visitor"]["pitch"] - math.radians(-15 if viewport == "390x844" else -8)) < 0.001


def test_a_full_office_with_high_walls_stays_inside_the_budget():
    spots = {"entrance": (15, 23, 0), "crowd": (30.5, 16, -2.4), "along": (31.2, 23, -0.8), "desks": (20, 14, 0.8), "corner": (1, 23, -0.9)}
    steps = [{"goto": "/office"}, {"click": "#quick", "wait": 1300}]
    for name, (x, z, yaw) in spots.items():
        steps += [{"probe": f"window.__office.put({x}, {z}, {yaw}, -0.12)"}, {"wait": 250, "snap": name}]
    with Office(**whole_team(60 - len(whole_team()["agents"]))) as office:
        snaps = office.run(steps, viewport="1280x800", SCHEME="dark")["snaps"]
    seen = {name: (snap["stats"]["triangles"], snap["stats"]["calls"], sum(f["whole"] for f in snap["figures"])) for name, snap in snaps.items()}
    print("\nPEOPLE", seen)
    assert all(triangles <= 30000 and calls <= 220 for triangles, calls, _ in seen.values()), seen


@pytest.mark.parametrize("look", [False, True], ids=["today", "new"])
def test_in_the_low_list_a_row_without_a_second_line_is_a_whole_target_too(look, monkeypatch):
    monkeypatch.setitem(LOOK, "new", look)
    rows = "(() => { const rows = [...document.querySelectorAll('#panel .row')].slice(0, 3); rows.forEach((row) => { row.querySelector('.row__meta')?.remove(); }); return rows.map((row) => row.getBoundingClientRect().height); })()"
    with Office(**whole_team()) as office:
        seen = office.run([{"goto": "/office"}, {"click": "#everyone"}, {"probe": rows}], viewport="750x295", TOUCH="1")["probes"][-1]
    assert len(seen) == 3 and all(high >= 44 for high in seen), seen


def everybody(ids, state):
    """Six departments; with ten people in each they need more than the nine blocks of desks. Everybody has a late task."""
    return {"agents": [agent_file(name=one, role=one, dept=f"D{i % 6}", state=state, task=f"T-9{i:02}", doing="x", updated=iso(-60)) for i, one in enumerate(ids)],
            "tasks": [task_file(name=f"T-9{i:02} x", owner=one, deadline=iso(-600), updated=iso(-60)) for i, one in enumerate(ids)]}


SIXTY = [f"p{i:02}" for i in range(60)]


class Shift(Office):
    def control(self, what):
        board = {"rest": lambda: everybody(SIXTY, "idle"), "replaced": lambda: everybody(SIXTY[:30] + [f"q{i:02}" for i in range(30)], "working")}.get(what)
        if board is None: return super().control(what)
        self.source.agents, self.source.tasks = board()["agents"], board()["tasks"]


@pytest.mark.parametrize("what", ["rest", "replaced"])
def test_more_people_than_the_desk_blocks_hold_and_all_of_them_on_their_feet(what):
    """A desk at a free place was there only while its owner worked, so every change of a state built all the furniture again; and whoever
    walked out was drawn beside whoever walked in: 32,300 triangles from this corner (the performance tester on a187414)."""
    peak = """(() => { window.peak = [0, 0]; const look = () => { const { triangles } = window.__office.stats(), all = window.__office.figures(); window.peak = [Math.max(window.peak[0], triangles), Math.max(window.peak[1], all.filter((f) => f.phase === 'walk' || f.whole).length)]; requestAnimationFrame(look); }; look(); })()"""
    seen = {"probe": "({ made: window.__office.made().furniture, desks: window.__office.stats().desks, peak: window.peak })"}
    with Shift(**everybody(SIXTY, "working")) as office:
        before, after = [one for one in office.run([{"goto": "/office", "waitStill": True}, {"click": "#quick", "wait": 1300}, {"probe": "window.__office.put(31.2, 23, 0.8, -0.12)"}, {"wait": 400}, {"probe": peak}, seen,
                                                    {"control": what, "waitPoll": True, "wait": 5000}, seen], viewport="1280x800")["probes"] if one]
    assert after["desks"] == before["desks"] == 60 and (what == "replaced" or after["made"] == before["made"]), (before, after)
    assert after["peak"][1] >= 10 and after["peak"][0] <= 30000, after


def test_sixty_people_who_are_late_and_free_stay_inside_the_budget():
    """All of them stand in the break corner, each with a ring: 30,086 with 24 whole figures (the performance tester on 0d3de4f), 30,416 from the first of these places. And 23 were not enough."""
    spots = [(35, 23, 0.31), (30, 23.6, -0.55), (31.2, 23, 0.8), (30.5, 16, -2.4), (31.2, 12.5, -1.6), (31.2, 1, 3.14), (31.2, 23, 0.1), (31.2, 8, -1.57), (28, 9, 0), (26, 10, -0.2), (24, 12, -0.5), (30, 12, 0.2)]
    steps = [{"goto": "/office", "waitStill": True}, {"click": "#quick", "wait": 1300}]
    for x, z, yaw in spots:
        steps += [{"probe": f"window.__office.put({x}, {z}, {yaw}, -0.12)"}, {"wait": 250}, {"probe": "[window.__office.stats().triangles, window.__office.figures().filter((f) => f.whole).length]"}]
    with Office(**everybody(SIXTY, "idle")) as office:
        found = [one for one in office.run(steps, viewport="1280x800", SCHEME="dark")["probes"] if one]
    print("\nLATE AND FREE", found)
    assert len(found) == len(spots) and 12 <= max(whole for _, whole in found) <= 13 and max(triangles for triangles, _ in found) <= 30000, found


def test_who_starts_to_work_or_goes_on_a_break_builds_no_furniture_again():
    """The code review of the new look: every change of a state built all of it again, a visible stop on a phone."""
    seen = {"probe": "({ made: window.__office.made().furniture, breaks: window.__office.stats().rooms.break })"}
    with Office() as office:
        before, idle, back = [one for one in office.run([{"goto": "/office", "waitStill": True}, seen, {"control": "developer_idle", "waitPoll": True, "wait": 500}, seen, {"control": "developer_working", "waitPoll": True, "wait": 500}, seen])["probes"] if one]
    assert before["made"] == idle["made"] == back["made"] == 1
    assert idle["breaks"] == before["breaks"] + 1 and back["breaks"] == before["breaks"]
