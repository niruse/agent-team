"""The one clock. Everything that needs the time takes a `now` callable and defaults to this one,
so a test (or a faked system clock) changes the time for the whole service in one place."""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def system_clock() -> datetime:
    """Looks `utc_now` up at call time, so replacing it reaches every holder of this clock."""
    return utc_now()
