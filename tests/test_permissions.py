"""Permissions (team/rules.md): ten settings that are `ask` by default, the same everywhere, and no real permission in this repository.

These tests hold the words. Whether an agent follows them, no test can hold."""
import json
import re
from pathlib import Path

import pytest

from tests.test_no_private_data import published_files
from tests.test_planning import SETTINGS, values
from tests.test_who_decides import rows

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
RULES = (ROOT / "team" / "rules.md").read_text(encoding="utf-8")
SECTION = RULES.split("### Permissions: a yes given in advance\n")[1].split("\n### ")[0]
FLAT = " ".join(SECTION.split())
TEAM = README.split("### Settings of the team\n")[1].split("\n### ")[0]
MADE_UP = "garden-shop"
SHORT = {"ASK_COMPUTER", "ASK_ACCESS", "ASK_SECRETS", "ASK_CHECKS"}      # 7 days at most; the others 30
ONE_ACTION = ("exactly this secret", "What cannot be restored: one named action", "Making public: one named action", "this contract or these terms", "this one check or role, in this one release")
LINE = re.compile(r'\{[^{}\n]*"setting"\s*:[^{}\n]*\}')


def in_the_rules() -> dict[str, list[str]]:
    return {row[1].strip("`"): row for row in rows("team/rules.md", "### Permissions: a yes given in advance")}


def in_the_readme() -> dict[str, list[str]]:
    return {re.match(r"`([A-Z_]+)`", row[0])[1]: row for row in rows("README.md", "### Settings of the team")}


def test_every_row_that_always_waits_has_one_setting_in_the_same_order():
    waits = [action for action, answer in rows("team/rules.md", "## Stop for the operator's approval") if answer.startswith("Always stop and ask")]
    ours = in_the_rules()
    assert len(waits) == len(ours) == 10
    for action, row in zip(waits, ours.values()):
        assert action.split("(")[0].split(":")[0].strip()[:24] == row[0].split("(")[0].split(":")[0].strip()[:24], row[0]


def test_the_readme_has_the_same_ten_and_every_default_is_ask():
    readme = in_the_readme()
    assert [name for name in readme if name.startswith("ASK_")] == list(in_the_rules())
    assert all(row[2:] == ["`ask`, a permission", "`ask`"] for name, row in readme.items() if name.startswith("ASK_"))
    assert "**Every one of them is `ask`** until the operator gives a permission." in FLAT


def test_the_other_defaults_are_the_careful_ones_and_the_real_ones():
    from app.config import load_settings
    from tools.package_wait import DEFAULT
    readme = in_the_readme()
    assert {name: re.findall(r"`([^`]+)`", readme[name][2]) for name in values(SETTINGS)} == values(SETTINGS)
    assert all(readme[name][3] == f"`{found[0]}`" for name, found in values(SETTINGS).items())
    assert readme["WHO_DECIDES"][3] == "`asks`" and readme["HIRING"][3] == "`ask`"
    assert readme["PACKAGE_WAIT_DAYS"][3] == f"`{DEFAULT}`" and load_settings({}).computer_roles == ()
    assert all(readme[name][3] == "empty" for name in ("COMPUTER_ROLES", "PUSH_WITHOUT_ASKING", "DEPLOY_WITHOUT_ASKING"))


def test_the_days_are_limited():
    assert {name: row[3] for name, row in in_the_rules().items()} == {name: "7" if name in SHORT else "30" for name in in_the_rules()}


def test_the_five_heavy_ones_are_one_named_action_and_the_readme_advises_against_them():
    for words in ONE_ACTION:
        assert words in FLAT, words
    assert "covers one named action, once, and never a kind of action." in FLAT
    marked = {name for name, row in in_the_readme().items() if "³" in row[0]}
    assert marked == {"ASK_DELETE", "ASK_SECRETS", "ASK_ACCESS", "ASK_LEGAL", "ASK_CHECKS"}
    flat = " ".join(TEAM.split())
    assert "**We advise leaving this on `ask`,**" in flat and "cannot be called back" in flat
    assert "Claude, for example, may still ask you or refuse" in flat and "not locks" in flat


@pytest.mark.parametrize("words", [
    "A number is used once, ever", "is `ask`, because what it points to can change after the yes",
    "typed a yes with its number in their own chat", "A session that cannot see that answer asks", "So is a yes to everything",
    "if the two differ, or one says `ask`, it is `ask`", "**Not ended,** as read again right before this use", "never uses a permission",
    "only one manager session runs at a time. Scheduled sessions use no permission", "Unclear counts as used, and nothing is tried twice",
    "every agent may add an ending, and nobody removes or changes one", "\"Stop\" without a number ends all of them",
    "The value of a secret never stands in a permission, a card or a record", "The operator sees and approves the first message to each recipient",
    "this section, the permissions, their endings, the record of uses, and the search for private data (rule 13)",
    "A role that had to check and did not run needs `ASK_CHECKS`", "an instruction to agents, not a lock"])
def test_what_closes_a_hole_is_still_there(words):
    assert words in FLAT


def test_the_example_contains_everything_itself():
    example = json.loads(LINE.search(SECTION)[0])
    assert set(example) == {"id", "setting", "what", "limit", "project", "until"} and all(example.values())
    assert example["setting"] in in_the_rules() and example["project"] == MADE_UP
    assert not re.search(r"T-\d|https?:|\.md|\bcard\b|\bfile\b", example["what"] + example["limit"])


def test_there_is_no_permission_in_this_repository():
    """Only the made-up examples of team/rules.md have the form of a permission or of a row."""
    found = {}
    for path in published_files():
        if path.suffix in (".md", ".py", ".yaml", ".yml", ".json", ".js", ".html", ".txt", ""):
            for line in LINE.findall(path.read_text(encoding="utf-8")):
                if re.search(r"ASK_|WHO_DECIDES|_WITHOUT_ASKING", line):
                    found.setdefault(str(path.relative_to(ROOT)), []).append(json.loads(line))
    assert set(found) == {"team/rules.md"} and len(found["team/rules.md"]) == 2
    assert all(line["project"] == MADE_UP for line in found["team/rules.md"])


def test_the_website_reads_none_of_them():
    names = re.compile(r"\bASK_[A-Z_]+|WHO_DECIDES|_WITHOUT_ASKING|permissions-ended|permission-uses")
    for path in [ROOT / "render.yaml", *(ROOT / "app").rglob("*")]:
        if path.is_file() and path.suffix in (".py", ".yaml", ".html", ".js", ".css") and "vendor" not in path.parts:
            assert not names.search(path.read_text(encoding="utf-8")), path.name
