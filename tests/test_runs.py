"""Who works now, from the work log: app/runs.py, and the folder `runs` in both sources."""
from __future__ import annotations

import json
import logging
import os
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import board, config, drive, logreader, runs, strings
from app.config import load_settings
from app.drive import DriveClient
from app import folder as app_folder
from app.folder import FolderSource
from app.sources import SourceError
from app.store import BoardStore
from tests.conftest import FOLDER_ID, NOW, Clock, FakeDrive, agent_file, live_settings, make_client, task_file
from tests.test_drive import AGENTS_ID, TASKS_ID, FakeResponse, board_session, folder
from tools import worklog

ROOT = Path(__file__).parent.parent
RUNS_ID = "runs-folder-id-0001"


@pytest.fixture(autouse=True)
def _patient(monkeypatch):
    """A busy machine is no reason to go on without the log; the tests about a slow one set their own time."""
    monkeypatch.setattr(logreader, "WAIT", 30)


def at(minutes: float) -> str:
    """So many minutes before now."""
    return (NOW - timedelta(minutes=minutes)).isoformat(timespec="seconds")


def line(start: float, end: float | None = None, number: int = 1, **over) -> dict:
    return {"id": f"R-20261229-7f3a-{number}", "who": "developer", "task": "T-007", "did": "Tests for the export button", "start": at(start),
            "end": None if end is None else at(end), "result": None, "version": None, "tokens": None, "from": "tool", **over}


def file(*lines: object, name: str = "2026-12-29-7f3a-01") -> dict:
    return {"name": name, "description": json.dumps({"runs": list(lines)}, ensure_ascii=False)}


class WithLog(FakeDrive):
    def __init__(self, *files: dict, agents=None) -> None:
        super().__init__(agents=agents)
        self.files, self.log_error, self.asked = list(files), None, []

    def read_runs(self, since):
        self.asked.append(since)
        if self.log_error:
            raise self.log_error
        return self.files


def shown(*lines: dict, lang: str = "en", settings: dict | None = None, **typed) -> tuple[dict, dict]:
    """(the developer as the page has them, the whole answer)"""
    source = WithLog(file(*lines), agents=[agent_file(**{"updated": at(200), **typed})])
    answer = BoardStore(live_settings(**(settings or {})), source=source, now=lambda: NOW).snapshot(lang)
    return answer["agents"][0], answer


def codes(answer: dict) -> list[tuple[str, str]]:
    return [(p["id"], p["code"]) for p in answer["problems"]]


# ---- what the log says, and what is shown ----------------------------------------------------------------

@pytest.mark.parametrize("typed", ["idle", "working"])
def test_a_start_without_an_end_is_somebody_at_work_on_that_task_since_then(typed):
    agent, answer = shown(line(20), state=typed, task="T-002", doing="Something of yesterday")
    assert (agent["state"], agent["task"], agent["doing"], agent["updated"]) == ("working", "T-007", "Tests for the export button", at(20))
    assert [(p["code"], p["field"]) for p in answer["problems"]] == [("log_differs", "task" if typed == "working" else "state")]
    assert answer["runs"] == [{"who": "developer", "task": "T-007", "did": "Tests for the export button", "start": at(20), "recorded": True}]


def test_what_the_agent_writes_during_its_run_is_newer_than_the_brief():
    agent, _ = shown(line(20), task="T-007", doing="Three of eight are done", updated=at(4))
    assert (agent["doing"], agent["updated"]) == ("Three of eight are done", at(4))


@pytest.mark.parametrize("minutes, open_for, works", [(59, 60, True), (60, 60, False), (61, 60, False), (61, 90, True), (11, 10, False)])
def test_after_some_time_without_an_end_it_no_longer_counts_as_work(minutes, open_for, works):
    agent, answer = shown(line(minutes), task="T-007", settings={"open_minutes": open_for})
    assert (agent["state"] == "working") == works and answer["runs"][0]["recorded"] == works
    assert codes(answer) == ([] if works else [("developer", "run_lost")])


def test_an_end_that_was_not_recorded_is_said_in_the_visitors_language():
    for lang, text in (("en", "Started 05:30, end not recorded"), ("he", "התחלה: 05:30, הסוף לא נרשם")):
        agent, answer = shown(line(90), lang=lang)       # 07:00 in Israel, less an hour and a half
        assert (agent["state"], agent["doing"], agent["task"]) == ("idle", text, "T-007")
        assert answer["problems"][0]["message"] == strings.t("problem_run_lost", lang)
    assert "28 Dec" in shown(line(20 * 60))[0]["doing"]       # with its day when that was not today


