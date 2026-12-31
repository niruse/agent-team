"""The search for people: the rule (tests/search_cases.json, asked of app/search.py and of static/search.js) and the page without script."""
import json
import logging
import os
import re
import shutil
import subprocess
from html import unescape
from pathlib import Path

import pytest

from app import search, security, strings, team
from app.config import Settings, load_settings
from tests.conftest import FakeDrive, agent_file, live_settings, make_client, task_file

ROOT = Path(__file__).parent.parent
TABLE = json.loads((ROOT / "tests" / "search_cases.json").read_text(encoding="utf-8"))
CASES = TABLE["cases"]
ODD = ["\u05e1\u05de\u05e0\u05db\u05f4\u05dc", "\u05d1\u05bc\u05b0\u05d3\u05b4\u05d9\u05e7\u05d4\u05be\u05d8\u05d5\u05d1\u05d4", "\ufb2a\ufb4b", "Caf\u00e9 \u0130stanbul \u00dfa", "\u03a3\u0391\u03a3 \u03c3\u03b1\u03c2", "\u2460 \u00bd \u2167 \u0663",
       "UI/UX_x-y.z", "\U0001f600a\U0001f600", "\U00010400b", "\u05de\u05dd \u05df\u05e5", "\u4e2d\u6587 \u0e01\u0e33", "a\u200fb\u00a0c\u0000d"]


def seen(found: list | None) -> tuple | None:
    """Who, in order, and what each was found by."""
    if found is None:
        return None
    names = [TABLE["agents"][one["at"]]["id"] for one in found]
    return names, {name: [by["text"] for by in one["by"]] for name, one in zip(names, found)}


def agrees(case: dict, found: list | None) -> None:
    got = seen(found)
    assert (got and got[0]) == case["found"] if case["found"] is not None else got is None, (case["why"], case["q"], got)
    for name, by in case.get("by", {}).items():
        assert got[1][name] == by, (case["why"], case["q"])


@pytest.mark.parametrize("case", CASES, ids=[case["why"] for case in CASES])
def test_the_rule_on_the_server(case):
    agrees(case, search.find(case["q"], TABLE["agents"], TABLE["tasks"]))


SCRIPT = """const fs = require('fs'); global.window = {}; require(process.argv[1]);
const [table, known, odd] = JSON.parse(fs.readFileSync(0, 'utf8')), s = window.peopleSearch;
console.log(JSON.stringify([table.cases.map((c) => s.find(c.q, table.agents, table.tasks, known)), odd.map(s.words), s.MAX_LENGTH]));"""


