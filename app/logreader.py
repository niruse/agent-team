"""Reads the work log beside the board, so that it can never slow the board down or take it away.

The board is read while visitors wait for it. The log is only an addition to it: it is read in a thread of its own, the
board waits a moment for it at most, and when it is late or fails the board stands with what was read last.
"""
from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from datetime import datetime

from . import board, runs
from .clock import Clock
from .sources import SourceError

log = logging.getLogger("agent_team.store")

WAIT = 1.0        # seconds the board waits for the log, and only when the log was on time before
PAUSE = 60        # seconds without another try after a failure, and after which a read that does not come back is a failure


class LogReader:
    def __init__(self, read: Callable[[datetime], list[dict]] | None, now: Clock, monotonic: Callable[[], float]) -> None:
        self._read, self._now, self._monotonic = read, now, monotonic
        self._found: list[runs.Run] = []
        self._problems: list[dict] = []
        self._thread: threading.Thread | None = None
        self._begun = 0.0                      # when the last try began, by the service's clock
        self._not_before: float | None = None  # after a failure
        self._failed = self._slow = False

    def refresh(self) -> None:
        """Begins a new read, unless one is still going on or has failed just now. Called by one thread at a time."""
        moment = self._monotonic()
        if self._read is None or (self._thread and self._thread.is_alive()) or (self._not_before is not None and moment < self._not_before):
            return
        self._begun, wait = moment, not self._slow
        thread = threading.Thread(target=self._ask, name="work-log", daemon=True)
        try:
            thread.start()
        except RuntimeError as exc:       # the computer has no thread left to give
            self._fail(exc)
            return
        self._thread = thread
        if wait:
            thread.join(WAIT)

    def _fail(self, exc: Exception) -> None:
        if not self._failed:
            if isinstance(exc, SourceError):
                log.warning("store: the work log could not be read: %s (status %s); the last one that was read is used", exc, exc.status)
            else:
                log.error("store: unexpected error while reading the work log", exc_info=exc)
        self._failed, self._not_before = True, self._monotonic() + PAUSE

    def _ask(self) -> None:
        began = time.monotonic()
        try:
            now = self._now()
            found, problems = runs.read(self._read(now - runs.RECENT), now)
        except Exception as exc:       # whatever it is, the board does not need to know
            self._fail(exc)
        else:
            self._found, self._problems, self._failed, self._not_before = found, problems, False, None
        self._slow = time.monotonic() - began > WAIT

    def latest(self) -> tuple[list[runs.Run], list[dict]]:
        """(the runs that were read last, the problems). It never waits."""
        stuck = self._thread is not None and self._thread.is_alive() and self._monotonic() - self._begun > PAUSE
        if self._failed or stuck:
            return self._found, [board.problem("runs", "", "log_unavailable")]
        return self._found, self._problems