@pytest.mark.parametrize("typed, expected, problems", [
    ("working", ("idle", None, None, at(5)), [("developer", "log_differs")]), ("idle", ("idle", "T-002", "Typed", at(200)), []),
])
def test_when_the_last_run_has_ended_nobody_works_whatever_is_typed(typed, expected, problems):
    agent, answer = shown(line(40, 5), state=typed, doing="Typed")
    assert (agent["state"], agent["task"], agent["doing"], agent["updated"]) == expected and codes(answer) == problems and answer["runs"] == []


@pytest.mark.parametrize("end, written, works", [
    (30, 0, True), (30, 15, True), (30, 15.1, False),       # for 15 minutes from the time in the file
    (5, 5, False), (5, 6, False), (5, 4.9, True),           # only when it was written after the end
    (30, -0.5, True), (30, -5, False),                      # a time that was guessed, in the future, says nothing
])
def test_a_working_that_is_typed_after_the_last_end_counts_for_a_short_time(end, written, works):
    """On Drive the next run's start comes to the board when the manager's turn ends."""
    agent, answer = shown(line(40, end), state="working", task="T-009", doing="Typed", updated=at(written))
    assert (agent["state"], agent["task"], agent["doing"]) == (("working", "T-009", "Typed") if works else ("idle", None, None))
    assert codes(answer) == ([] if works else [("developer", "log_differs")])
    assert shown(line(40, end), state="idle", updated=at(written))[0]["state"] == "idle"       # nobody is made to work by this
    assert shown(line(300), state="working", updated=at(written))[0]["state"] == "idle"        # nor when an end is missing


@pytest.mark.parametrize("written, expected", [(200, 20), (4, 4), (-90, 20), (None, 20)])
@pytest.mark.parametrize("task", ["T-007", "T-002"])
def test_the_start_of_an_open_run_is_an_update_too(written, expected, task):
    agent, _ = shown(line(20), task=task, updated=None if written is None else at(written))
    assert agent["updated"] == at(expected)


def test_the_list_says_no_update_for_a_long_time_only_long_after_the_start():
    for start, quiet in ((20, False), (40, True)):
        source = WithLog(file(line(start)), agents=[agent_file(updated=at(200))])
        text = make_client(live_settings(default_lang="en"), source).get("/").text
        assert ('class="meta__quiet">' in text) == quiet, start


@pytest.mark.parametrize("typed", ["blocked", "meeting", "off"])
@pytest.mark.parametrize("lines, problems", [([line(5)], {"off": ["log_differs_off"]}), ([line(9, 5)], {}), ([line(300)], dict.fromkeys(("blocked", "meeting", "off"), ["run_lost"]))])
def test_what_the_log_cannot_know_stays_as_typed(typed, lines, problems):
    agent, answer = shown(*lines, state=typed, doing="Typed")
    assert (agent["state"], agent["doing"], agent["task"]) == (typed, "Typed", "T-002")
    assert [code for _, code in codes(answer)] == problems.get(typed, [])


@pytest.mark.parametrize("typed, logged, differs", [("T-007", "T-007", False), ("T-002", "T-007", True), (None, "T-007", True), ("T-002", "none", True),
                                                    (None, "none", False), ("T-002", None, False)])
def test_another_task_in_the_file_is_a_difference_too(typed, logged, differs):
    """L2. A run whose brief did not name a task says nothing about it."""
    _, answer = shown(line(5, task=logged), task=typed)
    assert [(p["code"], p["field"]) for p in answer["problems"]] == ([("log_differs", "task")] if differs else [])


@pytest.mark.parametrize("lines", [[], [line(20, -540)], [line(5, who="tester")], [line(5, who=None)], [line(60 * 49)], [line(60 * 60, 60 * 49)], [line(-11)]])
def test_without_a_line_for_the_agent_the_typed_state_is_shown(lines):
    """Nothing, somebody else, nobody named, more than two days ago, an end or a start in the future."""
    agent, answer = shown(*lines, doing="Typed")
    assert (agent["state"], agent["doing"]) == ("working", "Typed") and codes(answer) == []


