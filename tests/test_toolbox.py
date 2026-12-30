"""Rule 22: an optional outside tool is off until it is switched on by its id, and only a checked one can be."""
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from tests.conftest import FakeDrive, live_settings, task_file
from tests.test_app import make_client
from tests.test_package_wait import HIDDEN, RUNS_ON
from tools import toolbox

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
CATALOGUE = (ROOT / "team" / "toolbox.md").read_text(encoding="utf-8")
LATER = date(2999, 1, 1)                    # for the real table: dates in it are never "in the future" of a faked clock
TOOLS = toolbox.load(CATALOGUE, LATER)

TODAY = date(2030, 3, 10)
HEAD = "## Made up\n\n| " + " | ".join(toolbox.COLUMNS) + " |\n|" + "---|" * 11 + "\n"
GOOD = "| path-finder | Finds routes | game-designer, frontend-developer | https://github.com/example/path-finder | package | - | checked: core only | 1.2.3 | 2030-02-01 | MIT | 2030-03-04 |\n"
READER = "| page-reader | Reads pages | librarian | https://github.com/example/page-reader | service | money, sends data | checked: public pages only | none | | MIT | 2030-03-04 |\n"
WAITS = "| slow-tool | Waits | librarian | | | money | waiting: no version | | | | |\n"
BAD = "| x-proxy | A proxy | - | | | | rejected: holds sign-in details | | | | 2030-03-04 |\n"
TABLE = HEAD + GOOD + READER + WAITS + BAD


def run(tmp_path, capsys, *args, table=TABLE, today=TODAY):
    path = tmp_path / "toolbox.md"
    path.write_text(table, encoding="utf-8")
    code = toolbox.main([*([] if "--list" in args else ["--task", "T-007"]), *args], today, path)
    said = capsys.readouterr()
    return code, said.out, said.err


# ---- the real table ----

def test_the_real_table_is_well_formed_and_names_real_roles():
    roles = {path.stem for path in (ROOT / "team" / "roles").glob("*.md")}
    for name, tool in TOOLS.items():
        assert set(tool["roles"]) <= roles, name
        assert (tool["roles"] == []) == (tool["state"] == "rejected") == (tool["field"] == "Rejected"), name
        assert tool["note"] or tool["state"] == "checked", f"{name}: nothing says why it cannot be switched on"
        assert tool["Kind"] != "package" or tool["state"] != "checked" or packages(tool), f"{name}: the exact name of its package is missing"


def test_every_tool_that_is_not_checked_is_refused_whatever_is_said():
    today = date(2026, 12, 30)
    for name, tool in TOOLS.items():
        if tool["state"] != "checked":
            for entry in (name, f"{name} approved 2026-12-30 for T-007"):
                with pytest.raises(toolbox.Refused):
                    toolbox.allow([(entry, "T-007")], TOOLS, today)
        elif tool["needs"]:
            with pytest.raises(toolbox.Refused):
                toolbox.allow([(name, "T-007")], TOOLS, today)


def test_the_readme_lists_the_same_tools_under_the_same_fields():
    section = README.split("### The toolbox\n")[1].split("\n### ")[0]
    rows = re.findall(r"^\| ([^|]+) \| [^|]+ \| (`[^|]+`) \|$", section, flags=re.MULTILINE)
    listed = [(field, name) for field, names in rows for name in re.findall(r"`([^`]+)`", names)]
    assert listed == [(tool["field"], name) for name, tool in TOOLS.items()]


def test_the_table_and_the_readme_say_plainly_what_the_switch_is():
    for text in (CATALOGUE, README):
        flat = " ".join(text.replace("*", "").split())
        assert "All of them are off." in flat and "a guard against forgetting, not a lock" in flat


# ---- the command ----

def test_nothing_asked_for_is_nothing_on(tmp_path, capsys):
    code, out, _ = run(tmp_path, capsys)
    assert code == 0 and "everything is off" in out and "allowed" not in out


