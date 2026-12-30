"""Rule 9: a new version waits PACKAGE_WAIT_DAYS before it is used. No network: pip and the index are stand-ins."""
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from tools import lock, toolbox

wait = toolbox.package_wait
ROOT = Path(__file__).parent.parent
NOW = datetime(2030, 3, 10, 12, 0, tzinfo=timezone.utc)
FIX = "GHSA-aaaa-bbbb-cccc"
BOOK = "# Packages\n\n" + wait.SECTION + "\nWords.\n\n" + "\n".join(wait.HEADING) + "\n\n## After\n\nThe end.\n"


@pytest.fixture(autouse=True)
def no_setting(monkeypatch):
    monkeypatch.delenv(wait.NAME, raising=False)


# ---- the setting ----

@pytest.mark.parametrize("env, expected", [({}, 7), ({"PACKAGE_WAIT_DAYS": ""}, 7), ({"PACKAGE_WAIT_DAYS": "0"}, 0), ({"PACKAGE_WAIT_DAYS": " 14 "}, 14), ({"PACKAGE_WAIT_DAYS": "90"}, 90)])
def test_the_setting(env, expected):
    assert wait.days(env) == expected


@pytest.mark.parametrize("value", ["91", "-1", "7.5", "seven", "off", "1e1", "٧", "7 days"])
def test_a_bad_setting_stops_with_an_error_and_is_not_guessed(value, index, monkeypatch, capsys):
    with pytest.raises(wait.Invalid, match="PACKAGE_WAIT_DAYS must be a whole number from 0 to 90"):
        wait.days({"PACKAGE_WAIT_DAYS": value})
    monkeypatch.setenv(wait.NAME, value)
    with pytest.raises(SystemExit, match="PACKAGE_WAIT_DAYS must be"):
        lock.main([], NOW)
    assert toolbox.main(["markitdown"], date(2026, 12, 30)) == 1
    said = capsys.readouterr()
    assert said.out == "" and "PACKAGE_WAIT_DAYS must be" in said.err and "Nothing is switched on." in said.err


def test_the_setting_is_read_in_one_place_and_described():
    readers = [path.name for folder in ("tools", "app") for path in (ROOT / folder).rglob("*.py") if re.search(r"environ|getenv", path.read_text(encoding="utf-8")) and "PACKAGE_WAIT_DAYS" in path.read_text(encoding="utf-8")]
    assert readers == ["package_wait.py"]
    assert f"| `PACKAGE_WAIT_DAYS` | `{wait.DEFAULT}` |" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "`PACKAGE_WAIT_DAYS`" in next(line for line in (ROOT / "team" / "rules.md").read_text(encoding="utf-8").splitlines() if line.startswith("| 9 |"))


def test_the_tools_start_as_commands():
    for tool, said in (("lock.py", "--urgent"), ("toolbox.py", "--project")):
        run = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tools" / tool), "--help"], capture_output=True, text=True, cwd="/")
        assert run.returncode == 0 and said in run.stdout, run.stderr


# ---- tools/lock.py ----