@pytest.mark.parametrize("lines, state, task", [
    ([line(50, 40, 1), line(30, None, 2, task="T-008")], "working", "T-008"),       # ended, and woken again
    ([line(30, None, 1, task="T-008"), line(20, 10, 2)], "working", "T-008"),       # two at once: one still goes on
    ([line(300, None, 1), line(20, 10, 2)], "idle", None),                          # an old open one does not come back
    ([line(300, None, 1), line(20, None, 2, task="none")], "working", None),
    ([line(20, None, 2, task="T-009"), line(30, None, 1)], "working", "T-009"),
])
def test_of_several_runs_the_one_that_goes_on_counts_then_the_latest(lines, state, task):
    for order in (lines, lines[::-1]):
        agent, _ = shown(*order)
        assert (agent["state"], agent["task"]) == (state, task)


def test_the_time_goes_on_between_two_reads_of_the_board():
    clock, source = Clock(), WithLog(file(line(59.5)))
    store = BoardStore(live_settings(cache_seconds=3600), source=source, monotonic=clock.monotonic, now=clock.now)
    assert store.snapshot()["agents"][0]["state"] == "working"
    clock.tick(40)
    assert store.snapshot()["agents"][0]["state"] == "idle" and len(source.asked) == 1
    assert source.asked[0] == NOW - runs.RECENT


def test_a_role_that_is_off_for_want_of_a_computer_stays_off():
    source = WithLog(file(line(5, who="video-maker")), agents=[agent_file("video-maker", state="idle")])
    assert BoardStore(live_settings(), source=source, now=lambda: NOW).snapshot()["agents"][0]["state"] == "off"


def test_the_coordinator_stays_off_while_parallel_work_is_off_and_the_board_says_that_the_log_differs():
    """The switch is asked before the log: otherwise somebody who is "off" would have the task and the words of a run."""
    for on, state, codes in ((False, "off", ["log_differs_off"]), (True, "working", ["log_differs"])):
        source = WithLog(file(line(5, who="parallel-coordinator")), agents=[agent_file("parallel-coordinator", state="idle", task=None, doing="")])
        snap = BoardStore(live_settings(parallel_work=on), source=source, now=lambda: NOW).snapshot()
        assert snap["agents"][0]["state"] == state and [p["code"] for p in snap["problems"] if p["kind"] == "agent"] == codes, on
        assert bool(snap["agents"][0]["task"]) is on, on


@pytest.mark.parametrize("role, code", [("parallel-coordinator", "parallel_off"), ("video-maker", "computer_off")])
@pytest.mark.parametrize("typed", ["working", "blocked"])
def test_a_role_that_a_switch_keeps_off_is_one_problem_and_the_same_in_the_servers_log(caplog, role, code, typed):
    """`log_differs` stood beside it and said that the log is shown, which was not true."""
    for lines in ([line(5, who=role)], [line(30, 9, who=role)]):
        caplog.clear()
        source = WithLog(file(*lines), agents=[agent_file(role, state=typed)])
        answer = BoardStore(live_settings(), source=source, now=lambda: NOW).snapshot()
        assert codes(answer) == [(role, code)] and answer["agents"][0]["state"] == "off"
        assert [record.getMessage() for record in caplog.records] == [f"board: agent {role!r}: {code} (field: state)"]


@pytest.mark.parametrize("lang, words", [("en", "and so it is shown"), ("he", "וכך הוא מוצג")])
def test_an_agent_whose_file_says_off_is_not_said_to_be_shown_by_the_log(lang, words):
    agent, answer = shown(line(5), lang=lang, state="off")
    assert agent["state"] == "off" and words in answer["problems"][0]["message"] and answer["problems"][0]["code"] == "log_differs_off"


def test_of_two_runs_at_once_the_one_that_ended_last_counts():
    """The long one ended five minutes ago, the short one started later and ended long ago. The file is older than the last end."""
    for order in (1, -1):
        agent, answer = shown(*[line(120, 5, 1), line(90, 80, 2)][::order], updated=at(10))
        assert agent["state"] == "idle" and codes(answer) == [("developer", "log_differs")]
        agent, answer = shown(*[line(120, 5, 1), line(90, None, 2)][::order], updated=at(10))       # nor does one without an end hide it
        assert agent["state"] == "idle" and codes(answer) == [("developer", "run_lost"), ("developer", "log_differs")]


