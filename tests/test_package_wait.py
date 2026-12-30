"""Rule 9: a new version waits PACKAGE_WAIT_DAYS before it is used. No network: pip and the index are stand-ins."""
import io
import json
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

import pytest

from tools import lock, toolbox

wait = toolbox.package_wait
ROOT = Path(__file__).parent.parent
NOW = datetime(2030, 3, 10, 12, 0, tzinfo=timezone.utc)
FIX = "GHSA-aaaa-bbbb-cccc"
BOOK = "# Packages\n\n" + wait.SECTION + "\nWords.\n\n" + "\n".join(wait.HEADING) + "\n\n## After\n\nThe end.\n"


@pytest.fixture(autouse=True)
def no_setting(monkeypatch, tmp_path):
    """No setting, and nothing real within reach: the tool writes files, and a fault in it must not change ours."""
    monkeypatch.delenv(wait.NAME, raising=False)
    monkeypatch.setattr(lock, "ROOT", tmp_path / "nowhere")


@pytest.fixture(autouse=True, scope="module")
def our_own_files_stay_as_they_are():
    files = [ROOT / name for name in ("requirements.lock", "requirements-dev.lock", "requirements.txt", "requirements-dev.txt", "docs/packages.md", "team/toolbox.md")]
    before = [path.read_bytes() for path in files]
    yield
    changed = [path.name for path, was in zip(files, before) if path.read_bytes() != was]
    for path, was in zip(files, before):
        path.write_bytes(was)
    assert changed == [], "a test of the package tools changed the real files"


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


def test_the_tools_start_as_commands(tmp_path):
    """A copy is started: a lock tool that does not stop at --help would write the lock files beside it."""
    shutil.copytree(ROOT / "tools", tmp_path / "tools")
    for tool, said in (("lock.py", "--urgent"), ("toolbox.py", "--project")):
        run = subprocess.run([sys.executable, "-I", "-B", str(tmp_path / "tools" / tool), "--help"], capture_output=True, text=True, cwd=tmp_path)
        assert run.returncode == 0 and said in run.stdout, run.stderr


# ---- tools/lock.py ----

