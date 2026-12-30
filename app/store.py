"""The board snapshot: read from the board source at most once per CACHE_SECONDS, kept in memory only.

- The source fails: the last good snapshot is served, marked stale, with the time it was taken.
- The source fails and there never was a good snapshot: an empty board, stale, with snapshot_at null.
- Which source (Drive, demo, or another) is decided in sources.py; this module does not know.
- A source whose own data exists in several languages (the demo) has a snapshot per language; any other
  source has one. The names of its people and departments are put in the page's language here (team.py);
  what people wrote (titles, `doing`) is shown as it was written.
"""
from __future__ import annotations

import logging
import threading
import time
from datetime import datetime

from . import board, runs, strings, team
from .clock import Clock, system_clock
from .config import Settings
from .sources import BoardSource, SourceError, make_source

log = logging.getLogger("agent_team.store")



def _iso(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


class BoardStore:
    def __init__(self, settings: Settings, source: BoardSource | None = None,
                 monotonic=time.monotonic, now: Clock = system_clock) -> None:
        self.settings = settings
        self._source = make_source(settings, now) if source is None else source
        self._monotonic, self._now = monotonic, now
        self._lock = threading.Lock()
        self._good: dict | None = None         # the last board read without an error
        self._good_at: datetime | None = None
        self._no_runs = False                  # the last attempt to read the work log failed
        self._failed = False                   # the last attempt failed
        self._checked: float | None = None     # monotonic time of the last attempt
        self._logged: frozenset = frozenset()  # problems already written to the log
        speaks = getattr(self._source, "in_language", None)
        self._by_lang = {lang: BoardStore(settings, speaks(lang), monotonic, now) for lang in strings.STRINGS} if speaks else {}

    def _read(self) -> dict:
        s = self.settings
        files = self._source.read(agents=s.feature_agents, tasks=s.feature_tasks)
        return {**board.build_board(files.get("agents"), files.get("tasks")), **self._read_runs()}

    def _read_runs(self) -> dict:
        """The work log of the last days. It is an addition: when it fails, the board stands without it."""
        read = getattr(self._source, "read_runs", None)
        if read is None or not self.settings.feature_work_log or not self.settings.feature_agents:
            return {"runs": [], "run_problems": []}
        try:
            found, problems = runs.read(read(self._now() - runs.RECENT))
        except SourceError as exc:
            if not self._no_runs:
                log.warning("store: the work log could not be read: %s (status %s); what the agents' files say is shown", exc, exc.status)
            self._no_runs = True
            return {"runs": [], "run_problems": [board.problem("runs", "", "log_unavailable")]}
        self._no_runs = False
        return {"runs": found, "run_problems": problems}

    def _log_problems(self, problems: list[dict]) -> None:
        """Each fault is logged when it first appears, not on every refresh."""
        current = frozenset((p["kind"], p["id"], p["code"], p["field"]) for p in problems)
        for kind, item, code, field in sorted(current - self._logged):
            log.warning("board: %s %r: %s (field: %s)", kind, item, code, field or "-")
        self._logged = current

    def _refresh(self) -> None:
        self._checked = self._monotonic()
        try:
            fresh = self._read()
        except SourceError as exc:
            self._failed = True
            log.error("store: the board source could not be read: %s (status %s); %s", exc, exc.status,
                      "serving the last good snapshot" if self._good else "no snapshot to fall back on")
            return
        except Exception:  # a bug must not take the page down; the traceback goes to the log only
            self._failed = True
            log.exception("store: unexpected error while reading the board")
            return
        if self._failed:
            log.info("store: the board source is readable again")
        self._failed = False
        fresh["problems"] = fresh["problems"] + team.waiting_for_a_computer(fresh["agents"], self.settings.computer_roles)
        self._good, self._good_at = fresh, self._now()
        differ = runs.applied(fresh["agents"], fresh["runs"], self._good_at, self.settings.open_minutes, strings.DEFAULT_LANG)[1]
        self._log_problems(fresh["problems"] + fresh["run_problems"] + differ)

    def snapshot(self, lang: str | None = None) -> dict:
        """The board as the API returns it, with this service's own words in `lang`. Never raises."""
        s = self.settings
        lang = lang if lang in strings.STRINGS else s.default_lang
        if self._by_lang:
            return self._by_lang[lang].snapshot(lang)
        with self._lock:
            if self._checked is None or self._monotonic() - self._checked >= s.cache_seconds:
                self._refresh()
            good, good_at, failed = self._good, self._good_at, self._failed
        now = self._now()
        if good is None:  # the source has never been read: an empty board, marked stale, with no snapshot time
            stale, agents, tasks, working = True, [], [], []
            problems = [board.problem("board", "", "source_unavailable")]
        else:
            stale = failed
            agents = [team.with_computer(team.spoken(agent, lang), s.computer_roles) for agent in good["agents"]] if s.feature_agents else []
            agents, differ = runs.applied(agents, good["runs"], now, s.open_minutes, lang)
            working = runs.open_ones(good["runs"], now, s.open_minutes)
            tasks = [team.with_names(task, agents, lang) for task in board.with_clock(good["tasks"], now)] if s.feature_tasks else []
            shown = {"agent": s.feature_agents, "task": s.feature_tasks}
            problems = [p for p in good["problems"] if shown.get(p["kind"], True)] + good["run_problems"] + differ
            if failed:
                problems = [board.problem("board", "", "source_unavailable")] + problems
        return {
            "generated_at": _iso(now),         # the server's clock; `overdue` and `late_min` are worked out for it
            "mode": "demo" if self._source.mode == "demo" else "live",
            "stale": stale,
            "snapshot_at": _iso(good_at) if good_at else None,  # the last good read from the source
            "features": {"agents": s.feature_agents, "tasks": s.feature_tasks,
                         "auto_refresh": s.feature_auto_refresh,
                         "office": s.feature_office and s.feature_agents,
                         "a11y_menu": s.feature_a11y_menu, "view_buttons": s.feature_view_buttons},
            "refresh_seconds": s.cache_seconds if s.feature_auto_refresh else 0,
            "agents": agents,
            "tasks": tasks,
            "problems": [{**p, "message": strings.t(f"problem_{p['code']}", lang)} for p in problems],
            "runs": working,                   # the runs that go on, from the work log
        }