@pytest.mark.parametrize("started, said", [(90, True), (119, True), (120, False), (121, False), (300, False), (60, True)])
def test_an_end_that_is_missing_is_said_also_when_another_run_ended_since(started, said):
    """Only when it started after the run that is shown did: one that was forgotten before the newer work began stays quiet."""
    for order in (1, -1):
        agent, answer = shown(*[line(started, None, 1), line(120, 5, 2)][::order], state="idle", doing="Typed")
        assert (agent["state"], agent["doing"]) == ("idle", "Typed") and codes(answer) == ([("developer", "run_lost")] if said else [])
    answer = shown(line(started, None, 1), line(120, 5, 2), state="working", updated=at(2))[1]       # and when the next run is on its way
    assert codes(answer) == ([("developer", "run_lost")] if said else [])
    assert codes(shown(line(started, None, 1, who="tester"), line(120, 5, 2), state="idle")[1]) == []       # somebody else's


def test_a_file_that_cannot_be_read_gets_no_state_from_the_log():
    source = WithLog(file(line(5)), agents=[{"name": "developer", "description": "{half"}])
    agent = BoardStore(live_settings(), source=source, now=lambda: NOW).snapshot()["agents"][0]
    assert agent["invalid"] and agent["state"] is None


# ---- outside input -------------------------------------------------------------------------------------

@pytest.mark.parametrize("bad", [
    "text", None, {}, line(5, id="x"), line(5, id=None), line(5, who="Two Words"), line(5, who=5), line(5, task="../x"), line(5, did=["x"]),
    {**line(5), "start": "yesterday"}, {**line(5), "start": None}, {**line(5), "start": "2026-12-29T05:00:00"}, {**line(5), "end": "soon"}, line(5, 9), {**line(5), "start": "0001-01-01T00:00:00+14:00"},
])
def test_a_line_that_is_not_as_it_should_be_is_left_out_and_counted_once(bad):
    source = WithLog(file(bad, bad, line(5, number=9, task="T-002")))
    answer = BoardStore(live_settings(), source=source, now=lambda: NOW).snapshot("en")
    assert codes(answer) == [("2026-12-29-7f3a-01", "bad_run")] and answer["problems"][0]["message"] == strings.t("problem_bad_run", "en")
    assert len(answer["runs"]) == 1 and answer["agents"][0]["state"] == "working"


@pytest.mark.parametrize("text", [None, "", "{half", "[]", "{}", '{"runs":{}}', "[" * 3999, "x" * 5000, json.dumps({"runs": [1] * 61})])
def test_a_file_that_cannot_be_read_is_a_problem_and_nothing_more(text):
    found, problems = runs.read([{"name": "2026-12-29-7f3a-02", "description": text}, file(line(5))], NOW)
    assert len(found) == 1 and [(p["id"], p["code"]) for p in problems] == [("2026-12-29-7f3a-02", "bad_run")]


def test_two_stories_about_one_run():
    """L3: the one that has an end counts, whichever comes first, and it is said."""
    for first, second in (((5, None), (5, 2)), ((5, 2), (5, None))):
        found, problems = runs.read([file(line(*first), name="2026-12-29-7f3a-02"), file(line(*second))], NOW)
        assert [run.end is not None for run in found] == [True] and [(p["id"], p["code"]) for p in problems] == [("2026-12-29-7f3a-02", "bad_run"), ("2026-12-29-7f3a-01", "bad_run")]
    assert runs.read([file(line(5)), file(line(5))], NOW)[1] == []       # the same twice is no fault


def test_html_and_long_texts_in_a_line_stay_harmless_text():
    evil = "</script><img src=x onerror=alert(1)>"
    source = WithLog(file(line(5, did=evil), line(5, number=2, did="word " * 300)))
    client = make_client(live_settings(), source)
    data = client.get("/api/board").json()
    assert data["runs"][0]["did"] == evil and len(data["runs"][1]["did"]) <= board.MAX_DOING
    for page in ("/", "/office"):
        assert "<img src=x" not in client.get(page).text


@pytest.mark.parametrize("name", ["zz", "2026-12-29-7f3a-01 copy", "2026-12-29-7F3A-01", "\u0662026-12-29-7f3a-01", "a\u202eb" + "x" * 500, 5, None, "2026-12-31-7f3a-01", "9999-12-29-7f3a-01"])
def test_other_names_take_nobodys_place(name):
    """L4: a hundred files of another name stood in front of the real one."""
    found, problems = runs.read([{**file(), "name": name}] * 300 + [file(line(5)), "no record"], NOW)
    assert len(found) == 1 and [(p["id"], p["code"]) for p in problems] == [("", "runs_left_out")]


