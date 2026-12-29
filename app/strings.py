"""Every user-facing string, in one place. Code, templates and the page script hold no text of their own.

The ids and the Hebrew are the ones in docs/design.md section 12; `{n}`, `{id}`, `{time}`, `{rel}`,
`{dur}` and `{status}` are placeholders. The page script gets the same table from the page itself
(a data attribute), so there is one source for both.

To add a language: add one more dictionary to STRINGS with the same keys
(tests/test_strings.py checks that no key is missing in any language).
"""
from __future__ import annotations

DEFAULT_LANG = "he"
DIRECTION = {"he": "rtl"}

STRINGS: dict[str, dict[str, str]] = {
    "he": {
        "app_title": "לוח הצוות",
        "title_late_prefix": "({n} באיחור)",
        "skip_to_content": "דילוג לתוכן",
        "updated_at": "עודכן {rel}",
        "updated_stale": "נתונים מ-{time}",
        "refresh_off": "רענון אוטומטי כבוי",
        "refresh_slow": "יותר מדי בקשות מכאן, הרענון מואט",
        "refresh_pause": "השהיית רענון",
        "refresh_resume": "המשך רענון",
        "refresh_now": "רענון עכשיו",
        "h_agents": "הצוות",
        "h_tasks": "משימות",
        "summary_late": "{n} משימות באיחור",
        "summary_late_one": "משימה אחת באיחור",
        "state_idle": "פנוי",
        "state_working": "עובד",
        "state_blocked": "תקוע",
        "state_off": "לא פעיל",
        "status_todo": "ממתינה",
        "status_doing": "בעבודה",
        "status_review": "בבדיקה",
        "status_done": "הושלמה",
        "status_blocked": "חסומה",
        "chip_invalid": "לא קריא",
        "agent_task": "משימה {id}",
        "agent_quiet": "אין עדכון זמן רב",
        "label_status": "מצב",
        "label_owner": "אחראי",
        "label_reviewer": "בודק",
        "label_estimate": "הערכה",
        "label_deadline": "דדליין",
        "label_actual": "בפועל",
        "value_missing": "—",
        "dur_min_one": "דקה אחת",
        "dur_min": "{n} דקות",
        "dur_hour_one": "שעה",
        "dur_hour_two": "שעתיים",
        "dur_hours": "{n} שעות",
        "task_late": "באיחור של {dur}",
        "task_late_soon": "באיחור של פחות מדקה",
        "tasks_more_done": "עוד {n} משימות שהושלמו",
        "tasks_more_done_one": "עוד משימה אחת שהושלמה",
        "card_fault": "שדה לא תקין: {fields}",
        "field_role": "תפקיד",
        "field_dept": "מחלקה",
        "field_state": "מצב",
        "field_task": "משימה",
        "field_doing": "תיאור העבודה",
        "field_updated": "זמן העדכון",
        "field_status": "מצב",
        "field_owner": "אחראי",
        "field_reviewer": "בודק",
        "field_estimate_min": "הערכה",
        "field_deadline": "דדליין",
        "field_started": "זמן ההתחלה",
        "field_finished": "זמן הסיום",
        "field_actual_min": "בפועל",
        "field_id": "מזהה",
        "task_over_estimate": "(מעל ההערכה)",
        "rel_now": "עכשיו",
        "rel_min_one": "לפני דקה",
        "rel_min": "לפני {n} דקות",
        "rel_hour_one": "לפני שעה",
        "rel_hour_two": "לפני שעתיים",
        "rel_hours": "לפני {n} שעות",
        "rel_yesterday": "אתמול",
        "rel_days": "לפני {n} ימים",
        "rel_unknown": "זמן לא ידוע",
        "empty_board": "הלוח ריק",
        "empty_agents": "אין סוכנים בלוח.",
        "empty_tasks": "אין משימות בלוח.",
        "empty_sections_off": "כל חלקי הלוח כבויים.",
        "banner_demo": "מצב הדגמה: הנתונים כאן לדוגמה בלבד, לא מהלוח האמיתי.",
        "banner_stale": "נתונים ישנים: אין חיבור למקור הלוח. מוצג המצב האחרון שנקרא, משעה {time}.",
        "banner_stale_never": "נתונים ישנים: אין חיבור למקור הלוח, ועדיין לא נקרא ממנו דבר.",
        "banner_offline": "אין חיבור לשרת: מוצג המצב האחרון שנטען. מנסה שוב.",
        "banner_auth": "אין הרשאה: צריך לפתוח את הדף מחדש מהקישור המלא.",
        "banner_problems": "שים לב: {n} קבצים בלוח לא קריאים.",
        "banner_problems_one": "שים לב: קובץ אחד בלוח לא קריא.",
        "banner_faults": "שים לב: שדה לא תקין ב-{n} קבצים.",
        "banner_faults_one": "שים לב: שדה לא תקין בקובץ אחד.",
        "banner_script": "תקלה בדף: הנתונים לא הוצגו כמו שצריך. הפרטים במסוף הדפדפן.",
        "live_task_status": "משימה {id} עברה למצב {status}",
        "live_task_late": "משימה {id} באיחור",
        "live_stale": "הנתונים ישנים, אין חיבור למקור הלוח",
        "live_fresh": "החיבור חזר, הנתונים מעודכנים",
        "live_more": "ועוד {n} שינויים",
        # problems[] messages in the API (not shown on the page, which only counts them)
        "problem_missing": "אין תיאור בקובץ",
        "problem_unreadable": "הקובץ לא ניתן לקריאה",
        "problem_too_long": "התיאור ארוך מדי",
        "problem_not_json": "התיאור אינו JSON תקין",
        "problem_not_object": "התיאור אינו אובייקט JSON",
        "problem_bad_name": "שם הקובץ אינו מזהה תקין",
        "problem_duplicate": "המזהה מופיע יותר מפעם אחת",
        "problem_missing_field": "חסר שדה חובה",
        "problem_bad_type": "שדה מסוג לא נכון",
        "problem_bad_value": "ערך לא מוכר בשדה",
        "problem_bad_date": "תאריך לא תקין",
        "problem_bad_number": "מספר לא תקין",
        "problem_text_cut": "טקסט ארוך מדי, קוצר",
        "problem_source_unavailable": "אין קשר למקור הלוח",
        # plain error pages
        "error_unauthorized": "נדרשת הרשאה.",
        "error_forbidden": "אין הרשאה.",
        "error_rate_limited": "יותר מדי בקשות. נסו שוב בעוד רגע.",
        "error_bad_request": "הבקשה אינה תקינה.",
        "error_not_found": "הדף לא נמצא.",
        "error_method": "הפעולה אינה נתמכת.",
        "error_server": "משהו השתבש בשרת. מספר התקלה:",
    },
}

SERVER_ONLY = ("problem_", "error_")  # never sent to the page script


def lang_strings(lang: str = DEFAULT_LANG) -> dict[str, str]:
    return STRINGS.get(lang, STRINGS[DEFAULT_LANG])


def page_strings(lang: str = DEFAULT_LANG) -> dict[str, str]:
    """The strings the page script needs."""
    return {k: v for k, v in lang_strings(lang).items() if not k.startswith(SERVER_ONLY)}


def t(key: str, lang: str = DEFAULT_LANG) -> str:
    """The string for `key`; the key itself if it is unknown (and never an exception)."""
    return lang_strings(lang).get(key, key)
