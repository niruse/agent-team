"""The board in a local folder: the source `folder`, the sample board and the writing tool (tools/board_file.py)."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest

from app import board, clock as clocks, folder, sources
from app.config import Settings, load_settings
from app.folder import FolderError, FolderSource
from app.store import BoardStore
from tests.conftest import ACCOUNT, FOLDER_ID, NOW, Clock, agent_file, make_client, task_file
from tools import board_file

ROOT = Path(__file__).parent.parent
SAMPLE = ROOT / "samples" / "board"
README = (ROOT / "README.md").read_text(encoding="utf-8")
FORMAT = (ROOT / "team" / "board-format.md").read_text(encoding="utf-8")
AGENT, TASK = agent_file()["description"], task_file()["description"]
SECRET = "outside-secret"      # stands in every file and path outside the board: it must appear nowhere


@pytest.fixture(params=[True, False], ids=["handles", "paths"], autouse=True)
def way(request, monkeypatch):
    """Both ways to open a file: relative to an open folder (Linux, Mac), and by path (Windows)."""
    if request.param and not folder.BY_HANDLE:
        pytest.skip("this system cannot open a file relative to a folder")
    monkeypatch.setattr(folder, "BY_HANDLE", request.param)
    monkeypatch.setattr(folder, "SECOND_LOOK", 0)
    return request.param


@pytest.fixture
def home(tmp_path):
    path = tmp_path / SECRET / "board"
    for part in ("agents", "tasks"):
        (path / part).mkdir(parents=True)
    (path / "agents" / "developer.json").write_text(AGENT, encoding="utf-8")
    (path / "tasks" / "T-002.json").write_text(json.dumps({**json.loads(TASK), "title": "Which day?"}), encoding="utf-8")
    return path


def settings(path, **over) -> Settings:
    return Settings(**{"board_source": "folder", "board_path": str(path), "open_board": True, **over})


def model(path) -> dict:
    files = FolderSource(str(path)).read()
    return board.build_board(files["agents"], files["tasks"])


def codes(built: dict) -> list[tuple[str, str]]:
    return [(p["id"], p["code"]) for p in built["problems"]]


# ---- reading ------------------------------------------------------------------------------------------

def test_a_folder_gives_the_same_board_as_drive(home):
    (home / "tasks" / "T-003 Named as on Drive.json").write_text(TASK, encoding="utf-8")
    built = model(home)
    drive = board.build_board([agent_file()], [task_file("T-002 Which day?"), task_file("T-003 Named as on Drive")])
    assert built == drive and built["problems"] == []


def test_a_part_that_is_switched_off_is_not_read(home):
    (home / "tasks" / "T-002.json").unlink()
    (home / "tasks").rmdir()
    assert FolderSource(str(home)).read(tasks=False)["tasks"] == []
    with pytest.raises(FolderError):
        FolderSource(str(home)).read()


def test_a_byte_order_mark_and_an_ending_in_capitals_are_fine(home):
    (home / "agents" / "writer.JSON").write_bytes(b"\xef\xbb\xbf" + AGENT.encode())
    built = model(home)
    assert [a["id"] for a in built["agents"]] == ["developer", "writer"] and built["problems"] == []


def test_what_is_not_a_record_is_left_out_and_said_once_in_the_log(home, caplog):
    for name in ("notes.txt", "developer.json.bak", ".hidden.json", ".developer.0a1b.tmp"):
        (home / "agents" / name).write_text(AGENT, encoding="utf-8")
    (home / "agents" / "old.json").mkdir()
    source = FolderSource(str(home))
    with caplog.at_level(logging.WARNING):
        assert [r["name"] for r in source.read()["agents"]] == ["developer"]
        source.read()
    assert [r.getMessage() for r in caplog.records] == ["folder: agents: 2 file(s) whose name does not end in .json; they are not read"]


@pytest.mark.parametrize("content, code", [
    (b"", "missing"), (b" \n", "missing"), (AGENT.encode()[:40], "not_json"), (b"[1, 2]", "not_object"),
    (b"\xff\xfe" + AGENT.encode("utf-16-le"), "not_json"), (b"\x00" * 50, "not_json"), (b"[" * 3999, "not_json"),
    (b" " * (folder.MAX_BYTES + 1), "too_long"), (b'{"a":"' + b"x" * 5000 + b'"}', "too_long"),
])
@pytest.mark.parametrize("part, name", [("agents", "broken"), ("tasks", "T-009")])
def test_a_broken_file_is_counted_and_the_rest_stays(home, part, name, content, code):
    (home / part / f"{name}.json").write_bytes(content)
    built = model(home)
    assert codes(built) == [(name, code)]
    assert len(built["agents"]) + len(built["tasks"]) == 3
    assert [i["invalid"] for i in built[part]].count(True) == 1


def test_a_huge_file_is_not_read_to_its_end(home, monkeypatch):
    with open(home / "agents" / "huge.json", "wb") as file:
        file.truncate(10 ** (9 if os.name == "nt" else 10))       # ten gigabytes that take no place on the disk; on Windows they do, so one
    taken, read = [], os.read
    monkeypatch.setattr(folder.os, "read", lambda fd, n: taken.append(n) or read(fd, n))
    assert codes(model(home)) == [("huge", "too_long")]
    assert max(taken) <= folder.MAX_BYTES + 1


def test_thousands_of_files_are_cut_and_the_log_says_so(home, monkeypatch, caplog):
    for number in range(3000):
        (home / "tasks" / f"T-{number + 1000}.json").write_text(TASK, encoding="utf-8")
    opened, whole = [], folder._content
    monkeypatch.setattr(folder, "_content", lambda at, name: opened.append(name) or whole(at, name))
    with caplog.at_level(logging.WARNING):
        tasks = FolderSource(str(home)).read(agents=False)["tasks"]
    assert len(tasks) == len(opened) == board.MAX_ITEMS and tasks[0]["name"] == "T-002 Which day?"
    assert "2501 file(s) more than the 500 that are shown" in caplog.text


def test_only_so_many_names_are_looked_at(home, monkeypatch, caplog):
    monkeypatch.setattr(folder, "MAX_LOOKED", 5)
    for number in range(50):
        (home / "agents" / f"a{number}.json").write_text(AGENT, encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        assert len(FolderSource(str(home)).read(tasks=False)["agents"]) == 5
    assert "there are more" in caplog.text


# ---- ways out of the folder ----------------------------------------------------------------------------

def outside(home: Path) -> Path:
    path = home.parent / f"{SECRET}.json"
    path.write_text(json.dumps({**json.loads(AGENT), "doing": SECRET, "title": SECRET}), encoding="utf-8")
    return path


def shown_everywhere(path, caplog) -> str:
    """Everything a visitor or a reader of the log can get to see."""
    with caplog.at_level(logging.DEBUG):
        client = make_client(settings(path))
        seen = "".join(client.get(address).text for address in ("/", "/office", "/api/board", "/healthz"))
    return seen + caplog.text


@pytest.mark.parametrize("kind", ["link", "link by ..", "hard link", "broken link", "pipe"])
def test_nothing_but_a_plain_file_of_the_folder_is_read(home, caplog, kind):
    if kind == "pipe" and not hasattr(os, "mkfifo"):
        pytest.skip("this system has no such files")
    away, here = outside(home), home / "agents" / "spy.json"
    if kind == "link":
        here.symlink_to(away)
    elif kind == "link by ..":
        here.symlink_to(Path("..") / ".." / away.name)
    elif kind == "hard link":
        os.link(away, here)
    elif kind == "broken link":
        here.symlink_to(home.parent / "nothing")
    else:
        os.mkfifo(here)       # opening it would wait for ever
    assert codes(model(home)) == [("spy", "missing")]
    text = shown_everywhere(home, caplog)
    assert SECRET not in text and "1 file(s) refused" in text


@pytest.mark.parametrize("target", ["outside", "inside"])
def test_a_folder_that_is_a_link_is_not_read(home, caplog, target):
    (home / "agents" / "developer.json").unlink()
    (home / "agents").rmdir()
    (home / "agents").symlink_to(outside(home).parent if target == "outside" else home / "tasks", target_is_directory=True)
    with pytest.raises(FolderError, match="agents' folder could not be opened: it is a link or not a folder"):
        FolderSource(str(home)).read()
    assert SECRET not in shown_everywhere(home, caplog)


def test_a_file_swapped_for_a_link_between_looking_and_opening(home, monkeypatch):
    away, here, real_open = outside(home), home / "agents" / "developer.json", os.open

    def swap(path, *args, **more):
        if str(path).endswith("developer.json"):
            here.unlink(missing_ok=True)
            here.symlink_to(away)
        return real_open(path, *args, **more)
    monkeypatch.setattr(folder.os, "open", swap)
    records = FolderSource(str(home)).read()["agents"]
    assert records == [{"name": "developer", "description": None}]


@pytest.mark.parametrize("way", [False], ids=["paths"], indirect=True)       # only for opening by path; a skipped test would stop the full run
def test_a_file_swapped_for_a_link_where_links_cannot_be_refused_at_opening(home, monkeypatch, way):
    """Windows has no "do not follow": there the file that was opened is compared with the one that was looked at."""
    monkeypatch.setattr(folder, "_FILE", folder._FILE & ~folder._NO_LINK)
    test_a_file_swapped_for_a_link_between_looking_and_opening(home, monkeypatch)


def test_the_folder_swapped_for_a_link_while_it_is_read(home, monkeypatch, way):
    away = home.parent / "away"
    away.mkdir()
    (away / "developer.json").write_text(json.dumps({"doing": SECRET}), encoding="utf-8")
    listed = FolderSource._names

    def swap(self, at, part):
        names = listed(self, at, part)
        (home / "agents").rename(home / "was")
        (home / "agents").symlink_to(away, target_is_directory=True)
        return names
    monkeypatch.setattr(FolderSource, "_names", swap)
    records = FolderSource(str(home)).read(tasks=False)["agents"]
    assert records == [{"name": "developer", "description": AGENT if way else None}]


@pytest.mark.skipif(os.name == "nt", reason="Windows does not allow such names")
def test_names_that_look_like_paths_stay_names(home):
    names = ["x\\..\\..\\y.json", "%2e%2e.json", "a\nb.json", "<img src=x onerror=alert(1)>.json"]
    if sys.platform != "darwin":       # a Mac refuses a name that is not UTF-8
        names.append(b"\xff.json".decode("utf-8", "surrogateescape"))
    for name in names:
        (home / "agents" / name).write_text(AGENT, encoding="utf-8")
    built = model(home)
    assert len(built["agents"]) == len(names) + 1 and {code for _, code in codes(built)} == {"bad_name"}
    client = make_client(settings(home))
    for page in ("/", "/office"):
        assert "<img src=x" not in client.get(page).text


def test_html_in_the_fields_stays_text(home):
    evil = "</script><img src=x onerror=alert(1)>"
    (home / "agents" / "developer.json").write_text(json.dumps({**json.loads(AGENT), "role": evil[:39], "doing": evil}), encoding="utf-8")
    (home / "tasks" / "T-002.json").write_text(json.dumps({**json.loads(TASK), "title": evil}), encoding="utf-8")
    client = make_client(settings(home))
    assert client.get("/api/board").json()["tasks"][0]["title"] == evil
    for page in ("/", "/office"):
        text = client.get(page).text
        assert "<img src=x" not in text and "onerror=alert" in text


def test_a_title_that_is_not_a_text_does_no_harm(home):
    for number, title in enumerate((None, 5, ["a"], {"a": 1}, "x" * 500, "a\u202eb\nc")):
        (home / "tasks" / f"T-{number + 10}.json").write_text(json.dumps({**json.loads(TASK), "title": title}), encoding="utf-8")
    titles = {t["id"]: t["title"] for t in model(home)["tasks"]}
    assert [titles[f"T-{n}"] for n in range(10, 14)] == [""] * 4
    assert len(titles["T-14"]) < board.MAX_NAME and titles["T-15"] == "a b c"


# ---- failures ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("spoil, says", [
    (lambda home: home.rename(home.parent / "gone"), "the folder of BOARD_PATH could not be opened: it is not there"),
    (lambda home: (home / "tasks").rename(home / "x"), "the board's 'tasks' folder could not be opened: it is not there"),
])
def test_a_board_that_goes_away_leaves_the_last_state_and_no_path_in_the_log(home, caplog, spoil, says):
    time = Clock()
    store = BoardStore(settings(home), monotonic=time.monotonic, now=time.now)
    assert store.snapshot()["stale"] is False
    spoil(home)
    time.tick(60)
    after = store.snapshot()
    assert after["stale"] and len(after["agents"]) == 1
    assert says in caplog.text and SECRET not in caplog.text + json.dumps(after) and "Traceback" not in caplog.text


@pytest.mark.parametrize("path", ["a\x00b", "nothing/here", __file__])
def test_a_path_that_is_no_folder_is_a_failed_read(path):
    with pytest.raises(FolderError) as caught:
        FolderSource(path).read()
    assert caught.value.__cause__ is None and "nothing" not in str(caught.value) and "test_folder" not in str(caught.value)


def test_a_file_that_may_not_be_read_or_fails_is_one_faulty_record(home, monkeypatch, caplog):
    whole = folder._content
    for error in (PermissionError(13, "no", SECRET), OSError(5, "no", SECRET)):
        def fail(at, name):
            if name == "developer.json":
                raise error
            return whole(at, name)
        monkeypatch.setattr(folder, "_content", fail)
        built = model(home)
        assert codes(built) == [("developer", "missing")] and len(built["tasks"]) == 1
    assert caplog.text.count("1 file(s) could not be opened or read") == 2 and SECRET not in caplog.text


@pytest.mark.parametrize("first", [b"", PermissionError()])
def test_a_file_that_is_being_written_gets_a_second_look(home, monkeypatch, first):
    whole, seen = folder._content, []

    def busy_once(at, name):
        seen.append(name)
        if name == "developer.json" and seen.count(name) == 1:
            if isinstance(first, Exception):
                raise first
            return first
        return whole(at, name)
    monkeypatch.setattr(folder, "_content", busy_once)
    assert model(home)["problems"] == [] and seen.count("developer.json") == 2


def test_a_file_taken_away_while_the_folder_is_read_is_simply_gone(home, monkeypatch):
    listed = FolderSource._names
    monkeypatch.setattr(FolderSource, "_names", lambda self, at, part: listed(self, at, part) + ["gone.json"])
    built = model(home)
    assert len(built["agents"]) == 1 and built["problems"] == []


@pytest.mark.skipif(not Path("/proc/self/fd").is_dir(), reason="counts open files where the system shows them")
def test_no_file_stays_open(home):
    (home / "agents" / "link.json").symlink_to(outside(home))
    source, before = FolderSource(str(home)), len(os.listdir("/proc/self/fd"))
    for _ in range(20):
        source.read()
    assert len(os.listdir("/proc/self/fd")) == before


# ---- the setting ---------------------------------------------------------------------------------------

def test_the_setting_chooses_the_folder_and_drops_a_key_that_was_left(home):
    chosen = load_settings({"BOARD_SOURCE": "folder", "BOARD_PATH": str(home), "BOARD_FOLDER_ID": FOLDER_ID,
                            "GOOGLE_SERVICE_ACCOUNT_JSON": json.dumps(ACCOUNT)})
    assert (chosen.board_source, chosen.board_path, chosen.service_account, chosen.board_folder_id) == ("folder", str(home), None, "")
    assert chosen.closed and chosen.notes == () and SECRET not in repr(chosen)      # closed until a token or OPEN_BOARD
    assert isinstance(sources.make_source(chosen), FolderSource)


@pytest.mark.parametrize("env, source", [
    ({"BOARD_SOURCE": "folder"}, "demo"), ({"BOARD_SOURCE": "folder", "BOARD_PATH": f"{SECRET}\nx"}, "demo"),
    ({"BOARD_PATH": SECRET}, "demo"),       # a path alone switches nothing on
])
def test_without_both_settings_it_is_the_demo_and_the_log_says_why(env, source, caplog):
    chosen = load_settings(env)
    assert chosen.board_source == source and chosen.board_path == "" and len(chosen.notes) == 1
    assert "BOARD_PATH" in caplog.text and SECRET not in caplog.text


def test_an_open_folder_board_answers_only_to_the_names_of_this_computer(home):
    """A web page that points its own name at 127.0.0.1 reaches the service, but its requests carry its own name."""
    env = {"BOARD_SOURCE": "folder", "BOARD_PATH": str(home), "OPEN_BOARD": "on"}
    for given in ({}, {"ALLOWED_HOSTS": " , "}, {"ALLOWED_HOSTS": "bad host!"}):
        client = make_client(load_settings({**env, **given}))
        for host in ("127.0.0.1:8000", "localhost", "LOCALHOST:8000", "[::1]", "[::1]:8000"):
            assert client.get("/api/board", headers={"host": host}).status_code == 200, host
        for host in ("evil.example.com", "evil.example.com:8000", "127.0.0.1.example.com", "[::2]", "[::1", "[::1]x", "[::1].example.com", "[::1]:x"):
            for address in ("/", "/office", "/api/board"):
                answer = client.get(address, headers={"host": host})
                assert answer.status_code == 400 and "developer" not in answer.text, host
    client = make_client(load_settings({**env, "ALLOWED_HOSTS": "board.example.com"}))       # a name that was chosen counts alone
    assert client.get("/api/board", headers={"host": "board.example.com"}).status_code == 200
    assert client.get("/api/board", headers={"host": "localhost"}).status_code == 400
    assert load_settings({}).allowed_hosts == ()       # the demo and Drive: as before


# ---- the sample board ----------------------------------------------------------------------------------

def sample(part: str) -> dict[str, dict]:
    return {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in sorted((SAMPLE / part).iterdir())}


def table(section: str) -> set[str]:
    """The fields named in the table of a section of board-format.md that are not optional."""
    rows = [line for line in FORMAT.split(f"## {section}\n")[1].split("\n## ")[0].splitlines() if line.startswith("| `")]
    return {name for row in rows if "Optional." not in row for name in re.findall(r"`(\w+)`", row.split("|")[1])}


@pytest.mark.parametrize("years", [0, 3, 30])
def test_the_sample_is_a_healthy_board_today_and_in_years(years):
    now = lambda: NOW.replace(year=2027 + years)
    shown = BoardStore(settings(SAMPLE), now=now).snapshot("en")
    assert shown["problems"] == [] and not shown["stale"] and shown["mode"] == "live"
    assert len(shown["agents"]) == 5 and len(shown["tasks"]) == 6
    assert [t["id"] for t in shown["tasks"] if t["overdue"] or t["late_min"]] == []
    assert {"working", "blocked", "meeting", "idle"} == {a["state"] for a in shown["agents"]}
    assert {"todo", "doing", "done", "blocked"} == {t["status"] for t in shown["tasks"]}


def test_the_sample_has_every_field_of_the_format_and_fits_together():
    agents, tasks, meetings = sample("agents"), sample("tasks"), sample("meetings")
    for state in agents.values():
        assert table("Agent file") <= set(state)
        assert state["task"] is None or state["task"] in tasks
    for state in tasks.values():
        assert table("Task file") | {"title"} == set(state)
        assert {state["owner"], state["reviewer"]} <= set(agents) and state["owner"] != state["reviewer"]
    lines = {name: state for name, state in meetings.items() if name.count("-") == 2}
    examples = [set(json.loads(found)) for found in re.findall(r"```json\n(.*)\n```", FORMAT.split("## Meetings\n")[1].split("\n## ")[0])]
    for name, state in meetings.items():
        assert set(state) == (examples[1] if name in lines else examples[0] | {"title"})
        assert name[:5] in meetings
    assert lines and all(state["by"] in agents for state in lines.values())
    assert any({"role_en", "role_he", "dept_en", "dept_he"} <= set(state) for state in agents.values())


def test_the_sample_permits_nothing_and_holds_nothing_else():
    assert sorted(path.name for path in SAMPLE.iterdir()) == ["agents", "meetings", "tasks"]
    for path in SAMPLE.rglob("*"):
        ends = b"\r\n" if os.name == "nt" else b"\n"       # git may give the files Windows line ends there
        assert path.is_dir() or path.suffix == ".json" and path.read_bytes().replace(ends, b"\n") == path.read_text(encoding="utf-8").encode()


def test_the_page_shows_the_sample_in_both_languages():
    client = make_client(settings(SAMPLE))
    for lang, role in (("en", "Plant expert"), ("he", "ייעוץ צמחים")):
        text = client.get(f"/?lang={lang}").text
        assert role in text and "Opening hours: which days?" in text and "עצות לגינה בקיץ" in text


# ---- the writing tool ----------------------------------------------------------------------------------

def write(home, *args: str, state: object = None) -> subprocess.CompletedProcess:
    text = state if isinstance(state, bytes) else json.dumps(state or {"doing": "עובדים"}).encode()
    return subprocess.run([sys.executable, str(ROOT / "tools" / "board_file.py"), str(home), *args, "--from", "-"], input=text, capture_output=True)


def test_the_tool_writes_what_the_service_reads(home):
    before = datetime.now(timezone.utc) - timedelta(seconds=2)
    fields = {**json.loads(TASK), "title": "כותרת: חדשה?"}
    assert write(home, "tasks", "T-002", "--now", state=fields).returncode == 0
    task = model(home)["tasks"][0]
    assert task["title"] == "כותרת: חדשה?" and not task["faults"]
    assert before <= datetime.fromisoformat(task["updated"]) <= datetime.now(timezone.utc)
    assert (home / "tasks" / "T-002.json").read_bytes().count(b"\n") == 1
    assert sorted(os.listdir(home / "tasks")) == ["T-002.json"]


@pytest.mark.parametrize("args, state, says", [
    (("agents", "../../x"), None, b"its id"), (("agents", "/etc/x"), None, b"its id"), (("agents", "con"), None, b"its id"),
    (("tasks", "T-002 Title"), None, b"its number"), (("tasks", "..\\T-1"), None, b"its number"), (("meetings", "x"), None, b"number"),
    (("meetings", "M-001"), None, b"no folder meetings"), (("rules", "permissions"), None, b"invalid choice"),
    (("projects", "settings"), None, b"invalid choice"), (("permissions-ended", "E-001-all"), None, b"invalid choice"),
    (("agents", "developer"), b"{half", b"not JSON"), (("agents", "developer"), b"[1]", b"one JSON object"),
    (("agents", "developer"), b'{"a":NaN}', b"not JSON"), (("agents", "developer"), b'{"a":"\\ud800"}', b"not JSON"),
    (("agents", "developer"), b"\xff", b"not UTF-8"), (("agents", "developer"), {"doing": "x" * 5000}, b"at most 4000"),
    (("tasks", "T-003"), None, b"another file for T-003"),
])
def test_the_tool_writes_nothing_when_something_is_wrong(home, args, state, says):
    (home / "tasks" / "T-003 Older name.json").write_text(TASK, encoding="utf-8")
    files = lambda: {path: path.read_bytes() for path in home.parent.rglob("*") if path.is_file()}
    before, done = files(), write(home, *args, state=state)
    assert done.returncode != 0 and says in done.stderr and b"Traceback" not in done.stderr and files() == before


def test_the_tool_does_not_write_through_a_link(home):
    away = home.parent / "away"
    away.mkdir()
    (home / "meetings").symlink_to(away, target_is_directory=True)
    assert write(home, "meetings", "M-001").returncode == 1 and not list(away.iterdir())
    outside(home)
    (home / "agents" / "spy.json").symlink_to(home.parent / f"{SECRET}.json")
    was = outside(home).read_bytes()
    assert write(home, "agents", "spy").returncode == 0       # the link itself is replaced by a file
    assert outside(home).read_bytes() == was and not (home / "agents" / "spy.json").is_symlink()


def test_the_tool_waits_for_a_reader_and_cleans_up_when_it_gives_up(home, monkeypatch):
    target, real, tries = home / "agents" / "developer.json", os.replace, []

    def refuse(times):
        def replace(*args):
            tries.append(1)
            if len(tries) <= times:
                raise PermissionError
            return real(*args)
        tries.clear()
        monkeypatch.setattr(board_file.os, "replace", replace)
    monkeypatch.setattr(board_file, "PAUSE", 0)
    refuse(3)
    board_file.write(target, "{}")
    assert target.read_text() == "{}\n"
    refuse(10 ** 6)
    with pytest.raises(PermissionError):
        board_file.write(target, '{"a":1}')
    assert target.read_text() == "{}\n" and os.listdir(home / "agents") == ["developer.json"]


def test_a_file_that_is_replaced_all_the_time_is_never_read_half(home):
    """Two states of very different length, written as fast as possible while the board is read."""
    short, long = AGENT, json.dumps({**json.loads(AGENT), "lessons": ["x" * 190] * 5})
    target, stop, faults = home / "agents" / "developer.json", threading.Event(), []

    def writer():
        try:
            while not stop.is_set():
                board_file.write(target, short)
                board_file.write(target, long)
        except Exception as exc:       # a writer that died would make the test prove nothing
            faults.append(exc)
    thread, source, seen = threading.Thread(target=writer), FolderSource(str(home)), set()
    thread.start()
    try:
        for _ in range(3000):
            for record in source.read(tasks=False)["agents"]:
                seen.add((record["description"] or "").strip())
            if {short, long} <= seen and _ > 300:
                break
    finally:
        stop.set()
        thread.join()
    assert faults == [] and seen == {short, long}


def test_the_tool_and_the_service_agree():
    assert board_file.LONGEST == board.MAX_DESCRIPTION
    for name in ("developer", "a-1_b", "x" * 32, "x" * 33, "1a", "A"):
        assert bool(board_file.NAMES["agents"].fullmatch(name)) == bool(board.AGENT_ID_RE.match(name)), name
    for name in ("T-1", "T-000001", "T-0000001", "t-1"):
        assert bool(board_file.NAMES["tasks"].fullmatch(name)) == bool(board.TASK_NAME_RE.match(name)), name


@pytest.mark.skipif(os.name == "nt", reason="Windows has other rights")
def test_the_tool_keeps_a_files_rights_and_a_new_file_is_its_writers_alone(home):
    target, mode = home / "agents" / "developer.json", lambda path: path.stat().st_mode & 0o777
    for rights in (0o640, 0o644, 0o600):
        target.chmod(rights)
        board_file.write(target, "{}")
        assert mode(target) == rights
    board_file.write(home / "agents" / "writer.json", "{}")
    outside(home).chmod(0o666)
    (home / "agents" / "spy.json").symlink_to(home.parent / f"{SECRET}.json")
    board_file.write(home / "agents" / "spy.json", "{}")
    assert mode(home / "agents" / "writer.json") == mode(home / "agents" / "spy.json") == 0o600


def test_only_plain_digits_make_a_number(home):
    """Digits of another script look alike and would be a second name for the same number."""
    strange = "T-\u0660\u0660\u0662"
    assert write(home, "tasks", strange).returncode == 1 and write(home, "meetings", strange.replace("T", "M")).returncode == 1
    assert write(home, "tasks", "T-002", state=json.loads(TASK)).returncode == 0
    (home / "tasks" / f"{strange}.json").write_text(json.dumps({**json.loads(TASK), "title": "Title"}), encoding="utf-8")
    assert strange in [record["name"] for record in FolderSource(str(home)).read()["tasks"]]       # not taken for a number: no title is added


# ---- Windows has no time zone database ------------------------------------------------------------------

def test_the_time_is_right_without_a_time_zone_database(monkeypatch):
    try:
        real = ZoneInfo("Asia/Jerusalem")
    except ZoneInfoNotFoundError:
        pytest.skip("this system has no database to compare with")

    def missing(name):
        raise ZoneInfoNotFoundError(name)
    monkeypatch.setattr(clocks, "ZoneInfo", missing)
    own = clocks.israel()
    assert type(own) is clocks._Israel
    moment = datetime(2024, 1, 1, tzinfo=timezone.utc)
    while moment.year < 2037:
        here, there = moment.astimezone(own), moment.astimezone(real)
        assert (here.replace(tzinfo=None), here.fold, here.utcoffset(), here.dst(), here.tzname()) == \
               (there.replace(tzinfo=None), there.fold, there.utcoffset(), there.dst(), there.tzname()), moment
        assert here.astimezone(timezone.utc) == moment
        moment += timedelta(hours=1 if moment.month in (3, 10) else 25)       # the clock changes in March and October


# ---- the documents -------------------------------------------------------------------------------------

def test_the_documents_name_the_real_limits_and_warn_about_render():
    part = " ".join(README.split("### On your own computer, without a Google account\n")[1].split("\n## ")[0].split())
    assert f"at most {board.MAX_ITEMS} of each" in part and f"none longer than {board.MAX_DESCRIPTION:,} characters" in part
    for words in ("Windows", "Mac", "Linux", "BOARD_SOURCE", "BOARD_PATH", "OPEN_BOARD", "ALLOWED_HOSTS", "tools/board_file.py",
                  "Not on Render's free plan.", "The disk there is erased at each start"):
        assert words in part, words
    assert part.count("--port 8000") == 2 and part.count("--host 0.0.0.0") == 1       # only in the warning
    assert "folder" not in re.findall(r"key: BOARD_SOURCE\n\s+value: (\w+)", (ROOT / "render.yaml").read_text(encoding="utf-8"))