def test_the_name_of_tomorrow_passes():
    """The day in a name is the writer's, and its clock may be ahead of ours at midnight."""
    assert runs.read([file(line(5), name="2026-12-30-7f3a-01")], NOW)[1] == []


def test_only_so_many_files_are_looked_at_the_newest():
    files = [file(line(5, number=number), name=f"2026-12-29-7f3a-{number:03d}") for number in range(1, runs.MAX_FILES + 2)]
    found, problems = runs.read(files, NOW)
    assert "R-20261229-7f3a-1" not in {run.id for run in found} and len(found) == runs.MAX_FILES and [p["code"] for p in problems] == ["runs_left_out"]
    assert runs.read(files[1:], NOW)[1] == [] and runs.read(None, NOW) == ([], [])


def test_only_so_many_open_runs_are_kept_and_sent():
    """M2: five thousand of them made every answer 443 KB long."""
    files = [file(*(line(5 + number / 100, number=100 * number + each) for each in range(10)), name=f"2026-12-29-7f3a-{number:02d}") for number in range(10, 60)]
    source = WithLog(*files, file(line(50, 40, who="tester")), agents=[agent_file("tester")])
    answer = BoardStore(live_settings(), source=source, now=lambda: NOW).snapshot("en")
    assert len(answer["runs"]) == runs.MAX_OPEN and min(run["start"] for run in answer["runs"]) >= at(5.2)       # the newest
    assert codes(answer) == [("", "too_many_runs"), ("tester", "log_differs")]       # and somebody else's end still counts


# ---- the switch, and a log that cannot be read ------------------------------------------------------------

@pytest.mark.parametrize("off", ["feature_work_log", "feature_agents"])
def test_switched_off_the_log_is_not_even_read(off):
    source = WithLog(file(line(5)))
    answer = BoardStore(live_settings(**{off: False}), source=source, now=lambda: NOW).snapshot()
    assert source.asked == [] and answer["runs"] == [] and codes(answer) == [] and all(a["task"] == "T-002" for a in answer["agents"])


def test_a_source_without_a_work_log_is_as_before():
    answer = BoardStore(live_settings(), source=FakeDrive(), now=lambda: NOW).snapshot()
    assert answer["runs"] == [] and answer["problems"] == [] and answer["agents"][0]["state"] == "working"


def test_with_the_tasks_switched_off_a_run_does_not_say_what_for():
    """L5"""
    run, = BoardStore(live_settings(feature_tasks=False), source=WithLog(file(line(5))), now=lambda: NOW).snapshot()["runs"]
    assert (run["who"], run["task"], run["did"]) == ("developer", None, None)


@pytest.mark.parametrize("lines, typed, state, doing", [
    ([line(5)], "working", "working", "Typed"), ([line(5)], "idle", "working", None), ([line(5, task="T-002")], "working", "working", "Typed"),
    ([line(300)], "working", "idle", "Started 02:00, end not recorded"), ([line(30, 5)], "working", "idle", None), ([line(5)], "blocked", "blocked", "Typed"),
])
def test_with_the_tasks_switched_off_an_agent_takes_only_its_state_from_the_log(lines, typed, state, doing):
    """The list `runs` did not say what for, and the agent's own entry did."""
    agent, answer = shown(*lines, settings={"feature_tasks": False}, state=typed, task="T-002", doing="Typed")
    assert (agent["state"], agent["doing"], agent["task"]) == (state, doing, "T-002" if doing == "Typed" else None)
    assert "Tests for the export button" not in json.dumps(answer) and "T-007" not in json.dumps(answer)
    assert all(problem["field"] == "state" for problem in answer["problems"])


@pytest.mark.parametrize("error", [SourceError("Drive answered 403", 403), KeyError("x"), MemoryError()])
def test_a_log_that_cannot_be_read_never_takes_the_board_away(caplog, error):
    """M1: the last log that was read is used, and for a minute nobody asks again."""
    clock, source = Clock(), WithLog(file(line(30, 5)))
    store = BoardStore(live_settings(), source=source, monotonic=clock.monotonic, now=clock.now)
    assert store.snapshot()["agents"][0]["state"] == "idle"
    source.log_error = error
    with caplog.at_level(logging.WARNING):
        for _ in range(12):       # two minutes, a read of the board every ten seconds
            clock.tick(10)
            answer = store.snapshot()
            assert not answer["stale"] and ("", "log_unavailable") in codes(answer) and answer["agents"][0]["state"] == "idle"
    assert len(source.calls) == 13 and len(source.asked) == 1 + 2
    assert sum("work log" in record.getMessage() for record in caplog.records) == 1
    source.log_error, source.files = None, [file(line(3, task="T-002"))]
    clock.tick(60)
    answer = store.snapshot()
    assert answer["agents"][0]["state"] == "working" and codes(answer) == []


