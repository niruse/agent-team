"""The work log (tools/worklog.py, docs/work-log.md). Every transcript here is invented; only the form is Claude Code's."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import team
from tools import release_check, worklog
from tools.worklog import ClaudeCode, Log, Trouble, UnknownForm

ROOT = Path(__file__).parent.parent
TOOL = ROOT / "tools" / "worklog.py"
SESSION = "invented-session"
DAY = datetime(2030, 3, 4, 10, 0, tzinfo=timezone.utc)
PRIVATE = "Violet"       # a word of briefs and reports that must appear in no output
BRIEF = f"Run: T-007 developer: tests for the export button\nRead /srv/{PRIVATE}/plan first."
REPORT = f"Result: done\nVersion: 1a2b3c4\nThe file {PRIVATE} is finished."


def at(minute: float) -> str:
    return (DAY + timedelta(minutes=minute)).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Worker:
    """Writes the transcript of one worker, line by line, as Claude Code does."""

    def __init__(self, name: str) -> None:
        self.name, self.lines, self.requests = name, [], 0

    def line(self, kind: str, minute: float, message: dict, **more) -> Worker:
        self.lines.append({"type": kind, "timestamp": at(minute), "agentId": self.name, "isSidechain": True, "message": message, **more})
        return self

    def brief(self, minute: float, text: str = BRIEF) -> Worker:
        self.lines.append({"type": "attachment", "timestamp": at(minute), "attachment": {"type": "date"}})
        return self.line("user", minute, {"role": "user", "content": text})

    def woken(self, minute: float, text: str, wrapped: bool = True) -> Worker:
        text = f"{worklog.WOKEN}\n{text}\n\nAddress this before completing your current task." if wrapped else text
        return self.line("user", minute, {"role": "user", "content": text}, isMeta=True, origin={"kind": "coordinator"})

    def answer(self, minute: float, *blocks: dict, stop: str = "tool_use", tokens=(100, 20, 1000, 50)) -> Worker:
        """One request that stands on as many lines as it has blocks, each with the same numbers."""
        self.requests += 1
        usage = dict(zip(("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"), tokens))
        for block in blocks:
            self.line("assistant", minute, {"id": f"msg_{self.name}_{self.requests}", "role": "assistant", "content": [block], "stop_reason": stop, "usage": usage})
        return self

    def works(self, minute: float) -> Worker:
        call = f"call-{self.requests}"
        self.answer(minute, {"type": "thinking", "thinking": PRIVATE}, {"type": "tool_use", "id": call, "name": "Bash", "input": {"command": PRIVATE}})
        return self.line("user", minute, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call, "content": PRIVATE}]})

    def says(self, minute: float, text: str = REPORT) -> Worker:
        return self.answer(minute, {"type": "text", "text": text}, stop="end_turn")

    def hands_back(self, minute: float, text: str = REPORT) -> Worker:
        call = f"back-{self.requests}"
        self.answer(minute, {"type": "tool_use", "id": call, "name": "SubagentHandback", "input": {"message": text}})
        return self.line("user", minute, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call, "content": "ok"}]})

    def interrupted(self, minute: float) -> Worker:
        return self.line("user", minute, {"role": "user", "content": [{"type": "text", "text": "[Request interrupted by user]"}]})


@pytest.fixture
def place(tmp_path):
    return Place(tmp_path)


class Place:
    def __init__(self, folder: Path) -> None:
        self.folder, self.main = folder, folder / "projects" / "x" / f"{SESSION}.jsonl"
        self.main.parent.mkdir(parents=True)
        self.main.write_text(json.dumps({"type": "queue-operation", "timestamp": at(0), "content": PRIVATE}) + "\n", encoding="utf-8")
        self.env = {"WORK_LOG_DIR": str(folder / "log")}

    def put(self, *workers: Worker, kind: str = "general-purpose", tail: str = "", session: Path | None = None) -> Place:
        folder = (session or self.main).with_suffix("") / "subagents"
        folder.mkdir(parents=True, exist_ok=True)
        for worker in workers:
            (folder / f"agent-{worker.name}.jsonl").write_text("".join(json.dumps(line) + "\n" for line in worker.lines) + tail, encoding="utf-8")
            (folder / f"agent-{worker.name}.meta.json").write_text(json.dumps({"agentType": kind, "description": PRIVATE}), encoding="utf-8")
        return self

    def notice(self, minute: float, worker: str, status: str) -> None:
        text = f"<task-notification>\n<task-id>{worker}</task-id>\n<output-file>/x</output-file>\n<status>{status}</status>\n</task-notification>"
        with open(self.main, "a", encoding="utf-8") as file:
            file.write(json.dumps({"type": "queue-operation", "timestamp": at(minute), "content": text}) + "\n")

    def lines(self) -> list[dict]:
        with Log(self.env, SESSION).open() as log:
            log.add(ClaudeCode(self.main).runs())
            return [entry["line"] for entry in log.data["runs"]]

    def call(self, capsys, *argv: str, given: object = None, now: datetime = DAY) -> tuple[int, str]:
        code = worklog.main([*argv], {**self.env}, now, None if given is None else json.dumps(given).encode())
        said = capsys.readouterr()
        return code, said.out + said.err

    def scan(self, capsys, command: str = "scan") -> str:
        code, said = self.call(capsys, command, "--transcript", str(self.main))
        assert code == 0, said
        return said

    def stop(self, capsys, again: bool = False) -> tuple[int, str]:
        return self.call(capsys, "before-stop", given={"hook_event_name": "Stop", "transcript_path": str(self.main), "stop_hook_active": again})

    def ask(self, capsys, tool: str, more: dict | None = None, **given) -> tuple[int, str]:
        return self.call(capsys, "check-brief", given={"tool_name": tool, "tool_input": given, "transcript_path": str(self.main), **(more or {})})


def brief_of(lines: list[dict], *keys: str) -> list[tuple]:
    return [tuple(line[key] for key in keys) for line in lines]


# ---- reading --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("ends", ["hands_back", "says"])
def test_one_run_is_one_line_with_every_field(place, ends):
    worker = Worker("a1").brief(5).works(6).works(7)
    getattr(worker, ends)(41)
    assert place.put(worker).lines() == [{
        "id": f"R-20300304-{place_mark(place)}-1", "who": "developer", "task": "T-007", "did": "tests for the export button",
        "start": "2030-03-04T10:05:00+00:00", "end": "2030-03-04T10:41:00+00:00", "result": "done", "version": "1a2b3c4",
        "tokens": {"new": 3 * 170, "cached": 3000}, "from": "tool"}]       # three requests, five lines


def place_mark(place: Place, session: str = SESSION) -> str:
    with Log(place.env, session).open() as log:
        return log.data["mark"]


def test_a_worker_who_is_woken_gets_a_line_for_each_run(place):
    worker = Worker("a1").brief(0).works(1).hands_back(2)
    worker.woken(10, "Run: T-008 tester: second task").works(11).hands_back(12, "Result: sent back\nVersion: none")
    worker.woken(20, "Run: none developer: tidying up", wrapped=False).works(21).hands_back(25, "Result: passed")
    lines = place.put(worker).lines()
    assert brief_of(lines, "task", "who", "did", "result", "version") == [
        ("T-007", "developer", "tests for the export button", "done", "1a2b3c4"), ("T-008", "tester", "second task", "sent back", None),
        ("none", "developer", "tidying up", "passed", None)]
    assert [line["start"][11:16] + line["end"][11:16] for line in lines] == ["10:0010:02", "10:1010:12", "10:2010:25"]
    assert [line["tokens"]["new"] for line in lines] == [340, 340, 340]


def test_two_workers_at_once_stand_in_the_order_of_their_start(place):
    first, second = Worker("zz").brief(1).works(30).hands_back(40), Worker("aa").brief(2, "Run: T-009 tester: other").hands_back(5)
    assert brief_of(place.put(first, second).lines(), "task", "end") == [("T-007", "2030-03-04T10:40:00+00:00"), ("T-009", "2030-03-04T10:05:00+00:00")]


def test_a_run_that_did_not_end_is_open_and_says_nothing_about_it(place):
    line, = place.put(Worker("a1").brief(0).works(1)).lines()
    assert (line["end"], line["result"], line["version"], line["tokens"]) == (None, None, None, None)


@pytest.mark.parametrize("status, result", [("killed", "stopped"), ("stopped", "stopped"), ("failed", "not said"), ("completed", None)])
def test_a_run_whose_record_breaks_off_ends_when_the_session_says_so(place, status, result):
    place.put(Worker("a1").brief(0).works(7), Worker("b2").brief(1).works(8)).notice(9, "a1", status)
    broken, other = place.lines()
    assert broken["result"] == result and broken["end"] == ("2030-03-04T10:07:00+00:00" if result else None) and other["end"] is None


def test_a_stopped_run_and_the_next_one(place):
    worker = Worker("a1").brief(0).works(1).interrupted(3).woken(9, "Run: T-007 developer: again").hands_back(10)
    assert brief_of(place.put(worker).lines(), "end", "result") == [("2030-03-04T10:03:00+00:00", "stopped"), ("2030-03-04T10:10:00+00:00", "done")]


def test_what_is_not_a_new_run(place):
    """A summary repeats the brief, a word to somebody at work, a notice about a program of the worker's own."""
    worker = Worker("a1").brief(0).works(1)
    worker.line("user", 2, {"role": "user", "content": BRIEF}, isCompactSummary=True)
    worker.lines.append({"type": "attachment", "timestamp": at(3), "attachment": {"type": "queued_command", "prompt": BRIEF}})
    worker.woken(4, "Only a word in between").says(5, "Waiting for the tests")
    worker.line("user", 6, {"role": "user", "content": f"<task-notification>{BRIEF}"}, origin={"kind": "task-notification"}).works(7).hands_back(8)
    line, = place.put(worker).lines()
    assert (line["end"], line["result"], line["tokens"]["new"]) == ("2030-03-04T10:08:00+00:00", "done", 4 * 170)


