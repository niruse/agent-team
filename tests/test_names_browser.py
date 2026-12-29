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


def test_owners_without_an_agent_file_keep_their_names_after_a_refresh(opened):
    from tests.conftest import agent_file, task_file
    from tests.test_browser import iso
    board = {"agents": [agent_file(name="sales", role="מכירות", dept="עסקים", state="idle", updated=iso(-60))],
             "tasks": [task_file(name="T-501 משימה", owner="tester", reviewer="translator", deadline=iso(3600), updated=iso(-60))]}
    people = "[...document.querySelectorAll('.fact--owner bdi, .fact--reviewer bdi')].map((e) => e.textContent)"
    with Office(**board) as office:
        result = office.run([{"goto": "/office"}, {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": people},
                             {"probe": "document.querySelector('.fact--owner bdi').textContent = '?'"}, {"waitPoll": True}, {"probe": people}])
    assert result["probes"][1] == result["probes"][3] == {"en": ["Tester", "Translator"], "he": ["בודק", "תרגום"]}[opened]


@pytest.mark.parametrize("where", ["list", "card"])
def test_the_dots_between_the_parts_keep_the_pages_direction(opened, where):
    """The translator's review of cb87af0: a department in the other language carried its dot to the wrong side."""
    from tests.conftest import agent_file
    from tests.test_browser import iso
    yard = {"en": "חצר", "he": "Yard"}[opened]
    # every dot is drawn by an element whose direction is the page's; and the parts stand on the line in their order
    probe = """((root) => {
      const line = document.querySelector(root), dots = [], parts = [...line.children].filter((e) => !e.hidden && e.textContent);
      line.querySelectorAll('*').forEach((e) => ['::before', '::after'].forEach((side) => { const c = getComputedStyle(e, side).content; if (/\u00b7/.test(c)) { dots.push(e.getAttribute('dir') || e.tagName); } }));
      const at = parts.map((e) => { const range = document.createRange(); range.selectNodeContents(e); const r = range.getClientRects()[0]; return [Math.round(r.top / 8), r.left]; });
      return { dots, at, rtl: getComputedStyle(line).direction === 'rtl' };
    })(%r)""" % (".agent .card__meta" if where == "list" else "#card .card__meta")
    with Office(agents=[agent_file(name="gardener", role="x", dept=yard, state="working", task=None, doing="", updated=iso(-60))], tasks=[]) as office:
        steps = [{"goto": "/office"}]
        steps += [{"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}] if where == "list" else [{"probe": "(() => { window.location.hash = '#a-gardener'; })()", "wait": 900}]
        line = office.run([*steps, {"probe": probe}], viewport="1280x800")["probes"][-1]
    assert line["dots"] and set(line["dots"]) == {"SPAN"} and len(line["at"]) >= 3
    first = [spot[1] for spot in line["at"] if spot[0] == line["at"][0][0]]
    assert first == sorted(first, reverse=line["rtl"])