def test_a_log_that_was_never_read_leaves_the_board_as_the_files_say():
    source = WithLog()
    source.log_error = SourceError("no")
    answer = BoardStore(live_settings(), source=source, now=lambda: NOW).snapshot()
    assert not answer["stale"] and answer["agents"][0]["state"] == "working" and codes(answer) == [("", "log_unavailable")]


def test_without_a_thread_to_read_it_the_board_still_stands(monkeypatch, caplog):
    clock, source = Clock(), WithLog(file(line(30, 5)))
    store = BoardStore(live_settings(), source=source, monotonic=clock.monotonic, now=clock.now)
    store.snapshot()

    def none_left(self):
        raise RuntimeError("can't start new thread")
    with monkeypatch.context() as patch:
        patch.setattr(threading.Thread, "start", none_left)
        for _ in range(3):
            clock.tick(10)
            answer = store.snapshot()
            assert not answer["stale"] and answer["agents"][0]["state"] == "idle" and ("", "log_unavailable") in codes(answer)
    assert caplog.text.count("unexpected error while reading the work log") == 1
    clock.tick(60)
    assert ("", "log_unavailable") not in codes(store.snapshot()) and len(source.asked) == 2


def test_a_slow_log_does_not_hold_the_board(monkeypatch):
    """M1: it is read beside the board. What comes late is used as soon as it is there."""
    monkeypatch.setattr(logreader, "WAIT", 0.05)
    clock, source, go = Clock(), WithLog(file(line(30, 5))), threading.Event()
    read = source.read_runs
    source.read_runs = lambda since: (read(since), go.wait(60))[0]
    store = BoardStore(live_settings(), source=source, monotonic=clock.monotonic, now=clock.now)
    answer = store.snapshot()       # with the board's own read inside: if it waited for the log, this would last a minute
    assert answer["agents"][0]["state"] == "working" and codes(answer) == [] and not go.is_set()
    for _ in range(7):
        clock.tick(10)
        answer = store.snapshot()
    assert len(source.asked) == 1 and len(source.calls) == 8 and codes(answer) == [("", "log_unavailable")]       # it is not asked twice at a time
    go.set()
    store._work_log._thread.join(30)
    answer = store.snapshot()
    assert answer["agents"][0]["state"] == "idle" and ("", "log_unavailable") not in codes(answer)


def test_after_a_slow_read_the_board_does_not_wait_for_the_log_at_all(monkeypatch):
    reader = logreader.LogReader(lambda since: [], lambda: NOW, lambda: 0.0)
    waited, real = [], threading.Thread.join
    monkeypatch.setattr(threading.Thread, "join", lambda self, timeout=None: (waited.append(timeout), real(self, timeout))[1])
    reader.refresh()
    assert waited == [30]
    reader._slow = True
    reader.refresh()
    assert waited == [30]
    real(reader._thread, 30)
    assert reader._slow is False       # this one was quick, so the next is waited for again


def test_a_difference_is_logged_once(caplog):
    clock, source = Clock(), WithLog(file(line(30, 5)))
    store = BoardStore(live_settings(), source=source, monotonic=clock.monotonic, now=clock.now)
    for _ in range(3):
        store.snapshot()
        clock.tick(60)
    assert caplog.text.count("log_differs") == 1


def test_the_settings_and_their_places():
    assert load_settings({}).feature_work_log is True and load_settings({}).open_minutes == 60
    chosen = load_settings({"FEATURE_WORK_LOG": "off", "WORK_LOG_OPEN_MINUTES": "5"})
    assert chosen.feature_work_log is False and chosen.open_minutes == config.OPEN_MIN and len(chosen.notes) == 1
    assert load_settings({"WORK_LOG_OPEN_MINUTES": "9999"}).open_minutes == config.OPEN_MAX
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    rows = {name: (default.strip(), text) for name, default, text in re.findall(r"^\| `([A-Z0-9_]+)` \| ([^|]+) \| ([^|]*)", readme, flags=re.MULTILINE)}
    assert rows["FEATURE_WORK_LOG"][0] == "`on`" and rows["WORK_LOG_OPEN_MINUTES"][0] == f"`{config.OPEN_DEFAULT}`"
    assert f"Minimum {config.OPEN_MIN}, maximum {config.OPEN_MAX}" in rows["WORK_LOG_OPEN_MINUTES"][1]


