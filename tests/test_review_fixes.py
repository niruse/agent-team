"""One test (or more) per defect of docs/review.md that is not covered elsewhere. Each fails on the old code."""
import json
import logging
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from app import board, security, sources, strings, view
from app.config import Settings
from app.main import create_app
from tests.conftest import DEMO_AGENTS, DEMO_TASKS, he, he_settings, said, Clock, FakeDrive, NOW, agent_file, desc, live_settings, make_client, task_file
from tests.test_page import Page

ROOT = Path(__file__).parent.parent
TOKEN = "correct-horse-battery-staple-0123456789"


# --- D1: nothing depends on the real time of day ------------------------------------------------

MOMENTS = ["2026-12-29T05:07:00+00:00",   # just after the fixed test clock (the moment the old suite broke)
           "2026-12-29T21:59:30+00:00",   # 23:59:30 in Israel, just before midnight
           "2026-12-29T22:00:10+00:00",   # just after midnight in Israel
           "2026-12-31T23:59:59+00:00",   # the last second of the year in UTC
           "2026-03-27T00:30:00+00:00",   # the night the clocks change in Israel
           "2031-06-15T10:00:00+00:00"]   # years from now


@pytest.mark.parametrize("moment", MOMENTS)
def test_d1_the_default_app_is_the_same_at_any_time_of_day(monkeypatch, moment):
    """No injected clock at all: only the system clock is faked, in the one place it is read."""
    fixed = datetime.fromisoformat(moment)
    monkeypatch.setattr("app.clock.utc_now", lambda: fixed)
    client = TestClient(create_app(he_settings()), base_url="https://testserver")
    data = client.get("/api/board").json()
    assert data["generated_at"] == fixed.isoformat(timespec="seconds")
    assert {t["id"]: (t["overdue"], t["late_min"]) for t in data["tasks"]} == {
        f"T-{n}": (n == 103, 7 if n == 103 else 0) for n in range(101, 101 + DEMO_TASKS)}
    page = Page(client.get("/").text)
    assert [c["attrs"]["data-id"] for c in page.find("li", cls="task")] == [
        "T-103", "T-104", "T-102", "T-109", "T-105", "T-110", "T-111", "T-106", "T-108", "T-107", "T-101"]
    assert page.find("span", cls="badge--late")[0]["text"] == "באיחור של 7 דקות"
    assert page.one("p", cls="summary")["text"] == "משימה אחת באיחור"


def test_d1_the_system_clock_is_read_in_exactly_one_place():
    for path in (ROOT / "app").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        if path.name != "clock.py":
            assert "datetime.now(" not in text and "time.time(" not in text and "utcnow(" not in text, path.name
    assert (ROOT / "app" / "clock.py").read_text(encoding="utf-8").count("datetime.now(") == 1


def test_d1_the_demo_source_uses_the_clock_it_is_given():
    clock = Clock()
    clock.tick(86400 * 3)
    first = sources.make_source(he_settings(), clock.now).read()
    assert json.loads(first["tasks"][2]["description"])["deadline"] == (clock.now() - timedelta(minutes=7)).isoformat(timespec="seconds")


# --- D2: no single record can take the page or the API down -----------------------------------

