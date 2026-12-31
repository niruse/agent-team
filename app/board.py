"""Turn Drive file metadata into the board model.

Everything read from a source is outside input: any agent (or person) may have written anything
into a description. Nothing here raises on bad input, whatever one record holds.

Two kinds of trouble are kept apart:
- The record cannot be read at all (no description, not JSON, not an object, too long, or a name
  that is not an id): it is still listed, with `invalid: true` and no details.
- One field is faulty (wrong type, unknown value, bad date, text that had to be shortened): only
  that field is blanked (or shortened) and its name goes into the item's `faults`. Everything else
  about the item stands, so a late task stays late.
Either way there is one entry per fault in `problems`.

No storage id leaves this module.
"""
from __future__ import annotations

import json
import re
import logging
from datetime import datetime

from . import strings

log = logging.getLogger("agent_team.board")

STATES = ("idle", "working", "blocked", "meeting", "off")
RANKS = ("manager", "worker")
STATUSES = ("todo", "doing", "review", "done", "blocked")
AGENT_ORDER = ("manager", "designer", "developer", "tester")  # then any others, by id

MAX_DESCRIPTION = 4000
MAX_NAME = 120
MAX_SHORT = 40      # role, dept, owner, reviewer, task id
MAX_DOING = 200
MAX_MINUTES = 60 * 24 * 365
MAX_ITEMS = 500     # per list
MAX_TOKENS, MAX_ACTIONS, MAX_RETURNS = 10 ** 12, 10 ** 7, 10 ** 4   # each count has its own ceiling
MAX_LESSONS, MAX_LESSON = 5, 200

AGENT_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")
TASK_NAME_RE = re.compile(r"^(T-\d{1,6})(?:\s+(.*))?$", re.DOTALL)
# Control characters, line and paragraph separators, the byte order mark, and every character that
# changes text direction (marks, embeddings, overrides, isolates, the Arabic letter mark).
CONTROL_RE = re.compile("[\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028\u2029\u202a-\u202e\u2066-\u2069\ufeff]")
# Characters that draw nothing (zero width, soft hyphen, fillers, variation selectors, tags). At the start of a text they are dropped,
# so a text of nothing else is empty, as one of spaces is. Inside and at the end they stay: words and emoji are joined with some of them.
UNSEEN_RE = re.compile("^[\\s\u00ad\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200d\u2060-\u2065\u206a-\u206f\u2800\u3164\ufe00-\ufe0f\uffa0\ufff0-\ufffb\U000e0000-\U000e0fff]+")
SURROGATE_RE = re.compile("[\ud800-\udfff]")   # half of a pair: cannot be sent as UTF-8 at all


def clean(value: str) -> str:
    """Text that is safe to send and to show: no lone surrogates, no control or direction characters, and empty when nothing in it is seen."""
    return UNSEEN_RE.sub("", CONTROL_RE.sub(" ", SURROGATE_RE.sub("\ufffd", value))).strip()


def shorten(text: str, limit: int) -> str:
    """At most `limit` characters: a longer text ends with a whole word and "…", so it is seen that something is missing."""
    if len(text) <= limit:
        return text
    head = text[:limit - 1]
    if not text[limit - 1].isspace() and (space := head.rfind(" ")) > limit // 2:       # one very long word is cut where it is
        head = head[:space]
    return head.rstrip(" ,;:.-") + "…"