# ---- Drive ---------------------------------------------------------------------------------------------

def with_runs(*pages) -> object:
    folders = [folder("agents", AGENTS_ID), folder("tasks", TASKS_ID), folder("runs", RUNS_ID)]
    return board_session(**{FOLDER_ID: [folders], RUNS_ID: list(pages) or [[file(line(5))]]})


def test_drive_is_asked_once_more_for_the_files_of_the_last_days_only():
    session = with_runs([file(line(5)), folder("old", "old-folder-id-001")])
    client = DriveClient(session=session)
    client.read_board(FOLDER_ID)
    before = len(session.calls)
    assert [f["name"] for f in client.read_runs(FOLDER_ID, NOW.astimezone(timezone(timedelta(hours=2))))] == ["2026-12-29-7f3a-01"]
    call, = session.calls[before:]
    assert call["params"]["pageSize"] == runs.MAX_FILES + 1 and "modifiedTime > '2026-12-29T05:00:00'" in call["params"]["q"] and call["params"]["orderBy"] == "name desc"
    assert call["params"]["fields"] == drive.FIELDS and "alt" not in call["params"]       # never a file's content
    assert all("modifiedTime >" not in other["params"]["q"] for other in session.calls[:before])


def test_drive_is_asked_for_one_page_and_never_for_the_next():
    session = with_runs([file(line(5))], [file(line(5))])
    assert len(DriveClient(session=session).read_runs(FOLDER_ID, NOW)) == 1 and len(session.calls) == 2


def test_other_names_on_the_first_page_are_worth_a_second_one_and_never_a_third():
    junk = [{"name": name, "description": ""} for name in ("zz", "9999-12-29-7f3a-01")]
    session = with_runs(junk, [file(line(5)), *junk], [file(line(5))])
    answer = DriveClient(session=session).read_runs(FOLDER_ID, NOW - runs.RECENT)
    assert len(session.calls) == 3 and len(answer) == 5 and len(runs.read(answer, NOW)[0]) == 1


def test_the_log_has_a_client_of_its_own(monkeypatch):
    """It is read at the same time as the board, and a refused folder must not make the board look for its own again."""
    made = []
    monkeypatch.setattr(drive, "DriveClient", lambda account: made.append(DriveClient(session=with_runs())) or made[-1])
    source = drive.DriveSource({}, FOLDER_ID)
    source.read(), source.read_runs(NOW), source.read(), source.read_runs(NOW)
    assert len(made) == 2 and [len(client.session.calls) for client in made] == [5, 3]


def test_without_the_folder_drive_is_not_asked_until_some_time_has_passed(monkeypatch):
    session, time = board_session(), [5000.0]
    monkeypatch.setattr(drive.time, "monotonic", lambda: time[0])
    client = DriveClient(session=session)
    for _ in range(5):
        client.read_board(FOLDER_ID)
        assert client.read_runs(FOLDER_ID, NOW) == []
    assert len(session.calls) == 1 + 5 * 2
    session.pages.update(with_runs().pages)       # the folder is made
    time[0] += drive.LOOK_AGAIN
    assert len(client.read_runs(FOLDER_ID, NOW)) == 1


def test_a_failure_of_the_folder_is_a_failed_read_of_the_log_only():
    session = with_runs()
    session.pages[RUNS_ID] = FakeResponse({}, status=500)
    source = drive.DriveSource(None, FOLDER_ID, client=DriveClient(session=session))
    answer = BoardStore(live_settings(), source=source, now=lambda: NOW).snapshot()
    assert not answer["stale"] and len(answer["agents"]) == 1 and codes(answer) == [("", "log_unavailable")]


# ---- a folder on this computer ----------------------------------------------------------------------------

@pytest.fixture
def home(tmp_path) -> Path:
    for part, name, record in (("agents", "developer", agent_file(state="idle")), ("tasks", "T-002", task_file())):
        (tmp_path / "board" / part).mkdir(parents=True)
        (tmp_path / "board" / part / f"{name}.json").write_text(record["description"], encoding="utf-8")
    return tmp_path / "board"


