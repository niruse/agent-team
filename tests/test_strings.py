import re
from pathlib import Path

import pytest

from app import board, strings

APP = Path(__file__).parent.parent / "app"
HEBREW = re.compile(r"[\u0590-\u05ff]")


def test_every_language_has_every_key():
    keys = set(strings.STRINGS[strings.DEFAULT_LANG])
    for lang, table in strings.STRINGS.items():
        assert set(table) == keys, lang
        assert lang in strings.DIRECTION
        assert all(isinstance(v, str) and v for v in table.values())


def test_every_state_status_and_problem_has_a_string():
    table = strings.lang_strings("he")
    for state in board.STATES:
        assert f"state_{state}" in table
    for status in board.STATUSES:
        assert f"status_{status}" in table
    codes = set(re.findall(r'append\(\("([a-z_]+)", ', (APP / "board.py").read_text(encoding="utf-8")))
    codes |= {"source_unavailable", "duplicate"}
    assert len(codes) >= 12
    for code in codes:
        assert f"problem_{code}" in table, code


def test_template_uses_only_known_strings():
    template = (APP / "templates" / "board.html").read_text(encoding="utf-8")
    table = strings.lang_strings("he")
    used = set(re.findall(r"\bs\.([a-z_]+)", template))
    assert len(used) >= 15
    for key in used:
        assert key in table, key


def test_script_uses_only_known_strings_and_gets_them_from_the_page():
    script = (APP / "static" / "board.js").read_text(encoding="utf-8")
    page = strings.page_strings("he")
    used = set(re.findall(r'\bt\("([a-z_]+)"\)', script))
    assert len(used) >= 40
    for key in used:
        assert key in page, key
    for name in re.findall(r'countText\("([a-z_]+)"', script):   # name, name_one and (where used) name_none
        assert name in page and f"{name}_one" in page, name
    for prefix, values in (("state_", board.STATES), ("status_", board.STATUSES)):
        assert f't("{prefix}" + ' in script
        for value in values:
            assert prefix + value in page
    assert not any(k.startswith(("error_", "problem_")) for k in page)  # server-only strings stay on the server


def test_every_string_in_the_design_spec_exists():
    spec = (APP.parent / "docs" / "design.md").read_text(encoding="utf-8")
    ids = re.findall(r"^\| `([a-z_]+)` \| ", spec.split("## 12. Strings")[1], flags=re.MULTILINE)
    assert len(ids) >= 70
    table = strings.lang_strings("he")
    for key in ids:
        assert key in table, key


def test_no_hebrew_outside_the_strings_module():
    """Rule 12: user-facing text lives in app/strings.py only (team.py is the table of names, in every
    language; sources.py holds demo data, not UI text)."""
    for path in list(APP.rglob("*.py")) + list(APP.rglob("*.html")) + list(APP.rglob("*.js")):
        if path.name in ("strings.py", "team.py", "sources.py"):
            continue
        assert not HEBREW.search(path.read_text(encoding="utf-8")), path.name


def test_unknown_key_does_not_raise():
    assert strings.t("no_such_key") == "no_such_key"


def test_two_days_and_two_returns_have_words_of_their_own():
    """The translator, 2026-12-29: "לפני 2 ימים", "הוחזר 2 פעמים", "50 hours late"."""
    from datetime import timedelta

    from app import view
    from tests.conftest import NOW
    for lang, (ago, late, days, back) in {"he": ("לפני יומיים", "באיחור של יומיים", "3 ימים", "הוחזר פעמיים"), "en": ("2 days ago", "2 days late", "3 days", "Returned twice")}.items():
        s = strings.lang_strings(lang)
        assert view.rel(s, NOW - timedelta(hours=50), NOW) == ago and view.late_text(s, 50 * 60) == late and view.dur(s, 75 * 60) == days
        assert view.returns_text(s, 2) == back and "1,204" in view.returns_text(s, 1204)


def test_the_words_about_the_keys_name_the_button_as_it_is_written():
    """`office_keys` says which button opens the list of all employees; it must be the button's own word."""
    for lang in strings.STRINGS:
        assert f'"{strings.t("office_ceo_go", lang)}"' in strings.t("office_keys", lang), lang


@pytest.mark.parametrize("lang", ["en", "he"])
def test_a_date_in_another_year_says_its_year_only_beyond_183_days(lang):
    from datetime import datetime, timedelta, timezone

    from app.view import clock
    s, now = strings.lang_strings(lang), datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
    near, far = (clock(s, now + timedelta(days=days), now) for days in (182, 184))
    assert "2027" not in near and "2027" in far and near.endswith("15:00") and far != near
    assert "2026" not in clock(s, now - timedelta(days=300), now)       # this year needs no year, however far away