class _Reader:
    """Reads typed fields out of one description and collects what was wrong."""

    def __init__(self, description: object) -> None:
        self.issues: list[tuple[str, str]] = []  # (code, field)
        self.data: dict = {}
        if not isinstance(description, str) or not description.strip():
            self.issues.append(("missing", "description"))
        elif len(description) > MAX_DESCRIPTION:
            self.issues.append(("too_long", "description"))
        else:
            try:
                data = json.loads(description)
            except (ValueError, RecursionError):
                self.issues.append(("not_json", "description"))
            else:
                if isinstance(data, dict):
                    self.data = data
                else:
                    self.issues.append(("not_object", "description"))

    @property
    def readable(self) -> bool:
        return not self.issues or self.issues[0][1] != "description"

    def text(self, key: str, limit: int, required: bool = False) -> str | None:
        value = self.data.get(key)
        if value is None:
            if required and self.readable:
                self.issues.append(("missing_field", key))
            return None
        if not isinstance(value, str):
            self.issues.append(("bad_type", key))
            return None
        if SURROGATE_RE.search(value):  # a text cut in the middle of a character: shown repaired, and flagged
            self.issues.append(("bad_value", key))
        value = clean(value)
        if len(value) > limit:
            self.issues.append(("text_cut", key))
            value = shorten(value, limit)
        return value

    def choice(self, key: str, allowed: tuple[str, ...]) -> str | None:
        value = self.data.get(key)
        if value is None:
            if self.readable:
                self.issues.append(("missing_field", key))
            return None
        if not isinstance(value, str):
            self.issues.append(("bad_type", key))
            return None
        if value not in allowed:
            self.issues.append(("bad_value", key))
            return None
        return value

    def date(self, key: str, required: bool = False) -> str | None:
        value = self.data.get(key)
        if value is None:
            if required and self.readable:
                self.issues.append(("missing_field", key))
            return None
        parsed = parse_date(value)
        if parsed is None:
            self.issues.append(("bad_date", key))
            return None
        return parsed.isoformat(timespec="seconds")

    def rank(self) -> str:
        """`manager` or `worker`; missing means worker; anything else is a fault and worker."""
        value = self.data.get("rank")
        if value is None:
            return "worker"
        if not isinstance(value, str) or value not in RANKS:
            self.issues.append(("bad_value", "rank"))
            return "worker"
        return value

    def count(self, key: str, most: int) -> int | None:
        """A whole number from 0 to `most`; anything else is a fault and None."""
        value = self.data.get(key)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= most:
            self.issues.append(("bad_number", key))
            return None
        return value

    def texts(self, key: str, most: int, limit: int) -> list[str]:
        """A short list of short texts. A value that is not a list is a fault and []; an entry that is
        not a text is dropped, a long one is shortened, extra ones are cut, and each of those is a fault."""
        value = self.data.get(key)
        if value is None:
            return []
        if not isinstance(value, list):
            self.issues.append(("bad_type", key))
            return []
        out, fault = [], len(value) > most
        for entry in value[:most]:
            if not isinstance(entry, str):
                fault = True
                continue
            fault = fault or bool(SURROGATE_RE.search(entry))
            text = clean(entry)
            if len(text) > limit:
                fault, text = True, shorten(text, limit)
            if text:
                out.append(text)
        if fault:
            self.issues.append(("bad_value", key))
        return out

    def minutes(self, key: str) -> int | None:
        value = self.data.get(key)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_MINUTES:
            self.issues.append(("bad_number", key))
            return None
        return value


def read_state(description: object) -> dict | None:
    """The JSON object in a description, for a file that is neither an agent nor a task; None when there is none."""
    reader = _Reader(description)
    return reader.data if reader.readable else None


def parse_date(value: object) -> datetime | None:
    """An ISO 8601 time with a UTC offset, in a sane year; anything else is None."""
    if not isinstance(value, str) or not 10 <= len(value) <= 40:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None or not 2000 <= parsed.year <= 2100:
        return None
    return parsed


def _name(file: dict) -> str:
    name = file.get("name")
    return clean(name)[:MAX_NAME] if isinstance(name, str) else ""


def _agent(file: dict) -> tuple[dict, list[tuple[str, str]]]:
    name = _name(file)
    r = _Reader(file.get("description"))
    if not AGENT_ID_RE.match(name):
        r.issues.append(("bad_name", "name"))
    agent = {
        "id": name,
        "role": r.text("role", MAX_SHORT),
        "dept": r.text("dept", MAX_SHORT),
        # the same two in a language of the page, for an id that team.py does not know
        "names": {key: r.text(key, MAX_SHORT) for key in NAME_FIELDS},
        "state": r.choice("state", STATES),
        "task": r.text("task", MAX_SHORT),
        "doing": r.text("doing", MAX_DOING),
        "updated": r.date("updated"),
        "rank": r.rank(),
        "tokens": r.count("tokens", MAX_TOKENS),
        "actions": r.count("actions", MAX_ACTIONS),
        "returns": r.count("returns", MAX_RETURNS),
        "lessons": r.texts("lessons", MAX_LESSONS, MAX_LESSON),
    }
    return agent, r.issues


def _task(file: dict) -> tuple[dict, list[tuple[str, str]]]:
    name = _name(file)
    r = _Reader(file.get("description"))
    match = TASK_NAME_RE.match(name)
    if match:
        task_id, title = match.group(1), (match.group(2) or "").strip()
    else:
        task_id, title = name[:MAX_SHORT], ""
        r.issues.append(("bad_name", "name"))
    task = {
        "id": task_id,
        "title": title,
        "status": r.choice("status", STATUSES),
        "owner": r.text("owner", MAX_SHORT),
        "reviewer": r.text("reviewer", MAX_SHORT),
        "estimate_min": r.minutes("estimate_min"),
        "deadline": r.date("deadline", required=True),  # a task with no deadline could never be late
        "expected": r.date("expected"),  # when the owner now honestly expects to finish; it never moves the deadline
        "started": r.date("started"),
        "finished": r.date("finished"),
        "actual_min": r.minutes("actual_min"),
        "doing": r.text("doing", MAX_DOING),
        "updated": r.date("updated"),
        "overdue": False,
        "late_min": 0,
    }
    return task, r.issues