class Index:
    """A made-up PyPI, a made-up OSV, and a made-up pip that takes the newest version it is not told to leave out."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.clock, self.answers, self.asked = folder, format_datetime(NOW), True, []
        # {(package, version): how many days ago each of its files came}. In the order of the versions: pip takes the last
        self.ages = {("direct", "1.0"): [100], ("In.direct", "2.0"): [100], ("In.direct", "2.1"): [3], ("In.direct", "2.2"): [1]}
        self.withdrawn: set[str] = set()
        self.known = {("in-direct", "2.0"): [{"id": "PYSEC-2030-7", "aliases": [FIX, "CVE-2030-11111"]}]}

    def digest(self, name: str, version: str, number: int) -> str:
        return f"{list(name.encode() + version.encode())!r}{number}".encode().hex()[-64:].rjust(64, "0")

    def resolve(self, source, held, text=None):
        newest = [version for name, version in self.ages if name == "In.direct" and (name, version) not in held]
        if not newest:
            raise subprocess.CalledProcessError(1, "pip")
        return [("direct", "1.0"), ("In.direct", newest[-1])]

    def files(self, name, version) -> list[dict]:
        return [{"filename": f"file-{number}", "digests": {"sha256": self.digest(name, version, number)}, "yanked": self.digest(name, version, number) in self.withdrawn,
                 "upload_time_iso_8601": (NOW - timedelta(days=age)).isoformat() if isinstance(age, (int, float)) else age} for number, age in enumerate(self.ages[name, version])]

    def open(self, request, timeout):
        """Stands where urllib is, so that nothing here can reach the network."""
        address = request if isinstance(request, str) else request.full_url
        if address.startswith("https://pypi.org/pypi/"):
            _, name, version, _ = address.removeprefix("https://pypi.org").strip("/").split("/")
            answer = io.BytesIO(json.dumps({"urls": self.files(name, version)}).encode())
            answer.headers = {"Date": self.clock} if self.clock else {}
            return answer
        assert address == "https://api.osv.dev/v1/query"
        question = json.loads(request.data)
        name, version = question["package"]["name"], question.get("version")
        assert question["package"]["ecosystem"] == "PyPI"
        self.asked.append((name, version))
        if self.answers is not True:
            raise self.answers
        found = [one for (package, at), listed in self.known.items() if package == name and version == at for one in listed]
        return io.BytesIO(json.dumps({"vulns": found} if found else {}).encode())

    def lock(self, version: str, header: str = "") -> str:
        """The two lock files as they are now, with this version in them. Returns their text."""
        lines = [header] if header else []
        for name, at in (("direct", "1.0"), ("In.direct", version)):
            digests = [self.digest(name, at, number) for number in range(len(self.ages.get((name, at), [1])))]
            lines += [f"{name}=={at} \\", *(f"    --hash=sha256:{one}" + (" \\" if one != digests[-1] else "") for one in digests)]
        for target in ("requirements.lock", "requirements-dev.lock"):
            (self.folder / target).write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.text()

    def text(self) -> str:
        return (self.folder / "requirements.lock").read_text(encoding="utf-8")

    def book(self, *rows: str) -> None:
        (self.folder / "docs" / "packages.md").write_text(BOOK.replace(wait.HEADING[1] + "\n", "\n".join([wait.HEADING[1], *rows]) + "\n"), encoding="utf-8")

    def __getitem__(self, place):
        return (self.ages, self.folder)[place]


@pytest.fixture
def index(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    (tmp_path / "requirements.txt").write_text("direct==1.0\n", encoding="utf-8")
    (tmp_path / "requirements-dev.txt").write_text("-r requirements.txt\n", encoding="utf-8")
    made = Index(tmp_path)
    made.book()
    monkeypatch.setattr(lock, "ROOT", tmp_path)
    monkeypatch.setattr(lock, "resolve", made.resolve)
    monkeypatch.setattr(lock.urllib.request, "urlopen", made.open)
    return made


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
    monkeypatch.setattr(lock, "resolve", lambda source, held, text=None: [("In.direct", "2.2")])
    with pytest.raises(SystemExit, match="pip took a version that was held back: In.direct 2.2"):
        lock.main([], NOW)


def test_pip_is_told_what_to_leave_out(monkeypatch, tmp_path):
    def run(command, **_):
        told = Path(command[command.index("-c") + 1]).read_text(encoding="utf-8")
        assert told == "In.direct!=2.2\nother!=1.0\n" and "--dry-run" in command
        assert "--only-binary=:all:" in command                # or a source package's own code runs to say what it needs
        Path(command[command.index("--report") + 1]).write_text('{"install": [{"metadata": {"name": "x", "version": "1"}}]}', encoding="utf-8")
    monkeypatch.setattr(lock.subprocess, "run", run)
    assert lock.resolve(tmp_path / "requirements.txt", [("In.direct", "2.2"), ("other", "1.0")]) == [("x", "1")]


def test_when_nothing_old_enough_fits_it_says_what_was_held_back(index):
    index[0]["In.direct", "2.0"] = [5]
    with pytest.raises(SystemExit, match="Held back for being too new: In.direct 2.2, In.direct 2.1, In.direct 2.0"):
        lock.main([], NOW)
    assert not (index[1] / "requirements.lock").exists()


def test_an_urgent_fix_is_taken_printed_and_written_and_later_runs_find_it(index, capsys):
    index.lock("2.0")
    lock.main(["--urgent", "in-direct==2.2", FIX], NOW)
    book = (index[1] / "docs" / "packages.md").read_text(encoding="utf-8")
    assert locked(index[1]) == "2.2" and f"URGENT: In.direct 2.2 is used before its waiting time is over, for {FIX}." in capsys.readouterr().out
    assert book == BOOK.replace(wait.HEADING[1] + "\n", wait.HEADING[1] + f"\n| in-direct | 2.2 | 2.0 | {FIX} | 2030-03-10 |\n")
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
    ("other==1.0", FIX, "is not locked yet"), ("in-direct==2.3", FIX, "would not be used"), ("in-direct==2.1", FIX, None), ("direct==1.0", FIX, "needs no exception"),
])
def test_an_exception_names_one_version_and_its_advisory(index, pin, advisory, message):
    before = index.lock("2.0")
    if message is None:                       # 2.2 is held back, and 2.1 is the one that was named
        lock.main(["--urgent", pin, advisory], NOW)
        assert locked(index[1]) == "2.1"
        return
    with pytest.raises(SystemExit, match=message):
        lock.main(["--urgent", pin, advisory], NOW)
    assert index.text() == before and (index[1] / "docs" / "packages.md").read_text(encoding="utf-8") == BOOK


@pytest.mark.parametrize("row", ["| in-direct | 2.2 | 2.0 | soon | 2030-03-10 |", "| in-direct | 2.2 | " + FIX + " | 2030-03-10 |", "| in-direct | 2.2 | - | " + FIX + " | 2030-03-10 |", "| in-direct | | 2.0 | " + FIX + " | 2030-03-10 |", "| * | 2.2 | 2.0 | " + FIX + " | 2030-03-10 |", "| in-direct | 2.2 |",
                                 "in-direct | 2.2 | 2.0 | " + FIX + " | 2030-03-10 |", "  | in-direct | 2.2 | 2.0 | " + FIX + " | 2030-03-10 |"])
def test_a_row_that_cannot_be_read_stops_the_tool(index, row):
    book = index[1] / "docs" / "packages.md"
    book.write_text(BOOK.replace(wait.HEADING[1] + "\n", wait.HEADING[1] + "\n" + row + "\n"), encoding="utf-8")
    with pytest.raises(SystemExit, match="cannot be read|an advisory number is needed"):
        lock.main([], NOW)


# ---- what the reviewer sent back ----

@pytest.mark.parametrize("version", ["2.1a1", "2.1b2", "2.1rc1", "2.1.dev3"])
def test_no_pre_release_is_taken_because_the_stable_one_waits(index, version):
    index.ages = {("direct", "1.0"): [100], ("In.direct", version): [50], ("In.direct", "2.2"): [1]}
    with pytest.raises(SystemExit, match=re.escape(f"In.direct {version} is a pre-release") + ".*Held back for being too new: In.direct 2.2"):
        lock.main([], NOW)
    assert not (index.folder / "requirements.lock").exists()
    (index.folder / "requirements-dev.txt").write_text(f"-r requirements.txt\nin_direct=={version}\n", encoding="utf-8")
    lock.main([], NOW)
    assert locked(index.folder) == version                               # named, exactly


def test_a_file_added_to_a_locked_version_changes_nothing_until_it_is_old_enough(index, capsys):
    index.ages = {("direct", "1.0"): [100], ("In.direct", "1.9"): [200], ("In.direct", "2.0"): [100]}
    index.lock("2.0")
    old, new = (index.digest("In.direct", "2.0", number) for number in (0, 1))
    index.ages["In.direct", "2.0"] = [100, 2]
    lock.main([], NOW)
    assert locked(index.folder) == "2.0" and old in index.text() and new not in index.text()
    assert "left out: 1 newer file(s) of In.direct 2.0, which is locked, until 2030-03-15 12:00 UTC." in capsys.readouterr().out
    index.ages["In.direct", "2.0"] = [107, 9]
    lock.main([], NOW)
    assert old in index.text() and new in index.text()


def test_a_raised_number_does_not_move_a_locked_version_down(index, monkeypatch):
    index.ages = {("direct", "1.0"): [100], ("In.direct", "2.0"): [100], ("In.direct", "2.1"): [10], ("In.direct", "2.2"): [1]}
    index.lock("2.1")
    monkeypatch.setenv(wait.NAME, "14")
    lock.main([], NOW)
    assert locked(index.folder) == "2.1" and wait.HEADER.format(10) in index.text()        # what is true of it, not what is asked


def test_it_stops_rather_than_go_below_the_locked_version(index):
    before = index.lock("2.0.5")                                         # it is not on the index any more
    with pytest.raises(SystemExit, match=r"In.direct would go down from 2.0.5, which is locked, to 2.0\. Held back for being too new: In.direct 2.2, In.direct 2.1"):
        lock.main([], NOW)
    assert index.text() == before
    (index.folder / "requirements-dev.txt").write_text("-r requirements.txt\nIn.direct==2.0\n", encoding="utf-8")
    lock.main([], NOW)
    assert locked(index.folder) == "2.0"                                 # somebody decided it


@pytest.mark.parametrize("how", ["gone", "withdrawn"])
def test_a_locked_file_that_is_no_longer_there_stops_the_tool(index, how):
    index.ages["In.direct", "2.0"] = [100, 100]
    before = index.lock("2.0")
    if how == "gone":
        index.ages["In.direct", "2.0"] = [100]
    else:
        index.withdrawn = {index.digest("In.direct", "2.0", 1)}
    with pytest.raises(SystemExit, match="In.direct 2.0: a file that is locked is no longer on the index"):
        lock.main([], NOW)
    assert index.text() == before


def test_the_lock_files_have_to_be_readable_and_agree(index):
    index.lock("2.0")
    (index.folder / "requirements-dev.lock").write_text(index.text().replace("In.direct==2.0", "In.direct==2.1"), encoding="utf-8")
    with pytest.raises(SystemExit, match="in-direct has no hashes, or is not the same in both"):
        lock.main([], NOW)
    index.lock("2.0", "In.direct>=2.0")
    with pytest.raises(SystemExit, match="this line cannot be read: In.direct>=2.0"):
        lock.main([], NOW)


@pytest.mark.parametrize("ahead", [timedelta(days=30), timedelta(days=-30), timedelta(days=1, minutes=1)])
def test_a_clock_that_is_wrong_lets_nothing_in(index, ahead):
    with pytest.raises(SystemExit, match="more than a day apart"):
        lock.main([], NOW + ahead)
    assert not (index.folder / "requirements.lock").exists()


def test_the_time_is_the_indexs_own(index):
    index.ages["In.direct", "2.2"] = [6.5]
    lock.main([], NOW + timedelta(hours=20))                             # by this computer's clock it would be old enough
    assert locked(index.folder) == "2.0"


@pytest.mark.parametrize("told", ["", "yesterday", "Sun, 10 Mar 2030 12:00:00 -0000"])
def test_an_index_that_does_not_say_the_time_stops_the_tool(index, told):
    index.clock = told
    with pytest.raises(SystemExit, match="did not say what time it is"):
        lock.main([], NOW)


@pytest.mark.parametrize("date_of_a_file", ["", "soon", None, "2030-03-01T00:00:00"])
def test_an_odd_date_is_reported_with_the_packages_name(index, date_of_a_file):
    index.ages["In.direct", "2.2"] = [date_of_a_file]
    with pytest.raises(SystemExit, match="In.direct 2.2: the index gives no readable date or hash for file-0"):
        lock.main([], NOW)


URGENT = ["--urgent", "in-direct==2.2", FIX]


def refused(index, args, message, version="2.0") -> None:
    before, book = index.lock(version), (index.folder / "docs" / "packages.md").read_text(encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        lock.main(args, NOW)
    assert index.text() == before and (index.folder / "docs" / "packages.md").read_text(encoding="utf-8") == book


def test_a_made_up_advisory_is_refused(index):
    index.known = {}
    refused(index, URGENT, f"{FIX} is not listed by OSV for In.direct 2.0")
    assert index.asked == [("in-direct", "2.0")]


def test_an_advisory_that_the_new_version_still_has_is_refused(index):
    index.known["in-direct", "2.2"] = [{"id": "GHSA-zzzz-zzzz-zzzz", "aliases": ["CVE-2030-11111"]}]      # the same fault under another number
    refused(index, URGENT, f"{FIX} is listed by OSV for In.direct 2.2 too")


def test_a_withdrawn_advisory_is_no_reason(index):
    index.known["in-direct", "2.0"][0]["withdrawn"] = "2030-03-09T00:00:00Z"
    refused(index, URGENT, "is not listed by OSV")


@pytest.mark.parametrize("answer", [OSError("down"), TimeoutError(), ValueError("not JSON")])
def test_without_an_answer_from_osv_nothing_is_written(index, answer):
    index.answers = answer
    refused(index, URGENT, "OSV gave no answer about In.direct 2.0")


@pytest.mark.parametrize("number", [FIX, "CVE-2030-11111", "PYSEC-2030-7"])
def test_an_advisory_is_found_by_any_of_its_numbers(index, number):
    index.lock("2.0")
    lock.main(["--urgent", "in-direct==2.2", number], NOW)
    assert locked(index.folder) == "2.2" and wait.HEADER.format(7) in index.text()


def test_a_row_written_by_hand_is_asked_about_too_until_its_time_is_over(index):
    row = "| in-direct | 2.2 | 2.0 | GHSA-made-made-made | 2030-03-10 |"
    index.book(row)
    refused(index, [], "GHSA-made-made-made is not listed by OSV for In.direct 2.0")
    refused(index, [], "GHSA-made-made-made is not listed by OSV for In.direct 2.0", version="2.2")
    index.ages["In.direct", "2.2"], index.asked = [7], []
    lock.main([], NOW)
    assert locked(index.folder) == "2.2" and index.asked == [("direct", "1.0"), ("in-direct", "2.2")]       # only whether they are malicious


def test_a_package_that_we_do_not_have_yet_is_never_urgent(index):
    with pytest.raises(SystemExit, match="in-direct is not locked yet"):
        lock.main(URGENT, NOW)
    index.book(f"| in-direct | 2.2 | 2.0 | {FIX} | 2030-03-10 |")
    with pytest.raises(SystemExit, match="In.direct 2.2: the package is not locked yet"):
        lock.main([], NOW)


def test_an_old_advisory_that_our_earlier_version_did_not_have_is_refused(index):
    """The review of 652831c2: once the new version was locked, an advisory of any version of the package was enough."""
    index.known = {("in-direct", "1.0"): [{"id": "GHSA-oldd-oldd-oldd"}]}
    index.book("| in-direct | 2.2 | 2.0 | GHSA-oldd-oldd-oldd | 2030-03-10 |")
    refused(index, [], "GHSA-oldd-oldd-oldd is not listed by OSV for In.direct 2.0", version="2.2")
    assert index.asked == [("in-direct", "2.0")]


def test_a_row_has_to_name_the_version_that_was_locked(index):
    index.book(f"| in-direct | 2.2 | 1.0 | {FIX} | 2030-03-10 |")
    refused(index, [], "says it is used instead of 1.0, and 2.0 is locked")


def test_a_row_is_not_overruled_by_another_number(index):
    index.book(f"| in-direct | 2.2 | 2.0 | {FIX} | 2030-03-10 |")
    refused(index, ["--urgent", "in-direct==2.2", "CVE-2030-11111"], f"stands in docs/packages.md for {FIX}")


WARNING = "WARNING: the waiting time is {} days, less than the default 7. Only the operator may lower it."


@pytest.mark.parametrize("days", ["0", "6", "7", "8"])
def test_a_lower_number_leaves_a_trace(index, tmp_path, monkeypatch, capsys, days):
    index.ages = {("direct", "1.0"): [100], ("In.direct", "2.0"): [100]}
    monkeypatch.setenv(wait.NAME, days)
    lock.main([], NOW)
    assert (WARNING.format(days) in capsys.readouterr().err) is (int(days) < 7)
    assert index.text().splitlines()[2] == wait.HEADER.format(days) == (index.folder / "requirements-dev.lock").read_text(encoding="utf-8").splitlines()[2]
    for published in ("2030-02-01", "2030-03-08"):                       # an answer of yes and one of no
        _, _, err = ask(tmp_path, monkeypatch, capsys, published, days=days)
        assert (WARNING.format(days) in err) is (int(days) < 7)


def test_the_trace_does_not_go_away_by_running_again_with_the_default(index, monkeypatch, capsys):
    monkeypatch.setenv(wait.NAME, "0")
    lock.main([], NOW)
    monkeypatch.delenv(wait.NAME)
    lock.main([], NOW)
    assert locked(index.folder) == "2.2" and wait.HEADER.format(1) in index.text()
    assert "kept: In.direct 2.2 is locked, though it has been out for 1 days only." in capsys.readouterr().out


# ---- the penetration test and the security review of 02e49cf ----

# Ways to hide text from a reader, from the penetration tester's list. {} is what is hidden, lines and all.
HIDDEN = ["<!--\n{}-->\n", "words <!-- a\n{} b -->\n", "<!-->\n{}\n", "<!-- never closed\n{}", "<?x\n{}?>\n", "<!X\n{}>\n", "<![CDATA[\n{}]]>\n", "<div hidden>\n{}</div>\n", "   <details>\n{}</details>\n",
          "words\n\n    ```\n\n```\n{}```\n", "``` a`b\n{}```\n", "- a\n\n  ```\n{}  ```\n", "```\n    ```\n{}```\n", "```\nwords\n   ```\n{}", "```\n{}",
          # from the vulnerability researcher's, of 94792c9
          "words <details>\n\n{}\n</details>\n", "words <div hidden>\n\n{}\n</div>\n", "`<details>`\n\n{}",
          # and of ebac4cd (M1b): only spaces and tabs make a line empty for Markdown, so this footnote goes on over a whole table
          *(f"[^x]: words\n{odd}\n" + "\n".join(wait.HEADING) + "\n{}" for odd in ("\u00a0", "\f"))]
RUNS_ON = ['[a]: /u "\n{}"\n', "[^x]: words\n{}"]          # the title of a link, or a footnote, that nobody uses: it goes on until an empty line

def spoil(index, change) -> None:
    """The index gives something odd about the package In.direct."""
    files = index.files
    index.files = lambda name, version: [change(one) if name == "In.direct" else one for one in files(name, version)]


@pytest.mark.parametrize("digest", ["a" * 64 + "\n--extra-index-url https://example.invalid/simple", "a" * 64 + "\n", "A" * 64, "a" * 63, "", "٣" * 64, 5, None, ["a"]])
def test_only_a_hash_is_written_as_a_hash(index, digest):
    """A line break in it wrote a line of its own into the lock file, which pip obeys."""
    spoil(index, lambda file: {**file, "digests": {"sha256": digest}})
    refused(index, [], "In.direct .*the index gives no readable date or hash")


@pytest.mark.parametrize("when", ["9999-12-31T23:59:59Z", "9999-12-31T23:59:59-14:00", "0001-01-01T00:00:00+14:00"])
def test_a_year_that_cannot_be_counted_with_is_said_plainly(index, when):
    spoil(index, lambda file: {**file, "upload_time_iso_8601": when})
    refused(index, [], "In.direct .*the index gives no readable date or hash")


def test_an_exception_that_is_not_needed_is_refused(index):
    """2.2 came today and 2.1 a month ago; both are free of the advisory, so there is no reason to hurry."""
    index.ages["In.direct", "2.1"] = [30]
    refused(index, URGENT, f"In.direct 2.2 is not needed for {FIX}: 2.1 has been out long enough and is free of it")
    index.book(f"| in-direct | 2.2 | 2.0 | {FIX} | 2030-03-10 |")                       # a row written by hand is no way round
    refused(index, [], "2.1 has been out long enough and is free of it")
    index.book()
    index.known["in-direct", "2.1"] = index.known["in-direct", "2.0"]                    # 2.1 has the fault too
    index.lock("2.0")
    lock.main(URGENT, NOW)
    assert locked(index.folder) == "2.2"


def test_an_older_version_with_a_fault_of_its_own_is_no_reason_to_refuse(index):
    index.ages["In.direct", "2.1"] = [30]
    index.known["in-direct", "2.1"] = [{"id": "MAL-2030-9"}]
    index.lock("2.0")
    lock.main(URGENT, NOW)
    assert locked(index.folder) == "2.2"


@pytest.mark.parametrize("answer", [{"code": 3, "message": "Invalid version"}, {"vulns": [], "error": "x"}, {"vulns": None}, {"vulns": {}}, [], None, "none", 0])
@pytest.mark.parametrize("about", ["2.0", "2.2"])
def test_an_answer_that_is_none_is_not_taken_for_a_clean_one(index, answer, about):
    """OSV's error, sent with status 200, read as "nothing is listed for the new version"."""
    usual = index.open
    index_open = lambda request, timeout: io.BytesIO(json.dumps(answer).encode()) if not isinstance(request, str) and json.loads(request.data)["version"] == about else usual(request, timeout)
    lock.urllib.request.urlopen = index_open           # the fixture's monkeypatch puts the real one back
    refused(index, URGENT, f"OSV gave no answer about In.direct {about}")