def test_helpers_that_search_are_not_logged_and_a_session_without_workers_is_fine(place):
    assert place.lines() == []
    assert place.put(Worker("a1").brief(0).says(1), kind="Explore").lines() == []


@pytest.mark.parametrize("brief, expected", [
    ("Please write tests.", (None, None, None)), ("", (None, None, None)), (f"Hello\n{BRIEF}", (None, None, None)),
    ("Run: T-7 developer", (None, None, None)), ("Run: T-12345678 developer: x", (None, None, None)), ("Run: T-007 Two Words: x", (None, None, None)),
    ("Run: none, a quick look", ("none", None, "a quick look")), ("\n  Run:T-007  developer :  x  ", ("T-007", "developer", "x")),
    ('Run: T-007 developer: say "hi" \\ {}', ("T-007", "developer", 'say "hi" \\ {}')),
    ("Run: T-007 developer: a\u202eb\x07c\ud800d\te", ("T-007", "developer", "a b c d e")),
    ("Run: T-007 developer: " + "x" * 100_000, ("T-007", "developer", "x" * 119 + "…")), ("x" * 100_000 + "\n" + BRIEF, (None, None, None)),
])
def test_the_line_of_a_brief(brief, expected):
    assert worklog.the_run(brief) == expected


@pytest.mark.parametrize("report, expected", [
    (REPORT, ("done", "1a2b3c4")), ("**Result: passed**\n\n**Version:** `1a2b3c4d`", ("passed", "1a2b3c4d")), ("result: SENT BACK", ("sent back", None)),
    ("", ("not said", None)), ("All is done.\nResult: done", ("not said", None)), ("Result: almost done", ("not said", None)),
    ("Result: done\nVersion: the newest", ("done", None)), ("Version: 1a2b3c4\nResult: done", ("not said", None)),
])
def test_the_lines_of_a_report(report, expected):
    assert worklog.the_result(report) == expected


