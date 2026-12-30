"""The one clock. Everything that needs the time takes a `now` callable and defaults to this one,
so a test (or a faked system clock) changes the time for the whole service in one place."""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def system_clock() -> datetime:
    """Looks `utc_now` up at call time, so replacing it reaches every holder of this clock."""
    return utc_now()


class _Israel(tzinfo):
    """Israel time by the rule of the law since 2013: summer time from 02:00 on the Friday before the last Sunday of March
    until 02:00 on the last Sunday of October. Only for a computer without a time zone database."""

    WINTER, SUMMER = timedelta(hours=2), timedelta(hours=3)

    @staticmethod
    def _last_sunday(year: int, month: int) -> datetime:       # both months have 31 days
        last = datetime(year, month, 31)
        return last - timedelta(days=(last.weekday() + 1) % 7)

    def _summer(self, year: int) -> tuple[datetime, datetime]:
        """Its first and last moment in UTC: 02:00 winter time, 02:00 summer time."""
        return (self._last_sunday(year, 3) - timedelta(days=2), self._last_sunday(year, 10) - timedelta(hours=1))

    def fromutc(self, moment: datetime) -> datetime:
        start, end = self._summer(moment.year)
        utc = moment.replace(tzinfo=None)
        if start <= utc < end:
            return moment + self.SUMMER
        return (moment + self.WINTER).replace(fold=int(end <= utc < end + timedelta(hours=1)))

    def utcoffset(self, moment: datetime | None) -> timedelta:
        if moment is None:
            return self.WINTER
        start, end = self._summer(moment.year)
        local = moment.replace(tzinfo=None, fold=0)
        after = end + (self.WINTER if moment.fold else self.SUMMER)
        return self.SUMMER if start + self.WINTER <= local < after else self.WINTER

    def dst(self, moment: datetime | None) -> timedelta:
        return self.utcoffset(moment) - self.WINTER

    def tzname(self, moment: datetime | None) -> str:
        return "IDT" if self.dst(moment) else "IST"


def israel() -> tzinfo:
    """The zone the pages show times in. Windows has no time zone database of its own, and the package that brings one is
    not among ours; without this the service would not even start there."""
    try:
        return ZoneInfo("Asia/Jerusalem")
    except ZoneInfoNotFoundError:
        return _Israel()