@pytest.mark.parametrize("listed", [{"id": "MAL-2030-9"}, {"id": "GHSA-zzzz-zzzz-zzzz"}, {"id": "GHSA-zzzz-zzzz-zzzz", "aliases": ["CVE-2030-22222"]}])
def test_a_new_version_with_another_fault_is_refused(index, listed):
    """T3: only the advisory's own number was looked for, so a version that is listed as malicious was let in."""
    index.known["in-direct", "2.2"] = [listed]
    refused(index, URGENT, f"OSV lists .*{listed['id']}.* for In.direct 2.2")


def test_a_fault_that_both_versions_have_is_no_reason_to_refuse_and_malware_always_is(index):
    both = {"id": "GHSA-yyyy-yyyy-yyyy", "aliases": ["CVE-2030-33333"]}
    index.known["in-direct", "2.0"].append(both)
    index.known["in-direct", "2.2"] = [{"id": "PYSEC-2030-8", "aliases": ["CVE-2030-33333"]}]
    index.lock("2.0")
    lock.main(URGENT, NOW)
    assert locked(index.folder) == "2.2"
    index.book()
    index.known["in-direct", "2.0"].append({"id": "MAL-2030-9"})
    index.known["in-direct", "2.2"] = [{"id": "MAL-2030-9"}]
    refused(index, URGENT, "OSV lists MAL-2030-9 for In.direct 2.2")


