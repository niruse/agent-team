import json
from datetime import datetime, timedelta, timezone

import pytest

from app import board, team
from tests.conftest import NOW, agent_file, task_file


def one_agent(**kw):
    return board.build_board([agent_file(**kw)], [])


def one_task(**kw):
    return board.build_board([], [task_file(**kw)])


def codes(result):
    return [(p["code"], p["field"]) for p in result["problems"]]


def test_good_agent_is_parsed():
    result = one_agent()
    assert result["problems"] == []
    assert result["agents"] == [{
        "id": "developer", "role": "מפתח", "dept": "בנייה", "state": "working", "task": "T-002",
        "doing": "כותב קוד", "updated": "2026-12-29T06:40:00+02:00", "rank": "worker", "tokens": None,
        "actions": None, "returns": None, "lessons": [], "invalid": False, "faults": [],
        "names": {"role_en": None, "role_he": None, "dept_en": None, "dept_he": None},
    }]


def test_good_task_is_parsed_and_title_is_split_from_the_name():
    task = one_task(name="T-001 עיצוב דף הלוח")["tasks"][0]
    assert task["id"] == "T-001" and task["title"] == "עיצוב דף הלוח"
    assert task["status"] == "doing" and task["owner"] == "developer" and task["reviewer"] == "tester"
    assert task["estimate_min"] == 30 and task["deadline"] == "2026-12-29T07:20:00+02:00"
    assert task["finished"] is None and task["actual_min"] is None and task["invalid"] is False


def test_no_drive_file_id_in_the_model():
    result = board.build_board([agent_file()], [task_file()])
    assert "drive-file-id" not in json.dumps(result)


@pytest.mark.parametrize("description, code", [
    (None, "missing"),
    ("", "missing"),
    ("   ", "missing"),
    (12345, "missing"),
    ("not json at all", "not_json"),
    ('{"state": "working"', "not_json"),
    ("[1, 2, 3]", "not_object"),
    ('"just a string"', "not_object"),
    ("null", "not_object"),
    ("[" * 3000, "not_json"),                      # deep nesting
    ('{"doing": "' + "x" * 5000 + '"}', "too_long"),
])
def test_unreadable_description_is_listed_as_invalid(description, code):
    file = {"id": "drive-file-id-x", "name": "tester", "description": description}
    result = board.build_board([file], [])
    assert codes(result) == [(code, "description")]
    agent = result["agents"][0]
    assert agent["id"] == "tester" and agent["invalid"] is True and agent["state"] is None
    assert result["problems"][0]["kind"] == "agent" and result["problems"][0]["message"]


def test_missing_description_key_on_a_task():
    result = board.build_board([], [{"name": "T-009 בלי תיאור"}])
    task = result["tasks"][0]
    assert task["id"] == "T-009" and task["title"] == "בלי תיאור" and task["invalid"] is True
    assert task["overdue"] is False and task["late_min"] == 0
    assert codes(result) == [("missing", "description")]


def test_unknown_state_and_status():
    assert codes(one_agent(state="sleeping")) == [("bad_value", "state")]
    result = one_task(status="DONE")
    assert codes(result) == [("bad_value", "status")] and result["tasks"][0]["status"] is None


def test_missing_state_is_a_problem():
    file = {"name": "designer", "description": '{"role": "מעצב"}'}
    result = board.build_board([file], [])
    assert codes(result) == [("missing_field", "state")] and result["agents"][0]["role"] == "מעצב"


@pytest.mark.parametrize("unseen", ["\u200b", "\u2060", "\u00ad", "\u3164", "\u200d\u200c", " \u200b\u2060 \u00ad", "\ufe0f", "\u200b" * 60])
def test_a_role_of_which_nothing_is_seen_counts_as_missing(unseen):
    """The penetration tester, 2026-12-31: such a person had an empty name on the page. The id is shown."""
    agent = one_agent(role=unseen, role_he=unseen)["agents"][0]
    assert not agent["role"] and not agent["names"]["role_he"]
    made_up = team.spoken(one_agent(name="stranger", role=unseen, role_he=unseen)["agents"][0], "he")
    assert (made_up["role"] or made_up["id"]) == "stranger"                         # as the pages write a name
    assert one_agent(role=unseen + "מפתח")["agents"][0]["role"] == "מפתח"          # and it takes no room from what is seen