HOSTILE = [
    '{"role":"r","dept":"d","state":"working","doing":"\\ud83d"}',            # the tester's case: half an emoji
    '{"state":"working","doing":"\\udc00\\ud800 reversed pair"}',
    '{"state":"working","role":"\\ud83d\\ude00"}',                             # a whole emoji: valid, must survive
    '{"state":"working","doing":"a\\u0000b\\u001fc\\u007f"}',
    '{"state":"working","doing":"\\u202eevil\\u202c \\u2066x\\u2069 \\u061c \\u2028 \\u2029 \\ufeff \\u200f"}',
    '{"state":"working","doing":"' + "x" * 3900 + '"}',
    '{"state":"working","doing":' + "[" * 900 + "]" * 900 + "}",
    '{"state":' + '{"a":' * 500 + "1" + "}" * 500 + "}",
    '{"state":["working"],"role":{"x":1},"dept":3.5,"task":true,"doing":null,"updated":12}',
    '{"state":"working","updated":"9999999999-01-01T00:00:00+00:00"}',
    '{"state":"working","updated":"2026-12-29T06:00:00+99:99"}',
    '{"state":"working","estimate_min":1e999,"actual_min":-1e999,"deadline":NaN}',
    '{"state":"working","estimate_min":' + "9" * 400 + "}",
    '{"state":"working","\\ud83d":"key","__proto__":{"x":1},"constructor":"y"}',
    '{"state":"<script>alert(1)</script>","role":"<img src=x onerror=alert(1)>","doing":"\\"><svg onload=alert(1)>"}',
    '{"state":"working","doing":"{{7*7}} {% raw %} ${x} %s %n"}',
    '{"status":"doing","deadline":"2026-12-29T06:00:00+02:00","owner":"\\udfff","reviewer":"\\ud800"}',
    '{"status":"done","finished":"\\ud83d","deadline":"\\ud83d","actual_min":"\\ud83d"}',
    "\ud83d",                                                                   # a raw lone surrogate, not even JSON
    '"\\ud83d"', "[]", "{}", "null", "0", "true", "", " ", "{", "\x00", "\ufeff{}", "{" * 3000,
    '{"state":"working"' + ',"k%d":"v"' * 300 % tuple(range(300)) + "}",
]
HOSTILE_VALUES = [None, 5, 5.5, True, [], {}, ["x"], {"description": "x"}, b"bytes", object()]
HOSTILE_NAMES = ["\ud83d", "T-001 \udc00", "a\x00b", "<script>", "", " ", "x" * 5000, "T-" + "9" * 50, "\u202eT-002", None, 7, [], {}]


def hostile_client(clock=None):
    good_agent, good_task = agent_file(name="manager"), task_file(name="T-900 תקינה", deadline="2026-12-29T09:00:00+02:00")
    agents = [good_agent] + [{"name": f"a{i}", "description": d} for i, d in enumerate(HOSTILE + HOSTILE_VALUES)]
    agents += [{"name": n, "description": desc(state="working")} for n in HOSTILE_NAMES]
    tasks = [good_task] + [{"name": f"T-{i} כותרת", "description": d} for i, d in enumerate(HOSTILE + HOSTILE_VALUES)]
    tasks += [{"name": n, "description": desc(status="todo", deadline="2026-12-29T09:00:00+02:00")} for n in HOSTILE_NAMES]
    tasks += [None, 5, "x", [], {}]
    return make_client(live_settings(rate_per_minute=6000), FakeDrive(agents=agents, tasks=tasks), clock)


def test_d2_hostile_records_never_take_the_page_or_the_api_down(caplog):
    client = hostile_client()
    api, page = client.get("/api/board"), client.get("/")
    assert api.status_code == 200 and page.status_code == 200
    api.content.decode("utf-8"), page.content.decode("utf-8")              # both are clean UTF-8
    data = api.json()
    by_id = {a["id"]: a for a in data["agents"]}
    assert by_id["manager"]["invalid"] is False and by_id["manager"]["faults"] == []   # the good ones are untouched
    assert {t["id"]: t for t in data["tasks"]}["T-900"]["faults"] == []
    assert by_id["a2"]["role"] == "\U0001F600" and by_id["a2"]["faults"] == []          # a real emoji is kept
    flagged = [a for a in data["agents"] if a["invalid"] or a["faults"]]
    assert len(flagged) >= 40 and len(data["problems"]) >= 60
    text = api.text + page.text
    for bad in ("\x00", "\u202e", "\u2066", "\u061c", "\u2028", "\u2029", "\ufeff"):
        assert bad not in text, repr(bad)
    for markup in ("<script>alert", "<svg onload", "<img src=x"):      # shown as text, never as markup
        assert markup not in page.text, markup
    assert not re.search(r"[\ud800-\udfff]", text) and "\\ud83d\"" not in api.text


def test_d2_the_testers_exact_record():
    record = {"name": "developer", "description": '{"role":"r","dept":"d","state":"working","doing":"\\ud83d"}'}
    client = make_client(live_settings(), FakeDrive(agents=[record, agent_file(name="manager")], tasks=[]))
    api = client.get("/api/board")
    assert api.status_code == 200 and client.get("/").status_code == 200
    agents = {a["id"]: a for a in api.json()["agents"]}
    assert agents["developer"]["faults"] == ["doing"] and agents["developer"]["state"] == "working"
    assert agents["manager"]["faults"] == [] and not agents["manager"]["invalid"]
    assert [(p["id"], p["code"], p["field"]) for p in api.json()["problems"]] == [("developer", "bad_value", "doing")]


