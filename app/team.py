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
# One line for every file in team/roles/: id, department, name. How a role is added: tools/roles.py, which also says what is missing.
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
    "database-specialist": ("knowledge", ("Database specialist", "מסדי נתונים")),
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
    "sound-designer": ("business", ("Voice and sound designer", "עיצוב קול וצליל")),
    "brand-designer": ("business", ("Brand designer", "מיתוג")),
    "release-manager": ("management", ("Release manager", "ניהול גרסאות")),
    "monitoring-specialist": ("infrastructure", ("Monitoring specialist", "ניטור")),
    "smart-home-specialist": ("infrastructure", ("Smart home specialist", "בית חכם")),
    "incident-responder": ("security", ("Incident responder", "אירועי אבטחה")),
    "content-writer": ("support", ("Content writer", "כתיבת תוכן")),
    "community-manager": ("support", ("Community manager", "ניהול קהילה")),
    "data-analyst": ("knowledge", ("Data analyst", "ניתוח נתונים")),
    "data-engineer": ("knowledge", ("Data engineer", "הנדסת נתונים")),
    "ai-specialist": ("knowledge", ("AI specialist", "בינה מלאכותית")),
    "trainer": ("knowledge", ("Trainer", "הדרכה")),
    "game-developer": ("build", ("Game developer", "פיתוח משחקים")),
    "game-tester": ("review", ("Game tester", "בדיקות משחקים")),
    "requirements-interviewer": ("management", ("Requirements interviewer", "בירור דרישות")),
    "prompt-writer": ("knowledge", ("Prompt writer", "כתיבת פרומפטים")),
}
# The short ids that a small team uses on its board (team/README.md, "What exists today").
SHORT_IDS: dict[str, tuple[str, Text]] = {
    "developer": ("build", ("Developer", "פיתוח")),
    "designer": ("build", ("Designer", "עיצוב")),
    "tester": ("review", ("Tester", "בדיקות")),
    "writer": ("support", ("Writer", "כתיבת תיעוד")),
}
KNOWN = {**ROLES, **SHORT_IDS}
# What a visitor would type to find a role (app/search.py): English and Hebrew, with commas between them. Every id above has a line.
WORDS: dict[str, Text] = {
    "manager": ("boss, lead, head, manager, planning, deadlines, assign, who does what, project, tasks, schedule, CEO",
        "מנכ״ל, מנהל, מנהלת, בוס, ראש הצוות, תכנון, לוח זמנים, חלוקת עבודה, מי עושה מה, מנהלים, פרויקט, משימות, לוחות זמנים, סמנכ״לית"),
    "product-manager": ("feature, priorities, roadmap, idea, what to build, users, ideas, specification",
        "מנהל מוצר, תכונה, סדר עדיפויות, רעיון, מה לבנות, מפת דרכים, רעיונות, אפיון"),
    "architect": ("architecture, technical plan, structure, technology, how to build",
        "אדריכל, ארכיטקט, תכנון טכני, מבנה, טכנולוגיה, איך לבנות, אדריכלית"),
    "hr-manager": ("human resources, hiring, new role, teamwork, improve, people, hire",
        "כוח אדם, גיוס, תפקיד חדש, עבודת צוות, שיפור, אנשים, לגייס"),
    "expert-advisor": ("expert, advice, hard question, consultant, second opinion",
        "יועץ, מומחה, עצה, שאלה קשה, חוות דעת"),
    "parallel-coordinator": ("side by side, branches, merge, conflicts, faster",
        "במקביל, ענפים, מיזוג, התנגשויות, מהר יותר, קונפליקטים"),
    "backend-developer": ("server, code, API, python, programmer, bug, bugs",
        "שרת, קוד, מתכנת, תכנות, צד שרת, באג, מפתח, מפתחת, באגים"),
    "frontend-developer": ("browser, website, screen, javascript, css, html, programmer, bug, bugs",
        "דפדפן, אתר, מסך, כפתורים, מתכנת, תכנות, באג, מפתח, מפתחת, באגים"),
    "ui-ux-designer": ("design, look, colours, colors, layout, buttons, icons, user experience, graphics, interface",
        "מעצב, מעצבת, מראה, צבעים, פריסה, כפתורים, סמלים, חוויית משתמש, ממשק משתמש, גרפיקה, גרפיקאי, גרפיקאית"),
    "game-designer": ("game, difficulty, rewards, levels, rules, fun, video game",
        "משחק, רמת קושי, פרסים, שלבים, כיף, כללי המשחק, גיימינג, משחק מחשב"),
    "database-specialist": ("sql, tables, query, data model, migration",
        "דאטהבייס, טבלאות, שאילתה, מודל נתונים, הסבה, דאטה בייס, בסיס נתונים"),
    "mobile-developer": ("phone, app, iphone, android, ios, tablet",
        "טלפון, אפליקציה, אייפון, אנדרואיד, נייד, טאבלט, איפון, אפליקציות, פלאפון, סלולרי, סמארטפון"),
    "integrations-specialist": ("api, connect, webhook, outside service, sync, payment service, payments, credit card",
        "חיבור, ממשק, שירות חיצוני, סנכרון, סליקה, התחברות, אינטגרציה, אינטגרציות, תשלומים, כרטיס אשראי"),
    "reverse-engineer": ("undocumented, protocol, decode, how it works, old system",
        "פרוטוקול, פענוח, איך זה עובד, מערכת ישנה, בלי תיעוד"),
    "infrastructure-specialist": ("servers, hosting, environment, capacity, setup",
        "שרתים, אירוח, סביבה, קיבולת, הקמה"),
    "devops": ("deploy, release pipeline, automation, build, ci, rollback, git, docker",
        "פריסה, אוטומציה, צינור, חזרה לאחור, דבאופס, דב אופס, גיט, דוקר, העלאה לאוויר"),
    "sysadmin": ("server, linux, windows, permissions, updates, operating system, computers, email",
        "שרת, לינוקס, ווינדוס, הרשאות, עדכונים, מערכת הפעלה, מחשבים, וינדוס, מייל"),
    "cloud-specialist": ("cloud, hosting, aws, azure, google cloud, availability",
        "ענן, אירוח, זמינות, שרתים, אמזון"),
    "network-specialist": ("dns, domain, certificate, firewall, vpn, wifi, router, internet",
        "דומיין, תעודה, חומת אש, נתב, אינטרנט, גישה מרחוק, אלחוטי, ווייפיי, וייפיי, ראוטר, פיירוול"),
    "storage-specialist": ("disk, backup, files, storage, restore, space, backups",
        "דיסק, גיבוי, קבצים, שחזור, מקום פנוי, אחסון, גיבויים"),
    "qa-tester": ("test, testing, quality, bug, check, broken, bugs, error, crash",
        "בודק, בודקת, טסטים, איכות, באג, תקלה, לא עובד, באגים, תקלות, שגיאה, שגיאות"),
    "code-reviewers": ("review, code, pull request, second look",
        "סוקרים, סקירה, קוד, אישור, מבט נוסף"),
    "usability-tester": ("easy to use, confusing, user, awkward, try out",
        "נוח לשימוש, מבלבל, משתמש, מסורבל, ניסיון"),
    "performance-tester": ("slow, speed, fast, load, memory, response time, site is slow",
        "איטי, מהירות, מהיר, עומס, זיכרון, זמן תגובה, זמן טעינה, לאט, האתר איטי, טוען לאט"),
    "mobile-tester": ("phone, iphone, android, touch, small screen, tablet",
        "טלפון, אייפון, אנדרואיד, מגע, מסך קטן, נייד, טאבלט, איפון, פלאפון, סלולרי, סמארטפון"),
    "accessibility-and-privacy": ("a11y, wcag, screen reader, contrast, blind, disability, personal data, gdpr, cookies, motion",
        "נגיש, קורא מסך, ניגודיות, עיוורים, מוגבלות, מידע אישי, תקן, עוגיות, קוקיז"),
    "security-defender": ("security, password, secrets, keys, protection, safe, cyber, virus",
        "אבטחה, סיסמה, סודות, הגנה, בטוח, סיסמאות, סייבר, וירוס, אבטחת מידע"),
    "penetration-tester": ("hacker, attack, break in, pentest, exploit",
        "האקר, תקיפה, פריצה, פורץ, חדירה, האקרים, מבדק חדירה"),
    "vulnerability-researcher": ("cve, packages, dependencies, security update, weakness",
        "חולשה, חבילות, תלויות, עדכון אבטחה, פרצה"),
    "documentation-writer": ("docs, readme, manual, guide, instructions",
        "מסמכים, מדריך, הוראות, הסבר, תיעוד"),
    "support": ("help, questions, issues, users, answer, problem, customer service, complaint",
        "עזרה, שאלות, פניות, תשובה, בעיה, שירות לקוחות, בעיות, תלונה"),
    "translator": ("translation, language, hebrew, english, right to left, localisation, localization",
        "תרגום, מתרגם, שפה, עברית, אנגלית, מימין לשמאל, מתרגמת, שפות"),
    "legal-advisor": ("lawyer, contract, licence, license, terms, privacy, law, copyright, terms of use, privacy policy",
        "עורך דין, עורכת דין, חוזה, רישיון, תנאי שימוש, פרטיות, חוק, זכויות יוצרים, עו״ד, תקנון, רשיון, חוקים, מדיניות פרטיות"),
    "librarian": ("library, knowledge, sources, archive, look up, research",
        "ספרייה, ידע, מקורות, ארכיון, חיפוש, מחקר"),
    "business-analyst": ("requirements, features, market, competitors, needs, customers",
        "אנליסט, דרישות, שוק, מתחרים, צרכים, לקוחות"),
    "finance-officer": ("money, cost, budget, price, invoice, spending, accounting, accountant, how much",
        "כסף, עלות, תקציב, מחיר, חשבונית, הוצאות, הנהלת חשבונות, עלויות, כמה עולה, רואה חשבון, חשבוניות"),
    "sales": ("offer, customers, price quote, deal, sell",
        "הצעת מחיר, לקוחות, עסקה, למכור, איש מכירות, מוכר, מוכרת"),
    "marketing": ("audience, campaign, seo, launch, promote, newsletter, email, instagram",
        "קהל יעד, קמפיין, קידום, השקה, חשיפה, קידום אתרים, אינסטגרם, ניוזלטר, דיוור, מייל"),
    "advertising-specialist": ("ads, campaign, google ads, facebook, paid, banner",
        "מודעות, קמפיין, פרסומת, ממומן, באנר, פייסבוק, גוגל, פרסומות"),
    "video-maker": ("video, film, clip, animation, 3d, blender, picture, images, photo",
        "וידאו, סרט, קליפ, אנימציה, הדמיה, תמונה, סרטים, תמונות, תלת מימד"),
    "sound-designer": ("audio, music, speech, narration, recording, noise, song",
        "אודיו, מוזיקה, דיבור, קריינות, הקלטה, רעש, צלילים, סאונד, מוסיקה, שיר"),
    "brand-designer": ("logo, colours, colors, fonts, identity, slogan, branding",
        "לוגו, צבעים, גופן, זהות, סלוגן, שם המותג, עיצוב מותג"),
    "release-manager": ("version, publish, launch, changelog, schedule, go live",
        "גרסה, שחרור, השקה, רשימת שינויים, עלייה לאוויר, גירסה"),
    "monitoring-specialist": ("alerts, alarm, logs, uptime, down, health, site is down, outage",
        "התראות, אזעקה, לוגים, זמינות, נפל, תקינות, האתר נפל, מוניטורינג"),
    "smart-home-specialist": ("home assistant, automation, lights, sensors, devices, dashboard, cameras",
        "אוטומציה, אורות, חיישנים, מכשירים, תאורה, מזגן, הום אסיסטנט, מצלמה, מצלמות"),
    "incident-responder": ("breach, hacked, emergency, attack, leak, investigation",
        "פריצה, חירום, מתקפה, דליפה, חקירה, תקרית, דליפת מידע"),
    "content-writer": ("texts, article, blog, copy, seo, words, post",
        "טקסטים, מאמר, בלוג, כותב, כותבת, ניסוח, פוסטים"),
    "community-manager": ("forum, social media, feedback, contributors, discussion",
        "פורום, רשתות חברתיות, משוב, תורמים, דיון"),
    "data-analyst": ("statistics, numbers, report, chart, excel, measure, graphs",
        "סטטיסטיקה, מספרים, דוח, תרשים, אקסל, מדידה, גרפים, דוחות"),
    "data-engineer": ("pipeline, import, export, etl, cleaning data, csv",
        "צינור נתונים, ייבוא, ייצוא, ניקוי נתונים, המרה"),
    "ai-specialist": ("artificial intelligence, model, machine learning, llm, claude, chatbot, gpt",
        "מודל, למידת מכונה, מודל שפה, קלוד, צ׳אטבוט, צ׳אט, בוטים"),
    "trainer": ("training, course, lesson, teach, learn, tutorial, workshop",
        "קורס, שיעור, ללמד, ללמוד, מדריך, סדנה, מדריכה"),
    "game-developer": ("game, physics, code, engine, programmer, controls, video game",
        "משחק, פיזיקה, קוד, מנוע, מתכנת, תכנות, מפתח, מפתחת, גיימינג, משחק מחשב"),
    "game-tester": ("game, play, difficulty, fair, stuck, player, video game",
        "משחק, לשחק, רמת קושי, הוגן, תקוע, שחקן, גיימר, גיימרית, גיימינג, משחק מחשב"),
    "requirements-interviewer": ("questions, clarify, interview, unclear, what is needed",
        "שאלות, הבהרה, ראיון, לא ברור, מה צריך, אפיון"),
    "prompt-writer": ("prompt, brief, instructions, ai, wording, chatgpt, midjourney",
        "פרומפט, הנחיה, הוראות, תדריך, ניסוח, צ׳אט ג׳יפיטי"),
    "developer": ("code, programmer, bug, server, website, bugs",
        "קוד, מתכנת, תכנות, באג, שרת, אתר, מפתח, מפתחת, באגים"),
    "designer": ("design, look, colours, colors, layout, screen",
        "מעצב, מעצבת, מראה, צבעים, פריסה, מסך"),
    "tester": ("test, quality, bug, check, broken",
        "בודק, בודקת, טסטים, איכות, באג, תקלה"),
    "writer": ("docs, readme, guide, instructions, texts",
        "מסמכים, מדריך, הוראות, הסבר, טקסטים"),
}
# The roles that need somebody's own computer or phone: "all" of their work, or a "part" of it (the README's table
# "Roles that need your computer"; tests/test_computer_roles.py compares the two). COMPUTER_ROLES switches them on.
COMPUTER: dict[str, str] = {
    "video-maker": "all",
    **dict.fromkeys(("manager", "mobile-developer", "mobile-tester", "performance-tester", "accessibility-and-privacy",
                     "reverse-engineer", "storage-specialist", "ai-specialist", "smart-home-specialist"), "part"),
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


def _also(agent: dict, out: dict) -> dict[str, list[str]]:
    """What the board's file calls the role and the department, where the page shows another word: the search knows both."""
    found = {}
    for field in ("role", "dept"):
        texts = (agent.get(field), *((agent.get("names") or {}).get(f"{field}_{code}") for code in LANGS))
        found[field] = [text for text in dict.fromkeys(texts) if text and text != out[field]]
    return {field: texts for field, texts in found.items() if texts}


def spoken(agent: dict, lang: str, search: bool = False) -> dict:
    """An agent as the page in `lang` shows it. `dept_key` is the department's own key, the same in every
    language: agents are grouped by it, and the departments stand in its order. `also`, for the search alone: `_also`."""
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
    also = _also(agent, out) if search else {}
    return {**out, "also": also} if also else out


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
