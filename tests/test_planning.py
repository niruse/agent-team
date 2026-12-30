"""The operator's settings are described twice, in the board's format and in the skill that uses them: the two agree."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
BOARD = (ROOT / "team" / "board-format.md").read_text(encoding="utf-8")
SKILL = (ROOT / "team" / "skills" / "planning-something-new" / "SKILL.md").read_text(encoding="utf-8")
RULES = (ROOT / "team" / "rules.md").read_text(encoding="utf-8")
SETTINGS = BOARD.split("## Settings\n")[1].split("\n## ")[0]
CAREFUL = {"AFTER_MEETING": "approve first", "DISAGREEMENT": "think together", "WHEN_AWAY": "wait", "OPEN_MEETINGS": "by itself", "HOURLY_CHECK": "off"}


def values(text: str) -> dict[str, list[str]]:
    """{setting: its values, the default first}, from the table's rows: the last cell holds the values."""
    rows = re.findall(r"^\| `([A-Z_]+)` \|(.*)\|$", text, flags=re.MULTILINE)
    return {name: re.findall(r"`([^`]+)`", cells.split("|")[-1]) for name, cells in rows}


def test_both_have_the_same_settings_values_and_careful_defaults():
    board, skill = values(SETTINGS), values(SKILL)
    assert board == skill and {name: found[0] for name, found in board.items()} == CAREFUL
    assert all(len(found) == 2 for found in board.values())


def test_the_example_uses_real_settings_and_real_values():
    example = json.loads(re.search(r"```json\n(.*)\n```", SETTINGS)[1])
    assert example and all(value in values(SETTINGS)[name] for name, value in example.items())


def test_what_always_waits_is_not_among_these_settings_and_both_say_so():
    assert "**What is not here:** everything that \"always\" waits for the operator (`rules.md`, \"Stop for the operator's approval\")." in SETTINGS
    for text in (SKILL,):
        said = " ".join(re.split(r"\*\*Not among these:\*\*", text)[1].split("\n- ")[0].split())
        for word in ("money", "deleting", "secrets", "private data", "contacting people", "giving access", "legal commitments", "weakening a check"):
            assert word in said, word
    always = [line for line in RULES.splitlines() if "| Always stop and ask" in line]
    for start in ("Spend money", "Delete data", "Ask for, enter or change a secret", "Send private data", "Contact a human being", "Give somebody access", "Make a legal commitment", "Change or skip a rule, or weaken"):
        assert any(line.startswith(f"| {start}") for line in always), start


def test_the_examples_of_a_meeting_can_be_read_and_fit():
    examples = [json.loads(text) for text in re.findall(r"```json\n(.*)\n```", BOARD.split("## Meetings\n")[1].split("\n## ")[0])]
    meeting, line = examples
    assert meeting["stage"] in range(1, 6) and set(meeting["people"]) <= {path.stem for path in (ROOT / "team" / "roles").glob("*.md")}
    assert len(line["text"].split("\n")[0]) <= 200 and f"`{line['kind']}`" in BOARD and line["by"] in meeting["people"]