def test_an_allowed_tool_is_shown_with_its_version_and_limit(tmp_path, capsys):
    code, out, err = run(tmp_path, capsys, "path-finder", "page-reader approved 2030-03-05 for T-007")
    assert code == 0 and err == ""
    first, second = out.splitlines()
    for part in ("path-finder", "1.2.3", "core only", "game-designer, frontend-developer", "https://github.com/example/path-finder"):
        assert part in first
    assert second.startswith("page-reader: allowed")


@pytest.mark.parametrize("entry, message", [
    ("path-findr", "path-findr is not in team/toolbox.md. Did you mean path-finder?"),
    ("slow-tool", "slow-tool has not passed the security check yet: no version. Ask the vulnerability researcher."),
    ("slow-tool approved 2030-03-05 for T-007", "slow-tool has not passed the security check yet: no version. Ask the vulnerability researcher."),
    ("x-proxy", "x-proxy was rejected on 2030-03-04: holds sign-in details."),
    ("x-proxy approved 2030-03-05 for T-007", "x-proxy was rejected on 2030-03-04: holds sign-in details."),
    ("page-reader", "page-reader needs the operator's yes (money, sends data). None is recorded."),
    ("page-reader approved", '"page-reader approved" is not an entry.'),
    ("page-reader approved 2030-02-30 for T-007", '"page-reader approved 2030-02-30 for T-007" is not an entry.'),
    ("page-reader approved 2030-03-11 for T-007", '"page-reader approved 2030-03-11 for T-007" is not an entry.'),          # a yes from tomorrow
    ("page-reader approved 2030-03-03 for T-007", "page-reader: the operator's yes (2030-03-03) is older than the check (2030-03-04). Ask again."),
    ("page-reader approved 2030-03-05 for T-007 and more", "is not an entry."),
    ("", '"" is not an entry.'),
])
def test_one_refused_entry_switches_nothing_on(tmp_path, capsys, entry, message):
    code, out, err = run(tmp_path, capsys, "path-finder", entry)
    assert code == 1 and out == ""
    assert message in err and err.endswith("Nothing is switched on.\n")


def test_every_refusal_is_told_and_not_only_the_first(tmp_path, capsys):
    _, _, err = run(tmp_path, capsys, "nobody", "slow-tool", "x-proxy", "page-reader")
    assert len(err.splitlines()) == 5


def test_a_check_holds_for_ninety_days(tmp_path, capsys):
    checked = date(2030, 3, 4)
    assert run(tmp_path, capsys, "path-finder", today=checked + timedelta(days=90))[0] == 0
    code, _, err = run(tmp_path, capsys, "path-finder", today=checked + timedelta(days=91))
    assert code == 1 and "path-finder was checked on 2030-03-04, more than 90 days ago. It needs a new check." in err