def spoiled(change) -> Worker:
    worker = Worker("a1").brief(0).works(1).hands_back(2)
    change(worker.lines)
    return worker


@pytest.mark.parametrize("change", [
    lambda lines: lines[2].pop("timestamp"), lambda lines: lines[2].update(timestamp="yesterday"), lambda lines: lines[2].update(timestamp="2030-03-04T10:00:00"),
    lambda lines: lines[2].pop("message"), lambda lines: lines[2]["message"].update(content=5), lambda lines: lines[2]["message"].update(content=["x"]),
    lambda lines: lines[2]["message"].pop("usage"), lambda lines: lines[2]["message"].pop("id"), lambda lines: lines[2]["message"].update(usage={"tokens": 5}),
    lambda lines: lines[2]["message"]["usage"].update(input_tokens="many"), lambda lines: lines[2]["message"]["usage"].update(output_tokens=-5),
    lambda lines: lines[2].pop("type"), lambda lines: lines.insert(1, ["a list"]), lambda lines: lines.pop(1),
])
def test_a_form_that_is_not_known_gives_an_error_and_no_line_at_all(place, capsys, change):
    place.put(Worker("b2").brief(0).hands_back(1), spoiled(change))
    with pytest.raises(UnknownForm):
        ClaudeCode(place.main).runs()
    code, said = place.call(capsys, "scan", "--transcript", str(place.main))
    assert code == 1 and "work log:" in said and "Traceback" not in said and PRIVATE not in said
    assert not list((place.folder / "log").glob("*.json"))