def problem(kind: str, item_id: str, code: str, field: str = "", lang: str = strings.DEFAULT_LANG) -> dict:
    return {"kind": kind, "id": item_id, "code": code, "field": field,
            "message": strings.t(f"problem_{code}", lang)}


RECORD_FIELDS = ("description", "name")  # a fault here means the record itself cannot be read


NAME_FIELDS = tuple(f"{field}_{lang}" for field in ("role", "dept") for lang in strings.STRINGS)
AGENT_FIELDS = ("role", "dept", "state", "task", "doing", "updated", "tokens", "actions", "returns")
TASK_FIELDS = ("status", "owner", "reviewer", "estimate_min", "deadline", "expected", "started", "finished",
               "actual_min", "doing", "updated")


def _blank(kind: str, file: object) -> dict:
    """An item with nothing but an id, for a record the parser itself failed on. It calls no parser."""
    try:
        name = _name(file)[:MAX_SHORT]
    except Exception:
        name = ""
    if kind == "agent":
        return {"id": name, **dict.fromkeys(AGENT_FIELDS), "rank": "worker", "lessons": []}
    return {"id": name, "title": "", **dict.fromkeys(TASK_FIELDS), "overdue": False, "late_min": 0}


def _collect(kind: str, files: object, parse) -> tuple[list[dict], list[dict]]:
    items: list[dict] = []
    problems: list[dict] = []
    seen: set[str] = set()
    for file in (files if isinstance(files, list) else [])[:MAX_ITEMS]:
        if not isinstance(file, dict):
            continue
        try:
            item, issues = parse(file)
            json.dumps(item, ensure_ascii=False).encode("utf-8")  # must be sendable, whatever was in it
        except Exception:  # one record, whatever it holds, never takes the board down
            log.exception("board: a %s record could not be parsed", kind)
            item, issues = _blank(kind, file), [("unreadable", "description")]
        if item["id"] in seen and not any(code == "bad_name" for code, _ in issues):
            issues.append(("duplicate", "id"))
        seen.add(item["id"])
        item["invalid"] = any(field in RECORD_FIELDS for _, field in issues)
        item["faults"] = sorted({field for _, field in issues if field not in RECORD_FIELDS})
        items.append(item)
        problems.extend(problem(kind, item["id"], code, field) for code, field in issues)
    return items, problems


def _agent_key(agent: dict) -> tuple:
    known = agent["id"] in AGENT_ORDER
    return (0 if known else 1, AGENT_ORDER.index(agent["id"]) if known else 0, agent["id"])


def _task_key(task: dict) -> tuple:
    match = re.fullmatch(r"T-(\d{1,6})", task["id"])
    return (0, int(match.group(1)), "") if match else (1, 0, task["id"])


def build_board(agent_files: object, task_files: object) -> dict:
    """{"agents": [...], "tasks": [...], "problems": [...]}, sorted, with no clock applied yet."""
    agents, agent_problems = _collect("agent", agent_files, _agent)
    tasks, task_problems = _collect("task", task_files, _task)
    return {
        "agents": sorted(agents, key=_agent_key),   # sorted() is stable: equal ids keep Drive's order
        "tasks": sorted(tasks, key=_task_key),
        "problems": agent_problems + task_problems,
    }


def timing(task: dict, now: datetime) -> tuple[bool, int]:
    """(overdue, late_min) for a task at `now` (which must carry a time zone).

    overdue: the deadline has passed and the status is not `done`.
    late_min: whole minutes past the deadline. For a task that is not done, counted up to now;
    for a done task with a `finished` time, how late it finished (so a late finish stays visible);
    otherwise 0.
    """
    deadline = parse_date(task.get("deadline"))
    if deadline is None or task.get("invalid"):
        return False, 0
    if task.get("status") == "done":
        finished = parse_date(task.get("finished"))
        if finished is None or finished <= deadline:
            return False, 0
        return False, int((finished - deadline).total_seconds() // 60)
    if now <= deadline:
        return False, 0
    return True, int((now - deadline).total_seconds() // 60)


def with_clock(tasks: list[dict], now: datetime) -> list[dict]:
    """Copies of the tasks with `overdue` and `late_min` worked out for `now`."""
    out = []
    for task in tasks:
        overdue, late = timing(task, now)
        out.append({**task, "overdue": overdue, "late_min": late})
    return out
