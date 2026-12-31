"""The demo board shows the whole team: whoever joins team/roles/ joins the demo too."""
import pathlib
import re
from collections import Counter

import pytest

from app import sources, strings
from tests.conftest import DEMO_OFF, DEMO_STATES, NOW
from tests.test_app import make_client

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROLES = {path.stem: path.read_text(encoding="utf-8") for path in (ROOT / "team" / "roles").glob("*.md")}


def board(lang: str = "en") -> dict:
    return make_client().get(f"/api/board?lang={lang}").json()


def test_the_demo_has_every_role_of_the_team_and_nobody_else():
    assert ROLES and set(sources.DEMO_TEAM) == set(ROLES), "a file in team/roles/ and app/sources.py DEMO_TEAM differ"
    assert {a["id"] for a in board()["agents"]} == set(ROLES)


def test_departments_and_ranks_are_the_ones_the_role_files_state():
    for agent in board()["agents"]:
        text = ROLES[agent["id"]]
        dept = re.search(r"^- \*\*Department:\*\* (\w+)", text, flags=re.MULTILINE).group(1)
        rank = re.search(r"^- \*\*Rank:\*\* `(\w+)`", text, flags=re.MULTILINE).group(1)
        assert (agent["dept"], agent["rank"]) == (dept, rank), agent["id"]


def test_the_manager_is_shown_as_the_vp():
    names = {lang: next(a["role"] for a in board(lang)["agents"] if a["id"] == "manager") for lang in strings.STRINGS}
    assert names == {"en": "VP", "he": "סמנכ״ל"}


def test_most_of_the_demo_team_is_at_work_and_some_of_every_other_state_is_there():
    """The operator, 2026-12-31: on the plan only part of the roles could be seen. Most stood in the break corner, without a name."""
    data = board()
    states = Counter(a["state"] for a in data["agents"])
    assert states == DEMO_STATES and states["working"] >= 0.6 * len(ROLES) and states["idle"] <= 0.25 * len(ROLES)
    assert states["blocked"] == 1 and 3 <= states["meeting"] <= 5
    assert [a["id"] for a in data["agents"] if a["state"] == "off"] == DEMO_OFF == ["parallel-coordinator", "video-maker"]       # PARALLEL_WORK, and rule 21
    assert [t["id"] for t in data["tasks"] if t["overdue"]] == ["T-103"]


def test_the_demo_tasks_fit_the_demo_people():
    data = board()
    tasks, people = {t["id"]: t for t in data["tasks"]}, {a["id"]: a for a in data["agents"]}
    assert not data["problems"] and all(not item["faults"] and not item["invalid"] for item in data["agents"] + data["tasks"])
    working = [a for a in people.values() if a["state"] == "working"]
    assert len({a["task"] for a in working}) == len({a["doing"] for a in working}) == len(working) and len({t["title"] for t in tasks.values()}) == len(tasks)
    for task in tasks.values():
        assert 10 <= task["estimate_min"] <= 120, task["id"]
        assert task["owner"] in people and task["reviewer"] in people and task["owner"] != task["reviewer"], task["id"]
    for agent in people.values():
        if agent["state"] in ("idle", "off"):
            assert not agent["task"] and not agent["doing"], agent["id"]
            continue
        task = tasks[agent["task"]]
        assert agent["doing"], agent["id"]
        if agent["state"] == "working":      # somebody at a desk works on a task of their own, or checks one in review
            assert agent["id"] == (task["reviewer"] if task["status"] == "review" else task["owner"]), agent["id"]
        if agent["state"] == "blocked":
            assert task["status"] == "blocked" and task["owner"] == agent["id"]


@pytest.mark.parametrize("lang", sorted(strings.STRINGS))
def test_names_are_different_and_in_one_language(lang):
    files = sources.DemoSource(lambda: NOW).in_language(lang).read()
    names = [a["role"] for a in board(lang)["agents"]]
    assert len(set(names)) == len(names) == len(ROLES)
    assert all(bool(re.search("[\u0590-\u05ff]", name)) == (lang == "he") for name in names)
    assert lang != "he" or not re.search("[A-Za-z]", " ".join(names))
    assert len(files["tasks"]) == len(sources.demo_files(NOW, "en")["tasks"])


def test_every_language_of_the_page_has_a_demo():
    assert set(sources.DEMO_LANGS) == set(strings.STRINGS)