def test_the_rule_in_the_script_is_the_same():
    if not shutil.which("node"):
        assert os.environ.get("REQUIRE_BROWSER_TESTS") != "1", "node is missing"
        pytest.skip("needs node")
    done = subprocess.run(["node", "-e", SCRIPT, str(ROOT / "app/static/search.js")], input=json.dumps([TABLE, search.tables(), ODD]), capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    found, words, most = json.loads(done.stdout)
    for case, one in zip(CASES, found, strict=True):
        agrees(case, one)
        assert one == search.find(case["q"], TABLE["agents"], TABLE["tasks"]), case["why"]
    assert words == [search.words(text) for text in ODD] and most == search.MAX_LENGTH


def test_every_role_is_found_first_by_its_name_and_by_every_word_of_its_own():
    agents = [{"id": role, "role": names[0], "dept": None, "dept_key": f"00 {dept}", "state": "idle"} for role, (dept, names) in team.ROLES.items()]
    known = search.tables()
    for at, agent in enumerate(agents):
        for name in team.ROLES[agent["id"]][1]:
            assert at in [one["at"] for one in search.find(name, agents, [], known) if not one["by"]], name
        for word in known["roles"][agent["id"]]["words"]:
            assert at in [one["at"] for one in search.find(word, agents, [], known)], (agent["id"], word)


# ---- the page as the server sends it ---------------------------------------------------------------------------
def people(html: str) -> list[tuple[str, str]]:
    """(id, what they were found by) of the cards that are shown."""
    cards = re.findall(r'<li class="card agent" data-id="([^"]+)"([^>]*)>(.*?)</li>\n', html, flags=re.DOTALL)
    out = []
    for name, rest, inside in cards:
        line = re.search(r'<p class="card__found"( hidden)?>(.*?)</p>', inside)
        if " hidden" not in rest:
            out.append((name, unescape(re.sub(r"<[^>]+>", "", line[2])) if line and not line[1] else ""))
    return out


def shown(html: str, name: str) -> str | None:
    found = re.search(rf'<(\w+)[^>]* id="{name}"([^>]*)>(.*?)</\1>', html, flags=re.DOTALL)
    return None if not found or " hidden" in found[2] else found[3]


@pytest.mark.parametrize("lang, q, by, count", [("en", "firewall", "Found by: firewall", "1 found"), ("he", "firewall", "נמצא לפי: firewall", "נמצא אחד"), ("en", "חומת אש", "Found by: חומת אש", "1 found")])
def test_without_script_the_address_filters(lang, q, by, count):
    html = make_client(Settings(default_lang=lang)).get("/", params={"q": q}).text
    assert people(html) == [("network-specialist", by)] and shown(html, "search-count") == count
    assert shown(html, "search-try") is None and shown(html, "idle-more") is None
    assert f'href="/" >{strings.t("search_all", lang)}' in html.replace('"/">', '"/" >')


def test_nothing_found_says_what_to_try_and_the_whole_list_is_one_press_away():
    client = make_client(Settings(default_lang="en"))
    html = client.get("/?q=zebra&lang=he").text
    assert people(html) == [] and shown(html, "search-count") == "לא נמצא דבר" and shown(html, "search-try") == strings.t("search_try", "he")
    assert 'id="search-all" href="/?lang=he">' in html


@pytest.mark.parametrize("path", ["/", "/?q=", "/?q=%20%22"])
def test_without_a_word_the_page_is_the_whole_list_and_shows_no_field_that_would_do_nothing(path):
    html = make_client(Settings(default_lang="en")).get(path).text
    assert "<form" not in html and re.search(r'<div class="search" id="search"[^>]* hidden>', html) and re.search(r'id="search-box" hidden>', html)
    assert len(people(html)) > 20 and all(not by for _, by in people(html)) and shown(html, "idle-more")


def test_what_is_asked_is_only_text():
    html = make_client(Settings(default_lang="en")).get("/", params={"q": '"><script>alert(1)</script>'}).text
    assert "<script>alert" not in html and 'value="&#34;&gt;&lt;script&gt;alert(1)&lt;/script&gt;"' in html
    assert search.asked("a\u0000\n b\u202e " + "x" * 90) == ("a b " + "x" * 90)[:search.MAX_LENGTH]


def test_the_longest_search_fits_an_address_and_a_longer_address_is_refused():
    from urllib.parse import urlencode
    client = make_client(Settings(default_lang="en"))
    longest = urlencode({"lang": "he", "q": "ש" * search.MAX_LENGTH})
    assert len(longest) <= security.MAX_QUERY and client.get("/?" + longest).status_code == 200
    assert client.get("/?" + urlencode({"q": "ש" * 90})).status_code == 400


WORST = ["\ufdfa" * search.MAX_LENGTH, "\ufdfa " * 25, "aa bb cc dd ee ff gg hh ii jj kk ll mm nn oo pp q", "z " * 25, "\u3316" * search.MAX_LENGTH]       # U+FDFA unfolds into four words, U+3316 into six letters


@pytest.mark.parametrize("q", WORST, ids=ascii)
def test_no_search_compares_more_than_eight_words_with_everybody(monkeypatch, q):
    """One short address asked for 151 words in every text of the board (the penetration tester, 2026-12-31). Counted, not timed."""
    asked, real = [], search._place
    monkeypatch.setattr(search, "_place", lambda word, texts, how: asked.append(word) or real(word, texts, how))
    search.find(q, TABLE["agents"], TABLE["tasks"])
    assert 0 < len(asked) <= search.MAX_WORDS * len(TABLE["agents"]) * len(search.ROUNDS) and max(map(len, asked)) <= search.MAX_LENGTH


def test_the_script_has_the_same_limit():
    if not shutil.which("node"):
        assert os.environ.get("REQUIRE_BROWSER_TESTS") != "1", "node is missing"
        pytest.skip("needs node")
    count = """const fs = require('fs'); global.window = {}; require(process.argv[1]); const [table, known, asked] = JSON.parse(fs.readFileSync(0, 'utf8')), real = String.prototype.indexOf;
let n = 0; String.prototype.indexOf = function (...all) { n += 1; return real.apply(this, all); };
console.log(JSON.stringify([window.peopleSearch.MAX_WORDS, ...asked.map((q) => { n = 0; window.peopleSearch.find(q, table.agents, table.tasks, known); return n; })]));"""
    done = subprocess.run(["node", "-e", count, str(ROOT / "app/static/search.js")], input=json.dumps([TABLE, search.tables(), ["zqxjk", *WORST]]), capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    most, one, *worst = json.loads(done.stdout)
    assert most == search.MAX_WORDS and one > 0 and max(worst) <= most * one


def test_the_office_does_not_search_for_nothing(monkeypatch):
    asked = []
    monkeypatch.setattr(search, "find", lambda *all_, **more: asked.append(all_))
    client = make_client(Settings(default_lang="en"))
    assert client.get("/office?q=backup").status_code == 200 and asked == []
    assert client.get("/?q=backup").status_code == 200 and len(asked) == 1


def test_a_search_counts_for_the_rate_limit_and_is_not_logged(caplog):
    client = make_client(Settings(default_lang="en", rate_per_minute=10))
    with caplog.at_level(logging.DEBUG):
        answers = [client.get("/?q=secretword").status_code for _ in range(12)]
    assert answers == [200] * 10 + [429] * 2
    assert not [one for one in caplog.records if one.name.startswith("agent_team") and "secretword" in one.getMessage()]


def test_a_real_board_in_one_language_is_found_in_its_own_words():
    drive = FakeDrive(agents=[agent_file(name="developer"), agent_file(name="baker", role="אופה", role_en="Baker", dept="חצר", dept_en="Yard", task=None)], tasks=[task_file()])
    client = make_client(live_settings(default_lang="en"), drive)
    assert people(client.get("/", params={"q": "אופה"}).text) == [("baker", "")]
    assert people(client.get("/", params={"q": "חצר"}).text) == [("baker", "Found by: חצר")]
    assert people(client.get("/", params={"q": "שרת T-002"}).text)[0][0] == "developer"
    assert people(client.get("/", params={"q": "כותב קוד"}).text)[0] == ("developer", "Found by: what they are doing now, קוד")
    agents = {agent["id"]: agent for agent in client.get("/api/board").json()["agents"]}
    assert agents["baker"]["also"] == {"role": ["אופה"], "dept": ["חצר"]}


@pytest.mark.parametrize("off", [{"feature_search": False}, {"feature_agents": False}])
def test_switched_off_nothing_of_it_is_left(off):
    client = make_client(Settings(default_lang="en", **off))
    html, data = client.get("/?q=firewall").text, client.get("/api/board").json()
    assert "search.js" not in html and "data-search" not in html and 'id="search"' not in html and "card__found" not in html
    assert data["features"]["search"] is False and not any("also" in agent for agent in data["agents"])
    assert off.get("feature_agents") is False or len(people(html)) > 20


def test_the_switch_is_read():
    assert load_settings({}).feature_search is True and load_settings({"FEATURE_SEARCH": "off"}).feature_search is False


# ---- what people really type (tests/search_words.json) ---------------------------------------------------------------
TYPED = json.loads((ROOT / "tests" / "search_words.json").read_text(encoding="utf-8"))
AT_LEAST = 0.98       # of all the words find somebody. This number only ever goes up.


def test_what_people_type_finds_somebody_and_the_right_one_first():
    known, nobody, wrong = search.tables(), [], []
    for column, lang in enumerate(team.LANGS):
        agents = [{"id": role, "role": names[column], "dept": team.DEPARTMENTS[dept][column], "dept_key": f"00 {dept}", "state": "idle"} for role, (dept, names) in sorted(team.ROLES.items())]
        for word in TYPED[lang]:
            found = search.find(word, agents, [], known)
            nobody += [] if found else [word]
            wrong += [(word, lang)] if word in TYPED["first"] and (not found or agents[found[0]["at"]]["id"] != TYPED["first"][word]) else []
    many = sum(len(TYPED[lang]) for lang in team.LANGS)
    assert many >= 413 and len(nobody) <= many * (1 - AT_LEAST), nobody
    assert wrong == [] and len(TYPED["first"]) >= 100 and set(TYPED["first"]) <= {*TYPED["he"], *TYPED["en"]}