@pytest.mark.parametrize("role", ["می\u200cخواهم", "क्\u200dष", "\U0001f469\u200d\U0001f4bb", "\u2764\ufe0f"])
def test_what_joins_letters_and_emoji_stays(role):
    assert one_agent(role=role)["agents"][0]["role"] == role


def test_wrong_types_do_not_crash():
    result = one_task(owner=["a", "b"], estimate_min="30", actual_min=True, doing={"x": 1}, deadline=20261229)
    assert sorted(codes(result)) == [("bad_date", "deadline"), ("bad_number", "actual_min"),
                                     ("bad_number", "estimate_min"), ("bad_type", "doing"), ("bad_type", "owner")]
    task = result["tasks"][0]
    assert task["invalid"] is False                       # the record itself can be read
    assert task["faults"] == ["actual_min", "deadline", "doing", "estimate_min", "owner"]
    assert task["owner"] is None and task["estimate_min"] is None and task["deadline"] is None
    assert task["status"] == "doing"  # the good fields are kept


@pytest.mark.parametrize("value", [-1, 10**9, 1.5, float("nan")])
def test_absurd_numbers(value):
    description = json.dumps({"status": "todo", "estimate_min": value, "deadline": "2026-12-29T09:00:00+02:00"})
    result = board.build_board([], [{"name": "T-1 x", "description": description}])
    assert codes(result) == [("bad_number", "estimate_min")]


@pytest.mark.parametrize("value", ["yesterday", "2026-13-45T00:00:00+02:00", "2026-12-29T07:00:00", "",
                                   "9999-12-31T23:59:59+00:00", "2026-12-29T07:00:00+02:00" + " " * 40, 5, []])
def test_bad_dates(value):
    result = one_task(deadline=value)
    assert codes(result) == [("bad_date", "deadline")]
    assert result["tasks"][0]["deadline"] is None and result["tasks"][0]["overdue"] is False


def test_long_text_is_cut_and_reported():
    result = one_agent(doing="א" * 1000)
    assert codes(result) == [("text_cut", "doing")]
    assert len(result["agents"][0]["doing"]) == board.MAX_DOING


def test_a_long_text_ends_with_a_whole_word_and_a_sign_that_it_goes_on():
    """Seen in a picture of the list page, 2026-12-30: "... לתשובה ממתי", cut in the middle of a word."""
    text = "ממתינה לתשובה " * 30
    result = one_agent(doing=text, lessons=[text])
    for cut in (result["agents"][0]["doing"], result["agents"][0]["lessons"][0]):
        assert cut.endswith("…") and set(cut[:-1].split()) == {"ממתינה", "לתשובה"} and text.startswith(cut[:-1])
    assert len(result["agents"][0]["doing"]) <= board.MAX_DOING
    assert board.shorten("one two", 7) == "one two" and board.shorten("one two three", 8) == "one two…" and board.shorten("one two, three", 10) == "one two…"


def test_control_and_direction_characters_are_removed():
    agent = one_agent(doing="שלום\x00\u202eעולם\n")["agents"][0]
    assert agent["doing"] == "שלום  עולם"


def test_bad_file_names():
    result = board.build_board([agent_file(name="<script>alert(1)</script>")], [task_file(name="משימה בלי מספר")])
    assert codes(result) == [("bad_name", "name"), ("bad_name", "name")]
    assert result["agents"][0]["invalid"] and result["tasks"][0]["invalid"]
    assert result["tasks"][0]["title"] == ""


def test_duplicate_ids_are_reported():
    result = board.build_board([agent_file(), agent_file()], [])
    assert codes(result) == [("duplicate", "id")]
    assert [a["faults"] for a in result["agents"]] == [[], ["id"]]
    assert [a["invalid"] for a in result["agents"]] == [False, False]