@pytest.mark.parametrize("old, new, fault", [
    ("checked: core only", "fine", "Result is not a known value"),
    ("| package |", "| program |", "Kind is not a known value"),
    ("| - | checked", "| time | checked", "Needs is not a known value"),
    ("| - | checked", "| | checked", "Needs is not a known value"),
    ("https://github.com/example/path-finder", "", "Link is not an https address"),
    ("| 1.2.3 |", "| |", "Version is not one exact version"),
    ("| 1.2.3 |", "| ^1.2.3 |", "Version is not one exact version"),
    ("| 1.2.3 |", "| latest |", "Version is not one exact version"),
    ("| 1.2.3 |", "| 1.2.x |", "Version is not one exact version"),
    ("| 1.2.3 |", "| 1.2.X |", "Version is not one exact version"),
    ("| 1.2.3 |", "| 1.2-latest |", "Version is not one exact version"),
    ("checked: core only", "checked", "a checked tool has no limit"),
    ("| package | - | checked: core only", "| rules | - | checked: core only", "the limit of rules does not begin with"),
    ("| 1.2.3 |", "| none |", "Version is not one exact version"),               # only rules and services have none
    ("2030-02-01", "", "Published is not a date"),
    ("2030-02-01", "2030-02-30", "Published is not a date"),
    ("2030-02-01", "2030-03-05", "Published is later than Checked"),
    ("| MIT |", "| |", "Licence is empty"),
    ("2030-03-04", "", "Checked is not a date up to today"),
    ("2030-03-04", "2030-03-11", "Checked is not a date up to today"),
    ("| path-finder |", "| Path finder |", "Id is not small letters"),
    ("| path-finder |", "| page-reader |", "page-reader is listed twice"),
    ("| MIT |", "| MIT | more |", "not 11 columns"),
])
def test_a_fault_in_the_table_switches_nothing_on(tmp_path, capsys, old, new, fault):
    assert old in GOOD
    table = HEAD + READER + GOOD.replace(old, new)
    code, out, err = run(tmp_path, capsys, "page-reader approved 2030-03-05 for T-007", table=table)
    assert code == 1 and out == "" and f"team/toolbox.md line 6: " in err and fault in err


@pytest.mark.parametrize("table, fault", [("", "no tools found"), ("## Made up\n" + GOOD, "with its heading and the line of dashes"),
                                          (HEAD + WAITS.replace("| | | | |", "| | soon | | |"), "Published is not a date"),
                                          (HEAD + BAD.replace(": holds sign-in details", ""), "a rejected tool has no reason")])
def test_a_table_that_cannot_be_trusted_is_refused(tmp_path, capsys, table, fault):
    code, _, err = run(tmp_path, capsys, table=table)
    assert code == 1 and fault in err


def test_the_card_and_the_project_are_joined(tmp_path, capsys):
    project = tmp_path / "a-game" / "toolbox.txt"
    project.parent.mkdir()
    project.write_text("# this game\npage-reader approved 2030-03-05 for a-game   # for its manual\n\n", encoding="utf-8")
    assert toolbox.entries(["path-finder"], project.read_text(encoding="utf-8"), "T-007", "a-game") == [("path-finder", "T-007"), ("page-reader approved 2030-03-05 for a-game", "a-game")]
    assert toolbox.entries(None) == [] == toolbox.entries({}.get("tools"), "# nothing\n")
    code, out, _ = run(tmp_path, capsys, "--project", str(project), "path-finder", "page-reader")
    assert code == 0 and [line.split(":")[0] for line in out.splitlines()] == ["path-finder", "page-reader"]
    assert run(tmp_path, capsys, "page-reader approved 2030-03-05 for T-007", "page-reader")[0] == 0        # a yes counts in either place
    code, _, err = run(tmp_path, capsys, "--project", str(tmp_path / "missing.txt"), "path-finder")
    assert code == 1 and "missing.txt" in err


def test_a_yes_covers_the_task_or_the_project_that_it_names(tmp_path, capsys):
    """The security review of 02e49cf (T4): a yes was good on every card until the next check."""
    yes = "page-reader approved 2030-03-05 for T-007"
    assert run(tmp_path, capsys, "--", yes)[0] == 0
    for entry, said in ((yes.replace("7", "8"), "the operator's yes is for T-008, not for T-007"), ("page-reader approved 2030-03-05 for a-game", "for a-game, not for T-007"),
                        ("page-reader approved 2030-03-05", "is not an entry")):
        code, out, err = run(tmp_path, capsys, "--", entry)
        assert code == 1 and out == "" and said in err, entry
    assert toolbox.main(["--", yes], TODAY, tmp_path / "toolbox.md") == 1 and "not for a task without a number (--task)" in capsys.readouterr().err
    project = tmp_path / "a-game" / "toolbox.txt"
    project.parent.mkdir()
    for line, good in ((yes, False), (yes.replace("T-007", "another-game"), False), (yes.replace("T-007", "a-game"), True)):
        project.write_text(line + "\n", encoding="utf-8")
        assert (run(tmp_path, capsys, "--project", str(project))[0] == 0) is good, line


