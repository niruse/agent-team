"""Names of people and departments follow the page's language, whatever language the board file is in.

The operator, right after a release (2026-12-29): on the real board every name stayed in Hebrew on the English
page. The languages had been checked on the demo only, whose names exist in both. The browser part is in
tests/test_names_browser.py.
"""
import json
import re

import pytest

from app import strings, team
from tests.conftest import FakeDrive, agent_file, live_settings, task_file
from tests.test_app import make_client
from tests.test_page import Page

HEBREW, LATIN = re.compile("[\u0590-\u05ff]"), re.compile("[A-Za-z]")
FOREIGN = {"en": HEBREW, "he": LATIN}        # letters that no name may have on a page in this language


def written_in(lang: str) -> dict:
    """A board of the whole team, short ids too, whose files were written in one language only."""
    column, states = team.LANGS.index(lang), ("working", "idle", "meeting", "blocked")
    agents = [agent_file(name=who, role=name[column], dept=team.DEPARTMENTS[dept][column], state=states[n % 4], task=None, doing="",
                         lessons=[]) for n, (who, (dept, name)) in enumerate(team.KNOWN.items())]
    title = {"he": "T-501 טופס הזמנה", "en": "T-501 Order form"}[lang]
    return {"agents": agents, "tasks": [task_file(name=title, owner="developer", reviewer="qa-tester", doing={"he": "כותבת", "en": "Writing"}[lang])]}


def seen(board: dict, lang: str) -> tuple[dict, Page]:
    client = make_client(live_settings(), FakeDrive(**board))
    return client.get(f"/api/board?lang={lang}").json(), Page(client.get(f"/?lang={lang}").text)


OPENED = [("he", "en"), ("en", "he"), ("en", "en"), ("he", "he")]


@pytest.mark.parametrize("written, opened", OPENED)
def test_every_name_is_in_the_language_of_the_page(written, opened):
    api, page = seen(written_in(written), opened)
    assert len(api["agents"]) == len(team.KNOWN)
    column = team.LANGS.index(opened)
    for agent in api["agents"]:
        dept, name = team.KNOWN[agent["id"]]
        assert (agent["role"], agent["dept"]) == (name[column], team.DEPARTMENTS[dept][column])
        assert "names" not in agent and agent["faults"] == (["state"] if agent["computer"] == "off" else [])       # (a file that says "working" for a role that is not enabled)
    shown = [e["text"] for tag, cls in (("h3", "card__title"), ("span", "meta__dept"), ("div", "fact--owner"), ("div", "fact--reviewer"))
             for e in page.find(tag, cls=cls) if e["text"] and "T-501" not in e["text"]]
    assert len(shown) >= 2 * len(team.KNOWN) + 2
    assert [text for text in shown if FOREIGN[opened].search(text)] == []


def test_order_and_groups_are_the_same_in_every_language_whatever_the_board_was_written_in():
    boards = [seen(written_in(written), opened) for written, opened in OPENED]
    for field in ("id", "dept_key"):
        assert len({json.dumps([a[field] for a in api["agents"]]) for api, _ in boards}) == 1, field
    assert len({json.dumps([e["attrs"]["data-id"] for e in page.find("li", cls="agent")]) for _, page in boards}) == 1


def test_an_id_the_table_does_not_know_uses_the_files_own_names_and_then_what_is_written():
    own = dict(role="גנן", dept="חצר", role_en="Gardener", dept_en="Yard")
    files = [agent_file(name="gardener", **own), agent_file(name="painter", role="צבע", dept="בנייה"), agent_file(name="plain", role="Runner", dept="Track")]
    for lang, wanted in {"en": [("Gardener", "Yard"), ("צבע", "Development"), ("Runner", "Track")], "he": [("גנן", "חצר"), ("צבע", "פיתוח"), ("Runner", "Track")]}.items():
        api, page = seen({"agents": files, "tasks": []}, lang)
        assert [(a["role"], a["dept"]) for a in api["agents"]] == wanted         # a department the table knows is translated for anybody
        assert [a["dept_key"] for a in api["agents"]] == ["99 חצר", "02 build", "99 Track"]
        marked = {e["text"]: e["attrs"].get("lang") for e in page.find("bdi") if e["text"]}
        assert marked["צבע"] == ("he" if lang == "en" else None) and marked["Runner"] == ("en" if lang == "he" else None)


