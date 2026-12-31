"""The names of the team's roles and departments, in every language: the one table for the real board and
for the demo.

A board file says `role` and `dept` in whatever language its writer used. Somebody who reads the page in
another language would see those names untranslated (the operator, 2026-12-29: the whole team in Hebrew on the
English page). So: the board's own words when they are in the visitor's language already, which are also the
file's `role_<language>` and `dept_<language>`; otherwise, for an id of the team, the names from here; and for
any other id the text as it was written.
"""
from __future__ import annotations

from . import strings

LANGS = ("en", "he")         # the order of the two texts in each pair below
Text = tuple[str, str]

# In the order in which the departments' blocks stand in the office: the same in every language.
DEPARTMENTS: dict[str, Text] = {
    "security": ("Security", "אבטחה"),
    "review": ("Review", "ביקורת"),
    "build": ("Development", "פיתוח"),
    "management": ("Management", "הנהלה"),
    "knowledge": ("Knowledge", "ידע"),
    "legal": ("Legal", "משפטים"),
    "business": ("Business", "עסקים"),
    "support": ("Support", "תמיכה"),
    "infrastructure": ("Infrastructure", "תשתיות"),
}
# What a department was called before. A board that still says it stands in the same block and shows the new name.
FORMER: dict[str, tuple[Text, ...]] = {"build": (("Build", "בנייה"),)}
# One line for every file in team/roles/ (tests/test_demo_team.py compares the two): id, department, name.
ROLES: dict[str, tuple[str, Text]] = {
    "manager": ("management", ("VP", "סמנכ״ל")),
    "product-manager": ("management", ("Product manager", "ניהול מוצר")),
    "architect": ("management", ("Architect", "ארכיטקטורה")),
    "hr-manager": ("management", ("HR manager", "משאבי אנוש")),
    "expert-advisor": ("management", ("Expert advisor", "ייעוץ מומחה")),
    "parallel-coordinator": ("management", ("Parallel work coordinator", "תיאום עבודה במקביל")),
    "backend-developer": ("build", ("Backend developer", "פיתוח מערכת")),
    "frontend-developer": ("build", ("Frontend developer", "פיתוח מסכים")),
    "ui-ux-designer": ("build", ("UI/UX designer", "עיצוב מסכים")),
    "game-designer": ("build", ("Game designer", "עיצוב משחקים")),
    "database-specialist": ("build", ("Database specialist", "מסדי נתונים")),
    "mobile-developer": ("build", ("Mobile developer", "פיתוח מובייל")),
    "integrations-specialist": ("build", ("Integrations specialist", "חיבור מערכות")),
    "reverse-engineer": ("build", ("Reverse engineer", "הנדסה לאחור")),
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
    "mobile-tester": ("review", ("Mobile tester", "בדיקות מובייל")),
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
    "advertising-specialist": ("business", ("Advertising specialist", "פרסום")),
    "video-maker": ("business", ("Video and 3D maker", "סרטונים ותלת־ממד")),
}
# The short ids that a small team uses on its board (team/README.md, "What exists today").
SHORT_IDS: dict[str, tuple[str, Text]] = {
    "developer": ("build", ("Developer", "פיתוח")),
    "designer": ("build", ("Designer", "עיצוב")),
    "tester": ("review", ("Tester", "בדיקות")),
    "writer": ("support", ("Writer", "כתיבת תיעוד")),
}
KNOWN = {**ROLES, **SHORT_IDS}
# The roles that need somebody's own computer or phone: "all" of their work, or a "part" of it (the README's table
# "Roles that need your computer"; tests/test_computer_roles.py compares the two). COMPUTER_ROLES switches them on.
COMPUTER: dict[str, str] = {
    "video-maker": "all",
    **dict.fromkeys(("manager", "mobile-developer", "mobile-tester", "performance-tester", "accessibility-and-privacy",
                     "reverse-engineer", "storage-specialist"), "part"),
}
PARALLEL = "parallel-coordinator"      # the role that PARALLEL_WORK switches on (README, "Work side by side")
AT_WORK = ("working", "meeting", "blocked")
KEPT_OFF = ("computer_off", "parallel_off")       # the two problems that say: the file is at work, a switch keeps the role off
_DEPARTMENT_OF = {name.casefold(): key for key, pair in DEPARTMENTS.items() for name in (key, *pair)}
_RENAMED = {old.casefold(): new for key, pairs in FORMER.items() for pair in pairs for old, new in zip(pair, DEPARTMENTS[key])}


def _written_in(text: str | None) -> str:
    """The language of a name: Hebrew when it has a Hebrew letter (also beside Latin ones, "עיצוב UI"), else English."""
    if not text:
        return ""
    return "he" if strings.HEBREW.search(text) else ("en" if strings.LATIN.search(text) else "")