@pytest.mark.parametrize("entry", ["-h", "--help", "--list=made", "--project=empty.txt", "--", "@toolbox.txt"])
def test_what_a_card_says_is_never_an_option(tmp_path, capsys, entry):
    """The penetration test of 02e49cf: a card with "-h" in it ended with 0, and a second --project took the place of the first."""
    code, out, err = run(tmp_path, capsys, "--", "path-finder", entry)
    assert code == 1 and out == "" and f'"{entry}" is not an entry.' in err


@pytest.mark.parametrize("args", [["x-proxy", "-h"], ["-h", "x-proxy"], ["--help", "--"], ["--li=made"], ["--proj", "a"], ["--project", "a", "--project", "b"], ["--task", "T-1", "--task", "T-2"],
                                  ["--list", "made", "--list=made"], ["--task", "7"], ["--list", "made", "--task", "T-1"]])
def test_an_option_that_is_unclear_is_refused(tmp_path, capsys, args):
    path = tmp_path / "toolbox.md"
    path.write_text(TABLE, encoding="utf-8")
    try:
        code = toolbox.main(args, TODAY, path)
    except SystemExit as stopped:                    # argparse's own way
        code = stopped.code
    assert code in (1, 2) and capsys.readouterr().out == ""


def test_a_table_in_a_block_of_code_switches_nothing_on(tmp_path, capsys):
    for block in ("```\n{}```\n", "~~~~ text\n```\n{}~~~~\n"):
        code, _, err = run(tmp_path, capsys, "path-finder", table=block.format(TABLE))
        assert code == 1 and "no tools found" in err
        assert run(tmp_path, capsys, "path-finder", table=TABLE + "\n" + block.format(TABLE))[0] == 0          # and what a reader does see is there, once


@pytest.mark.parametrize("hidden", HIDDEN)
def test_a_table_that_could_hide_a_row_is_refused(tmp_path, capsys, hidden):
    for table in (hidden.format(TABLE), TABLE + "\n" + hidden.format(BAD)):
        code, out, err = run(tmp_path, capsys, "path-finder", table=table)
        assert code == 1 and out == "" and "team/toolbox.md" in err


@pytest.mark.parametrize("hidden", RUNS_ON)
def test_a_table_without_its_line_of_dashes_is_none(tmp_path, capsys, hidden):
    """The vulnerability review of 94792c9: such a row was read, and no reader saw it."""
    heading = "| " + " | ".join(toolbox.COLUMNS) + " |\n"
    for table in (hidden.format(heading + GOOD), HEAD + READER + "\n" + hidden.format(heading + GOOD), HEAD + READER + "\n" + heading + GOOD, HEAD + READER + "\n" + heading + "|---|---|\n" + GOOD):
        code, out, err = run(tmp_path, capsys, "path-finder", table=table)
        assert code == 1 and out == "" and "a table begins after an empty line, with its heading and the line of dashes" in err


def test_a_row_that_is_not_in_the_table_is_refused(tmp_path, capsys):
    code, _, err = run(tmp_path, capsys, "path-finder", table=HEAD + READER + "\nwords\n" + GOOD)
    assert code == 1 and "a table begins after an empty line, with its heading and the line of dashes" in err


def test_a_project_has_a_clear_name(tmp_path, capsys):
    """The penetration test of 2f8303d: a folder named T-007, or a link to another project's file, borrowed a yes."""
    yes = "page-reader approved 2030-03-05 for "
    for name in ("a-game", "T-007", "t-8"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "toolbox.txt").write_text(yes + name + "\n", encoding="utf-8")
    (tmp_path / "b-game").mkdir()
    (tmp_path / "b-game" / "toolbox.txt").symlink_to(tmp_path / "a-game" / "toolbox.txt")
    (tmp_path / "c-game").symlink_to(tmp_path / "a-game")
    ask = lambda name: run(tmp_path, capsys, "--project", str(tmp_path / name / "toolbox.txt"))
    assert ask("a-game")[0] == 0
    for name, said in (("T-007", "like the number of a task"), ("t-8", "like the number of a task"), ("b-game", "reached by a link"), ("c-game", "reached by a link")):
        code, out, err = ask(name)
        assert code == 1 and out == "" and said in err, name


