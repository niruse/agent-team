"""The first render of the page: the board snapshot turned into ready-to-print text.

The page script (static/board.js) applies the same rules on every refresh; the rules themselves are
in docs/design.md (sorting in section 4, cards in 5 and 6, states in 8, helpers in 12).
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from . import search, strings
from .clock import israel, system_clock

log = logging.getLogger("agent_team.view")
ZONE = israel()
AGENT_ORDER = ("working", "blocked", "meeting", "idle", "off")
TASK_ORDER = ("blocked", "doing", "review", "todo")
QUIET_SECONDS = 30 * 60


def fill(template: str, **values) -> str:
    for key, value in values.items():
        template = template.replace("{" + key + "}", str(value))
    return template


def around(template: str, key: str) -> dict:
    """The text before and after a placeholder, so the template can put an element in its place."""
    pre, _, post = template.partition("{" + key + "}")
    return {"pre": pre, "post": post}


def label_rest(text: str) -> dict:
    """A banner's bold first words (up to the colon) and the rest."""
    label, colon, rest = text.partition(":")
    return {"label": label + colon, "rest": rest} if colon else {"label": "", "rest": text}


def _parse(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else None


def rel(s: dict, then: datetime | None, now: datetime) -> str:
    if then is None:
        return s["rel_unknown"]
    seconds = (now - then).total_seconds()
    if seconds < -60:
        return s["rel_unknown"]
    minutes = int(max(0, seconds) // 60)
    if minutes < 1:
        return s["rel_now"]
    if minutes == 1:
        return s["rel_min_one"]
    if minutes < 60:
        return fill(s["rel_min"], n=minutes)
    if minutes < 120:
        return s["rel_hour_one"]
    if minutes < 180:
        return s["rel_hour_two"]
    hours = minutes // 60
    if hours < 24:
        return fill(s["rel_hours"], n=hours)
    if hours < 48:
        return s["rel_yesterday"]
    return s["rel_day_two"] if hours < 72 else fill(s["rel_days"], n=hours // 24)


def dur(s: dict, minutes) -> str:
    if not isinstance(minutes, int) or isinstance(minutes, bool):
        return s["value_missing"]
    if minutes == 1:
        return s["dur_min_one"]
    if minutes < 120:
        return fill(s["dur_min"], n=minutes)
    hours = minutes // 60
    if hours >= 48:
        return s["dur_day_two"] if hours < 72 else fill(s["dur_days"], n=hours // 24)
    return s["dur_hour_two"] if hours == 2 else fill(s["dur_hours"], n=hours)


def day(s: dict, name: str, local: datetime) -> str:
    """A date in the way the page's language writes it (strings `date_short`, `date_full`, `months`)."""
    return fill(s[name], dd=f"{local.day:02d}", d=local.day, mm=f"{local.month:02d}", yyyy=local.year,
                month=s["months"].split()[local.month - 1])


YEAR_AWAY = 183       # days: a date in another year says which year only when it is further away than this (the same number in board.js and office.js)


def clock(s: dict, then: datetime | None, now: datetime) -> str:
    """HH:mm in Israel time; with the date in front when it is not today, and with its year when that is another one and
    more than half a year away: nearer than that nobody asks which, and the hour needs the room."""
    if then is None:
        return ""
    local, today = then.astimezone(ZONE), now.astimezone(ZONE)
    text = local.strftime("%H:%M")
    return text if local.date() == today.date() else day(s, "date_short" if local.year == today.year or abs(then - now) <= timedelta(days=YEAR_AWAY) else "date_full", local) + " " + text


def absolute(s: dict, then: datetime | None) -> str:
    local = then.astimezone(ZONE) if then else None
    return day(s, "date_full", local) + local.strftime(" %H:%M") if local else ""


def keyed(items: list[dict]) -> list[tuple[str, dict]]:
    """(key, item): the id, or id#2, id#3 for a repeated id, so every card has its own data-id."""
    seen: dict[str, int] = {}
    out = []
    for item in items:
        count = seen[item["id"]] = seen.get(item["id"], 0) + 1
        out.append((item["id"] if count == 1 else f"{item['id']}#{count}", item))
    return out


DONE_SHOWN = 5  # finished tasks shown before "show more"; live work is never capped
IDLE_SHOWN = 3  # the same for employees who are free, so the tasks are not under dozens of cards on a phone


def _fault(s: dict, item: dict) -> dict:
    """The line that names an item's faulty fields: text before, the field names, text after."""
    fields = ", ".join(s.get(f"field_{name}", name) for name in item.get("faults") or [])
    return {"show": bool(fields) and not item.get("invalid"), "fields": fields, **around(s["card_fault"], "fields")}


def returns_text(s: dict, n: int) -> str:
    return s[("returns_none", "returns_one", "returns_two")[n]] if n < 3 else fill(s["returns_many"], n=f"{n:,}")


def _numbers(s: dict, a: dict) -> list[dict]:
    """The three numbers of an employee, as the office's card has them; a missing one is left out."""
    shown = [("tokens", lambda n: f"{n:,}"), ("actions", lambda n: f"{n:,}"), ("returns", lambda n: returns_text(s, n))]
    return [{"name": name, "label": s[f"label_{name}"], "value": say(a[name]), "ltr": name != "returns"} for name, say in shown if isinstance(a.get(name), int)]


def _agent(s: dict, key: str, a: dict, now: datetime) -> dict:
    updated = _parse(a.get("updated"))
    invalid, state = bool(a.get("invalid")), a.get("state")
    plain = not invalid and state in ("working", "meeting", "idle", "off")
    quiet = (not invalid and state == "working" and updated is not None
             and (now - updated).total_seconds() > QUIET_SECONDS)
    return {
        "key": key, "id": a["id"], "invalid": invalid, "state": "" if invalid else (state or ""),
        "badge_kind": "invalid" if invalid else ("blocked" if state == "blocked" else ""),
        "badge_text": s["chip_invalid"] if invalid else (s["state_blocked"] if state == "blocked" else ""),
        "state_text": s[f"state_{state}"] if plain else "",
        "title": a.get("role") or a["id"],
        "rank": "" if invalid else s["rank_manager" if a.get("rank") == "manager" else "rank_worker"],
        "numbers": [] if invalid else _numbers(s, a), "lessons": [] if invalid else (a.get("lessons") or []),
        "doing": "" if invalid or state == "off" else (a.get("doing") or ""),
        "computer": s[f"computer_{a['computer']}"] if a.get("computer") and not invalid else "",
        "dept": a.get("dept") or "", "task": a.get("task") or "",
        "updated": a.get("updated") or "", "updated_rel": rel(s, updated, now),
        "updated_abs": absolute(s, updated), "quiet": quiet, "fault": _fault(s, a), "capped": False, "found_by": [],
    }


def late_text(s: dict, minutes) -> str:
    return fill(s["task_late"], dur=dur(s, minutes)) if isinstance(minutes, int) and minutes >= 1 else s["task_late_soon"]


def finish_text(s: dict, t: dict, now: datetime) -> str:
    """When a task is expected to be finished (office spec 16.14), by the rule of the office's card: what its owner says; when nobody
    has said, the start and the estimate; when neither is still ahead, a late task says that it is not known."""
    if t.get("invalid") or t.get("status") == "done":
        return ""
    at, started, estimate = _parse(t.get("expected")), _parse(t.get("started")), t.get("estimate_min")
    if at is None and started and estimate:
        at = started + timedelta(minutes=estimate)
    if at and at > now:
        return fill(s["wall_finish"], time=clock(s, at, now))
    return s["wall_finish_unknown"] if t.get("overdue") else ""


def _task(s: dict, key: str, t: dict, now: datetime) -> dict:
    invalid, status = bool(t.get("invalid")), t.get("status")
    deadline = _parse(t.get("deadline"))
    estimate, actual = t.get("estimate_min"), t.get("actual_min")
    overdue = bool(t.get("overdue")) and not invalid   # a faulty field never hides lateness
    plain = not invalid and status in ("todo", "doing", "review", "done")
    return {
        "key": key, "id": t["id"], "title": t.get("title") or "", "invalid": invalid,
        "status": "" if invalid else (status or ""),
        "badge_kind": "invalid" if invalid else ("blocked" if status == "blocked" else ""),
        "badge_text": s["chip_invalid"] if invalid else (s["status_blocked"] if status == "blocked" else ""),
        "status_text": s[f"status_{status}"] if plain else "",
        "overdue": overdue,
        "late_text": late_text(s, t.get("late_min")) if overdue else "",
        "doing": "" if invalid else (t.get("doing") or ""),
        "owner": t.get("owner_name") or s["value_missing"],
        "reviewer": t.get("reviewer_name") or s["value_missing"],
        "estimate": dur(s, estimate),
        "deadline": t.get("deadline") or "", "deadline_text": clock(s, deadline, now) or s["value_missing"],
        "deadline_abs": absolute(s, deadline), "finish": finish_text(s, t, now),
        "done": status == "done" and not invalid, "actual": dur(s, actual),
        "over": status == "done" and isinstance(actual, int) and isinstance(estimate, int) and actual > estimate,
        "fault": _fault(s, t), "capped": False,
    }


def _blank_card(s: dict, key: str, item: dict, now: datetime, task: bool) -> dict:
    """What is shown for an item the view itself could not render: an unreadable card, never a 500."""
    safe = {"id": str(item.get("id", "")), "invalid": True}
    return _task(s, key, safe, now) if task else _agent(s, key, safe, now)


def _agent_rank(a: dict) -> tuple:
    state = a.get("state")
    return (1 if a.get("invalid") else 0, AGENT_ORDER.index(state) if state in AGENT_ORDER else len(AGENT_ORDER))


def _task_rank(t: dict) -> tuple:
    """Overdue first (latest first), then blocked, doing, review, todo, a status that could not be
    read, done (newest finish first), and unreadable records last."""
    if t.get("invalid"):
        return (3, 0, 0, 0.0, "")
    deadline = _parse(t.get("deadline"))
    stamp = deadline.timestamp() if deadline else float("inf")
    if t.get("overdue"):
        return (0, -(t.get("late_min") or 0), 0, stamp, t["id"])
    status = t.get("status")
    if status == "done":
        finished = _parse(t.get("finished"))
        return (2, 0, 0, -finished.timestamp() if finished else float("inf"), t["id"])
    return (1, 0, TASK_ORDER.index(status) if status in TASK_ORDER else len(TASK_ORDER), stamp, t["id"])


def count_text(s: dict, name: str, n: int) -> str:
    if n == 0:
        return s.get(f"{name}_none", "")
    return s[f"{name}_one"] if n == 1 else fill(s[name], n=n)


def build(board: dict, lang: str = strings.DEFAULT_LANG, asked: str = "") -> dict:
    """Everything board.html prints. `board` is BoardStore.snapshot(), `asked` what somebody searches for."""
    s = strings.lang_strings(lang)
    now = _parse(board.get("generated_at")) or system_clock()
    features = board["features"]
    snapshot = _parse(board.get("snapshot_at"))

    def cards(items: list[dict], ranker, make, task: bool) -> list[dict]:
        out = []
        for key, item in sorted(keyed(items), key=lambda pair: ranker(pair[1])):
            try:
                out.append(make(key, item))
            except Exception:  # one card must never take the page down
                log.exception("view: a card could not be rendered")
                out.append(_blank_card(s, key, item, now, task))
        return out

    agents = cards(board["agents"], _agent_rank, lambda key, a: _agent(s, key, a, now), task=False)
    tasks = cards(board["tasks"], _task_rank, lambda key, t: _task(s, key, t, now), task=True)

    def cap(cards_: list[dict], most: int) -> int:
        """Hides the cards after the first `most`; returns how many."""
        for card in cards_[most:]:
            card["capped"] = True
        return max(0, len(cards_) - most)

    done_hidden = cap([t for t in tasks if t["done"]], DONE_SHOWN)
    found = search.find(asked, sorted(board["agents"], key=_agent_rank), board["tasks"]) if asked else None
    idle_hidden = cap([a for a in agents if a["state"] == "idle"], IDLE_SHOWN) if found is None else 0
    if found is not None:       # whoever is found first, the best at the top; the others stay in the page, hidden
        for one in found:
            agents[one["at"]]["found_by"] = [s["search_by_doing"] if by["kind"] == "doing" else by["text"] for by in one["by"]]
        first = {one["at"] for one in found}
        others = [{**card, "capped": True} for at, card in enumerate(agents) if at not in first]
        agents = [agents[one["at"]] for one in found] + others

    late = sum(1 for t in tasks if t["overdue"])
    unreadable = sum(1 for item in agents + tasks if item["invalid"])
    faulty = sum(1 for item in agents + tasks if item["fault"]["show"])
    stale = bool(board.get("stale"))
    sections = int(features["agents"]) + int(features["tasks"])

    unknown = rel(s, snapshot, now) == s["rel_unknown"]
    if stale and snapshot:
        updated = {**around(s["updated_stale"], "time"), "text": clock(s, snapshot, now), "ltr": True}
    elif unknown:       # a sentence of its own: "updated" and "at an unknown time" do not join in every language
        updated = {"pre": "", "post": "", "text": s["updated_unknown"], "ltr": False}
    else:
        updated = {**around(s["updated_at"], "rel"), "text": rel(s, snapshot, now), "ltr": False}
    stale_parts = label_rest(s["banner_stale"] if snapshot else s["banner_stale_never"])

    return {
        "title": (fill(s["title_late_prefix"], n=late) + " " if late else "") + s["app_title"],
        "updated": {**updated, "iso": board.get("snapshot_at") or "", "abs": absolute(s, snapshot)},
        "refresh_text": "" if features["auto_refresh"] else s["refresh_off"],
        "banners": {
            "stale": {"show": stale, "label": stale_parts["label"], **around(stale_parts["rest"], "time"),
                      "time": clock(s, snapshot, now), "iso": board.get("snapshot_at") or ""},
            "demo": {"show": board.get("mode") == "demo", **label_rest(s["banner_demo"])},
            "problems": {"show": unreadable > 0, **label_rest(
                count_text(s, "banner_problems", unreadable) if unreadable else s["banner_problems"])},
            "faults": {"show": faulty > 0, **label_rest(
                count_text(s, "banner_faults", faulty) if faulty else s["banner_faults"])},
            "offline": label_rest(s["banner_offline"]),
            "auth": label_rest(s["banner_auth"]),
            "script": label_rest(s["banner_script"]),
            "a11y": label_rest(s["live_a11y_failed"]),
        },
        "summary_late": count_text(s, "summary_late", late) if late else "",
        "done_more": count_text(s, "tasks_more_done", done_hidden) if done_hidden else "",
        "idle_more": count_text(s, "agents_more_idle", idle_hidden) if idle_hidden else "",
        "found": None if found is None else count_text(s, "search_count", len(found)), "found_none": found == [],
        "found_by": around(s["search_by"], "what"),
        "sections": sections,
        "empty_all": sections == 2 and not agents and not tasks,
        "agent_task": around(s["agent_task"], "id"),
        "agents": agents,
        "tasks": tasks,
    }