def test_d2_a_parser_bug_on_one_record_is_contained(monkeypatch, caplog):
    real = board._agent

    def explode(file):
        if file.get("name") == "tester":
            raise RuntimeError("a bug in the parser")
        return real(file)

    monkeypatch.setattr(board, "_agent", explode)
    with caplog.at_level(logging.ERROR, logger="agent_team.board"):
        result = board.build_board([agent_file(), agent_file(name="tester")], [])
    assert [(a["id"], a["invalid"]) for a in result["agents"]] == [("developer", False), ("tester", True)]
    assert [(p["id"], p["code"]) for p in result["problems"]] == [("tester", "unreadable")]
    assert "a bug in the parser" in caplog.text


def test_d2_a_view_bug_on_one_card_is_contained(monkeypatch, caplog):
    real = view._task

    def explode(s, key, t, roles, now):
        if t["id"] == "T-002" and not t.get("invalid"):
            raise RuntimeError("a bug in the view")
        return real(s, key, t, roles, now)

    monkeypatch.setattr(view, "_task", explode)
    client = make_client(live_settings(), FakeDrive(tasks=[task_file(), task_file(name="T-003 אחרת")]))
    with caplog.at_level(logging.ERROR, logger="agent_team.view"):
        response = client.get("/")
    assert response.status_code == 200 and 'data-id="T-003"' in response.text and "a bug in the view" in caplog.text


# --- D3: a faulty field never hides lateness; the page and the API agree ------------------------

LATE = "2026-12-29T05:30:00+02:00"   # 90 minutes before the test clock


@pytest.mark.parametrize("fault, field", [
    ({"doing": "x" * 201}, "doing"),
    ({"updated": "not a date"}, "updated"),
    ({"owner": 5}, "owner"),
    ({"estimate_min": "soon"}, "estimate_min"),
    ({"status": "almost"}, "status"),
    ({"doing": "\ud83d"}, "doing"),
])
def test_d3_a_late_task_with_a_faulty_field_is_still_late_everywhere(fault, field):
    tasks = [task_file(name="T-001 תקינה", deadline="2026-12-29T09:00:00+02:00"),
             task_file(name="T-002 מאחרת עם תקלה", deadline=LATE, **fault)]
    client = make_client(live_settings(), FakeDrive(agents=[], tasks=tasks))
    data, html = client.get("/api/board").json(), client.get("/").text
    task = {t["id"]: t for t in data["tasks"]}["T-002"]
    assert task["overdue"] is True and task["late_min"] == 90 and task["invalid"] is False and task["faults"] == [field]
    assert task["deadline"] == LATE
    page = Page(html)
    cards = page.find("li", cls="task")
    assert [c["attrs"]["data-id"] for c in cards] == ["T-002", "T-001"]                    # at the top
    assert cards[0]["attrs"]["data-overdue"] == "true" and "data-invalid" not in cards[0]["attrs"]
    assert page.find("span", cls="badge--late")[0]["text"] == "באיחור של 90 דקות" and not page.find("span", cls="badge--late")[0]["hidden"]
    assert [e["text"] for e in page.find("time") if e["attrs"].get("datetime") == LATE] == ["05:30"]   # deadline shown
    assert page.one("p", cls="summary")["text"] == "משימה אחת באיחור"                       # counted
    assert page.one("title")["text"].startswith("(1 באיחור)")
    fault_lines = page.find("p", cls="card__fault")
    label = he(f"field_{field}")
    assert not fault_lines[0]["hidden"] and fault_lines[1]["hidden"]                         # flagged
    assert fault_lines[0]["text"] == "שדה לא תקין: " + label and field not in fault_lines[0]["text"]
    assert not page.one("p", data_banner="faults")["hidden"] and page.one("p", data_banner="problems")["hidden"]
    assert not any(b["text"] == "לא קריא" for b in page.shown("span", cls="badge"))        # not "unreadable"


def test_d3_a_shortened_text_is_shown_shortened_not_blanked():
    task = board.build_board([], [task_file(doing="א" * 500)])["tasks"][0]
    assert len(task["doing"]) == board.MAX_DOING and task["faults"] == ["doing"] and not task["invalid"]


def test_d3_the_script_follows_the_same_rule():
    script = (ROOT / "app" / "static" / "board.js").read_text(encoding="utf-8")
    assert "if (!task.invalid && !isNaN(deadline))" in script        # lateness needs only a readable record and a deadline
    assert "pair[1].overdue; }).length" in script                    # the late count does not look at faults
    assert "item.faults" in script and "card__fault" in script


