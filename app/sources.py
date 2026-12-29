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

from . import strings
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
    """Built-in sample data, made up, relative to the current time. It reads nothing from anywhere.
    The sample exists in every language the page speaks, so the demo is all in one language."""

    mode = "demo"

    def __init__(self, now: Clock = system_clock) -> None:
        self._now = now

    def in_language(self, lang: str) -> BoardSource:
        return _DemoIn(lang, self._now)

    def read(self, agents: bool = True, tasks: bool = True) -> dict[str, list[dict]]:
        return self.in_language(strings.DEFAULT_LANG).read(agents, tasks)


class _DemoIn:
    mode = "demo"

    def __init__(self, lang: str, now: Clock) -> None:
        self._lang, self._now = lang, now

    def read(self, agents: bool = True, tasks: bool = True) -> dict[str, list[dict]]:
        files = demo_files(self._now(), self._lang)
        return {"agents": files["agents"] if agents else [], "tasks": files["tasks"] if tasks else []}


# Invented for the demo: the whole team, building a web shop for a made-up bakery. This is board data
# (what a team would write on its board), not text of the service, so it is here and not in strings.py.
# Every text is a pair, in the order of DEMO_LANGS.
DEMO_LANGS = ("en", "he")
Text = tuple[str, str]
DEMO_DEPARTMENTS: dict[str, Text] = {
    "management": ("Management", "הנהלה"), "build": ("Build", "בנייה"), "infrastructure": ("Infrastructure", "תשתיות"),
    "review": ("Review", "ביקורת"), "security": ("Security", "אבטחה"), "support": ("Support", "תמיכה"),
    "legal": ("Legal", "משפטים"), "knowledge": ("Knowledge", "ידע"), "business": ("Business", "עסקים"),
}
# One line for every file in team/roles/ (tests/test_demo_team.py compares the two): id, department, name.
DEMO_TEAM: dict[str, tuple[str, Text]] = {
    "manager": ("management", ("VP", "סמנכ״ל")),
    "product-manager": ("management", ("Product manager", "ניהול מוצר")),
    "architect": ("management", ("Architect", "ארכיטקטורה")),
    "hr-manager": ("management", ("HR manager", "משאבי אנוש")),
    "expert-advisor": ("management", ("Expert advisor", "ייעוץ מומחה")),
    "backend-developer": ("build", ("Backend developer", "פיתוח מערכת")),
    "frontend-developer": ("build", ("Frontend developer", "פיתוח מסכים")),
    "ui-ux-designer": ("build", ("UI/UX designer", "עיצוב מסכים")),
    "game-designer": ("build", ("Game designer", "עיצוב משחקים")),
    "database-specialist": ("build", ("Database specialist", "מסדי נתונים")),
    "mobile-developer": ("build", ("Mobile developer", "פיתוח לנייד")),
    "integrations-specialist": ("build", ("Integrations specialist", "חיבור מערכות")),
    "reverse-engineer": ("build", ("Reverse engineering", "הנדסה לאחור")),
    "infrastructure-specialist": ("infrastructure", ("Infrastructure specialist", "תשתיות")),
    "devops": ("infrastructure", ("DevOps", "תפעול ופריסה")),
    "sysadmin": ("infrastructure", ("System administrator", "ניהול מערכות")),
    "cloud-specialist": ("infrastructure", ("Cloud specialist", "שירותי ענן")),
    "network-specialist": ("infrastructure", ("Network specialist", "רשתות")),
    "storage-specialist": ("infrastructure", ("Storage specialist", "אחסון")),
    "qa-tester": ("review", ("QA tester", "בדיקות איכות")),
    "code-reviewers": ("review", ("Code reviewers", "ביקורת קוד")),
    "usability-tester": ("review", ("Usability tester", "בדיקות שימושיות")),
    "performance-tester": ("review", ("Performance tester", "בדיקות ביצועים")),
    "mobile-tester": ("review", ("Mobile tester", "בודק מובייל")),
    "accessibility-and-privacy": ("review", ("Accessibility and privacy", "נגישות ופרטיות")),
    "security-defender": ("security", ("Security defender", "הגנת מידע")),
    "penetration-tester": ("security", ("Penetration tester", "בדיקות חדירה")),
    "vulnerability-researcher": ("security", ("Vulnerability researcher", "חקר חולשות")),
    "documentation-writer": ("support", ("Documentation writer", "כתיבת תיעוד")),
    "support": ("support", ("Support", "תמיכה במשתמשים")),
    "translator": ("support", ("Translator", "תרגום")),
    "legal-advisor": ("legal", ("Legal advisor", "ייעוץ משפטי")),
    "librarian": ("knowledge", ("Librarian", "ספרנות")),
    "business-analyst": ("business", ("Business analyst", "ניתוח עסקי")),
    "finance-officer": ("business", ("Finance officer", "כספים")),
    "sales": ("business", ("Sales", "מכירות")),
    "marketing": ("business", ("Marketing", "שיווק")),
    "advertising-specialist": ("business", ("Advertising specialist", "מומחה פרסום")),
}
DEMO_MANAGERS = ("manager", "product-manager", "architect")
# Who is not on a break: state, task, what they are doing. Everybody else is idle.
DEMO_AT_WORK: dict[str, tuple[str, str, Text]] = {
    "manager": ("meeting", "T-111", ("Planning next week", "מתכננים את השבוע הבא")),
    "product-manager": ("meeting", "T-111", ("Choosing what to build next", "בוחרים מה לבנות עכשיו")),
    "architect": ("meeting", "T-111", ("Explaining the parts of the shop", "הסבר על חלקי החנות")),
    "backend-developer": ("working", "T-102", ("Saving the cake orders", "שמירה של הזמנות העוגות")),
    "frontend-developer": ("working", "T-103", ("Building the holiday menu", "בנייה של תפריט החגים")),
    "ui-ux-designer": ("working", "T-105", ("Drawing the gift box page", "ציור של עמוד מארזי המתנה")),
    "database-specialist": ("working", "T-106", ("Making the order search faster", "האצה של חיפוש ההזמנות")),
    "cloud-specialist": ("working", "T-108", ("Preparing for the holiday rush", "הכנה לעומס של החגים")),
    "qa-tester": ("working", "T-107", ("Checking the payment page", "בדיקה של עמוד התשלום")),
    "documentation-writer": ("working", "T-109", ("Writing the help page", "כתיבה של עמוד העזרה")),
    "translator": ("working", "T-110", ("Translating the menu", "תרגום של התפריט")),
    "accessibility-and-privacy": ("blocked", "T-104", ("Waiting for T-102", "מחכה ל-T-102")),
}
DEMO_LESSONS: dict[str, tuple[Text, ...]] = {
    "backend-developer": (("Run all the tests before handing over", "להריץ את כל הבדיקות לפני שמוסרים"),
                          ("Update the docs in the same change", "לעדכן את התיעוד באותו שינוי")),
    "ui-ux-designer": (("Check the design on a phone before handing it over", "לבדוק את העיצוב בטלפון לפני שמוסרים"),),
    "integrations-specialist": (("Ask for a test account on the first day", "לבקש חשבון בדיקה כבר ביום הראשון"),),
}


