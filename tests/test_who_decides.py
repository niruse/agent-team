"""What always waits for the operator stands in the README and in team/rules.md: the two lists stay the same."""
from pathlib import Path

ROOT = Path(__file__).parent.parent
PERMIT = {"Push to the public repository", "Deploy to production"}       # the two that a row on the permit list can allow


def rows(path: str, heading: str) -> list[list[str]]:
    """The cells of the first table under a heading, without its two head lines."""
    lines = (ROOT / path).read_text(encoding="utf-8").split(f"{heading}\n")[1].splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("|"))
    end = next(i for i, line in enumerate(lines[start:], start) if not line.startswith("|"))
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[start + 2:end]]


def test_the_readme_and_the_rules_have_the_same_list_of_what_always_waits():
    in_readme = [row[2] for row in rows("README.md", "### Who decides")]
    in_rules = rows("team/rules.md", "## Stop for the operator's approval")
    assert in_readme == [action for action, answer in in_rules if answer.startswith("Always stop and ask")]
    assert {action for action, answer in in_rules if not answer.startswith("Always")} == PERMIT


def test_a_project_without_a_row_asks():
    """The way that needs no action from the operator is the careful one, in both places."""
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert '"asks"**, the default' in readme
    rules = " ".join((ROOT / "team" / "rules.md").read_text(encoding="utf-8").split())
    assert 'A project without a row on the permit list "asks". So does a row that does not say which way.' in rules