# --- D8 and D10: redirects -----------------------------------------------------------------

def test_d8_no_redirect_is_ever_built_from_the_host_header():
    client = make_client()
    for path in ("/api/board/", "/static", "/healthz/", "//", "/static/"):
        response = client.get(path, headers={"host": "evil.example"})
        assert response.status_code in (200, 404) and "location" not in response.headers, path
        assert not 300 <= response.status_code < 400


@pytest.mark.parametrize("path", ["/%2F%2Fevil.example", "//evil.example", "/\\evil.example", "/x/..//evil.example",
                                  "/https:%2F%2Fevil.example", "/api/board/../../evil.example"])
def test_d10_the_sign_in_redirect_only_goes_to_our_own_pages(path):
    response = make_client(he_settings(view_token=TOKEN)).get(f"{path}?token={TOKEN}")
    if response.status_code == 303:
        assert response.headers["location"] in ("/", "/api/board")
    else:
        assert "location" not in response.headers
    assert "evil" not in response.headers.get("location", "")


def test_d10_the_two_real_pages_still_redirect_to_themselves():
    client = make_client(he_settings(view_token=TOKEN))
    assert client.get(f"/?token={TOKEN}").headers["location"] == "/"
    assert client.get(f"/api/board?token={TOKEN}&x=1").headers["location"] == "/api/board"


# --- D14, D15, D16, D17 ------------------------------------------------------------------------

@pytest.mark.parametrize("char", ["\u061c", "\u2028", "\u2029", "\ufeff", "\u200e", "\u200f", "\u202a", "\u202e",
                                  "\u2066", "\u2069", "\x00", "\x1f", "\x7f", "\x85"])
def test_d14_every_control_and_direction_character_is_removed(char):
    agent = board.build_board([agent_file(doing=f"לפני{char}אחרי")], [])["agents"][0]
    assert agent["doing"] == "לפני אחרי" and char not in json.dumps(agent, ensure_ascii=False)


def test_d15_a_task_without_a_deadline_is_reported():
    result = board.build_board([], [task_file(deadline=None)])
    assert [(p["code"], p["field"]) for p in result["problems"]] == [("missing_field", "deadline")]
    assert result["tasks"][0]["faults"] == ["deadline"] and result["tasks"][0]["invalid"] is False
    description = desc(status="todo", owner="developer")                     # the key is not there at all
    assert board.build_board([], [{"name": "T-5 x", "description": description}])["tasks"][0]["faults"] == ["deadline"]


def test_d16_head_requests_are_answered():
    client = make_client()
    for path in ("/", "/api/board", "/healthz"):
        response = client.head(path)
        assert response.status_code == 200 and response.content == b"", path
    assert make_client(he_settings(view_token=TOKEN)).head("/").status_code == 401


def test_d16_the_script_handles_the_401_and_429_details():
    script = (ROOT / "app" / "static" / "board.js").read_text(encoding="utf-8")
    assert "features.auto_refresh && !stopped" in script                 # no pause button after a 401
    assert 't("refresh_slow")' in script                                 # the back-off is shown
    assert "שרת" not in he("refresh_slow")                        # S4: it is this visitor, not the server


def test_d17_demo_data_is_invented_and_unlike_a_real_board():
    files = sources.DemoSource(lambda: NOW).in_language("he").read()
    names = [f["name"] for f in files["tasks"]]
    assert names[:4] == ["T-101 עמוד הבית של המאפייה", "T-102 טופס הזמנת עוגות", "T-103 תפריט החגים", "T-104 בדיקת נגישות לטופס"]
    text = json.dumps(files, ensure_ascii=False)
    for word in ("דרייב", "הלוח", "שרת", "Drive", "T-001", "T-002", "T-003", "T-004"):
        assert word not in text, word


# --- D9 (the parts that can be checked without a browser; the rest is in test_browser.py) -------

def test_d9_script_faults_are_reported_as_faults():
    script = (ROOT / "app" / "static" / "board.js").read_text(encoding="utf-8")
    assert "console.error(" in script and 'data-banner="script"' in script
    assert 'window.addEventListener("error"' in script
    assert not re.search(r"\.catch\(function \(\) \{ setBanner\(\"offline\", true\); \}\)", script)
    page = Page(make_client().get("/").text)
    assert page.one("p", data_banner="script")["hidden"] and page.one("p", data_banner="script")["text"]
