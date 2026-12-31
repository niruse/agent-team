"""Both languages (rule 12, T-018): the tables, which language a request gets, the switch, the error
pages, the sample board, and that no template or script holds a text of its own."""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import config, language, strings, view
from app.config import Settings
from tests.conftest import DEMO_AGENTS, DEMO_TASKS, FakeDrive, agent_file, live_settings, make_client, said, task_file
from tests.test_page import Page

ROOT = Path(__file__).parent.parent
APP = ROOT / "app"
HEBREW = re.compile("[\u0590-\u05ff]")
LANGS = list(strings.STRINGS)
KEYS, KEY_NAMES = {"Enter", "Shift", "Alt"}, ("Page Down", "Page Up")      # keys have their Latin names in Hebrew too; those of two words count only whole


def latin_words(text: str) -> set[str]:
    """The Latin words of a Hebrew text, but for the names of keys. tests/test_language_browser.py asks a whole page the same."""
    for name in KEY_NAMES:
        text = re.sub(rf"\b{name}\b", " ", text)
    return set(re.findall("[A-Za-z]{2,}", text)) - KEYS


TOKEN = "a-long-made-up-token-for-the-tests-only-1234"


def client(**settings):
    return make_client(Settings(**settings))


def spoken(response) -> tuple[str, str]:
    html = Page(response.text).one("html")["attrs"]
    return html["lang"], html["dir"]


# --- the tables ---------------------------------------------------------------------------------------

def test_english_is_the_default_and_both_languages_are_complete():
    assert strings.DEFAULT_LANG == Settings().default_lang == "en" and LANGS == ["en", "he"]
    assert strings.DIRECTION == {"en": "ltr", "he": "rtl"} and strings.NAMES == {"en": "English", "he": "עברית"}
    english, hebrew = strings.STRINGS["en"], strings.STRINGS["he"]
    assert set(english) == set(hebrew), set(english) ^ set(hebrew)
    dates = {"date_short", "date_full"}                            # each language writes a date its own way
    for key in english:
        assert english[key].strip() and hebrew[key].strip(), key
        assert not HEBREW.search(english[key]), key               # no Hebrew left in the English table
        if key not in dates:
            marks = [sorted(re.findall(r"\{\w+\}", table[key])) for table in (english, hebrew)]
            assert marks[0] == marks[1], key                      # and the same placeholders
        if key not in dates | {"value_missing", "live_agent_state", "office_room_count", "a11y_key"}:       # signs and placeholders only, no word
            assert HEBREW.search(hebrew[key]), key
    assert all(len(strings.STRINGS[lang]["months"].split()) == 12 for lang in LANGS)


# --- no text outside the tables -------------------------------------------------------------------------

LETTERS = re.compile("[A-Za-z\u0590-\u05ff]{2,}")


def template_literals(text: str) -> list[str]:
    """Words a template would show that do not come from the tables: between tags, or in an attribute people read."""
    text = re.sub(r"\{#.*?#\}|\{%.*?%\}|\{\{.*?\}\}", " ", text, flags=re.S)
    text = re.sub(r'(<input type="(?:radio|checkbox)"[^>]*?) value="[^"]*"', r"\1", text)        # a radio button's value is never shown
    text = re.sub(r"<!doctype[^>]*>|<(script|style)\b.*?</\1>", " ", text, flags=re.S | re.I)
    found = re.findall(r'\b(?:aria-label|aria-description|title|alt|placeholder|value)="([^"]*[^\W\d_]{2,}[^"]*)"', text)
    return found + LETTERS.findall(re.sub(r"<[^>]*>", " ", text))


SINKS = re.compile(r"(?:setText|drawLine|fillText|sign|createTextNode|strokeText|alert|confirm)\s*\(|"
                   r"\.(?:textContent|innerText|title|placeholder|alt|innerHTML)\s*=(?!=)|"
                   r"setAttr(?:ibute)?\s*\([^;]*?\"(?:aria-label|title|alt|placeholder|aria-description)\"\s*,|"
                   r"\"(?:aria-label|title|alt|placeholder)\"\s*:")


