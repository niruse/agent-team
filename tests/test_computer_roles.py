"""Rule 21: a role that needs somebody's own computer says so in its file and stands in the README's table."""
import logging
import re
from pathlib import Path

import pytest

from app import strings, team
from app.config import load_settings
from tests.conftest import FakeDrive, agent_file, live_settings
from tests.test_app import make_client
from tests.test_page import Page

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
LINE = re.compile(r"^- \*\*Needs a computer:\*\* (yes|for part of the work): (.+)\. \*\*Without it:\*\* (.+)\.$", re.MULTILINE)


def in_the_role_files() -> dict[str, tuple[str, str, str]]:
    found = {}
    for path in (ROOT / "team" / "roles").glob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert text.count("Needs a computer:") == len(LINE.findall(text)) <= 1, f"{path.name}: the line is not in its form"
        if match := LINE.search(text):
            found[path.stem] = match.groups()
    return found


def in_the_readme() -> dict[str, tuple[str, str, str]]:
    section = README.split("### Roles that need your computer\n")[1].split("\n### ")[0]
    rows = re.findall(r"^\| `([a-z-]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", section, flags=re.MULTILINE)
    assert len(rows) == len({row[0] for row in rows}) == section.count("\n| `"), "a role is listed twice, or a row is not in its form"
    return {role: (how.strip("*").lower(), need, without) for role, how, need, without in rows}


def test_the_readme_and_the_role_files_name_the_same_roles_in_the_same_words():
    files, readme = in_the_role_files(), in_the_readme()
    assert files and set(files) == set(readme), "a role that needs a computer is missing from the README, or the other way round"
    same = lambda row: tuple(text[0].lower() + text[1:] for text in row)
    assert {role: same(row) for role, row in files.items()} == {role: same(row) for role, row in readme.items()}


def test_the_setting_is_documented_and_empty_by_default():
    assert re.search(r"^\| `COMPUTER_ROLES` \| empty \|", README, flags=re.MULTILINE)
    assert "`COMPUTER_ROLES`" in README.split("## Deploy\n")[1].split("\n## ")[0]


def test_a_role_that_checks_every_version_never_needs_a_computer_for_all_its_work():
    """It would be off by default, and no version could ship."""
    from tools.release_check import VERSION
    assert {role for role, (how, *_) in in_the_role_files().items() if how == "yes"}.isdisjoint(VERSION)


def test_the_table_of_the_code_is_the_one_in_the_readme():
    assert team.COMPUTER == {role: {"yes": "all"}.get(how, "part") for role, (how, *_) in in_the_readme().items()}


PEOPLE = [agent_file(name="video-maker", role="Video", state="working", doing="A film", task=None), agent_file(name="mobile-tester", role="Mobile", state="working", doing="A check"),
          agent_file(name="developer", role="Developer", state="working", doing="Code")]


def shown(lang: str, roles: str) -> tuple[dict, dict]:
    client = make_client(live_settings(computer_roles=load_settings({"COMPUTER_ROLES": roles}).computer_roles), FakeDrive(agents=PEOPLE, tasks=[]))
    api = {a["id"]: a for a in client.get(f"/api/board?lang={lang}").json()["agents"]}
    page = Page(client.get(f"/?lang={lang}").text)
    marks = [e["text"] for e in page.find("span", cls="meta__computer")]
    return api, dict(zip([e["attrs"]["data-id"] for e in page.find("li", cls="agent")], marks))


@pytest.mark.parametrize("lang", sorted(strings.STRINGS))
def test_empty_a_role_that_needs_a_computer_is_off_and_the_board_says_why(lang):
    api, marks = shown(lang, "")
    assert (api["video-maker"]["state"], api["video-maker"]["computer"]) == ("off", "off")       # its board file says "working"
    assert marks == {"video-maker": strings.t("computer_off", lang), "mobile-tester": "", "developer": ""}
    assert (api["mobile-tester"]["state"], api["mobile-tester"]["computer"]) == ("working", "")      # only a part of its work waits
    assert "computer" in api["developer"] and api["developer"]["computer"] == ""


@pytest.mark.parametrize("lang", sorted(strings.STRINGS))
@pytest.mark.parametrize("state, wrong", [("working", True), ("meeting", True), ("blocked", True), ("idle", False), ("off", False)])
def test_a_role_that_is_off_while_its_file_says_it_works_is_shown_as_a_problem(lang, state, wrong):
    """The board said "Off" and nothing else, so that somebody really at work was hidden without a word (security review, E2)."""
    people = [agent_file(name="video-maker", role="Video", state=state, doing="A film", task=None)]
    for roles, expected in (("", wrong), ("video-maker", False)):
        client = make_client(live_settings(computer_roles=load_settings({"COMPUTER_ROLES": roles}).computer_roles), FakeDrive(agents=people, tasks=[]))
        board = client.get(f"/api/board?lang={lang}").json()
        said = [(p["id"], p["field"], p["message"]) for p in board["problems"]]
        assert said == ([("video-maker", "state", strings.t("problem_computer_off", lang))] if expected else []), (state, roles)
        assert board["agents"][0]["state"] == ("off" if not roles else state) and board["agents"][0]["faults"] == (["state"] if expected else [])
        page = Page(client.get(f"/?lang={lang}").text)
        assert ("hidden" not in page.one("p", **{"data-banner": "faults"})["attrs"]) is expected


@pytest.mark.parametrize("lang", sorted(strings.STRINGS))
def test_listed_roles_work_and_have_a_small_mark(lang):
    api, marks = shown(lang, " Video-Maker, mobile-tester,,video-maker ")
    assert {role: (a["state"], a["computer"]) for role, a in api.items()} == {"video-maker": ("working", "on"), "mobile-tester": ("working", "on"), "developer": ("working", "")}
    assert marks == {"video-maker": strings.t("computer_on", lang), "mobile-tester": strings.t("computer_on", lang), "developer": ""}


def test_an_unknown_name_is_an_error_in_the_log_and_the_others_count(caplog):
    with caplog.at_level(logging.INFO):
        settings = load_settings({"COMPUTER_ROLES": "video-maker,vidoe-maker,developer"})
    assert settings.computer_roles == ("video-maker",)
    said = [r for r in caplog.records if "COMPUTER_ROLES" in r.getMessage()]
    assert len(said) == 1 and said[0].levelno == logging.ERROR and "2 name(s)" in said[0].getMessage() and "mobile-tester" in said[0].getMessage()
    assert "vidoe" not in caplog.text                       # what is typed into a setting is never written to the log


def test_the_private_service_has_the_setting_and_it_is_empty():
    demo, private = (ROOT / "render.yaml").read_text(encoding="utf-8").split("  # 2. ")
    assert "COMPUTER_ROLES" not in demo and re.search(r'- key: COMPUTER_ROLES\n\s+value: ""', private)