def test_a_malicious_version_can_be_left_at_once(index):
    index.known["in-direct", "2.0"] = [{"id": "MAL-2030-9"}]
    index.lock("2.0")
    lock.main(["--urgent", "in-direct==2.2", "MAL-2030-9"], NOW)
    assert locked(index.folder) == "2.2"


@pytest.mark.parametrize("version", ["1.2.3", "v1.2.3", "a" * 40, "1!2.0", "25"])
def test_a_row_takes_the_same_versions_as_the_toolbox(version):
    """The code review of 02e49cf (L2): team/toolbox.md allows v1.2.3 and a commit, and the row for it could not be read."""
    row = f"| some-tool | {version} | {version} | {FIX} | 2030-03-10 |\n"
    assert wait.urgent(BOOK.replace("\n\n## After", "\n" + row + "\n## After")) == {("some-tool", version): wait.Urgent(FIX, version)}


@pytest.mark.parametrize("row", ["| in-direct | 2.2 | 2.0 | {} | 9999-99-99 |", "| in-direct | 2.2 | 2.0 | {} | 2030-02-30 |", "| in-direct | 2.2 | 2.0 | {} | ٢٠٣٠-٠٣-١٠ |", "| in-direct | 2.2 | 2.0 | CVE-٢٠٣٠-١١١١١ | 2030-03-10 |",
                                 "| in-direct | ٢.٢ | 2.0 | {} | 2030-03-10 |", "| in-direct | 2.* | 2.0 | {} | 2030-03-10 |", "| in-direct | v2.x | 2.0 | {} | 2030-03-10 |"])