def test_a_row_inside_another_line_is_none(tmp_path, capsys):
    for between in ("\x0c", "\x0b", "\u2028", "\x85"):
        code, _, err = run(tmp_path, capsys, "path-finder", table=HEAD + READER + "words " + between + GOOD)
        assert code == 1 and "path-finder is not in team/toolbox.md" in err, repr(between)
    code, _, err = run(tmp_path, capsys, "page-reader", table=HEAD + READER + "    " + GOOD)
    assert code == 1 and "line 6: a row that does not begin at the start of its line" in err


def test_the_newest_yes_counts(tmp_path, capsys):
    old, new = "page-reader approved 2030-03-03 for T-007", "page-reader approved 2030-03-05 for T-007"
    assert run(tmp_path, capsys, old, new)[0] == run(tmp_path, capsys, new, old)[0] == 0
    assert run(tmp_path, capsys, "page-reader approved 2030-03-04 for T-007")[0] == 0        # a yes from the day of the check counts


@pytest.mark.parametrize("card, message", [([7], "7 is not an entry"), ([None], "None is not an entry"), ([["path-finder"]], "is not an entry"),
                                           ("path-finder", "not a list"), ({"path-finder": 1}, "not a list")])
def test_a_card_that_is_not_a_list_of_texts_is_refused(card, message):
    with pytest.raises(toolbox.Refused, match=message):
        toolbox.allow(toolbox.entries(card), toolbox.load(TABLE, TODAY), TODAY)


def test_rules_may_be_read_and_nothing_more(tmp_path, capsys):
    path = ROOT / "team" / "toolbox.md"
    today = TOOLS["superpowers"]["checked"]
    assert toolbox.main(["superpowers"], today, path) == 0
    said = capsys.readouterr()
    assert said.out.startswith("superpowers: may be read. Install nothing, run nothing from it.") and "allowed" not in said.out and said.err == ""


def test_two_ways_of_working_at_once_are_warned_about(capsys):
    path = ROOT / "team" / "toolbox.md"
    today = TOOLS["superpowers"]["checked"]
    assert toolbox.main(["superpowers", "ponytail"], today, path) == 0
    assert "Warning: more than one way of working is on: superpowers, ponytail." in capsys.readouterr().err
    assert toolbox.main(["superpowers", "markitdown", "jolt-physics"], today, path) == 0          # a program is not a way of working
    assert capsys.readouterr().err == ""


def test_a_list_and_ids_do_not_go_together(tmp_path, capsys):
    project = tmp_path / "toolbox.txt"
    project.write_text("path-finder\n", encoding="utf-8")
    for more in (["path-finder"], ["--project", str(project)]):
        code, out, err = run(tmp_path, capsys, *more, "--list", "made")
        assert code == 1 and out == "" and "--list" in err


def test_a_field_can_be_listed(tmp_path, capsys):
    code, out, _ = run(tmp_path, capsys, "--list", "made")
    assert code == 0 and len(out.splitlines()) == 4 and "x-proxy: A proxy. rejected: holds sign-in details" in out
    code, _, err = run(tmp_path, capsys, "--list", "nothing")
    assert code == 1 and "Made up" in err


# ---- the repository around it ----

def test_the_board_takes_a_card_with_the_field_and_one_without():
    """`tools` is for the agents: the service neither shows it nor calls it a fault."""
    cards = [task_file(name="T-001 One", tools=["markitdown"]), task_file(name="T-002 Two")]
    board = make_client(live_settings(), FakeDrive(agents=[], tasks=cards)).get("/api/board").json()
    assert len(board["tasks"]) == 2 and board["problems"] == [] and "markitdown" not in str(board)