def test_a_last_line_that_is_being_written_is_left_for_the_next_time_and_a_broken_one_inside_is_an_error(place):
    worker = Worker("a1").brief(0).works(1)
    assert len(place.put(worker, tail='{"type":"assistant","mess').lines()) == 1
    with pytest.raises(UnknownForm):
        place.put(worker, tail='{"type":"assistant","mess\n').lines()


# ---- the copy and the files of the board -----------------------------------------------------------------

def test_scanning_twice_changes_nothing_and_a_run_that_goes_on_keeps_its_id(place, capsys):
    worker = Worker("a1").brief(0).works(1)
    assert "at work" in place.put(worker, Worker("b2").brief(3).hands_back(4)).scan(capsys)
    before = place.lines()
    place.put(worker.works(5))
    assert "nothing new" in place.scan(capsys) and place.lines() == before       # more work alone is no news for the board
    place.put(worker.hands_back(6))
    assert place.scan(capsys).count("R-") == 1
    assert [line["id"] for line in place.lines()] == [line["id"] for line in before]


def test_an_interruption_in_the_middle_leaves_the_copy_as_it_was(place, monkeypatch):
    place.put(Worker("a1").brief(0).hands_back(1)).lines()
    copy, = (place.folder / "log").glob("*.json")
    was = copy.read_bytes()
    place.put(Worker("b2").brief(3).hands_back(4))
    with monkeypatch.context() as patch:
        patch.setattr(worklog.os, "replace", lambda *_: (_ for _ in ()).throw(KeyboardInterrupt))
        with pytest.raises(KeyboardInterrupt):
            place.lines()
    assert copy.read_bytes() == was and sorted(path.name for path in copy.parent.iterdir()) == [copy.name]
    assert [line["id"][-2:] for line in place.lines()] == ["-1", "-2"]


def test_a_copy_that_cannot_be_read_is_left_alone(place, capsys):
    place.put(Worker("a1").brief(0)).lines()
    copy, = (place.folder / "log").glob("*.json")
    copy.write_text("{half")
    code, said = place.call(capsys, "scan", "--transcript", str(place.main))
    assert code == 1 and "cannot be read" in said and copy.read_text() == "{half"


def test_a_lock_that_was_left_behind_does_not_stop_the_log_for_ever(place):
    place.put(Worker("a1").brief(0)).lines()
    copy, = (place.folder / "log").glob("*.json")
    lock = copy.with_suffix(".lock")
    lock.touch()
    os.utime(lock, (time.time() - 1000,) * 2)
    assert len(place.lines()) == 1 and not lock.exists()


def many(count: int, text: str, ended: bool) -> list[Worker]:
    workers = [Worker(f"w{number:03d}").brief(number / 10, f"Run: T-123456 {'d' * 32}: {text}") for number in range(count)]
    return [worker.hands_back(200, f"Result: sent back\nVersion: {'f' * 40}") for worker in workers] if ended else workers


@pytest.mark.parametrize("text", ["x" * 120, '"\\' * 60, "ש" * 120])
def test_a_file_never_grows_above_its_limit_also_when_open_runs_end_in_it(place, text):
    for ended in (False, True):
        place.put(*many(40, text, ended)).lines()
        with Log(place.env, SESSION).open() as log:
            files = log.files()
        assert max(map(len, files.values())) <= worklog.FILE_MAX and len(files) > 3
        assert sum(len(json.loads(state)["runs"]) for state in files.values()) == 40
        assert all(re.fullmatch(r"2030-03-04-[0-9a-f]{4}-\d\d", name) for name in files)
        if not ended:
            before = {name: [line["id"] for line in json.loads(state)["runs"]] for name, state in files.items()}
    assert {name: [line["id"] for line in json.loads(state)["runs"]] for name, state in files.items()} == before