def test_a_row_has_a_real_date_and_latin_digits(index, row):
    index.book(row.format(FIX))
    refused(index, [], "cannot be read|an advisory number is needed")


@pytest.mark.parametrize("hidden", ["```\n{}\n```", "~~~\n{}\n~~~", "~~~ words\n```\n{}\n~~~~", "~~~~\n~~~\n{}\n~~~~"])
def test_a_row_that_no_reader_sees_permits_nothing(index, hidden):
    index.book("", hidden.format(f"| in-direct | 2.2 | 2.0 | {FIX} | 2030-03-10 |"))
    index.lock("2.0")
    lock.main([], NOW)
    assert locked(index.folder) == "2.0"


@pytest.mark.parametrize("hidden", HIDDEN + RUNS_ON)
def test_a_document_that_could_hide_a_row_is_refused(index, hidden):
    """The penetration test of 2f8303d (B): the program followed Markdown, and there was always one more way to hide a row."""
    index.book("", hidden.format(f"| in-direct | 2.2 | 2.0 | {FIX} | 2030-03-10 |\n"))
    refused(index, [], "docs/packages.md")


def test_what_osv_lists_besides_malicious_is_said_and_stops_nothing(index, capsys):
    index.known["direct", "1.0"] = [{"id": "PYSEC-2030-7", "aliases": ["CVE-2030-22222", "GHSA-zzzz-zzzz-zzzz"]}]
    lock.main([], NOW)
    assert "OSV lists GHSA-zzzz-zzzz-zzzz for direct 1.0." in capsys.readouterr().out


