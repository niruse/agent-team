"""PARALLEL_WORK switches the coordinator of parallel work on and off. The board shows it, and the documents say the same everywhere."""
import logging
import re
from pathlib import Path

import pytest

from app import strings, team
from app.config import load_settings
from tests.conftest import FakeDrive, agent_file, live_settings
from tests.test_app import make_client
from tests.test_page import Page
from tests.test_permissions import in_the_readme

ROOT = Path(__file__).parent.parent
ROLE = "parallel-coordinator"
LANGS = sorted(strings.STRINGS)


def text(name: str) -> str:
    return " ".join((ROOT / name).read_text(encoding="utf-8").split())


def shown(lang: str, value: str | None, state: str = "working") -> tuple[dict, Page]:
    env = {} if value is None else {"PARALLEL_WORK": value}
    people = [agent_file(name=ROLE, role="Coordinator", state=state, doing="A plan", task=None), agent_file(name="developer", role="Developer", state="working", doing="Code")]
    client = make_client(live_settings(parallel_work=load_settings(env).parallel_work), FakeDrive(agents=people, tasks=[]))
    return client.get(f"/api/board?lang={lang}").json(), Page(client.get(f"/?lang={lang}").text)


@pytest.mark.parametrize("lang", LANGS)
def test_on_the_board_file_counts(lang):
    board, page = shown(lang, "on")
    assert {a["id"]: a["state"] for a in board["agents"]} == {ROLE: "working", "developer": "working"} and board["problems"] == []
    assert "hidden" in page.one("p", **{"data-banner": "faults"})["attrs"]


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("value", [None, "", "off", "sometimes"])
def test_off_or_unknown_the_role_is_off_and_a_file_that_says_otherwise_is_a_problem(lang, value):
    board, page = shown(lang, value)
    assert {a["id"]: a["state"] for a in board["agents"]} == {ROLE: "off", "developer": "working"}
    assert [(p["id"], p["field"], p["message"]) for p in board["problems"]] == [(ROLE, "state", strings.t("problem_parallel_off", lang))]
    assert "hidden" not in page.one("p", **{"data-banner": "faults"})["attrs"]
    card = next(e for e in page.find("li", cls="agent") if e["attrs"]["data-id"] == ROLE)
    assert strings.t("state_off", lang) in card["text"]


@pytest.mark.parametrize("state", ["idle", "off"])
def test_off_and_not_at_work_is_no_problem(state):
    board, _ = shown("en", "off", state)
    assert next(a for a in board["agents"] if a["id"] == ROLE)["state"] == "off" and board["problems"] == []


@pytest.mark.parametrize("value, on, said", [("on", True, 0), (" ON ", True, 0), ("off", False, 0), ("", False, 0), ("sometimes", False, 1), ("4", False, 1)])
def test_an_unknown_value_counts_as_off_and_is_said(caplog, value, on, said):
    with caplog.at_level(logging.INFO):
        assert load_settings({"PARALLEL_WORK": value}).parallel_work is on
    lines = [r.getMessage() for r in caplog.records if "PARALLEL_WORK" in r.getMessage()]
    assert len(lines) == said and all("using off" in line for line in lines)
    assert "sometimes" not in caplog.text                    # what is typed into a setting is never written to the log


def test_the_private_service_has_it_on_and_the_demo_has_the_default():
    demo, private = (ROOT / "render.yaml").read_text(encoding="utf-8").split("  # 2. ")
    assert "PARALLEL_WORK" not in demo and re.search(r'- key: PARALLEL_WORK\n\s+value: "on"', private)
    agent = next(a for a in make_client().get("/api/board").json()["agents"] if a["id"] == ROLE)
    assert agent["state"] == "off"


def test_both_tables_have_the_two_settings_with_the_real_defaults():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    rows = in_the_readme()
    assert load_settings({}).parallel_work is False and rows["PARALLEL_WORK"][2:] == ["`off`, `on`", "`off`"]
    assert rows["PARALLEL_BRANCHES"][2:] == ["`1` to `8`", "`4`"]
    assert re.search(r"^\| `PARALLEL_WORK` \| `off` \|", readme, flags=re.MULTILINE) and re.search(r"^\| `PARALLEL_BRANCHES` \| `4` \|", readme, flags=re.MULTILINE)


def test_the_role_the_runbook_and_the_skill_say_the_same():
    skill, role, runbook = text("team/skills/parallel-work/SKILL.md"), text(f"team/roles/{ROLE}.md"), text("team/runbook.md")
    assert team.PARALLEL == ROLE and "**Switched on by:** `PARALLEL_WORK`" in role
    assert "`PARALLEL_WORK`, `off` by default, and `PARALLEL_BRANCHES`, how many at once, `4` by default" in skill
    assert "or has a value that is not `on` or `off`, that role is not started" in runbook


def test_no_check_becomes_smaller():
    """The words that keep the way of working from being read as a shorter check."""
    assert "the released commit has a full run that passed and every required verdict" in text("team/skills/parallel-work/SKILL.md")
    assert "The search for private words comes first, and the manager pushes." in text("team/skills/parallel-work/SKILL.md")
    assert "When a branch comes back a third time with the same kind of failure, nobody patches it again" in text("team/skills/parallel-work/SKILL.md")
    assert "**On the integration branch, once:** the full run." in text("team/skills/parallel-work/SKILL.md")
    assert "An early reading is preparation, not a verdict." in text("team/skills/parallel-work/SKILL.md")
    assert "counts a run of one branch as the run of the release" in text(f"team/roles/{ROLE}.md")
    from tools.release_check import VERSION
    assert ROLE not in VERSION                               # it is off by default: a version may not wait for it