def test_the_boards_own_words_win_when_they_are_in_the_visitors_language():
    files = [agent_file(name="manager", role="המנהלת הראשית", dept="הנהלה ומוצר"), agent_file(name="ui-ux-designer", role="UI מעצבת", dept="בנייה"),
             agent_file(name="qa-tester", role="Head of quality", dept="Quality"), agent_file(name="sales", role=None, dept=None),
             agent_file(name="devops", role="תפעול", dept="תשתיות", role_en="Release captain")]
    wanted = {"he": {"manager": ("המנהלת הראשית", "הנהלה ומוצר"), "ui-ux-designer": ("UI מעצבת", "פיתוח"), "qa-tester": ("בדיקות איכות", "ביקורת"), "sales": ("מכירות", "עסקים"), "devops": ("תפעול", "תשתיות")},
              "en": {"manager": ("VP", "Management"), "ui-ux-designer": ("UI/UX designer", "Development"), "qa-tester": ("Head of quality", "Quality"), "sales": ("Sales", "Business"), "devops": ("Release captain", "Infrastructure")}}
    keys = []
    for lang, names in wanted.items():
        api, _ = seen({"agents": files, "tasks": []}, lang)
        assert {a["id"]: (a["role"], a["dept"]) for a in api["agents"]} == names
        keys.append([a["dept_key"] for a in api["agents"]])
    assert keys[0] == keys[1]                                     # the same groups, whatever the words


def test_what_people_wrote_stays_and_is_marked_with_its_own_language():
    _, page = seen(written_in("he"), "en")
    title = page.one("span", cls="title__text")
    assert title["text"] == "טופס הזמנה" and title["attrs"]["lang"] == "he" and title["attrs"]["dir"] == "rtl"
    assert [e["attrs"].get("lang") for e in page.find("bdi") if e["text"] == "כותבת"] == ["he"]
    _, same = seen(written_in("he"), "he")
    assert "lang" not in same.one("span", cls="title__text")["attrs"]


def test_a_bad_extra_name_is_named_and_harms_nothing():
    api, _ = seen({"agents": [agent_file(name="gardener", role="גנן", dept="חצר", role_en=7)], "tasks": []}, "en")
    assert api["agents"][0]["role"] == "גנן" and api["agents"][0]["faults"] == ["role_en"]
    assert all(f"field_{field}" in strings.STRINGS["en"] for field in ("role_en", "role_he", "dept_en", "dept_he"))


def test_the_language_of_a_text_is_told_by_most_of_its_letters():
    """The accessibility review: "QA של הטופס" was marked as English, because its first letter is."""
    he, en = {"dir": "rtl"}, {"dir": "ltr"}
    assert strings.said("QA של הטופס החדש", "en") == {**he, "lang": "he"} and strings.said("QA של הטופס החדש", "he") == he
    assert strings.said("The טופס form", "he") == {**en, "lang": "en"} and strings.said("The טופס form", "en") == en
    assert strings.said("שלום", "he") == he and strings.said("12:30", "en") == {"dir": "auto"} == strings.said(None, "en")


MIXED = "PayPal נבדק, עכשיו בודקים את Bit (שלב 2)."


@pytest.mark.parametrize("lang", ["he", "en"])
def test_a_mixed_text_is_laid_out_by_most_of_its_letters_too(lang):
    """The translator on 926351b: the text was marked as Hebrew and laid out as English, because it begins with "PayPal"."""
    board = {"agents": [agent_file(name="gardener", role=MIXED[:40], doing=MIXED)], "tasks": [task_file(name="T-900 " + MIXED, doing=MIXED)]}
    _, page = seen(board, lang)
    held = [e["attrs"] for e in [*page.find("bdi"), *page.find("span", cls="title__text")] if e["text"].startswith("PayPal")]
    assert len(held) >= 4 and all(a.get("dir") == "rtl" and a.get("lang") == ("he" if lang == "en" else None) for a in held)


