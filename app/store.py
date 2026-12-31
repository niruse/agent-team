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
from .logreader import LogReader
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
        self._failed = False                   # the last attempt failed
        self._checked: float | None = None     # monotonic time of the last attempt
        self._logged: frozenset = frozenset()  # problems already written to the log
        wanted = settings.feature_work_log and settings.feature_agents
        self._work_log = LogReader(getattr(self._source, "read_runs", None) if wanted else None, now, monotonic)
        speaks = getattr(self._source, "in_language", None)
        self._by_lang = {lang: BoardStore(settings, speaks(lang), monotonic, now) for lang in strings.STRINGS} if speaks else {}

    def _read(self) -> dict:
        s = self.settings
        files = self._source.read(agents=s.feature_agents, tasks=s.feature_tasks)
        return board.build_board(files.get("agents"), files.get("tasks"))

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
        fresh["problems"] += team.not_in_parallel(fresh["agents"], self.settings.parallel_work)
        self._good, self._good_at = fresh, self._now()
        self._work_log.refresh()               # the board is complete already: whatever happens there, it stands
        found, problems = self._work_log.latest()
        differ = self._with_log(fresh, found, self._good_at, strings.DEFAULT_LANG)[1]
        self._log_problems(fresh["problems"] + problems + differ)

    def _with_log(self, good: dict, found: list[runs.Run], now: datetime, lang: str) -> tuple[list[dict], list[dict]]:
        """(the agents as the page shows them, where the log and their files differ): the same for the page and the server's log."""
        s = self.settings
        agents = [team.with_computer(team.spoken(agent, lang, search=s.feature_search), s.computer_roles) for agent in good["agents"]] if s.feature_agents else []
        agents = [team.with_parallel(agent, s.parallel_work) for agent in agents]
        kept_off = frozenset(p["id"] for p in good["problems"] if p["code"] in team.KEPT_OFF)
        return runs.applied(agents, found, now, s.open_minutes, lang, kept_off, s.feature_tasks)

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
            found, run_problems = self._work_log.latest()
            agents, differ = self._with_log(good, found, now, lang)
            working = runs.open_ones(found, now, s.open_minutes, s.feature_tasks)
            tasks = [team.with_names(task, agents, lang) for task in board.with_clock(good["tasks"], now)] if s.feature_tasks else []
            shown = {"agent": s.feature_agents, "task": s.feature_tasks}
            problems = [p for p in good["problems"] if shown.get(p["kind"], True)] + run_problems + differ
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
                         "new_look": s.feature_new_look, "a11y_menu": s.feature_a11y_menu, "view_buttons": s.feature_view_buttons,
                         "clear_view": s.feature_clear_view, "tall_sheets": s.feature_tall_sheets,
                         "search": s.feature_search and s.feature_agents},
            "refresh_seconds": s.cache_seconds if s.feature_auto_refresh else 0,
            "agents": agents,
            "tasks": tasks,
            "problems": [{**p, "message": strings.t(f"problem_{p['code']}", lang)} for p in problems],
            "runs": working,                   # the runs that go on, from the work log
        }