def test_a_folder_gives_the_files_that_were_changed_since_then_the_newest_first(home):
    source, since = FolderSource(str(home)), NOW - runs.RECENT
    assert source.read_runs(since) == []       # no folder `runs`: normal
    (home / "runs").mkdir()
    for number, days in ((1, 5), (2, 1), (3, 0)):
        path = home / "runs" / f"2026-12-2{number}-7f3a-01.json"
        path.write_text(file(line(5))["description"], encoding="utf-8")
        os.utime(path, ((NOW - timedelta(days=days)).timestamp(),) * 2)
    assert [record["name"][:10] for record in source.read_runs(since)] == ["2026-12-23", "2026-12-22"]
    (home / "runs" / "9999-12-29-7f3a-01.json").write_text("{}")
    for number in range(150):       # other names do not take the place of the log's own, and not every file is opened
        (home / "runs" / f"zz{number}.json").write_text("{}")
    names = [record["name"] for record in source.read_runs(since)]
    assert names[0][:10] == "2026-12-23" and names[1][:10] == "2026-12-22" and len(names) == runs.MAX_FILES + 1
    assert [record["name"] for record in source.read()["agents"]] == ["developer"]       # the other folders are read whole, however old


def test_a_folder_with_more_names_than_are_looked_at_is_said_on_the_board(home, monkeypatch):
    (home / "runs").mkdir()
    for number in range(4):
        (home / "runs" / f"{datetime.now(timezone.utc):%Y-%m-%d}-7f3a-0{number}.json").write_text('{"runs":[]}')
    for most, expected in ((4, []), (3, [("", "runs_left_out")])):
        monkeypatch.setattr(app_folder, "MAX_LOOKED", most)
        assert codes(BoardStore(live_settings(), source=FolderSource(str(home))).snapshot()) == expected


def test_a_link_in_the_place_of_the_folder_or_a_file_is_not_read(home, tmp_path):
    (tmp_path / "away").mkdir()
    (tmp_path / "away" / "2026-12-29-7f3a-01.json").write_text(file(line(5))["description"])
    (home / "runs").symlink_to(tmp_path / "away", target_is_directory=True)
    answer = BoardStore(live_settings(), source=FolderSource(str(home)), now=lambda: NOW).snapshot()
    assert codes(answer) == [("", "log_unavailable")] and answer["runs"] == []
    (home / "runs").unlink()
    (home / "runs").mkdir()
    (home / "runs" / "2026-12-29-7f3a-01.json").symlink_to(tmp_path / "away" / "2026-12-29-7f3a-01.json")
    answer = BoardStore(live_settings(), source=FolderSource(str(home)), now=lambda: datetime.now(timezone.utc)).snapshot()
    assert codes(answer) == [("2026-12-29-7f3a-01", "bad_run")] and answer["runs"] == []


def test_from_the_tool_that_writes_the_log_to_the_page(home, tmp_path, capsys):
    """The two halves together: tools/worklog.py writes the folder, the service shows who works."""
    env = {"WORK_LOG_DIR": str(tmp_path / "log"), "BOARD_SOURCE": "folder", "BOARD_PATH": str(home)}
    now = datetime.now(timezone.utc)       # the files' own times are the real clock's
    assert worklog.main(["start", "T-007", "developer", "Tests for the export button"], env, now) == 0
    name = re.search(r"R-\S+", capsys.readouterr().out)[0]

    def agent(minutes: int) -> dict:
        store = BoardStore(live_settings(), source=FolderSource(str(home)), now=lambda: now + timedelta(minutes=minutes))
        answer = store.snapshot("en")
        assert not any(p["code"] == "bad_run" for p in answer["problems"])
        return answer["agents"][0]
    assert (agent(5)["state"], agent(5)["task"], agent(5)["doing"]) == ("working", "T-007", "Tests for the export button")
    assert agent(70)["state"] == "idle" and "end not recorded" in agent(70)["doing"]
    assert worklog.main(["end", name, "done"], env, now + timedelta(minutes=30)) == 0
    assert agent(70)["state"] == "idle" and "recorded" not in agent(70)["doing"]


def test_the_example_of_the_format_is_a_line_that_the_service_reads():
    form = (ROOT / "team" / "board-format.md").read_text(encoding="utf-8").split("## Runs\n")[1]
    found, problems = runs.read([{"name": "2030-03-04-7f3a-01", "description": re.search(r"```json\n(.*)\n```", form)[1]}], datetime(2030, 3, 4, 11, tzinfo=timezone.utc))
    assert len(found) == 1 and problems == [] and worklog.FILE_MAX < board.MAX_DESCRIPTION
