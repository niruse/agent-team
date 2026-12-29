"""A board written in one language, opened in the other: no name in the wrong language anywhere (see test_names.py)."""
import pytest

from tests import test_office_browser as office_tests
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE
from tests.test_names import FOREIGN, written_in
from tests.test_office_browser import Office, clean

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")

OTHER = {"en": "he", "he": "en"}
LIST = """[...document.querySelectorAll('.agent .card__title bdi, .meta__dept, .fact--owner bdi, .fact--reviewer bdi')].map((e) => e.textContent).filter(Boolean)"""
MARKS = """[...document.querySelectorAll('.title__text, .card__doing')].filter((e) => e.textContent).map((e) => [e.lang, getComputedStyle(e).direction])"""
CARD = """[document.querySelector('#card-h bdi').textContent, ...[...document.querySelectorAll('#card .card__meta span')].map((e) => e.textContent)]"""


def foreign(texts, lang):
    return [text for text in texts if FOREIGN[lang].search(text)]


@pytest.fixture(params=["en", "he"])
def opened(request, monkeypatch):
    monkeypatch.setitem(office_tests.SPOKEN, "lang", request.param)
    return request.param


def test_the_list_page_after_a_refresh_by_the_script_too(opened):
    with Office(**written_in(OTHER[opened])) as office:
        result = office.run([{"goto": "/office"}, {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": LIST}, {"probe": MARKS},
                             {"waitPoll": True}, {"probe": LIST}, {"probe": MARKS}, {"probe": "document.title"}])
    first, marks, later, marks_later, title = result["probes"][1:]
    assert len(first) >= 80 and first == later and foreign(first, opened) == []
    assert marks == marks_later == [[OTHER[opened], "ltr" if opened == "he" else "rtl"]] * len(marks) and marks
    assert foreign([title], opened) == [] and clean(result) == []


def test_the_office_has_no_name_in_the_other_language(opened):
    board = written_in(OTHER[opened])
    with Office(**board) as office:
        result = office.run([{"goto": "/office", "snap": "above"}, {"click": "#view-toggle", "wait": 1200, "snap": "eye"},
                             {"probe": "(() => { window.location.hash = '#a-tester'; })()", "wait": 900}, {"probe": CARD}, {"press": "Escape", "wait": 200},
                             {"click": "#ceo-go", "wait": 1200, "snap": "ceo"}])
    snaps = result["snaps"]
    names = [f["text"]["name"] for f in snaps["above"]["figures"]]
    assert len(names) == 40 and foreign(names, opened) == []                          # tags and bubbles
    for snap in ("above", "eye"):
        assert foreign([s["text"] for s in snaps[snap]["signs"]], opened) == [] and len(snaps[snap]["signs"]) >= 9
    assert foreign(snaps["ceo"]["wall"]["names"], opened) == [] and snaps["ceo"]["wall"]["names"]
    rows = snaps["ceo"]["panel"]["rows"]
    assert len(rows) == len(board["agents"]) and foreign([row["name"] for row in rows], opened) == []
    assert foreign(result["probes"][1], opened) == [] and len(result["probes"][1]) >= 4
    assert foreign([snaps["ceo"]["title"]], opened) == [] and clean(result) == []


def test_what_is_said_to_a_screen_reader_when_somebody_changes(opened):
    """The people of the office tests are written in Hebrew; the sentence is in the page's language, the name too."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"control": "developer_idle", "waitPoll": True, "snap": "said"}])
    live = result["snaps"]["said"]["live"]
    assert live and foreign([live.replace("T-001", "").replace("T-002", "")], opened) == [], live


def test_people_stand_in_the_same_places_in_both_languages(monkeypatch):
    places = []
    for lang in ("en", "he"):
        monkeypatch.setitem(office_tests.SPOKEN, "lang", lang)
        with Office(**written_in("he")) as office:
            snap = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "all"}])["snaps"]["all"]
        places.append(([(f["id"], f["x"], f["z"], f["look"]) for f in sorted(snap["figures"], key=lambda f: f["id"])], [row["id"] for row in snap["panel"]["rows"]]))
    assert places[0] == places[1]
