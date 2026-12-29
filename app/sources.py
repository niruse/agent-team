"""Where the board comes from. The rest of the service knows only this interface.

A source returns raw file-like records; `board.py` validates them, `store.py` caches them and the
page shows them. To add a source (another storage service, a database, a local folder): write one
class with `mode` and `read()`, register it under a name, and set BOARD_SOURCE to that name.
Nothing else changes.

A record is a dict with `name` (an agent id, or a task id followed by its title) and
`description` (the one-line JSON state). See README.md, "Add a board source".
"""
from __future__ import annotations

import json
import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Protocol

from .clock import Clock, system_clock
from .config import Settings

log = logging.getLogger("agent_team.sources")

DEMO, DRIVE = "demo", "drive"


class SourceError(Exception):
    """The source could not be read. `status` is its HTTP answer, 0 when there was none."""

    def __init__(self, message: str, status: int = 0) -> None:
        super().__init__(message)
        self.status = status


class BoardSource(Protocol):
    mode: str  # "live" or "demo": what the page tells the visitor about the data

    def read(self, agents: bool = True, tasks: bool = True) -> dict[str, list[dict]]:
        """{"agents": [records], "tasks": [records]}; a part that is switched off may be left empty.
        Raises SourceError when the board cannot be read."""
        ...


class DemoSource:
    """Built-in sample data, made up, relative to the current time. It reads nothing from anywhere."""

    mode = "demo"

    def __init__(self, now: Clock = system_clock) -> None:
        self._now = now

    def read(self, agents: bool = True, tasks: bool = True) -> dict[str, list[dict]]:
        files = demo_files(self._now())
        return {"agents": files["agents"] if agents else [], "tasks": files["tasks"] if tasks else []}


def demo_files(now: datetime) -> dict[str, list[dict]]:
    """Sample records in the same shape a real source returns."""
    def at(minutes: int) -> str:
        return (now + timedelta(minutes=minutes)).isoformat(timespec="seconds")

    def desc(**fields) -> str:
        return json.dumps(fields, ensure_ascii=False)

    # Invented for the demo: a small team building a web shop for a made-up bakery.
    agents = [
        ("manager", desc(role="מנהלת", dept="הנהלה", rank="manager", state="meeting", task="T-104",
                         doing="בישיבת תכנון של השבוע", updated=at(-2),
                         tokens=48210, actions=12, returns=0, lessons=[])),
        ("designer", desc(role="מעצב", dept="בנייה", state="idle", task=None,
                          doing="סיים את עמוד הבית", updated=at(-12),
                          tokens=91530, actions=17, returns=1,
                          lessons=["לבדוק את העיצוב בטלפון לפני שמוסרים"])),
        ("developer", desc(role="מפתחת", dept="בנייה", state="working", task="T-102",
                           doing="בונה את טופס ההזמנה", updated=at(-1),
                           tokens=200507, actions=18, returns=2,
                           lessons=["להריץ את כל הבדיקות לפני שמוסרים", "לעדכן את התיעוד באותו שינוי"])),
        ("tester", desc(role="בודק", dept="ביקורת", state="blocked", task="T-104",
                        doing="מחכה לטופס ההזמנה כדי לבדוק אותו", updated=at(-5),
                        tokens=64900, actions=9, returns=0, lessons=[])),
    ]
    tasks = [
        ("T-101 עמוד הבית של המאפייה", desc(status="done", owner="designer", reviewer="tester", estimate_min=20,
                                            deadline=at(-15), started=at(-40), finished=at(-18), actual_min=22,
                                            doing="", updated=at(-18))),
        ("T-102 טופס הזמנת עוגות", desc(status="doing", owner="developer", reviewer="tester",
                                        estimate_min=30, deadline=at(20), started=at(-10),
                                        finished=None, actual_min=None, doing="כותבת בדיקות לטופס",
                                        updated=at(-1))),
        ("T-103 תפריט החגים", desc(status="todo", owner="developer", reviewer="tester", estimate_min=30,
                                   deadline=at(-7), started=None, finished=None, actual_min=None,
                                   doing="", updated=at(-30))),
        ("T-104 בדיקת נגישות לטופס", desc(status="blocked", owner="tester", reviewer="manager", estimate_min=25,
                                          deadline=at(60), started=None, finished=None, actual_min=None,
                                          doing="מחכה ל-T-102", updated=at(-5))),
    ]
    return {
        "agents": [{"name": n, "description": d} for n, d in agents],
        "tasks": [{"name": n, "description": d} for n, d in tasks],
    }


def _demo(settings: Settings, now: Clock) -> BoardSource:
    return DemoSource(now)


def _drive(settings: Settings, now: Clock) -> BoardSource:
    from .drive import DriveSource  # imported only when chosen: a demo deployment never loads the Drive code
    return DriveSource(settings.service_account, settings.board_folder_id)


# name -> factory. A new source is one class and one line here (or a call to register()).
# A factory gets the settings and the service's clock (a source that needs the time must use it).
Factory = Callable[[Settings, Clock], BoardSource]
SOURCES: dict[str, Factory] = {DEMO: _demo, DRIVE: _drive}


def register(name: str, factory: Factory) -> None:
    SOURCES[name] = factory


def make_source(settings: Settings, now: Clock = system_clock) -> BoardSource:
    """The source BOARD_SOURCE names. An unknown name falls back to demo, which can show nothing real."""
    factory = SOURCES.get(settings.board_source)
    if factory is None:
        log.error("sources: BOARD_SOURCE names an unknown source; using demo data")
        return DemoSource(now)
    return factory(settings, now)