def test_midnight_and_summer_time(place, monkeypatch):
    """The day is the one of the start, in UTC, wherever the computer stands."""
    monkeypatch.setenv("TZ", "Asia/Jerusalem")
    if hasattr(time, "tzset"):
        time.tzset()
    try:
        late, summer = Worker("a1").brief(14 * 60 - 1).hands_back(14 * 60 + 5), Worker("b2").brief(0).hands_back(90)
        for line in summer.lines:       # 02:00 on 29 March 2030, in the hour that the clock there skips
            line["timestamp"] = line["timestamp"].replace("2030-03-04T10", "2030-03-28T23").replace("2030-03-04T11", "2030-03-29T00")
        lines = place.put(late, summer).lines()
    finally:
        monkeypatch.undo()
        if hasattr(time, "tzset"):
            time.tzset()
    assert brief_of(lines, "start", "end") == [("2030-03-04T23:59:00+00:00", "2030-03-05T00:05:00+00:00"), ("2030-03-28T23:00:00+00:00", "2030-03-29T00:30:00+00:00")]
    assert [line["id"][2:10] for line in lines] == ["20300304", "20300328"]


def test_runs_before_the_first_day_are_left_out(place, capsys):
    place.put(Worker("a1").brief(0).hands_back(1), Worker("b2").brief(24 * 60).hands_back(24 * 60 + 1))
    place.env["WORK_LOG_FROM"] = "2030-03-05"
    assert [line["start"][:10] for line in place.lines()] == ["2030-03-05"]
    place.env["WORK_LOG_FROM"] = "tomorrow"
    assert place.call(capsys, "scan", "--transcript", str(place.main))[0] == 1


def test_a_second_session_never_uses_the_first_ones_four_characters(place, monkeypatch):
    other = place.main.with_name("another-session.jsonl")
    other.write_text("")
    place.put(Worker("a1").brief(0)).put(Worker("a1").brief(1), session=other).lines()
    mark = place_mark(place)
    real = worklog.hashlib.sha256

    class Same:       # the first four characters are the same for both sessions
        def __init__(self, data):
            self.data = data

        def hexdigest(self):
            return (mark if self.data.endswith(b" 0") else "") + real(self.data).hexdigest()
    monkeypatch.setattr(worklog.hashlib, "sha256", Same)
    with Log(place.env, "another-session").open() as log:
        log.add(ClaudeCode(other).runs())
        assert log.data["turn"] == 1 and log.data["mark"] != mark and mark not in " ".join(log.files())


def test_pending_until_the_board_has_exactly_this_content(place, capsys):
    worker = Worker("a1").brief(0).works(1)
    said = place.put(worker).scan(capsys, "pending")
    name, first = re.search(r"delivered (\S+) (\w+)", said).groups()
    assert f"create the file {name} in the folder runs" in said and json.loads(said.splitlines()[1])["runs"][0]["end"] is None
    where = ("--transcript", str(place.main))
    assert place.call(capsys, "delivered", name, "00000000", *where)[0] == 1 and place.call(capsys, "delivered", "x", first, *where)[0] == 1
    assert place.call(capsys, "delivered", name, first, *where) == (0, "noted\n")
    assert place.scan(capsys, "pending") == "nothing is pending\n"
    place.put(worker.hands_back(2))
    said = place.scan(capsys, "pending")
    assert f"update the file {name}" in said and first not in said
    shown = re.search(r"delivered \S+ (\w+)", said)[1]
    place.put(worker.woken(5, BRIEF)).scan(capsys)       # a new run while the manager was writing the older content
    assert "pending again" in place.call(capsys, "delivered", name, shown, *where)[1] and "update" in place.scan(capsys, "pending")
    assert place.call(capsys, "other-mark", *where)[0] == 1       # the board has it under this name


def test_other_characters_when_the_board_has_a_file_of_that_name(place, capsys):
    place.put(Worker("a1").brief(0)).lines()
    old = place_mark(place)
    code, said = place.call(capsys, "other-mark", "--transcript", str(place.main))
    assert code == 0 and place_mark(place) != old and old not in place.scan(capsys, "pending") and place_mark(place) in place.lines()[0]["id"]


@pytest.fixture
def board(place) -> Path:
    board = place.folder / "board"
    (board / "agents").mkdir(parents=True)
    (board / "agents" / "plant-expert.json").write_text("{}")
    place.env.update(BOARD_SOURCE="folder", BOARD_PATH=str(board))
    return board


