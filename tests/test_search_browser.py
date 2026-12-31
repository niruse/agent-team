"""The search for people on the list page, in both engines: typing, the count that is said, the X, a refresh, and the page without script."""
import json

import pytest

from app import search, strings
from tests.conftest import agent_file, task_file
from tests.test_axe_browser import faults
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, Server, iso
from tests.test_office_browser import Office
from tests.test_search import CASES, TABLE, agrees

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")
FIELD, CLEAR = "#search-field", "#search-clear"
STATE = """(() => { const q = (s) => document.querySelector(s), on = (e) => !!e && e.getClientRects().length > 0, text = (s) => on(q(s)) ? q(s).textContent.trim() : '';
  return { people: [...document.querySelectorAll('#agents-list > li')].filter(on).map((c) => [c.dataset.id, on(c.querySelector('.card__found')) ? c.querySelector('.card__found').textContent : '']),
    count: text('#search-count'), tries: text('#search-try'), all: on(q('#search-all')), clear: on(q('#search-clear')), hint: on(q('#search-hint')), described: document.getElementById(q('#search-field').getAttribute('aria-describedby')).textContent.length > 0, field: on(q('#search-field')), value: q('#search-field').value, idle: text('#idle-more'),
    live: q('#live').textContent, focus: document.activeElement.id, address: location.pathname + location.search, sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })()"""


@pytest.fixture(params=["en", "he"])
def lang(request):
    return request.param


@pytest.fixture
def server():
    with Server() as one:
        one.source.agents = [
            agent_file(name="storage-specialist", role="אחסון", dept="תשתיות", state="idle", task=None, doing="", updated=iso(-60)),
            agent_file(name="database-specialist", role="מסדי נתונים", dept="ידע", state="working", task="T-001", doing="ספירת הכיכרות", updated=iso(-60)),
            *[agent_file(name=name, role=None, dept=None, state="idle", task=None, doing="", updated=iso(-60)) for name in ("translator", "sales", "marketing", "business-analyst", "devops")]]
        one.source.tasks = [task_file(name="T-001 התנור", deadline=iso(3600), updated=iso(-60))]
        yield one


def looks(server, steps, **more) -> list[dict]:
    result = server.run([*steps], **more)
    assert result["console"] == [] and result["failed"] == []
    return result["probes"]


def test_typing_filters_says_how_many_and_the_x_brings_everybody_back(server, lang):
    say = strings.lang_strings(lang)
    before, one, gone, none = looks(server, [
        {"goto": f"/?lang={lang}"}, {"probe": STATE}, {"type": [FIELD, "customers"]}, {"wait": 1000}, {"probe": STATE},
        {"click": CLEAR}, {"wait": 200}, {"probe": STATE}, {"type": [FIELD, "zebra"]}, {"wait": 1000}, {"probe": STATE}])
    assert before["field"] and not before["clear"] and before["count"] == "" and before["idle"] and len(before["people"]) == 4
    by = say["search_by"].replace("{what}", "customers")
    assert one["people"] == [["business-analyst", by], ["sales", by]]       # both by a key word: in the order of the list
    assert one["count"] == one["live"] == say["search_count"].replace("{n}", "2") and one["clear"] and one["idle"] == "" and one["tries"] == ""
    assert gone["people"] == before["people"] and gone["value"] == gone["live"] == "" and gone["focus"] == "search-field" and not gone["clear"] and gone["count"] == "" and gone["idle"]
    assert none["people"] == [] and none["count"] == say["search_count_none"] and none["tries"] == say["search_try"] and none["live"] == f"{say['search_count_none']}. {say['search_try']}"
    assert all(state["sideways"] <= 0 and not state["all"] for state in (before, one, gone, none))
    assert [state["hint"] for state in (before, one, gone, none)] == [True, False, True, False] and all(state["described"] for state in (before, one, gone, none))