MARKUP = {"600 36px ", "data-alert", "data-now", "enter", "over", "{alert}", "aria-label", "aria-disabled", "view_plan_", "data-mode", "data-line", "eye", "whole", "zoomed", "computer_", "meta__computer", "meta__rank", "ltr", "manager", "details", "card__more", "summary", "sr-only", "more__who", "numbers", "dl", "h4", "more__h", "ul", "card__lessons", "returns", "fact fact--", "label_", "h3", "{n}", "actual", "actual__over", "actual__value", "aria-pressed", "auto", "badge badge--late", "bdi", "card__title",
          "data-kind", "datetime", "dd", "false", "id", "lang", "office_room_", "span", "state_", "status_", "string", "time", "title", "title__text", "true"}


def script_literals(text: str) -> list[str]:
    """Every string literal on a line that puts text in front of people must be the id of a string in the
    tables, a selector, or one of the markup names above. Anything else with letters in it is reported."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        code = re.sub(r"(?<![:\"'])//.*$", "", line)
        if SINKS.search(code):
            for double, back in re.findall(r'"((?:[^"\\]|\\.)*)"|`([^`]*)`', code):
                value = double or back
                if re.search("[A-Za-z\u0590-\u05ff]", value) and value not in strings.STRINGS["en"] and value not in MARKUP and not re.match(r"[.#\[]", value):
                    found.append(f"{number}: {value}")
    return found


@pytest.mark.parametrize("path", sorted((APP / "templates").glob("*.html")), ids=lambda p: p.name)
def test_no_template_holds_a_text_of_its_own(path):
    assert template_literals(path.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("name", ["board.js", "search.js", "office.js", "office-look.js", "office-wall.js", "a11y.js", "a11y-first.js", "sheets.js", "clear-view.js"])
def test_no_script_holds_a_text_of_its_own(name):
    assert script_literals((APP / "static" / name).read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("text", ["<p>Hello there</p>", '<button aria-label="Close">{{ s.x }}</button>', "<h1>{{ s.a }} שלום</h1>",
                                  '<img alt="A desk" src="/x">'])
def test_the_template_guard_catches_a_literal(text):
    assert template_literals(text)


@pytest.mark.parametrize("text", ['  setText(node, "Hello");', '  node.textContent = "3 left";', '  drawLine(ctx, "Late", 4, 5);',
                                  '  setText(note, n + " more");', '  setAttr(b, "aria-label", "Close");', '  sign("Kitchen", 1, 2);',
                                  '  document.title = late ? "Late" : t("app_title");', "  setText(node, `and ${n} more`);"])
def test_the_script_guard_catches_a_literal(text):
    assert script_literals(text)


# --- which language ------------------------------------------------------------------------------------

def test_a_first_visit_is_in_english_whatever_the_browser_prefers():
    for path in ("/", "/office"):
        assert spoken(client().get(path)) == ("en", "ltr")
        assert spoken(client().get(path, headers={"accept-language": "he-IL,he;q=0.9"})) == ("en", "ltr")      # not guessed from the browser


def test_choice_then_address_then_default():
    c = client(default_lang="he")
    assert spoken(c.get("/")) == ("he", "rtl")                                          # DEFAULT_LANG
    assert spoken(c.get("/?lang=en")) == ("en", "ltr")                                  # the address beats it
    assert spoken(c.get("/")) == ("he", "rtl")                                          # and is not remembered
    c.cookies.set(language.COOKIE, "he")
    assert spoken(c.get("/?lang=en")) == ("he", "rtl")                                  # the visitor's choice beats both
    c.cookies.set(language.COOKIE, "en")
    assert spoken(c.get("/office")) == ("en", "ltr")


@pytest.mark.parametrize("query", ["?lang=fr", "?lang=", "?lang=he&lang=en", "?lang=HE", "?lang=../he", "?lang=%D7%A2", "?" + "&".join(["a=1"] * 30) + "&lang=he"])
def test_an_unknown_or_repeated_language_in_the_address_is_ignored(query):
    response = client().get("/" + query)
    assert response.status_code == 200 and spoken(response) == ("en", "ltr")


def test_an_unknown_cookie_is_ignored_and_never_printed():
    c = client()
    response = c.get("/", headers={"cookie": f'{language.COOKIE}="><script>x</script>'})
    assert spoken(response) == ("en", "ltr") and "<script>x" not in response.text


def test_a_link_to_the_other_page_keeps_the_language_of_the_address():
    c = client()
    assert Page(c.get("/?lang=he").text).one("a", id="nav-office")["attrs"]["href"] == "/office?lang=he"
    assert Page(c.get("/office?lang=he").text).one("a", id="nav-list")["attrs"]["href"] == "/?lang=he"
    assert Page(c.get("/").text).one("a", id="nav-office")["attrs"]["href"] == "/office"
    c.cookies.set(language.COOKIE, "he")
    assert Page(c.get("/?lang=he").text).one("a", id="nav-office")["attrs"]["href"] == "/office"       # the cookie says it


# --- the switch ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("path", ["/", "/office", "/no-such-page"])
@pytest.mark.parametrize("lang", LANGS)
def test_every_page_has_the_switch_with_each_language_by_its_own_name(path, lang):
    page = Page(client().get(f"{path}?lang={lang}").text)
    options = page.find("a", cls="lang__option")
    assert [(o["text"], o["attrs"]["lang"]) for o in options] == [("English", "en"), ("עברית", "he")]
    assert all("dir" not in o["attrs"] for o in options)          # the page's direction shapes the switch (which corner is round)
    assert [o["attrs"].get("aria-current") for o in options] == [("true" if code == lang else None) for code in LANGS]
    back = path if path != "/no-such-page" else "/"
    assert [o["attrs"]["href"].replace("%2F", "/") for o in options] == [f"/lang?to={code}&next={back}" for code in LANGS]
    assert page.one("nav", cls="lang")["attrs"]["aria-label"] == strings.t("lang_label", lang)


def test_the_choice_is_remembered_in_a_cookie_that_holds_only_the_language():
    c = client()
    response = c.get("/lang?to=he&next=/office", follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/office"
    cookie = response.headers["set-cookie"]
    assert cookie.startswith("board-lang=he;") and "HttpOnly" in cookie and "samesite=lax" in cookie.lower() and "Path=/" in cookie
    assert f"Max-Age={365 * 24 * 3600}" in cookie and "secure" in cookie.lower()        # the test client speaks https
    assert response.headers["cache-control"] == "no-store"
    assert spoken(c.get("/")) == ("he", "rtl") and spoken(c.get("/office")) == ("he", "rtl")
    c.get("/lang?to=en")
    assert spoken(c.get("/")) == ("en", "ltr")


@pytest.mark.parametrize("where", ["//evil.example", "https://evil.example/", "/\\evil.example", "/api/board", "/static/board.js", "office", "/office/../..",
                                   "/office\r\nX-A: b", "javascript:alert(1)", ""])
def test_the_switch_only_ever_goes_to_one_of_the_two_pages(where):
    response = client().get("/lang", params={"to": "he", "next": where}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/" and "x-a" not in response.headers


@pytest.mark.parametrize("to", ["", "fr", "EN", "en ", "he;Domain=x", "en\r\nSet-Cookie: a=b"])
def test_the_switch_accepts_only_the_two_languages(to):
    response = client().get("/lang", params={"to": to}, follow_redirects=False)
    assert response.status_code == 400 and "set-cookie" not in response.headers


def test_the_switch_counts_in_the_rate_limit():
    c = client(rate_per_minute=10)
    answers = [c.get("/lang?to=he", follow_redirects=False).status_code for _ in range(12)]
    assert answers[:10] == [303] * 10 and answers[10:] == [429, 429]


def test_with_the_feature_off_only_the_default_language_is_spoken():
    c = client(feature_lang_switch=False, default_lang="he")
    c.cookies.set(language.COOKIE, "en")
    for path in ("/?lang=en", "/office?lang=en", "/nothing?lang=en"):
        response = c.get(path)
        assert spoken(response) == ("he", "rtl") and 'class="lang"' not in response.text and "/lang?" not in response.text
    refused = c.get("/lang?to=en", follow_redirects=False)
    assert refused.status_code == 404 and "set-cookie" not in refused.headers
    assert HEBREW.search(c.get("/api/board?lang=en").json()["agents"][0]["role"])


def test_the_settings_are_read_from_the_environment_and_a_bad_one_is_noted():
    assert config.load_settings({}).default_lang == "en" and config.load_settings({}).feature_lang_switch is True
    read = config.load_settings({"DEFAULT_LANG": " HE ", "FEATURE_LANG_SWITCH": "off"})
    assert read.default_lang == "he" and read.feature_lang_switch is False and read.notes == ()
    bad = config.load_settings({"DEFAULT_LANG": "klingon"})
    assert bad.default_lang == "en" and len(bad.notes) == 1 and "DEFAULT_LANG" in bad.notes[0] and "klingon" not in bad.notes[0]


# --- the sign-in and error pages ------------------------------------------------------------------------

def test_the_sign_in_page_has_the_switch_and_it_works_without_a_token():
    c = client(view_token=TOKEN)
    closed = c.get("/office")
    assert closed.status_code == 401 and spoken(closed) == ("en", "ltr") and said(closed) == strings.t("error_unauthorized", "en")
    assert "Manager" not in closed.text and "data-board" not in closed.text                 # and it shows nothing of the board
    moved = c.get("/lang?to=he&next=/office", follow_redirects=False)
    assert moved.status_code == 303 and moved.headers["location"] == "/office"
    closed = c.get("/office")
    assert closed.status_code == 401 and spoken(closed) == ("he", "rtl") and said(closed) == strings.t("error_unauthorized", "he")
    opened = c.get(f"/office?token={TOKEN}", follow_redirects=False)
    assert opened.status_code == 303 and opened.headers["location"] == "/office"
    assert spoken(c.get("/office")) == ("he", "rtl")


def test_the_full_link_can_carry_a_language():
    c = client(view_token=TOKEN)
    answer = c.get(f"/?token={TOKEN}&lang=he", follow_redirects=False)
    assert answer.headers["location"] == "/?lang=he" and TOKEN not in answer.headers["location"]
    assert client(view_token=TOKEN).get(f"/?token={TOKEN}&lang=//evil.example", follow_redirects=False).headers["location"] == "/"


@pytest.mark.parametrize("lang", LANGS)
def test_every_error_is_said_in_the_visitors_language(lang):
    def ask(path, method="get", **settings):
        c = client(**settings)
        c.cookies.set(language.COOKIE, lang)
        return getattr(c, method)(path)
    assert said(ask("/nothing")) == strings.t("error_not_found", lang)
    assert said(ask("/", "post")) == strings.t("error_method", lang)
    assert said(ask("/?x=" + "a" * 600)) == strings.t("error_bad_request", lang)
    assert said(ask("/?token=wrong", view_token=TOKEN)) == strings.t("error_forbidden", lang)
    api = ask("/api/board", view_token=TOKEN)
    assert api.headers["content-type"].startswith("text/plain") and api.text == strings.t("error_unauthorized", lang)
    limited = client(rate_per_minute=10)
    limited.cookies.set(language.COOKIE, lang)
    assert said([limited.get("/") for _ in range(11)][-1]) == strings.t("error_rate_limited", lang)


def test_no_hebrew_text_has_a_latin_word_but_for_these():
    """A new text with the name of a key in it was seen only by the browser tests, half an hour later (2026-12-31). A word that belongs in one is named here, with its text."""
    allowed = {"problem_not_json": {"JSON"}, "problem_not_object": {"JSON"}, "problem_parallel_off": {"PARALLEL", "WORK"}}
    found = {key: latin for key, text in strings.STRINGS["he"].items() if (latin := latin_words(re.sub(r"\{\w+\}", " ", text)))}
    assert found == allowed


def test_the_names_of_keys_count_only_whole():
    assert latin_words("Page Down ו־Page Up, Enter, Alt+A") == set()
    assert latin_words("Page, Down Page, Up, PageUp, Shifts") == {"Page", "Down", "Up", "PageUp", "Shifts"}


# --- the board's data -----------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("path", ["/", "/office"])
def test_the_demo_is_all_in_one_language(lang, path):
    text = client().get(f"{path}?lang={lang}").text
    text = re.sub(r'<nav class="lang".*?</nav>', "", text, flags=re.S)                    # the names of the languages
    text = re.sub(r' data-search="[^"]*"', "", text)       # what the search knows, in every language on purpose; nothing of it is shown as it stands
    if lang == "en":
        assert not HEBREW.search(text)
    else:
        shown = re.sub(r"<[^>]*>", " ", text)
        assert latin_words(shown) == set()


def test_the_sample_board_is_the_same_board_in_both_languages():
    boards = [client().get(f"/api/board?lang={lang}").json() for lang in LANGS]
    words = {"role", "dept", "doing", "title", "lessons", "owner_name", "reviewer_name"}
    for kind in ("agents", "tasks"):
        plain = [[{k: v for k, v in item.items() if k not in words | {"updated", "deadline", "started", "finished"}} for item in b[kind]] for b in boards]
        assert plain[0] == plain[1] and len(plain[0]) == (DEMO_AGENTS if kind == "agents" else DEMO_TASKS)
        assert [len(item.get("lessons") or []) for item in boards[0][kind]] == [len(item.get("lessons") or []) for item in boards[1][kind]]
    assert boards[0]["problems"] == boards[1]["problems"] == []


@pytest.mark.parametrize("lang", LANGS)
def test_what_is_written_on_a_real_board_is_shown_as_written(lang):
    drive = FakeDrive(agents=[agent_file(name="dev", role="מפתחת", doing="כותבת קוד"), agent_file(name="two", role="Reviewer", doing="Reading"),
                              {"name": "bad", "description": "not json"}],
                      tasks=[task_file(name="T-001 טופס ההזמנה")])
    c = make_client(live_settings(default_lang="en"), drive)
    text = c.get(f"/?lang={lang}").text
    for word in ("מפתחת", "כותבת קוד", "Reviewer", "Reading", "טופס ההזמנה"):
        assert word in text
    api = c.get(f"/api/board?lang={lang}").json()
    assert {a["id"]: a["role"] for a in api["agents"]} == {"dev": "מפתחת", "two": "Reviewer", "bad": None}
    assert [p["message"] for p in api["problems"]] == [strings.t("problem_not_json", lang)]


def test_the_data_follows_the_page_that_asks_for_it():
    c = client()
    c.cookies.set(language.COOKIE, "he")                 # the choice was changed in another tab
    assert not HEBREW.search(json.dumps(c.get("/api/board?lang=en").json(), ensure_ascii=False))      # this tab's page is still English
    assert HEBREW.search(json.dumps(c.get("/api/board").json(), ensure_ascii=False))


@pytest.mark.parametrize("lang, short, full", [("en", "28 Dec 23:00", "28 Dec 2026 23:00"), ("he", "28.12 23:00", "28.12.2026 23:00")])
def test_a_date_is_written_the_way_the_language_writes_it(lang, short, full):
    drive = FakeDrive(agents=[], tasks=[task_file(deadline="2026-12-28T23:00:00+02:00")])
    page = Page(make_client(live_settings(default_lang=lang), drive).get("/").text)
    time = [t for t in page.find("time") if t["attrs"].get("datetime", "").startswith("2026-12-28T23")][0]
    assert time["text"] == short and time["attrs"]["title"] == full and time["attrs"]["dir"] == "ltr"


@pytest.mark.parametrize("now, then, english, hebrew", [
    ("2030-12-31T12:00", "2031-01-01T09:30", "1 Jan 09:30", "01.01 09:30"),                    # another year, tomorrow: nobody asks which
    ("2031-01-01T12:00", "2030-12-31T09:30", "31 Dec 09:30", "31.12 09:30"),                   # and yesterday
    ("2030-12-31T12:00", "2031-07-02T13:00", "2 Jul 13:00", "02.07 13:00"),                    # exactly 183 days (an hour later by the clock: summer time)
    ("2030-12-31T12:00", "2031-07-02T13:01", "2 Jul 2031 13:01", "02.07.2031 13:01"),          # a minute more
    ("2031-01-01T12:00", "2030-07-02T12:59", "2 Jul 2030 12:59", "02.07.2030 12:59"),          # and as far back
    ("2030-01-02T12:00", "2030-12-30T09:30", "30 Dec 09:30", "30.12 09:30"),                   # further away, but in the same year
    ("2030-12-31T12:00", "2030-12-31T23:59", "23:59", "23:59")])
def test_a_date_says_its_year_only_in_another_one_and_more_than_half_a_year_away(now, then, english, hebrew):
    """The rule of app/view.py, without a browser. What the two scripts make of it: tests/test_new_look_review_browser.py."""
    at = lambda text: datetime.fromisoformat(text).replace(tzinfo=timezone(timedelta(hours=3 if "-07-" in text else 2)))       # Israel's own time
    said = {lang: view.clock(strings.STRINGS[lang], at(then), at(now)) for lang in ("en", "he")}
    assert said == {"en": english, "he": hebrew}


def test_the_three_clocks_have_the_same_number():
    assert f"only when it is more than {view.YEAR_AWAY} days away." in (ROOT / "docs" / "office-spec.md").read_text(encoding="utf-8")
    for script in ("board.js", "office.js"):
        assert re.findall(r"YEAR_AWAY = (\d+) \* 86400000;", (APP / "static" / script).read_text(encoding="utf-8")) == [str(view.YEAR_AWAY)], script