def demo_files(now: datetime, lang: str = strings.DEFAULT_LANG) -> dict[str, list[dict]]:
    """Sample records in the same shape a real source returns."""
    column = DEMO_LANGS.index(lang)

    def at(minutes: int | None) -> str | None:
        return None if minutes is None else (now + timedelta(minutes=minutes)).isoformat(timespec="seconds")

    def record(name: str, **fields) -> dict:
        return {"name": name, "description": json.dumps(fields, ensure_ascii=False)}

    agents = []
    for index, (agent, (dept, name)) in enumerate(DEMO_TEAM.items()):
        state, task, doing = DEMO_AT_WORK.get(agent, ("idle", None, ("", "")))
        agents.append(record(
            agent, role=name[column], dept=DEMO_DEPARTMENTS[dept][column],
            rank="manager" if agent in DEMO_MANAGERS else "worker", state=state, task=task, doing=doing[column],
            updated=at(-1 - index % 5 if state != "idle" else -8 - 3 * index),
            tokens=200507 if agent == "backend-developer" else 20110 + 3907 * index, actions=6 + index % 13,
            returns=2 if agent == "backend-developer" else index % 2,
            lessons=[lesson[column] for lesson in DEMO_LESSONS.get(agent, ())]))

    def task(number: int, title: Text, owner: str, reviewer: str, status: str, estimate: int, deadline: int,
             started: int | None = None, finished: int | None = None, doing: Text = ("", ""), updated: int = -2) -> dict:
        return record(f"T-{number} {title[column]}", status=status, owner=owner, reviewer=reviewer, estimate_min=estimate,
                      deadline=at(deadline), started=at(started), finished=at(finished),
                      actual_min=None if finished is None else finished - started, doing=doing[column], updated=at(updated))

    tasks = [
        task(101, ("Bakery home page", "עמוד הבית של המאפייה"), "ui-ux-designer", "usability-tester", "done", 20, -15, -40, -18, updated=-18),
        task(102, ("Cake order form", "טופס הזמנת עוגות"), "backend-developer", "qa-tester", "doing", 30, 20, -10,
             doing=("Writing tests for the form", "כתיבת בדיקות לטופס"), updated=-1),
        task(103, ("Holiday menu", "תפריט החגים"), "frontend-developer", "usability-tester", "doing", 30, -7, -36,
             doing=("The last three cakes are missing", "חסרות שלוש העוגות האחרונות")),
        task(104, ("Accessibility check of the form", "בדיקת נגישות לטופס"), "accessibility-and-privacy", "qa-tester", "blocked", 25, 60,
             doing=("Waiting for T-102", "מחכה ל-T-102"), updated=-5),
        task(105, ("Gift box page", "עמוד מארזי מתנה"), "ui-ux-designer", "usability-tester", "doing", 40, 35, -9),
        task(106, ("Search in past orders", "חיפוש בהזמנות קודמות"), "database-specialist", "performance-tester", "doing", 45, 50, -15),
        task(107, ("Payment page", "עמוד התשלום"), "integrations-specialist", "qa-tester", "review", 60, 25, -70),
        task(108, ("Ready for the holiday rush", "היערכות לעומס של החגים"), "cloud-specialist", "performance-tester", "doing", 50, 70, -20),
        task(109, ("Help page for customers", "עמוד עזרה ללקוחות"), "documentation-writer", "support", "doing", 25, 30, -8),
        task(110, ("The menu in a second language", "התפריט בשפה נוספת"), "translator", "documentation-writer", "doing", 20, 40, -6),
        task(111, ("Plan for next week", "תוכנית לשבוע הבא"), "manager", "product-manager", "doing", 30, 45, -12),
    ]
    return {"agents": agents, "tasks": tasks}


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
