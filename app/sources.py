"""Where the board comes from. The rest of the service knows only this interface.

A source returns raw file-like records; `board.py` validates them, `store.py` caches them and the
page shows them. To add a source (another storage service, a database): write one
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

from . import strings, team
from .clock import Clock, system_clock
from .config import Settings

log = logging.getLogger("agent_team.sources")

DEMO, DRIVE, FOLDER = "demo", "drive", "folder"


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

    # Optional: `read_runs(since: datetime) -> list[dict]`, the records of the folder `runs` that were changed since then,
    # the newest first. No such folder is an empty list. A source without the method has no work log.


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
DEMO_LANGS = team.LANGS
Text = team.Text
DEMO_TEAM = team.ROLES       # names and departments: the same table that names the people of a real board
DEMO_MANAGERS = ("manager", "product-manager", "architect")
# Who is not on a break: state, task, what they are doing; and below, in DEMO_JOBS, everybody with one task of their own.
# Whoever stands in neither is on a break.
DEMO_AT_WORK: dict[str, tuple[str, str, Text]] = {
    "manager": ("meeting", "T-111", ("Planning next week", "מתכננים את השבוע הבא")),
    "product-manager": ("meeting", "T-111", ("Choosing what to build next", "בוחרים מה לבנות עכשיו")),
    "architect": ("meeting", "T-111", ("Explaining the parts of the shop", "הסבר על חלקי החנות")),
    "business-analyst": ("meeting", "T-111", ("Counting the orders of last year", "ספירת ההזמנות של השנה שעברה")),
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
# The task, what they are doing now, who checks it, the estimate, how many minutes ago it began, in how many it has to be ready.
# The numbers follow the tasks in demo_files().
DEMO_JOBS: dict[str, tuple[Text, Text, str, int, int, int]] = {
    "hr-manager": (("Who works in the holidays", "מי עובד בחגים"), ("Planning the holiday shifts", "תכנון המשמרות לחגים"), "business-analyst", 30, 12, 25),
    "release-manager": (("The next version of the shop", "הגרסה הבאה של החנות"), ("Listing what is ready and what is not", "רשימה של מה שמוכן ומה שעדיין לא"), "code-reviewers", 35, 13, 30),
    "game-designer": (("The falling cookies game", "משחק העוגיות הנופלות"), ("Setting how fast the cookies fall", "קביעת הקצב שבו העוגיות נופלות"), "usability-tester", 50, 21, 40),
    "mobile-developer": (("Order again from the phone", "הזמנה חוזרת מהטלפון"), ("Adding a button that repeats an order", "הוספת כפתור להזמנה חוזרת"), "mobile-tester", 45, 17, 35),
    "infrastructure-specialist": (("A second server for the shop", "מחשב נוסף לחנות"), ("Writing down how it is set up", "כתיבת הוראות ההקמה"), "devops", 40, 8, 45),
    "devops": (("Safer updates of the shop", "עדכונים בטוחים יותר לחנות"), ("Testing the way back to the previous version", "ניסוי של חזרה לגרסה הקודמת"), "cloud-specialist", 35, 14, 30),
    "network-specialist": (("The shop for customers far away", "החנות ללקוחות רחוקים"), ("Measuring the speed from three places", "מדידת המהירות משלושה מקומות"), "performance-tester", 25, 6, 25),
    "monitoring-specialist": (("Why the shop was slow at noon", "למה החנות הייתה איטית בצהריים"), ("Following the slow orders in the log", "מעקב ביומן אחרי ההזמנות האיטיות"), "devops", 30, 9, 30),
    "smart-home-specialist": (("The oven says when it is hot", "התנור מודיע כשהוא חם"), ("Trying the message on made-up temperatures", "ניסוי ההודעה עם טמפרטורות מומצאות"), "qa-tester", 40, 16, 35),
    "code-reviewers": (("Code review of the order form", "ביקורת קוד לטופס ההזמנה"), ("Reading the part that saves an order", "קריאת החלק ששומר הזמנה"), "architect", 30, 11, 30),
    "usability-tester": (("Five customers try the form", "חמישה לקוחות מנסים את הטופס"), ("Writing down where they stopped", "רישום המקומות שבהם נעצרו"), "product-manager", 40, 19, 30),
    "performance-tester": (("Speed of the cake pictures", "המהירות של תמונות העוגות"), ("Opening the gallery on a slow connection", "פתיחת הגלריה בחיבור איטי"), "frontend-developer", 30, 9, 30),
    "mobile-tester": (("The shop on small phones", "החנות בטלפונים קטנים"), ("Filling in the form on a small screen", "מילוי הטופס במסך קטן"), "usability-tester", 35, 13, 35),
    "security-defender": (("Safer sign-in for customers", "כניסה בטוחה יותר ללקוחות"), ("Setting a limit for wrong passwords", "הגבלת מספר הסיסמאות השגויות"), "code-reviewers", 45, 22, 30),
    "penetration-tester": (("Break-in test of the discount codes", "בדיקת חדירה לקודי ההנחה"), ("Trying to use one code twice", "ניסיון להשתמש בקוד אחד פעמיים"), "security-defender", 40, 16, 35),
    "vulnerability-researcher": (("Check of the calendar package", "בדיקה של רכיב לוח השנה"), ("Reading about its known weaknesses", "קריאה על החולשות הידועות שלו"), "security-defender", 25, 7, 25),
    "support": (("Answers to common questions", "תשובות לשאלות נפוצות"), ("Answering questions about delivery times", "מענה לשאלות על זמני המשלוח"), "documentation-writer", 20, 5, 20),
    "content-writer": (("How to choose a birthday cake", "איך בוחרים עוגת יום הולדת"), ("Explaining how many slices a cake has", "הסבר כמה פרוסות יש בעוגה"), "documentation-writer", 40, 14, 35),
    "legal-advisor": (("Terms for cake orders", "תקנון להזמנת עוגות"), ("Writing the part about cancelling", "כתיבת הסעיף על ביטול הזמנה"), "business-analyst", 60, 28, 50),
    "librarian": (("All the recipes in one place", "כל המתכונים במקום אחד"), ("Sorting the recipes by season", "מיון המתכונים לפי עונות"), "documentation-writer", 45, 18, 40),
    "data-analyst": (("Which cakes sell on Fridays", "אילו עוגות נמכרות בימי שישי"), ("Counting the orders of twelve weeks", "ספירת ההזמנות של 12 שבועות"), "business-analyst", 35, 12, 35),
    "data-engineer": (("Orders into one table", "ההזמנות בטבלה אחת"), ("Joining phone and web orders", "איחוד ההזמנות מהטלפון ומהאתר"), "database-specialist", 50, 20, 45),
    "ai-specialist": (("Suggestions for a second cake", "הצעות לעוגה נוספת"), ("Comparing two models on made-up orders", "השוואה בין שני מודלים על הזמנות מומצאות"), "security-defender", 45, 15, 40),
    "finance-officer": (("What a gift box costs us", "כמה עולה לנו מארז מתנה"), ("Adding up flour, butter and boxes", "סיכום העלות של קמח, חמאה וקופסאות"), "business-analyst", 30, 10, 30),
    "sales": (("An offer for offices", "הצעה למשרדים"), ("Writing the offer for a weekly order", "כתיבת ההצעה להזמנה שבועית"), "finance-officer", 35, 15, 30),
    "marketing": (("The holiday newsletter", "עלון החגים"), ("Choosing the cake for the first picture", "בחירת העוגה לתמונה הראשונה"), "translator", 30, 12, 30),
    "sound-designer": (("Sounds for the cookies game", "צלילים למשחק העוגיות"), ("Trying a soft sound for a caught cookie", "ניסוי של צליל רך לעוגייה שנתפסה"), "accessibility-and-privacy", 40, 11, 40),
    "brand-designer": (("A logo for the bakery", "לוגו למאפייה"), ("Drawing the rolling pin in one colour", "ציור של המערוך בצבע אחד"), "ui-ux-designer", 55, 24, 45),
    "game-developer": (("Catching the falling cookies", "תפיסת העוגיות הנופלות"), ("Making the basket follow the finger", "חיבור הסל לתנועת האצבע"), "game-tester", 50, 19, 40),
    "game-tester": (("First round of the cookies game", "סיבוב ראשון במשחק העוגיות"), ("Counting how many tries the third level takes", "ספירת הניסיונות בשלב השלישי"), "game-designer", 35, 10, 35),
    "requirements-interviewer": (("Questions about the wedding cakes", "שאלות על עוגות החתונה"), ("Asking how many days ahead people order", "בירור כמה ימים מראש מזמינים"), "product-manager", 25, 7, 25),
    "prompt-writer": (("A brief for the cake pictures", "תדריך לתמונות העוגות"), ("Describing the light and the plate", "תיאור התאורה והצלחת"), "ai-specialist", 25, 9, 30),
}
DEMO_FIRST_JOB = 112
DEMO_AT_WORK.update({role: ("working", f"T-{number}", job[1]) for number, (role, job) in enumerate(DEMO_JOBS.items(), DEMO_FIRST_JOB)})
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
            agent, role=name[column], dept=team.DEPARTMENTS[dept][column],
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
        *(task(number, title, role, reviewer, "doing", estimate, deadline, -started, doing=doing)
          for number, (role, (title, doing, reviewer, estimate, started, deadline)) in enumerate(DEMO_JOBS.items(), DEMO_FIRST_JOB)),
    ]
    return {"agents": agents, "tasks": tasks}


def _demo(settings: Settings, now: Clock) -> BoardSource:
    return DemoSource(now)


def _drive(settings: Settings, now: Clock) -> BoardSource:
    from .drive import DriveSource  # imported only when chosen: a demo deployment never loads the Drive code
    return DriveSource(settings.service_account, settings.board_folder_id)


def _folder(settings: Settings, now: Clock) -> BoardSource:
    from .folder import FolderSource
    return FolderSource(settings.board_path)


# name -> factory. A new source is one class and one line here (or a call to register()).
# A factory gets the settings and the service's clock (a source that needs the time must use it).
Factory = Callable[[Settings, Clock], BoardSource]
SOURCES: dict[str, Factory] = {DEMO: _demo, DRIVE: _drive, FOLDER: _folder}


def register(name: str, factory: Factory) -> None:
    SOURCES[name] = factory


def make_source(settings: Settings, now: Clock = system_clock) -> BoardSource:
    """The source BOARD_SOURCE names. An unknown name falls back to demo, which can show nothing real."""
    factory = SOURCES.get(settings.board_source)
    if factory is None:
        log.error("sources: BOARD_SOURCE names an unknown source; using demo data")
        return DemoSource(now)
    return factory(settings, now)
