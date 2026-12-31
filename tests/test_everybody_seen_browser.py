"""The demo as it is, with every role of the team (the operator, 2026-12-31). Most stand no longer
in the break corner without a name: whoever works sits at a desk of their own department, and everybody can be opened."""
import json
from datetime import datetime, timezone

import pytest

from app import sources, team
from tests.conftest import DEMO_OFF, DEMO_STATES
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE
from tests.test_office_browser import SPOKEN, Office, _spoken, both_languages, clean, overlapping, say  # noqa: F401
from tools import roles

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")
LIVE = {"feature_new_look": True, "feature_clear_view": True}       # as in render.yaml
PRESENT = [role for role in sources.DEMO_TEAM if role not in DEMO_OFF]


def demo():
    return sources.demo_files(datetime.now(timezone.utc), SPOKEN["lang"])


@pytest.mark.parametrize("viewport", ["390x664", "1280x800"])
@both_languages
def test_the_whole_demo_team_is_in_the_office_and_whoever_works_sits_at_a_desk(_spoken, viewport):
    board = demo()
    states = {a["name"]: json.loads(a["description"])["state"] for a in board["agents"]}
    with Office(**LIVE, **board) as office:
        result = office.run([{"goto": "/office", "wait": 900, "snap": "above"}], viewport=viewport)
    snap = result["snaps"]["above"]
    figures = {f["id"]: f for f in snap["figures"]}
    assert set(figures) == set(PRESENT) and all(f["inView"] for f in figures.values())
    places = {state: {figures[role]["place"] for role in PRESENT if states[role] == state} for state in ("working", "meeting", "idle")}
    assert places == {"working": {"seat"}, "meeting": {"meeting"}, "idle": {"break"}}
    at_desks = [(round(f["x"], 1), round(f["z"], 1)) for f in figures.values() if f["place"] == "seat"]
    assert len(set(at_desks)) == len(at_desks) == DEMO_STATES["working"]                    # nobody shares a chair
    signs = {sign["name"]: sign["text"] for sign in snap["signs"]}
    assert signs[say("office_room_break")].endswith(f" {DEMO_STATES['idle']}") and signs[say("office_room_meeting")].endswith(f" {DEMO_STATES['meeting']}")
    column = team.LANGS.index(SPOKEN["lang"])
    assert {names[column] for names in team.DEPARTMENTS.values()} <= set(signs) and roles.blocks() <= 9      # every department has a sign of its own
    labels = [f["rect"] for f in figures.values() if f["rect"]] + [sign["rect"] for sign in snap["signs"] if sign["rect"]]
    assert overlapping(labels) == [] and clean(result) == []


OPENED = """(async () => { const pause = (ms) => new Promise((done) => setTimeout(done, ms)), card = document.querySelector('#card'), out = [];
  for (const id of %s) { location.hash = '#a-' + id; for (let i = 0; i < 150 && !(card.open && card.dataset.id === id); i++) { await pause(20); }
    out.push([card.open ? card.dataset.id : '', card.textContent]); card.close();
    for (let i = 0; i < 150 && location.hash; i++) { await pause(20); } await pause(60); }       // the page takes the address back when it has closed
  return { all: out }; })()"""


@both_languages
def test_everybodys_card_opens_with_their_name(_spoken):
    """Those who are off too: they are in the list, without a figure."""
    everybody, column = list(sources.DEMO_TEAM), team.LANGS.index(SPOKEN["lang"])
    with Office(**LIVE, **demo()) as office:
        opened = office.run([{"goto": "/office"}, {"probe": OPENED % json.dumps(everybody)}], viewport="390x664", REDUCED="1")["probes"][0]["all"]
    assert [one[0] for one in opened] == everybody
    assert [role for role, (_, text) in zip(everybody, opened) if team.ROLES[role][1][column] not in text] == []