@pytest.mark.parametrize("lang, owner, reviewer", [("en", "Tester", "Documentation writer"), ("he", "בדיקות", "כתיבת תיעוד")])
def test_a_tasks_people_have_names_also_without_an_agent_file(lang, owner, reviewer):
    """The translator's review of cb87af0: the raw id was shown when the owner had no agent file."""
    tasks = [task_file(name="T-501 משימה", owner="tester", reviewer="documentation-writer"), task_file(name="T-502 משימה", owner="developer", reviewer="somebody-else")]
    board = {"agents": [agent_file(name="developer", role={"en": "Our Dana", "he": "דנה שלנו"}[lang])], "tasks": tasks}
    api, page = seen(board, lang)
    assert [(t["owner_name"], t["reviewer_name"]) for t in api["tasks"]] == [(owner, reviewer), ({"en": "Our Dana", "he": "דנה שלנו"}[lang], "somebody-else")]
    assert [t["owner"] for t in api["tasks"]] == ["tester", "developer"]                  # the ids stay what they are
    shown = {(e["text"]) for cls in ("fact--owner", "fact--reviewer") for e in page.find("div", cls=cls)}
    assert not any("tester" in text or "documentation-writer" in text for text in shown)
    assert any(owner in text for text in shown) and any(reviewer in text for text in shown)


# --- the rest of the translator's review for this release, and the department's new name -----------------

@pytest.mark.parametrize("lang, name", [("en", "QA tester"), ("he", "בדיקות איכות")])
def test_an_unreadable_file_of_a_known_role_is_still_called_by_name(lang, name):
    broken = [{"name": "qa-tester", "description": "not json"}, {"name": "stranger", "description": "not json"}]
    api, page = seen({"agents": broken, "tasks": []}, lang)
    assert [(a["role"], a["dept"], a["dept_key"], a["invalid"]) for a in api["agents"]] == [(name, None, "", True), (None, None, "", True)]
    assert [e["text"] for e in page.find("h3", cls="card__title")] == [name, "stranger"]
    assert [e["text"] for e in page.shown("span", cls="badge--state")] == [strings.t("chip_invalid", lang)] * 2


@pytest.mark.parametrize("lang, wanted", [("en", "Updated at an unknown time"), ("he", "זמן העדכון לא ידוע")])
def test_the_header_before_anything_was_read_is_one_whole_sentence(lang, wanted):
    from app.sources import SourceError
    source = FakeDrive(agents=[], tasks=[])
    source.error = SourceError("down", 503)
    page = Page(make_client(live_settings(), source).get(f"/?lang={lang}").text)
    assert page.one("span", id="updated")["text"].strip() == wanted


OLD_AND_NEW = ["בנייה", "פיתוח", "Build", "Development", "BUILD"]


@pytest.mark.parametrize("lang, wanted", [("en", "Development"), ("he", "פיתוח")])
def test_a_department_that_was_renamed_is_one_department_whatever_the_files_say(lang, wanted):
    """Boards are not changed on the day of a release: "Build" and "בנייה" stand with "Development" and "פיתוח"."""
    files = [agent_file(name=f"p{n}", role="x", dept=dept) for n, dept in enumerate(OLD_AND_NEW)]
    files += [agent_file(name="backend-developer", dept="בנייה"), agent_file(name="ui-ux-designer", dept="פיתוח"), agent_file(name="stranger", role="x", dept=None, dept_he="בנייה", dept_en="Build")]
    api, _ = seen({"agents": files, "tasks": []}, lang)
    assert {(a["dept"], a["dept_key"]) for a in api["agents"]} == {(wanted, "02 build")}
