"""axe-core over every page and state, in both engines, with the accessibility menu untouched and at its strongest.

It finds what a machine can find, about a third of what matters; the reviewer's checklist
(team/checklists/accessibility-and-privacy.md) is still walked by hand. The file is in tests/browser/vendor/, pinned by
hash (tests/test_no_private_data.py): when it is missing these tests fail, they are never skipped for it.
"""
import pytest

from tests import test_office_browser as office_tests
from tests.conftest import agent_file, task_file
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_office_browser import FAULTY, UNREADABLE, Office, whole_team

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")

STRONGEST = '{"text": 200, "contrast": "%s", "spacing": true, "font": true, "still": true, "links": true, "cursor": true}'


def keep(choices: str) -> dict:
    return {"probe": f"(() => {{ localStorage.setItem('office-a11y', '{choices}'); }})()"}


def faults(result) -> dict:
    assert result["axe"] and all(state["passes"] >= 10 for state in result["axe"].values()), "axe did not run"
    return {name: state["faults"] for name, state in result["axe"].items() if state["faults"]}


@pytest.fixture(params=["en", "he"])
def lang(request, monkeypatch):
    monkeypatch.setitem(office_tests.SPOKEN, "lang", request.param)
    return request.param


def board() -> dict:
    """The whole team, one late, one blocked, an unreadable file, a faulty one, somebody with numbers and lessons."""
    team = whole_team()
    team["agents"] += [UNREADABLE, FAULTY, agent_file(name="somebody", role="Somebody", dept="Yard", state="off", tokens=10, actions=3, returns=2, lessons=["Ask first", "לשאול קודם"], updated=iso(-60))]
    team["tasks"] += [task_file(name="T-900 PayPal נבדק", status="done", finished=iso(-60), actual_min=70, updated=iso(-60))]
    return team


def states(lang: str) -> list:
    return [{"goto": "/office", "axe": "office from above"}, {"click": "#notices summary", "axe": "notices open"}, {"click": "#notices summary"},
            {"click": "#a11y-open", "axe": "menu in the office"}, {"press": "Escape"}, {"click": "#view-toggle", "wait": 1300, "axe": "eye level"},
            {"click": "#move-open", "axe": "movement"}, {"press": "Escape"}, {"probe": "(() => { window.location.hash = '#a-backend-developer'; })()", "wait": 1000, "axe": "card"}, {"press": "Escape"},
            {"click": "#ceo-go", "wait": 1000, "axe": "CEO room"}, *office_tests.open_the_list(False), {"wait": 300, "axe": "everyone"},
            {"probe": f"(() => {{ window.location.href = '/?lang={lang}'; }})()", "wait": 1200, "axe": "list"}, {"probe": "document.querySelectorAll('details').forEach((d) => { d.open = true; })", "axe": "list, everything open"},
            {"click": "#a11y-open", "axe": "menu on the list"}]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_no_fault_on_any_page_or_state(lang, viewport, scheme):
    with Office(**board()) as office:
        assert faults(office.run(states(lang), viewport=viewport, SCHEME=scheme)) == {}


@pytest.mark.parametrize("contrast", ["light", "dark"])
def test_no_fault_with_every_option_at_its_strongest(lang, contrast):
    with Office(**board()) as office:
        assert faults(office.run([{"goto": "/office"}, keep(STRONGEST % contrast), *states(lang)], viewport="390x844")) == {}


@pytest.mark.parametrize("path", ["/", "/nothing"])
def test_no_fault_on_the_pages_that_say_no(lang, path):
    with Office(view_token="t" * 32) as office:
        result = office.run([{"goto": path, "axe": "says no"}, {"click": "#a11y-open", "axe": "its menu"}])
    assert faults(result) == {}


def test_no_fault_on_an_empty_board_and_without_3d(lang):
    with Office(agents=[], tasks=[]) as office:
        assert faults(office.run([{"goto": "/office", "axe": "empty office"}, {"probe": "(() => { window.location.href = '/'; })()", "wait": 800, "axe": "empty list"}])) == {}
        assert faults(office.run([{"goto": "/office", "axe": "no 3D"}], NOWEBGL="1")) == {}


def test_the_checker_finds_a_fault_that_is_there():
    with Office(agents=[], tasks=[]) as office:
        result = office.run([{"goto": "/office"}, {"probe": "(() => { const b = document.createElement('button'); document.querySelector('main').append(b); })()", "axe": "planted"}])
    assert [fault[0] for fault in result["axe"]["planted"]["faults"]] == ["button-name"]