def plain(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def packages(tool: dict) -> list[str]:
    return re.findall(r"(?:npm|PyPI|Google) `([^`]+)`", tool["Result"])


def used_wrongly(tools: dict, pins: str, vendored: list[str], document: str) -> list[str]:
    """Tools of the toolbox that are in the repository without being checked, in another version, or not in docs/packages.md."""
    pinned = {plain(name): version for name, version in re.findall(r"^([A-Za-z0-9._-]+)(?:\[[^\]]*\])?(?:==([^\s;\\]+))?", pins, flags=re.MULTILINE)}
    kept = {plain(part) for path in vendored for name in path.split("/") for part in (name, name.split(".")[0])}
    wrong = []
    for name, tool in tools.items():
        names = {plain(word) for word in [name, *packages(tool)]}
        found = names & (set(pinned) | kept)
        if found:
            rows = [line for line in document.splitlines() if tool["Version"] in line and any(word in plain(line) for word in names)]
            if tool["state"] != "checked" or tool["Kind"] != "package" or not rows or any(pinned.get(word, tool["Version"]) != tool["Version"] for word in found):
                wrong.append(name)
    return wrong


def test_a_tool_that_is_in_this_repository_is_checked_and_documented():
    pins = "\n".join(path.read_text(encoding="utf-8") for path in ROOT.glob("requirements*"))
    vendored = [str(path.relative_to(folder)) for place in ("app", "tests") for folder in (ROOT / place).rglob("vendor") for path in folder.rglob("*")]
    assert "fastapi==" in pins and "three.module.min.js" in vendored
    assert used_wrongly(TOOLS, pins, vendored, (ROOT / "docs" / "packages.md").read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("pins, vendored, document, wrong", [
    ("path-finder==1.2.3", [], "| path-finder | 1.2.3 |", []),
    ("", ["path-finder.min.js"], "| path-finder | 1.2.3 |", []),
    ("path_finder[all]==1.2.4 \\", [], "| path-finder | 1.2.3 |", ["path-finder"]),       # another version
    ("path-finder", [], "| path-finder | 1.2.3 |", ["path-finder"]),                      # no version
    ("path-finder==1.2.3", [], "", ["path-finder"]),                                      # not in docs/packages.md
    ("", ["path-finder/index.js"], "", ["path-finder"]),
    ("slow-tool==1.0", [], "| slow-tool | 1.0 |", ["slow-tool"]),                         # not checked
    ("x-proxy==1.0", ["x-proxy.js"], "| x-proxy | 1.0 |", ["x-proxy"]),
])
def test_a_tool_that_slipped_in_is_found(pins, vendored, document, wrong):
    assert used_wrongly(toolbox.load(TABLE, TODAY), pins, vendored, document) == wrong


WORDS = {21: "twenty-one", 22: "twenty-two", 23: "twenty-three", 24: "twenty-four", 25: "twenty-five", 26: "twenty-six"}


def test_the_number_of_rules_in_words_is_the_number_of_rules():
    rules = (ROOT / "team" / "rules.md").read_text(encoding="utf-8")
    numbers = [int(number) for number in re.findall(r"^\| (\d+) \|", rules, flags=re.MULTILINE)]
    assert numbers == list(range(1, len(numbers) + 1))
    said = {path.name: re.findall(r"\btwenty(?:-\w+)?\b", path.read_text(encoding="utf-8").lower()) for path in [ROOT / "README.md", *(ROOT / "team").rglob("*.md")]
            if path.name != "lessons.md"}
    assert len(said["rules.md"]) == 2 and len([word for words in said.values() for word in words]) >= 4
    assert {word for words in said.values() for word in words} == {WORDS[len(numbers)]}