def test_a_board_in_a_folder_is_written_by_the_tool(place, board, capsys):
    worker = Worker("a1").brief(0)
    assert "1 file(s)" in place.put(worker).scan(capsys)
    file, = (board / "runs").iterdir()
    assert re.fullmatch(r"2030-03-04-[0-9a-f]{4}-01\.json", file.name) and json.loads(file.read_text())["runs"][0]["end"] is None
    file.chmod(0o640)
    place.put(worker.hands_back(3))
    assert place.stop(capsys) == (0, "")       # nothing for the manager to do
    assert json.loads(file.read_text())["runs"][0]["result"] == "done" and (os.name == "nt" or file.stat().st_mode & 0o777 == 0o640)
    for copy in (place.folder / "log").glob("*.json"):       # the local copy is lost: the same file again, not a second one
        copy.unlink()
    place.scan(capsys)
    assert [path.name for path in (board / "runs").iterdir()] == [file.name]


def test_a_file_of_another_session_on_the_board_is_not_touched(place, board, capsys):
    place.put(Worker("a1").brief(0)).lines()
    (board / "runs").mkdir()
    foreign = board / "runs" / f"2030-01-01-{place_mark(place)}-01.json"
    foreign.write_text('{"runs":[{"start":"2030-01-01T00:00:00+00:00"}]}')
    for copy in (place.folder / "log").glob("*.json"):
        copy.unlink()
    was, _ = foreign.read_bytes(), place.scan(capsys)
    assert foreign.read_bytes() == was and place_mark(place) not in foreign.name and len(list((board / "runs").iterdir())) == 2


def test_nothing_is_written_through_a_link_into_a_repository_or_beside_a_board(place, board, capsys):
    place.put(Worker("a1").brief(0))
    where = ("scan", "--transcript", str(place.main))
    (place.folder / "away").mkdir()
    (board / "runs").symlink_to(place.folder / "away", target_is_directory=True)
    assert place.call(capsys, *where)[0] == 1 and not list((place.folder / "away").iterdir())
    (board / "runs").unlink()
    place.env["WORK_LOG_DIR"] = str(ROOT / "work-log-here")
    code, said = place.call(capsys, *where)
    assert code == 1 and "inside a repository" in said and not (ROOT / "work-log-here").exists()
    place.env.update(WORK_LOG_DIR=str(place.folder / "log"), BOARD_PATH=str(place.folder / "log"))
    assert place.call(capsys, *where)[0] == 1


@pytest.mark.skipif(os.name == "nt", reason="Windows has other rights")
def test_the_copy_is_its_owners_alone(place):
    place.put(Worker("a1").brief(0)).lines()
    folder = place.folder / "log"
    assert folder.stat().st_mode & 0o777 == 0o700 and {path.stat().st_mode & 0o777 for path in folder.iterdir()} == {0o600}


# ---- by hand -------------------------------------------------------------------------------------------

def test_a_run_by_hand_takes_the_computers_time(place, capsys):
    code, said = place.call(capsys, "start", "T-007", "developer", f"Tests for\nthe export button")
    name = said.split()[0]
    assert code == 0 and "at work" in said
    assert place.call(capsys, "end", name, "done", "--version", "HEAD")[0] == 1
    code, said = place.call(capsys, "end", name, "done", "--version", "1a2b3c4", now=DAY + timedelta(minutes=30))
    assert code == 0 and place.call(capsys, "end", name, "done")[0] == 1       # it has ended
    line, = json.loads(place.call(capsys, "pending")[1].splitlines()[1])["runs"]
    assert (line["start"], line["end"], line["from"], line["tokens"], line["did"]) == \
           ("2030-03-04T10:00:00+00:00", "2030-03-04T10:30:00+00:00", "hand", None, "Tests for the export button")
    assert place.call(capsys, "start", "T-007", "nobody-here", "x")[0] == 1 and place.call(capsys, "start", "7", "developer", "x")[0] == 1


def test_a_scan_without_a_transcript_says_what_to_do(place, capsys):
    place.env["CLAUDE_CONFIG_DIR"] = str(place.folder)
    for session in ("", SESSION + "-none", "../../x"):
        place.env["CLAUDE_CODE_SESSION_ID"] = session
        code, said = place.call(capsys, "scan")
        assert code == 1 and "start and end" in said
    place.env["CLAUDE_CODE_SESSION_ID"] = SESSION       # and with one it is found by itself
    assert place.call(capsys, "scan") == (0, "nothing new\n")


# ---- the hooks -----------------------------------------------------------------------------------------