def test_a_row_is_never_written_where_nobody_sees_it(index):
    (index.folder / "docs" / "packages.md").write_text("```\n" + BOOK + "```\n" + BOOK, encoding="utf-8")
    refused(index, URGENT, "would not be seen")


# ---- the penetration test and the code review of 2f8303d ----

def named(index, version):
    (index.folder / "requirements.txt").write_text(f"direct==1.0\nIn.direct=={version}\n", encoding="utf-8")


def test_naming_the_version_is_no_way_round_the_question_whether_it_is_needed(index):
    index.ages["In.direct", "2.1"] = [30]
    named(index, "2.2")
    refused(index, URGENT, "is not needed for .*2.1 has been out long enough and is free of it")
    index.book(f"| in-direct | 2.2 | 2.0 | {FIX} | 2030-03-10 |")
    refused(index, [], "is not needed for .*2.1 has been out long enough and is free of it")
    index.book()
    index.known["in-direct", "2.1"] = index.known["in-direct", "2.0"]
    index.lock("2.0")
    lock.main(URGENT, NOW)                                                # named, and really needed
    assert locked(index.folder) == "2.2"


def test_when_it_cannot_be_found_out_whether_it_is_needed_it_stops(index, monkeypatch):
    usual = index.resolve

    def resolve(source, held, text=None):
        if text is not None:
            raise subprocess.CalledProcessError(1, "pip")
        return usual(source, held)
    monkeypatch.setattr(lock, "resolve", resolve)
    refused(index, URGENT, "That could not be found out: pip found no set of versions")


