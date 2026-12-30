"""team/skills/: every skill has its head, is short, is read by a role, and every name of a skill leads to one."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
TEAM = ROOT / "team"
SKILLS = {path.parent.name: path.read_text(encoding="utf-8") for path in (TEAM / "skills").glob("*/SKILL.md")}
ROLES = {path.stem: path.read_text(encoding="utf-8") for path in (TEAM / "roles").glob("*.md")}
HEAD = re.compile(r"\A---\nname: ([a-z0-9]+(?:-[a-z0-9]+)*)\ndescription: (\S.*)\n---\n\n# \S")
NAMED = re.compile(r"skills/([^/\s`)]+)/SKILL\.md")
WORDS = 800         # a skill nobody reads is useless; team/README.md says the same number
LESSONS = 30        # team/lessons.md, "How this file works"


def read_by(role: str) -> set[str]:
    return set(NAMED.findall(ROLES[role].split("## Reads before starting\n")[1].split("\n## ")[0]))


def test_there_are_skills_and_nothing_else_in_the_folder():
    folders = {path.name for path in (TEAM / "skills").iterdir()}
    assert SKILLS and folders == set(SKILLS), "a folder without its SKILL.md, or a file beside the folders"


@pytest.mark.parametrize("name", sorted(SKILLS))
def test_a_skill_has_its_head_and_is_short(name):
    head = HEAD.match(SKILLS[name])
    assert head, "the head is `name` and `description` between two lines of ---, then an empty line and the title"
    assert head[1] == name, "the name in the head is not the name of the folder"
    assert head[2].startswith("Use it when ") and len(head[2]) <= 400, "the description says when to use it"
    assert len(SKILLS[name].split()) <= WORDS


@pytest.mark.parametrize("name", sorted(SKILLS))
def test_a_skill_is_read_by_a_role_and_stands_in_the_teams_readme(name):
    assert any(name in read_by(role) for role in ROLES), "no role names it under Reads before starting"
    section = (TEAM / "README.md").read_text(encoding="utf-8").split("## Skills\n")[1].split("\n## ")[0]
    assert section.count(f"\n| `{name}` |") == 1 and f"at most {WORDS} words" in section


def test_every_name_of_a_skill_leads_to_one():
    for path in [ROOT / "README.md", *TEAM.rglob("*.md")]:
        text = path.read_text(encoding="utf-8")
        missing = {name for name in NAMED.findall(text) if name not in SKILLS and name != "<name>"}
        assert not missing, f"{path.relative_to(ROOT)} names a skill that does not exist: {missing}"
    listed = re.findall(r"^\| `([a-z0-9-]+)` \|", (TEAM / "README.md").read_text(encoding="utf-8").split("## Skills\n")[1].split("\n## ")[0], flags=re.MULTILINE)
    assert sorted(listed) == sorted(SKILLS)


@pytest.mark.parametrize("name", sorted(SKILLS))
def test_what_a_skill_refers_to_exists(name):
    for path in re.findall(r"`(team/[^`]+\.md)`", SKILLS[name]):
        assert (ROOT / path).is_file(), path
    rules = set(re.findall(r"^\| (\d+) \|", (TEAM / "rules.md").read_text(encoding="utf-8"), flags=re.MULTILINE))
    for found in re.findall(r"\brules? ([\d, and]*\d)", SKILLS[name]):
        assert set(re.findall(r"\d+", found)) <= rules, f"no such rule: {found}"


def test_the_lessons_name_real_skills_and_real_lines_and_stay_short():
    text = (TEAM / "lessons.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| \d{4}-\d\d-\d\d \| .+ \|$", text, flags=re.MULTILINE)
    assert 0 < len(rows) <= LESSONS and f"{LESSONS} lines at most" in text
    for name, lines in re.findall(r"\(`([a-z0-9-]+)`(?:, ([\d, andto]+))?\)", "\n".join(rows)):
        assert name in SKILLS, name
        for number in re.findall(r"\d+", lines):
            assert re.search(rf"^{number}\. ", SKILLS[name], flags=re.MULTILINE), f"{name} has no line {number}"
