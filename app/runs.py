"""Who works right now, from the work log (team/board-format.md, "Runs"; the log is written by tools/worklog.py).

A run with a start and no end is somebody at work. What an agent's own file says is typed by hand and easily forgotten, so
where the two differ the log is shown and the difference is a problem on the board. `blocked`, `meeting` and `off` stay as
typed: the log cannot know them. An agent without a line in the log is shown as its file says.

Like the rest of the board the files are outside input: a line that is not as it should be is left out and counted.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from . import board, strings, view

RECENT = timedelta(days=2)          # older runs say nothing about now
AHEAD = timedelta(minutes=10)       # a clock that is a little fast; a start further in the future is a fault
TYPED_FIRST = timedelta(minutes=15)  # so long a `working` typed after the last run's end counts: the next run's start may not be on the board yet
SKEW = timedelta(minutes=1)         # a typed time further in the future was guessed, and says nothing
MAX_FILES, MAX_LINES = 100, 60      # files of the last days, and lines in one of them: a full one holds about 13
MAX_OPEN = 100                      # runs without an end that are kept and sent, the newest
FILE = re.compile(r"\d{4}-\d\d-\d\d-[0-9a-f]{4}-\d{2,6}", re.ASCII)       # the name of a file of the log
RUN_ID = re.compile(r"R-\d{8}-[0-9a-f]{4}-\d{1,6}", re.ASCII)
TASK = re.compile(r"T-\d{1,6}|none", re.ASCII)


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


def _counts(run: Run, now: datetime) -> bool:
    """Does this run say anything about now? Not one of days ago, and not one with a time in the future."""
    return now - run.last <= RECENT and run.last - now <= AHEAD


def is_ours(name: object, now: datetime) -> bool:
    """The name of a file of the log, of a day that has come. Tomorrow's passes: a clock may be a little fast. Later ones
    would stand in front of the real files for ever, since the newest names are read first."""
    return isinstance(name, str) and FILE.fullmatch(name) is not None and name[:10] <= (now + timedelta(days=1)).astimezone(timezone.utc).date().isoformat()


def _kept(runs: list[Run], now: datetime) -> tuple[list[Run], bool]:
    """What is needed to say who works, the latest news last: the newest open runs, and for each agent the one that ended
    last, which with two at once is not always the one that started last. True when there were too many open ones. Done once for each read, not for every visitor."""
    runs = sorted((run for run in runs if _counts(run, now)), key=lambda run: (run.last, run.start, run.id))
    going = [run for run in runs if run.end is None]
    ended = {run.who: run for run in runs if run.end and run.who}
    return sorted([*going[-MAX_OPEN:], *ended.values()], key=lambda run: (run.last, run.start, run.id)), len(going) > MAX_OPEN


def read(files: object, now: datetime) -> tuple[list[Run], list[dict]]:
    """(the runs that count, the problems): one problem for each file that has a fault, however many."""
    found: dict[str, Run] = {}
    stands_in: dict[str, str] = {}       # the first file with this run
    faulty: set[str] = set()
    problems = []
    records = [file for file in files if isinstance(file, dict)] if isinstance(files, list) else []
    named = sorted((file for file in records if is_ours(file.get("name"), now)),
                   key=lambda file: file["name"], reverse=True)
    if len(named) < len(records) or len(named) > MAX_FILES:
        problems.append(board.problem("runs", "", "runs_left_out"))
    for file in named[:MAX_FILES]:
        name = file["name"]
        state = board.read_state(file.get("description"))
        lines = state.get("runs") if state else None
        if not isinstance(lines, list) or len(lines) > MAX_LINES:
            lines = []
            faulty.add(name)
        for line in lines:
            try:
                run = _run(line)
            except ValueError:
                faulty.add(name)
                continue
            other = found.setdefault(run.id, run)
            first = stands_in.setdefault(run.id, name)
            if other != run:       # one id, two stories: the one that has an end is the later one
                faulty |= {first, name}
                found[run.id] = run if run.end and not other.end else other
    problems += [board.problem("runs", name, "bad_run", "runs") for name in sorted(faulty, reverse=True)]
    kept, too_many = _kept(list(found.values()), now)
    if too_many:
        problems.append(board.problem("runs", "", "too_many_runs"))
    return kept, problems


def _latest(runs: list[Run], now: datetime, open_for: timedelta) -> dict[str, tuple[Run, str]]:
    """For each agent the run that counts now, and what it says: "open", "lost" (no end was recorded) or "ended"."""
    said: dict[str, tuple[Run, str]] = {}
    for run in runs:       # in the order of their news: the end, or the start of one without an end
        if run.who is None or not _counts(run, now):
            continue
        what = "ended" if run.end else "open" if now - run.start < open_for else "lost"
        if what == "open" or said.get(run.who, (run, ""))[1] != "open":       # somebody at work twice is at work until both have ended
            said[run.who] = (run, what)
    return said


def _missing_ends(runs: list[Run], latest: dict[str, tuple[Run, str]], now: datetime, open_for: timedelta) -> set[str]:
    """The agents who are shown by a run that has ended, while one that started after it began has no end and is past its
    time. One that was forgotten before the newer work began stays quiet."""
    return {run.who for run in runs if run.who in latest and run.end is None and _counts(run, now) and now - run.start >= open_for
            and latest[run.who][1] == "ended" and run.start > latest[run.who][0].start}


def applied(agents: list[dict], runs: list[Run], now: datetime, open_minutes: int, lang: str,
            kept_off: frozenset[str] = frozenset(), tasks: bool = True) -> tuple[list[dict], list[dict]]:
    """(the agents as the log knows them, where the log and their files differ). `kept_off`: agents that a switch keeps
    off although their file says that they are at work. The board says that already, so it is not said a second time.
    Without `tasks` (FEATURE_TASKS is off) an agent takes its state from the log, and neither the task nor the words."""
    open_for = timedelta(minutes=open_minutes)
    latest, out, problems = _latest(runs, now, open_for), [], []
    missing = _missing_ends(runs, latest, now, open_for)
    s = strings.lang_strings(lang)
    for agent in agents:
        run, what = latest.get(agent["id"], (None, ""))
        typed, written = agent.get("state"), board.parse_date(agent.get("updated"))
        if written and written - now > SKEW:
            written = None
        if run is None or agent.get("invalid"):
            out.append(agent)
            continue
        if agent["id"] in missing:
            problems.append(board.problem("agent", agent["id"], "run_lost", "state", lang))
        if what == "ended" and typed == "working" and written and written > run.end and now - written <= TYPED_FIRST:
            out.append(agent)
            continue
        code, field = "run_lost" if what == "lost" else "log_differs" if (typed == "working") != (what == "open") else "", "state"
        if what == "open" and typed in ("blocked", "meeting"):
            code = ""               # at work, and waiting or talking: no contradiction
        elif tasks and what == "open" and not code and run.task and (agent.get("task") or "none") != run.task:
            code, field = "log_differs", "task"
        if code == "log_differs" and typed == "off":       # the log is not what is shown here
            code = "" if agent["id"] in kept_off else "log_differs_off"
        if code:
            problems.append(board.problem("agent", agent["id"], code, field, lang))
        if typed in ("blocked", "meeting", "off"):
            out.append(agent)
        elif what == "open":
            same = typed == "working" and (not tasks or agent.get("task") == run.task)
            task, did = (None if run.task == "none" else run.task, run.did) if tasks else (agent.get("task") if same else None, None)
            updated = max(run.start, written) if written else run.start       # the start is an update too
            out.append({**agent, "state": "working", "task": task,
                        "doing": (agent.get("doing") if same else None) or did, "updated": updated.isoformat(timespec="seconds")})
        elif what == "lost":
            text = view.fill(s["run_lost"], time=view.clock(s, run.start, now))
            out.append({**agent, "state": "idle", "task": run.task if tasks and run.task != "none" else None, "doing": text})
        elif typed == "working":
            out.append({**agent, "state": "idle", "task": None, "doing": None, "updated": run.end.isoformat(timespec="seconds")})
        else:
            out.append(agent)
    return out, problems


def open_ones(runs: list[Run], now: datetime, open_minutes: int, tasks: bool = True) -> list[dict]:
    """What the API says about the runs that go on. `recorded` is false when the end should have come by now. Without
    `tasks` (FEATURE_TASKS is off) it does not say what for."""
    return [{"who": run.who, "task": run.task if tasks else None, "did": run.did if tasks else None, "start": run.start.isoformat(timespec="seconds"),
             "recorded": now - run.start < timedelta(minutes=open_minutes)}
            for run in runs if run.end is None and _counts(run, now)]