def test_only_the_packages_own_line_is_left_open(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("other==1.0\nIn_Direct[fast]==2.2 ; python_version > '3'\nin-direct-more==2.2\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("# words\n-r a.txt\nlast==3\n", encoding="utf-8")
    text = lock.loosened(tmp_path / "b.txt", lock.Locked("2.0", frozenset()), "in.direct")
    assert text.split("\n") == ["# words", "other==1.0", "In_Direct[fast]>=2.0 ; python_version > '3'", "in-direct-more==2.2", "last==3"]

    def run(command, **_):
        assert Path(command[command.index("-r") + 1]).read_text(encoding="utf-8") == text
        Path(command[command.index("--report") + 1]).write_text('{"install": []}', encoding="utf-8")
    monkeypatch.setattr(lock.subprocess, "run", run)
    assert lock.resolve(tmp_path / "b.txt", [], text) == []


@pytest.mark.parametrize("package, version", [("in-direct", "2.0"), ("direct", "1.0")])
def test_an_ordinary_run_stops_at_a_version_that_is_malicious(index, package, version):
    index.known[package, version] = [{"id": "GHSA-zzzz-zzzz-zzzz", "aliases": ["MAL-2030-9"]}]
    refused(index, [], "as malicious .MAL-2030-9.")


@pytest.mark.parametrize("listed", [{"id": 5}, {"id": None}, {"id": "A-1", "aliases": [5]}, {"id": "A-1", "aliases": "CVE-2030-1"}, {}, "x"])
def test_an_odd_advisory_is_said_plainly(index, listed):
    index.known["in-direct", "2.2"] = [listed]
    refused(index, URGENT, "OSV gave no answer about In.direct 2.2")


def test_the_message_about_a_missing_number_names_every_kind():
    with pytest.raises(wait.Invalid, match="GHSA-.*CVE-.*PYSEC-.*RUSTSEC-.*MAL-"):
        wait.entry("a", "1", "soon")


def test_the_real_lock_files_waited_long_enough():
    for _, target in lock.PAIRS:
        text = (ROOT / target).read_text(encoding="utf-8")
        found = re.findall("(?m)^" + re.escape(wait.HEADER).replace(r"\{\}", r"(\d+)") + "$", text)
        assert len(found) == 1 and int(found[0]) >= wait.DEFAULT, target


def test_who_may_change_the_number_is_written_everywhere():
    for name in ("team/rules.md", "README.md", "docs/packages.md"):
        text = re.sub(r"\s+", " ", (ROOT / name).read_text(encoding="utf-8"))
        assert "The team may raise the number; only the operator lowers it." in text, name


def test_the_real_document_has_the_table():
    text = (ROOT / "docs" / "packages.md").read_text(encoding="utf-8")
    before = wait.urgent(text)
    assert wait.urgent(wait.with_row(text, "some-package", "1.2.3", wait.Urgent(FIX, "1.2.2"), NOW.date())) == before | {("some-package", "1.2.3"): wait.Urgent(FIX, "1.2.2")}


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
    code, out, _ = ask(tmp_path, monkeypatch, capsys, "2030-03-07", rows=f"| new-tool | 1.2.3 | 1.2.2 | {FIX} | 2030-03-08 |\n")
    assert code == 0 and f"URGENT: new-tool 1.2.3 is used before its waiting time is over, for {FIX}." in out
    assert "The vulnerability researcher confirmed that number; this command works offline and did not." in out
    for row in (f"| new-tool | 1.2.4 | 1.2.2 | {FIX} | 2030-03-08 |\n", f"| old-tool | 1.2.3 | 1.2.2 | {FIX} | 2030-03-08 |\n"):
        assert ask(tmp_path, monkeypatch, capsys, "2030-03-07", rows=row)[0] == 1
    code, _, err = ask(tmp_path, monkeypatch, capsys, "2030-03-07", rows="| new-tool | 1.2.3 | 1.2.2 | soon | 2030-03-08 |\n")
    assert code == 1 and "an advisory number is needed" in err


def test_the_real_tools_that_are_checked_had_waited():
    tools = toolbox.load((ROOT / "team" / "toolbox.md").read_text(encoding="utf-8"), date(2999, 1, 1))
    waited = {name: toolbox.early(tool, wait.DEFAULT, {}) for name, tool in tools.items() if tool["state"] == "checked"}
    assert waited and set(waited.values()) == {None}
    assert tools["graphify"]["state"] == tools["bob"]["state"] == "waiting"