def test_folders_lists_and_junk_entries_do_not_crash():
    assert board.build_board(None, "nope") == {"agents": [], "tasks": [], "problems": []}
    result = board.build_board([None, 5, "x", {}], [[], {"name": 7}])
    assert len(result["agents"]) == 1 and len(result["tasks"]) == 1
    assert all(i["invalid"] for i in result["agents"] + result["tasks"])


def test_agents_are_in_a_stable_order_and_tasks_by_id():
    agents = [agent_file(name=n) for n in ("zed", "tester", "developer", "alpha", "manager", "designer")]
    tasks = [task_file(name=n) for n in ("T-010 י", "T-2 ב", "לא משימה", "T-001 א")]
    result = board.build_board(agents, tasks)
    assert [a["id"] for a in result["agents"]] == ["manager", "designer", "developer", "tester", "alpha", "zed"]
    assert [t["id"] for t in result["tasks"]] == ["T-001", "T-2", "T-010", "לא משימה"]
    again = board.build_board(list(reversed(agents)), list(reversed(tasks)))
    assert [a["id"] for a in again["agents"]] == [a["id"] for a in result["agents"]]


def test_too_many_files_are_capped():
    result = board.build_board([agent_file(name=f"a{i}") for i in range(board.MAX_ITEMS + 50)], [])
    assert len(result["agents"]) == board.MAX_ITEMS


# --- overdue and late_min -------------------------------------------------------------------

def iso(minutes: int) -> str:
    return (NOW + timedelta(minutes=minutes)).isoformat()


def timed(**fields):
    task = one_task(**fields)["tasks"]
    return board.with_clock(task, NOW)[0]


def test_deadline_in_the_future_is_not_overdue():
    task = timed(deadline=iso(20))
    assert task["overdue"] is False and task["late_min"] == 0


def test_deadline_passed_and_not_done_is_overdue():
    for status in ("todo", "doing", "review", "blocked"):
        task = timed(status=status, deadline=iso(-7))
        assert task["overdue"] is True and task["late_min"] == 7, status


def test_late_minutes_are_whole_minutes_rounded_down():
    task = timed(deadline=(NOW - timedelta(seconds=119)).isoformat())
    assert task["overdue"] is True and task["late_min"] == 1


def test_exactly_at_the_deadline_is_not_overdue():
    assert timed(deadline=iso(0))["overdue"] is False


def test_done_is_never_overdue():
    task = timed(status="done", deadline=iso(-60), finished=iso(-90))
    assert task["overdue"] is False and task["late_min"] == 0


def test_done_late_keeps_how_late_it_finished():
    task = timed(status="done", deadline=iso(-60), finished=iso(-45))
    assert task["overdue"] is False and task["late_min"] == 15


def test_no_deadline_is_not_overdue():
    assert timed(deadline=None)["overdue"] is False


def test_deadline_in_another_time_zone_is_compared_correctly():
    deadline = (NOW - timedelta(minutes=5)).astimezone(timezone(timedelta(hours=-8))).isoformat()
    task = timed(deadline=deadline)
    assert task["overdue"] is True and task["late_min"] == 5


def test_with_clock_does_not_change_the_cached_tasks():
    tasks = one_task(deadline=iso(-7))["tasks"]
    board.with_clock(tasks, NOW)
    assert tasks[0]["overdue"] is False and tasks[0]["late_min"] == 0
    assert isinstance(NOW, datetime)


# --- expected: the owner's own estimate of the finish (docs/office-spec.md, 16.14) -----------------------

def test_expected_is_optional_and_never_moves_the_deadline():
    assert one_task()["tasks"][0]["expected"] is None and codes(one_task()) == []       # missing is not a fault
    late = timed(deadline=iso(-7), expected=iso(20))
    assert late["expected"] == iso(20) and late["overdue"] is True and late["late_min"] == 7


@pytest.mark.parametrize("value", ["soon", 20261229, "2026-12-29", ["x"], True])
def test_a_bad_expected_is_named_and_nothing_else_is_lost(value):
    result = one_task(expected=value)
    assert codes(result) == [("bad_date", "expected")]
    task = result["tasks"][0]
    assert task["expected"] is None and task["faults"] == ["expected"] and task["deadline"] and not task["invalid"]
