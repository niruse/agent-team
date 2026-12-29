"""Rule 21: a role that needs somebody's own computer says so in its file and stands in the README's table."""
import re
from pathlib import Path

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
