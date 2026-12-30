"""Who works right now, from the work log (team/board-format.md, "Runs"; the log is written by tools/worklog.py).

A run with a start and no end is somebody at work. What an agent's own file says is typed by hand and easily forgotten, so
where the two differ the log is shown and the difference is a problem on the board. `blocked`, `meeting` and `off` stay as
typed: the log cannot know them. An agent without a line in the log is shown as its file says.

Like the rest of the board the files are outside input: a line that is not as it should be is left out and counted.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import board, strings, view

RECENT = timedelta(days=2)          # older runs say nothing about now
AHEAD = timedelta(minutes=10)       # a clock that is a little fast; a start further in the future is a fault
TYPED_FIRST = timedelta(minutes=15)  # so long a `working` typed after the last run's end counts: the next run's start may not be on the board yet
SKEW = timedelta(minutes=1)         # a typed time further in the future was guessed, and says nothing
MAX_FILES, MAX_LINES = 100, 60      # files of the last days, and lines in one of them: a full one holds about 13
RUN_ID = re.compile(r"R-\d{8}-[0-9a-f]{4}-\d{1,6}")
TASK = re.compile(r"T-\d{1,6}|none")


@dataclass(frozen=True)
class Run:
    id: str
    who: str | None
    task: str | None
    did: str | None
    start: datetime
    end: datetime | None

    @property
    def last(self) -> datetime:
        return self.end or self.start


def _text(value: object, allowed: re.Pattern) -> str | None:
    if value is not None and not (isinstance(value, str) and allowed.fullmatch(value)):
        raise ValueError
    return value


def _date(value: object) -> datetime:
    parsed = board.parse_date(value)
    if parsed is None:
        raise ValueError
    return parsed


def _run(line: object) -> Run:
    if not isinstance(line, dict) or not isinstance(line.get("id"), str) or not RUN_ID.fullmatch(line["id"]):
        raise ValueError
    did = line.get("did")
    if did is not None and not isinstance(did, str):
        raise ValueError
    start, end = _date(line.get("start")), None if line.get("end") is None else _date(line["end"])
    if end and end < start:
        raise ValueError
    return Run(line["id"], _text(line.get("who"), board.AGENT_ID_RE), _text(line.get("task"), TASK),
               board.shorten(board.clean(did), board.MAX_DOING) or None if did else None, start, end)


def read(files: object) -> tuple[list[Run], list[dict]]:
    """(the runs, the problems): one problem for each file that has a fault, however many."""
    found: dict[str, Run] = {}
    problems = []
    for file in (files if isinstance(files, list) else [])[:MAX_FILES]:
        if not isinstance(file, dict):
            continue
        name = file.get("name")
        name = board.clean(name)[:board.MAX_SHORT] if isinstance(name, str) else ""
        state, faulty = board.read_state(file.get("description")), False
        lines = state.get("runs") if state else None
        if not isinstance(lines, list) or len(lines) > MAX_LINES:
            lines, faulty = [], True
        for line in lines:
            try:
                run = _run(line)
            except ValueError:
                faulty = True
                continue
            found.setdefault(run.id, run)
        if faulty:
            problems.append(board.problem("runs", name, "bad_run", "runs"))
    return list(found.values()), problems


def _latest(runs: list[Run], now: datetime, open_for: timedelta) -> dict[str, tuple[Run, str]]:
    """For each agent the run that counts now, and what it says: "open", "lost" (no end was recorded) or "ended"."""
    said: dict[str, tuple[Run, str]] = {}
    for run in sorted(runs, key=lambda run: run.start):
        if run.who is None or now - run.last > RECENT or run.start - now > AHEAD:
            continue
        what = "ended" if run.end else "open" if now - run.start < open_for else "lost"
        if what == "open" or said.get(run.who, (run, ""))[1] != "open":       # somebody at work twice is at work until both have ended
            said[run.who] = (run, what)
    return said


def applied(agents: list[dict], runs: list[Run], now: datetime, open_minutes: int, lang: str) -> tuple[list[dict], list[dict]]:
    """(the agents as the log knows them, where the log and their files differ)."""
    latest, out, problems = _latest(runs, now, timedelta(minutes=open_minutes)), [], []
    s = strings.lang_strings(lang)
    for agent in agents:
        run, what = latest.get(agent["id"], (None, ""))
        typed, written = agent.get("state"), board.parse_date(agent.get("updated"))
        if written and written - now > SKEW:
            written = None
        if run is None or agent.get("invalid"):
            out.append(agent)
            continue
        if what == "ended" and typed == "working" and written and written > run.end and now - written <= TYPED_FIRST:
            out.append(agent)
            continue
        code = "run_lost" if what == "lost" else "log_differs" if (typed == "working") != (what == "open") else ""
        if what == "open" and typed in ("blocked", "meeting"):
            code = ""               # at work, and waiting or talking: no contradiction
        if code:
            problems.append(board.problem("agent", agent["id"], code, "state", lang))
        if typed in ("blocked", "meeting", "off"):
            out.append(agent)
        elif what == "open":
            same = typed == "working" and agent.get("task") == run.task
            updated = max(run.start, written) if written else run.start       # the start is an update too
            out.append({**agent, "state": "working", "task": None if run.task == "none" else run.task,
                        "doing": (agent.get("doing") if same else None) or run.did, "updated": updated.isoformat(timespec="seconds")})
        elif what == "lost":
            text = view.fill(s["run_lost"], time=view.clock(s, run.start, now))
            out.append({**agent, "state": "idle", "task": None if run.task == "none" else run.task, "doing": text})
        elif typed == "working":
            out.append({**agent, "state": "idle", "task": None, "doing": None, "updated": run.end.isoformat(timespec="seconds")})
        else:
            out.append(agent)
    return out, problems


def open_ones(runs: list[Run], now: datetime, open_minutes: int) -> list[dict]:
    """What the API says about the runs that go on. `recorded` is false when the end should have come by now."""
    return [{"who": run.who, "task": run.task, "did": run.did, "start": run.start.isoformat(timespec="seconds"),
             "recorded": now - run.start < timedelta(minutes=open_minutes)}
            for run in sorted(runs, key=lambda run: (run.start, run.id))
            if run.end is None and now - run.start <= RECENT and run.start - now <= AHEAD]