@pytest.fixture
def index(tmp_path, monkeypatch):
    """A made-up index and a made-up pip that takes the newest version it is not told to leave out."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "packages.md").write_text(BOOK, encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("direct==1.0\n", encoding="utf-8")
    (tmp_path / "requirements-dev.txt").write_text("-r requirements.txt\n", encoding="utf-8")
    ages = {("direct", "1.0"): [100], ("In.direct", "2.0"): [100], ("In.direct", "2.1"): [3], ("In.direct", "2.2"): [1]}

    def resolve(source, held):
        newest = [version for name, version in ages if name == "In.direct" and (name, version) not in held]
        if not newest:
            raise subprocess.CalledProcessError(1, "pip")
        return [("direct", "1.0"), ("In.direct", newest[-1])]

    def files(name, version):
        return [{"digests": {"sha256": f"{number:064x}"}, "upload_time_iso_8601": (NOW - timedelta(days=age)).isoformat()} for number, age in enumerate(ages[name, version])]

    monkeypatch.setattr(lock, "ROOT", tmp_path)
    monkeypatch.setattr(lock, "resolve", resolve)
    monkeypatch.setattr(lock, "files", files)
    return ages, tmp_path


def locked(folder) -> str:
    return re.search(r"In\.direct==(\S+)", (folder / "requirements.lock").read_text(encoding="utf-8"))[1]


def test_a_new_version_is_held_back_and_the_lock_says_so(index, capsys):
    lock.main([], NOW)
    out = capsys.readouterr().out
    assert locked(index[1]) == "2.0" and "In.direct==2.0" in (index[1] / "requirements-dev.lock").read_text(encoding="utf-8")
    assert "held back: In.direct 2.2, until 2030-03-16 12:00 UTC (PACKAGE_WAIT_DAYS=7). Taken instead: 2.0." in out
    assert "held back: In.direct 2.1, until 2030-03-14 12:00 UTC (PACKAGE_WAIT_DAYS=7). Taken instead: 2.0." in out
    assert (index[1] / "docs" / "packages.md").read_text(encoding="utf-8") == BOOK


@pytest.mark.parametrize("days, taken", [("0", "2.2"), ("1", "2.2"), ("2", "2.1"), ("3", "2.1"), ("4", "2.0")])
def test_the_number_decides_to_the_day(index, monkeypatch, days, taken):
    monkeypatch.setenv(wait.NAME, days)
    lock.main([], NOW)
    assert locked(index[1]) == taken


def test_a_file_added_later_makes_an_old_version_new_again(index):
    index[0]["In.direct", "2.0"] = [100, 2]
    index[0]["In.direct", "1.9"] = [200]
    ordered = sorted(index[0].items(), key=lambda item: item[0][1]); index[0].clear(); index[0].update(ordered)
    lock.main([], NOW)
    assert locked(index[1]) == "1.9"


def test_a_version_that_we_named_is_never_replaced_in_silence(index):
    index[0]["direct", "1.0"] = [2]
    with pytest.raises(SystemExit, match=r"direct==1\.0 is named in the requirements and is too new until 2030-03-15"):
        lock.main([], NOW)
    assert not (index[1] / "requirements.lock").exists()


def test_it_never_asks_pip_for_ever(index, monkeypatch):
    monkeypatch.setattr(lock, "resolve", lambda source, held: [("In.direct", "2.2")])
    with pytest.raises(SystemExit, match="pip took a version that was held back: In.direct 2.2"):
        lock.main([], NOW)


def test_pip_is_told_what_to_leave_out(monkeypatch, tmp_path):
    def run(command, **_):
        told = Path(command[command.index("-c") + 1]).read_text(encoding="utf-8")
        assert told == "In.direct!=2.2\nother!=1.0\n" and "--dry-run" in command
        Path(command[command.index("--report") + 1]).write_text('{"install": [{"metadata": {"name": "x", "version": "1"}}]}', encoding="utf-8")
    monkeypatch.setattr(lock.subprocess, "run", run)
    assert lock.resolve(tmp_path / "requirements.txt", [("In.direct", "2.2"), ("other", "1.0")]) == [("x", "1")]


def test_when_nothing_old_enough_fits_it_says_what_was_held_back(index):
    index[0]["In.direct", "2.0"] = [5]
    with pytest.raises(SystemExit, match="Held back for being too new: In.direct 2.2, In.direct 2.1, In.direct 2.0"):
        lock.main([], NOW)
    assert not (index[1] / "requirements.lock").exists()


def test_an_urgent_fix_is_taken_printed_and_written_and_later_runs_find_it(index, capsys):
    lock.main(["--urgent", "in-direct==2.2", FIX], NOW)
    book = (index[1] / "docs" / "packages.md").read_text(encoding="utf-8")
    assert locked(index[1]) == "2.2" and f"URGENT: In.direct 2.2 is used before its waiting time is over, for {FIX}." in capsys.readouterr().out
    assert book == BOOK.replace(wait.HEADING[1] + "\n", wait.HEADING[1] + f"\n| in-direct | 2.2 | {FIX} | 2030-03-10 |\n")
    lock.main([], NOW)
    assert locked(index[1]) == "2.2" and "URGENT: In.direct 2.2" in capsys.readouterr().out
    lock.main(["--urgent", "in-direct==2.2", FIX], NOW)
    assert (index[1] / "docs" / "packages.md").read_text(encoding="utf-8") == book         # not written twice
    index[0]["In.direct", "2.3"] = [1]
    lock.main([], NOW)
    assert locked(index[1]) == "2.2"                                                       # one version, not the next one


@pytest.mark.parametrize("pin, advisory, message", [
    ("in-direct==2.2", "urgent", "an advisory number is needed"), ("in-direct==2.2", "", "an advisory number is needed"),
    ("in-direct", FIX, "is not one version"), ("in-direct>=2.2", FIX, "is not one version"), ("*==*", FIX, "is not one version"), ("in-direct==2.*", FIX, "is not one version"),
    ("other==1.0", FIX, "would not be used"), ("in-direct==2.1", FIX, None), ("direct==1.0", FIX, "needs no exception"),
])
def test_an_exception_names_one_version_and_its_advisory(index, pin, advisory, message):
    if message is None:                       # 2.2 is held back, and 2.1 is the one that was named
        lock.main(["--urgent", pin, advisory], NOW)
        assert locked(index[1]) == "2.1"
        return
    with pytest.raises(SystemExit, match=message):
        lock.main(["--urgent", pin, advisory], NOW)
    assert not (index[1] / "requirements.lock").exists() and (index[1] / "docs" / "packages.md").read_text(encoding="utf-8") == BOOK


@pytest.mark.parametrize("row", ["| in-direct | 2.2 | soon | 2030-03-10 |", "| in-direct | | " + FIX + " | 2030-03-10 |", "| * | 2.2 | " + FIX + " | 2030-03-10 |", "| in-direct | 2.2 |"])
def test_a_row_that_cannot_be_read_stops_the_tool(index, row):
    book = index[1] / "docs" / "packages.md"
    book.write_text(BOOK.replace(wait.HEADING[1] + "\n", wait.HEADING[1] + "\n" + row + "\n"), encoding="utf-8")
    with pytest.raises(SystemExit, match="cannot be read|an advisory number is needed"):
        lock.main([], NOW)


def test_the_real_document_has_the_table():
    text = (ROOT / "docs" / "packages.md").read_text(encoding="utf-8")
    before = wait.urgent(text)
    assert wait.urgent(wait.with_row(text, "some-package", "1.2.3", FIX, NOW.date())) == before | {("some-package", "1.2.3"): FIX}


# ---- tools/toolbox.py ----

HEAD = "## Made up\n\n| " + " | ".join(toolbox.COLUMNS) + " |\n|" + "---|" * len(toolbox.COLUMNS) + "\n"
ROW = "| new-tool | New | librarian | https://github.com/example/new-tool | package | - | checked: npm `new-tool` | 1.2.3 | {} | MIT | 2030-03-08 |\n"


def ask(tmp_path, monkeypatch, capsys, published, days=None, rows=""):
    table, book = tmp_path / "toolbox.md", tmp_path / "packages.md"
    table.write_text(HEAD + ROW.format(published), encoding="utf-8")
    book.write_text(BOOK.replace(wait.HEADING[1] + "\n", wait.HEADING[1] + "\n" + rows), encoding="utf-8")
    monkeypatch.setattr(wait, "DOCUMENT", book)
    if days is not None:
        monkeypatch.setenv(wait.NAME, days)
    code = toolbox.main(["new-tool"], NOW.date(), table)
    said = capsys.readouterr()
    return code, said.out, said.err


def test_a_tool_that_was_too_new_at_its_check_is_refused(tmp_path, monkeypatch, capsys):
    code, out, err = ask(tmp_path, monkeypatch, capsys, "2030-03-02")
    assert code == 1 and out == ""
    assert "new-tool 1.2.3 was published on 2030-03-02, less than 7 days before its check (PACKAGE_WAIT_DAYS). It can be checked again from 2030-03-09." in err
    assert ask(tmp_path, monkeypatch, capsys, "2030-03-01")[0] == 0                        # seven days
    assert ask(tmp_path, monkeypatch, capsys, "2030-03-01", days="8")[0] == 1
    assert ask(tmp_path, monkeypatch, capsys, "2030-03-08", days="0")[0] == 0


def test_an_urgent_tool_is_let_in_by_its_own_row_only(tmp_path, monkeypatch, capsys):
    code, out, _ = ask(tmp_path, monkeypatch, capsys, "2030-03-07", rows=f"| new-tool | 1.2.3 | {FIX} | 2030-03-08 |\n")
    assert code == 0 and f"URGENT: new-tool 1.2.3 is used before its waiting time is over, for {FIX}." in out
    for row in (f"| new-tool | 1.2.4 | {FIX} | 2030-03-08 |\n", f"| old-tool | 1.2.3 | {FIX} | 2030-03-08 |\n"):
        assert ask(tmp_path, monkeypatch, capsys, "2030-03-07", rows=row)[0] == 1
    code, _, err = ask(tmp_path, monkeypatch, capsys, "2030-03-07", rows="| new-tool | 1.2.3 | soon | 2030-03-08 |\n")
    assert code == 1 and "an advisory number is needed" in err


def test_the_real_tools_that_are_checked_had_waited():
    tools = toolbox.load((ROOT / "team" / "toolbox.md").read_text(encoding="utf-8"), date(2999, 1, 1))
    waited = {name: toolbox.early(tool, wait.DEFAULT, {}) for name, tool in tools.items() if tool["state"] == "checked"}
    assert waited and set(waited.values()) == {None}
    assert tools["graphify"]["state"] == tools["bob"]["state"] == "waiting"