def _name(agent: dict, field: str, lang: str, table: Text | None) -> str | None:
    """The board's own words when they are in the visitor's language, then the table, then whatever is written."""
    own, text = agent.get("names") or {}, agent.get(field)
    if own.get(f"{field}_{lang}"):
        return own[f"{field}_{lang}"]
    if table is None or _written_in(text) == lang:
        return text or next((own[f"{field}_{code}"] for code in LANGS if own.get(f"{field}_{code}")), None)
    return table[LANGS.index(lang)]


def _renamed(text: str | None) -> str | None:
    return _RENAMED.get((text or "").casefold(), text)


def spoken(agent: dict, lang: str) -> dict:
    """An agent as the page in `lang` shows it. `dept_key` is the department's own key, the same in every
    language: agents are grouped by it, and the departments stand in its order."""
    out = {name: value for name, value in agent.items() if name != "names"}
    known = KNOWN.get(agent["id"])
    if agent.get("invalid"):       # nothing of the file is used, but whose file it is can still be said
        return {**out, "role": known[1][LANGS.index(lang)] if known else None, "dept": None, "dept_key": ""}
    names = {field: _renamed(text) if field.startswith("dept_") else text for field, text in (agent.get("names") or {}).items()}
    agent = {**agent, "dept": _renamed(agent.get("dept")), "names": names}
    written = [text for text in (agent["dept"], *(names.get(f"dept_{code}") for code in LANGS)) if text]
    key = known[0] if known else next((_DEPARTMENT_OF[text.casefold()] for text in written if text.casefold() in _DEPARTMENT_OF), "")
    out["role"] = _name(agent, "role", lang, known[1] if known else None)
    out["dept"] = _name(agent, "dept", lang, DEPARTMENTS[key] if key else None)
    out["dept_key"] = f"{list(DEPARTMENTS).index(key):02d} {key}" if key else (f"99 {written[0]}" if written else "")
    return out


def with_computer(agent: dict, switched_on: tuple[str, ...]) -> dict:
    """`computer`: "on" for a role named in COMPUTER_ROLES, "off" for one that cannot work without a computer and is
    not named, else "". Such a role is off whatever its board file says. A role that needs a computer for a part of its
    work is never off for that: only the part waits."""
    needs = "" if agent.get("invalid") else COMPUTER.get(agent["id"], "")
    if needs and agent["id"] in switched_on:
        return {**agent, "computer": "on"}
    return {**agent, "state": "off", "computer": "off"} if needs == "all" else {**agent, "computer": ""}


def waiting_for_a_computer(agents: list[dict], switched_on: tuple[str, ...]) -> list[dict]:
    """The roles shown as off (`with_computer`) whose board file says that they are at work: a fault to see on the board,
    since either the setting or the file is wrong. Marks the field in the agent and returns the problems."""
    found = []
    for agent in agents:
        if agent.get("state") in AT_WORK and with_computer(agent, switched_on)["computer"] == "off":
            agent["faults"] = sorted({*(agent.get("faults") or []), "state"})
            found.append({"kind": "agent", "id": agent["id"], "code": "computer_off", "field": "state", "message": ""})
    return found


def with_parallel(agent: dict, on: bool) -> dict:
    """The coordinator of parallel work is off while PARALLEL_WORK is, whatever its board file says."""
    return agent if on or agent["id"] != PARALLEL or agent.get("invalid") else {**agent, "state": "off"}


def not_in_parallel(agents: list[dict], on: bool) -> list[dict]:
    """The same fault as `waiting_for_a_computer`, for that role: shown as off while its board file says that it is at work."""
    found = []
    for agent in agents:
        if agent.get("state") in AT_WORK and with_parallel(agent, on)["state"] == "off":
            agent["faults"] = sorted({*(agent.get("faults") or []), "state"})
            found.append({"kind": "agent", "id": agent["id"], "code": "parallel_off", "field": "state", "message": ""})
    return found


def with_names(task: dict, agents: list[dict], lang: str) -> dict:
    """A task with the names of its owner and reviewer: as the agent on the board is called, then as the table calls
    that id, then the id itself. `agents` are the ones the page shows, already in `lang`."""
    called = {agent["id"]: agent["role"] for agent in agents if agent.get("role") and not agent.get("invalid")}

    def name(who: str | None) -> str | None:
        return called.get(who) or (KNOWN[who][1][LANGS.index(lang)] if who in KNOWN else who)
    return {**task, "owner_name": name(task.get("owner")), "reviewer_name": name(task.get("reviewer"))}