def test_escape_clears_the_field_and_the_old_count_is_not_read_out_again(server, lang):
    before, typed, gone = looks(server, [{"goto": f"/?lang={lang}"}, {"probe": STATE}, {"type": [FIELD, "customers"]}, {"wait": 1000}, {"probe": STATE}, {"press": "Escape"}, {"wait": 300}, {"probe": STATE}])
    assert len(typed["people"]) == 2 and typed["live"] and gone["people"] == before["people"] and gone["value"] == gone["count"] == gone["live"] == "" and gone["focus"] == "search-field"


def test_a_refresh_keeps_the_search_and_nothing_of_it_leaves_the_page(server):
    asked = []
    whole = server.app

    async def listening(scope, receive, send):
        asked.append((scope["path"], scope.get("query_string", b"").decode()))
        await whole(scope, receive, send)
    server.app = listening
    first, later = looks(server, [{"goto": "/?lang=en"}, {"type": [FIELD, "oven"]}, {"probe": STATE}, {"click": CLEAR}, {"type": [FIELD, "customers"]}, {"press": "Enter"}, {"waitPoll": True}, {"probe": STATE}])
    assert first["people"] == [] and len(later["people"]) == 2 and later["value"] == "customers" and later["focus"] == "" and later["address"] == "/?lang=en"
    assert ("/api/board", "lang=en") in asked and not [one for one in asked if "customers" in one[1] or "oven" in one[1] or "q=" in one[1]]


def test_a_search_in_the_address_fills_the_field_and_leaves_the_address(server):
    state, = looks(server, [{"goto": "/?lang=he&q=%D7%AA%D7%A0%D7%95%D7%A8"}, {"probe": STATE}])
    assert state["value"] == "תנור" and state["address"] == "/?lang=he" and state["people"] == [["database-specialist", "נמצא לפי: T-001 התנור"]] and not state["all"]


def test_without_script_the_address_filters_and_there_is_no_field(server, lang):
    state, = looks(server, [{"goto": f"/?lang={lang}&q=customers"}, {"probe": STATE}], NOSCRIPT="1")
    assert len(state["people"]) == 2 and state["all"] and not state["field"] and not state["clear"] and state["count"]
    plain, = looks(server, [{"goto": f"/?lang={lang}"}, {"probe": STATE}], NOSCRIPT="1")
    assert len(plain["people"]) == 4 and not plain["field"] and not plain["all"]


def test_the_rule_in_this_engine(server):
    known = json.dumps([TABLE["agents"], TABLE["tasks"], search.tables()], ensure_ascii=False)
    found, = looks(server, [{"goto": "/"}, {"probe": f"((all, asked) => asked.map((q) => peopleSearch.find(q, ...all)))({known}, {json.dumps([case['q'] for case in CASES])})"}])
    for case, one in zip(CASES, found, strict=True):
        agrees(case, one)


@pytest.mark.parametrize("size", ["100%", "200%"])
def test_the_field_and_the_x_fit_a_narrow_phone_in_large_letters(server, lang, size):
    box = "[...document.querySelectorAll('#search-field, #search-clear')].map((e) => { const r = e.getBoundingClientRect(); return [r.width, r.height, r.left, innerWidth - r.right]; })"
    boxes, state = looks(server, [{"goto": f"/?lang={lang}"}, {"fontSize": size}, {"type": [FIELD, "zebra"]}, {"probe": box}, {"probe": STATE}], viewport="320x568", TOUCH="1")
    assert len(boxes) == 2 and all(width >= 44 and height >= 44 and left >= 0 and right >= 0 for width, height, left, right in boxes) and state["sideways"] <= 0


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_no_fault_for_the_checker_while_searching(lang, scheme):
    with Office() as office:
        def asked(q):
            return {"probe": f"(() => {{ const f = document.querySelector('#search-field'); f.value = '{q}'; f.dispatchEvent(new Event('input')); }})()", "wait": 200}
        result = office.run([{"goto": f"/?lang={lang}"}, asked("a"), {"axe": "found"}, asked("zebra"), {"axe": "nothing found"}], viewport="390x844", SCHEME=scheme)
    assert faults(result) == {}