def test_a_start_without_a_task_is_refused(place, capsys):
    code, said = place.ask(capsys, "Agent", prompt="Please write tests.", subagent_type="general-purpose")
    assert code == 2 and "Run: T-007 developer:" in said
    assert place.ask(capsys, "Agent", prompt="Run: T-007 nobody-here: x")[0] == 2
    assert place.ask(capsys, "Agent", prompt=BRIEF, subagent_type="general-purpose") == (0, "")
    assert place.ask(capsys, "Agent", prompt="Run: none, a quick look") == (0, "")
    assert place.ask(capsys, "Agent", prompt="Where is it?", subagent_type="Explore") == (0, "")
    assert place.ask(capsys, "Agent", {"agent_id": "a1"}, prompt="A worker's own helper") == (0, "")
    assert place.ask(capsys, "Bash", command="ls") == (0, "")


def test_agents_of_the_own_board_are_known(place, board, capsys):
    assert place.ask(capsys, "Agent", prompt="Run: T-007 plant-expert: x")[0] == 0
    assert place.ask(capsys, "Agent", prompt="Run: T-007 cake-expert: x")[0] == 2
    place.env["WORK_LOG_AGENTS"] = "other, Cake-Expert"
    assert place.ask(capsys, "Agent", prompt="Run: T-007 cake-expert: x")[0] == 0


def test_a_message_is_a_brief_only_for_somebody_who_has_ended(place, capsys):
    place.put(Worker("busy").brief(0).works(1), Worker("free").brief(0).hands_back(1))
    assert place.ask(capsys, "SendMessage", to="busy", message="One more thing") == (0, "")
    assert place.ask(capsys, "SendMessage", to="free", message="One more thing")[0] == 2
    assert place.ask(capsys, "SendMessage", to="free", message=BRIEF) == (0, "")
    assert place.ask(capsys, "SendMessage", to="free", message="Run: T-007 nobody-here: x")[0] == 2
    assert place.ask(capsys, "SendMessage", to="another session", message="Hello") == (0, "")
    assert place.ask(capsys, "SendMessage", to="free", message={"type": "shutdown_request"}) == (0, "")


def test_a_turn_is_held_once_and_not_twice(place, capsys):
    place.put(Worker("a1").brief(0).hands_back(1))
    code, said = place.stop(capsys)
    assert code == 2 and "word for word" in said and '{"runs":[' in said
    assert place.stop(capsys, again=True) == (0, "")       # the storage may be down: the session is not locked
    assert place.stop(capsys)[0] == 2                      # the next turn
    place.call(capsys, *re.search(r"(delivered) (\S+) (\w+)", said).groups(), "--transcript", str(place.main))
    assert place.stop(capsys) == (0, "")


def test_the_hook_prints_two_files_and_names_the_rest(place, capsys):
    said = place.put(*many(40, "x" * 120, True)).stop(capsys)[1]
    assert said.count('{"runs":[') == 2 and "more: python3 tools/worklog.py pending" in said


def test_an_unknown_form_holds_one_turn_of_the_session_and_never_a_start(place, capsys):
    place.put(spoiled(lambda lines: lines[2].pop("timestamp")))
    assert place.stop(capsys)[0] == 2 and place.stop(capsys) == (0, "")
    assert place.ask(capsys, "SendMessage", to="a1", message="One more thing")[0] == 1       # 1 stops nothing


@pytest.mark.parametrize("given", [b"", b"{half", b"[]", b"\xff"])
@pytest.mark.parametrize("command", ["check-brief", "before-stop"])
def test_a_fault_of_the_tool_stops_nothing(place, capsys, command, given):
    assert worklog.main([command], place.env, DAY, given) == 1
    assert worklog.main([command, "--unknown"], place.env, DAY, given) == 1       # argparse itself would say 2
    assert worklog.main([command], {**place.env, "WORK_LOG": "off"}, DAY, given) == 0
    assert "Traceback" not in capsys.readouterr().err


def test_a_missing_transcript_stops_nothing_for_long_and_names_no_path(place, capsys):
    place.main.unlink()
    code, said = place.stop(capsys)
    assert code == 2 and str(place.folder) not in said and place.stop(capsys)[0] == 0


HOOKS = json.loads((ROOT / "tools" / "hooks" / "claude-code.json").read_text(encoding="utf-8"))["hooks"]


@pytest.mark.skipif(os.name == "nt", reason="the hooks' commands are written for a Unix shell")
def test_the_shipped_hooks_run_the_tool_and_do_nothing_without_it(place):
    place.put(Worker("a1").brief(0).hands_back(1))
    calls = {"PreToolUse": {"tool_name": "Agent", "tool_input": {"prompt": "no task"}}, "Stop": {}}
    assert set(HOOKS) == set(calls) and HOOKS["PreToolUse"][0]["matcher"] == "Agent|SendMessage"
    for event, call in calls.items():
        command = HOOKS[event][0]["hooks"][0]["command"]
        for folder, expected in ((str(ROOT), 2), (str(place.folder), 0), (None, 0)):
            env = {"PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}", **place.env, **({"AGENT_TEAM_DIR": folder} if folder else {})}
            done = subprocess.run(["sh", "-c", command], input=json.dumps({**call, "transcript_path": str(place.main)}).encode(), env=env, capture_output=True)
            assert done.returncode == expected, (event, folder, done.stderr)


def test_the_push_hooks_installer_does_not_install_these(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    before = set((tmp_path / ".git" / "hooks").glob("*")) if (tmp_path / ".git" / "hooks").exists() else set()
    release_check.install_hook()
    assert {path.name for path in set((tmp_path / ".git" / "hooks").glob("*")) - before} == {"pre-push"} and not (tmp_path / "home").exists()


# ---- private, and the documents -------------------------------------------------------------------------

def test_no_other_word_of_a_brief_or_a_report_appears_anywhere(place, capsys):
    worker = Worker("a1").brief(0).works(1).says(2, f"{PRIVATE}\n{REPORT}").woken(3, f"{PRIVATE} without its line").works(4).hands_back(5)
    place.put(worker, Worker("b2").brief(1).works(2).interrupted(3))
    said = "".join([place.scan(capsys), place.scan(capsys, "pending"), place.stop(capsys)[1],
                    place.ask(capsys, "Agent", prompt=f"{PRIVATE} without its line")[1], place.ask(capsys, "SendMessage", to="a1", message=PRIVATE)[1]])
    copies = "".join(path.read_text(encoding="utf-8") for path in (place.folder / "log").iterdir())
    assert "task: not said" in said and "tests for the export button" in copies
    for text in (said, copies):
        assert PRIVATE not in text and SESSION not in text and "/srv" not in text


def test_the_tool_uses_no_network_and_only_the_standard_library():
    names = set(re.findall(r"^(?:from|import) ([\w]+)", TOOL.read_text(encoding="utf-8"), flags=re.MULTILINE))
    assert names <= set(sys.stdlib_module_names) and not names & {"socket", "urllib", "http", "subprocess", "ssl"}


def test_the_documents_and_the_tool_agree(place):
    form = (ROOT / "team" / "board-format.md").read_text(encoding="utf-8").split("## Runs\n")[1].split("\n## ")[0]
    guide, readme = ((ROOT / name).read_text(encoding="utf-8") for name in ("docs/work-log.md", "README.md"))
    line, = place.put(Worker("a1").brief(0).hands_back(1)).lines()
    example, = json.loads(re.search(r"```json\n(.*)\n```", form)[1])["runs"]
    rows = [name for row in form.splitlines() if row.startswith("| `") for name in re.findall(r"`(\w+)`", row.split("|")[1])]
    assert list(line) == list(example) and sorted(rows) == sorted(line) and set(line["tokens"]) == set(example["tokens"])
    for command in ("scan", "pending", "delivered", "other-mark", "start", "end"):
        assert f"`python3 tools/worklog.py {command}" in guide, command
    assert all(f"`{word}`" in form for word in (*worklog.RESULTS, worklog.STOPPED, worklog.NOT_SAID)) and all(f"`{name}`" in guide for name in worklog.HELPERS)
    used = set(re.findall(r'env\.get\("(WORK_LOG\w*)"', TOOL.read_text(encoding="utf-8")))
    assert used == {"WORK_LOG", "WORK_LOG_DIR", "WORK_LOG_FROM", "WORK_LOG_AGENTS"} and all(f"| `{name}` |" in readme for name in used)
    assert f"at most {worklog.DID_MAX} characters" in guide and "2.1.358" in guide and "2.1.358" in ClaudeCode.__doc__
    assert set(worklog.SHORT_IDS) == set(team.SHORT_IDS) and worklog.the_run("Run: T-007 developer: tests for the export button")[0] == "T-007"
    assert "Run: T-007 developer:" in (ROOT / "team" / "runbook.md").read_text(encoding="utf-8")
