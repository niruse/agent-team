"""The service as the README starts it, on a folder with sample files: a real process, a real folder, whichever system this is.
Also run on Windows and macOS (.github/workflows/folder-systems.yml); together with test_folder.py that is all that runs there."""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import folder, logreader, runs
from app.config import Settings
from app.store import BoardStore

ROOT = Path(__file__).parent.parent
HEBREW = "כותרת בעברית"


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "הלוח שלי"             # the folder itself has a Hebrew name and a space too
    shutil.copytree(ROOT / "samples" / "board", path)
    task = json.loads(next((path / "tasks").iterdir()).read_text(encoding="utf-8"))
    del task["title"]                        # a file that is named as on Drive: the title is in its name
    (path / "tasks" / f"T-050 {HEBREW}.json").write_text(json.dumps(task), encoding="utf-8")
    agent = json.loads((path / "agents" / "developer.json").read_text(encoding="utf-8"))
    lines = json.dumps({**agent, "doing": f"CRLF {HEBREW}"}, ensure_ascii=False, indent=2)
    (path / "agents" / "windows-editor.json").write_bytes(lines.replace("\n", "\r\n").encode())
    return path


class Service:
    def __init__(self, port: int, log: Path) -> None:
        self.port, self.log = port, log

    def get(self, address: str) -> str:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{address}", timeout=10) as answer:
            assert answer.status == 200
            return answer.read().decode("utf-8")

    def board(self) -> dict:
        return json.loads(self.get("/api/board"))

    def until(self, right, seconds: float = 45) -> dict:
        """The board is read anew every few seconds, so a change is there a moment later."""
        end = time.monotonic() + seconds
        while not right(board := self.board()):
            assert time.monotonic() < end, board["problems"]
            time.sleep(1)
        return board


@contextmanager
def started(home: Path, tmp_path: Path):
    with socket.create_server(("127.0.0.1", 0)) as free:
        port = free.getsockname()[1]
    env = {**os.environ, "BOARD_SOURCE": "folder", "BOARD_PATH": str(home), "OPEN_BOARD": "on", "ALLOWED_HOSTS": "127.0.0.1,localhost"}
    log = tmp_path / "service.log"
    with open(log, "wb") as out:
        running = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port), "--no-access-log"], cwd=ROOT, env=env, stdout=out, stderr=out)
    service = Service(port, log)
    try:
        end = time.monotonic() + 60
        while True:
            try:
                service.get("/healthz")
                break
            except (OSError, urllib.error.URLError):
                assert running.poll() is None and time.monotonic() < end, log.read_text(encoding="utf-8", errors="replace")
                time.sleep(0.3)
        yield service
    finally:
        running.terminate()
        running.wait(20)


@contextmanager
def held(command: list[str]):
    """A file that is open in another program, for as long as this lasts. The program says "open" when it has it."""
    other = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert other.stdout.readline().strip() == "open"
        yield
    finally:
        other.stdin.close()
        other.wait(20)
        other.stdout.close()


def agents(board: dict) -> dict[str, dict]:
    return {one["id"]: one for one in board["agents"]}


def test_the_service_shows_a_folder_with_a_hebrew_name_and_windows_line_ends(home, tmp_path):
    with started(home, tmp_path) as service:
        page, board = service.get("/"), service.board()
    assert board["problems"] == [] and not board["stale"] and board["mode"] == "live" and board["runs"] == []       # without the folder `runs`
    assert {one["id"]: one["title"] for one in board["tasks"]}["T-050"] == HEBREW
    assert agents(board)["windows-editor"]["doing"] == f"CRLF {HEBREW}" and f"CRLF {HEBREW}" in page and HEBREW in page
    said = service.log.read_text(encoding="utf-8", errors="replace")
    assert "Traceback" not in said and str(home) not in said and str(tmp_path) not in said


def write_run(home: Path, number: int = 1, minutes: int = 5, who: str = "developer", task: str = "T-002") -> Path:
    """A file of the work log with one open run, as a Windows editor would save it."""
    start = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    run = {"id": f"R-{start:%Y%m%d}-7f3a-{number}", "who": who, "task": task, "did": f"{HEBREW} {number}", "start": start.isoformat(timespec="seconds"), "end": None}
    path = home / "runs" / f"{start:%Y-%m-%d}-7f3a-{number:03d}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(json.dumps({"runs": [run]}, ensure_ascii=False, indent=2).replace("\n", "\r\n").encode())
    return path


def snapshot(home: Path) -> dict:
    return BoardStore(Settings(board_source="folder", board_path=str(home), open_board=True)).snapshot("en")


@pytest.fixture
def patient(monkeypatch):
    """A slow machine is no reason to go on without the work log."""
    monkeypatch.setattr(logreader, "WAIT", 30)


def codes(board: dict) -> list[tuple[str, str]]:
    return [(one["id"], one["code"]) for one in board["problems"]]


def test_the_work_log_says_who_works(home, tmp_path):
    """Hebrew in the path and in the text, Windows line ends, and one file open in another program that only reads it."""
    reads = "import sys; file = open(sys.argv[1], 'rb'); print('open', flush=True); sys.stdin.read()"
    path = write_run(home)
    write_run(home, 2, who="designer")       # the sample says that this one is free
    with held([sys.executable, "-c", reads, str(path)]), started(home, tmp_path) as service:
        board = service.until(lambda one: one["runs"])
        page = service.get("/")
    assert sorted(one["did"] for one in board["runs"]) == [f"{HEBREW} 1", f"{HEBREW} 2"] and codes(board) == [("designer", "log_differs")]
    assert (agents(board)["designer"]["state"], agents(board)["designer"]["doing"]) == ("working", f"{HEBREW} 2") and f"{HEBREW} 2" in page
    said = service.log.read_text(encoding="utf-8", errors="replace")
    assert "Traceback" not in said and str(home) not in said


def test_a_folder_of_the_work_log_that_is_a_link_is_not_read(home, tmp_path, patient):
    write_run(home)
    (home / "runs").rename(tmp_path / "away")
    if os.name == "nt":       # a junction: Windows lets everybody make one, and it leads away as a link does
        import _winapi
        _winapi.CreateJunction(str(tmp_path / "away"), str(home / "runs"))
    else:
        (home / "runs").symlink_to(tmp_path / "away", target_is_directory=True)
    assert (home / "runs").is_dir() and len(list((home / "runs").iterdir())) == 1       # it does lead there
    board = snapshot(home)
    assert board["runs"] == [] and codes(board) == [("", "log_unavailable")] and not board["stale"] and board["agents"]


def test_a_file_of_the_work_log_that_is_a_link_is_not_read(home, tmp_path, patient):
    path = write_run(home)
    path.rename(tmp_path / "away.json")
    try:
        path.symlink_to(tmp_path / "away.json")
    except OSError:
        if os.name != "nt":
            raise
        pytest.skip("this Windows account may not make links to files")
    board = snapshot(home)
    assert board["runs"] == [] and codes(board) == [(path.stem, "bad_run")]


def test_only_so_many_names_of_the_work_log_are_looked_at(home, monkeypatch, patient):
    for number in range(1, runs.MAX_FILES + 4):
        write_run(home, number, minutes=5)
    board = snapshot(home)
    assert len(board["runs"]) == runs.MAX_FILES and codes(board) == [("", "runs_left_out")]
    assert f"{HEBREW} 1" not in {one["did"] for one in board["runs"]} and f"{HEBREW} {runs.MAX_FILES + 3}" in {one["did"] for one in board["runs"]}
    monkeypatch.setattr(folder, "MAX_LOOKED", 50)
    board = snapshot(home)
    assert len(board["runs"]) == 50 and ("", "runs_left_out") in codes(board)


def test_a_file_that_another_program_reads_is_shown(home, tmp_path):
    reads = "import sys; file = open(sys.argv[1], 'rb'); print('open', flush=True); sys.stdin.read()"
    with held([sys.executable, "-c", reads, str(home / "agents" / "developer.json")]), started(home, tmp_path) as service:
        assert service.board()["problems"] == [] and agents(service.board())["developer"]["doing"]


if os.name == "nt":       # only Windows lets a program keep a file to itself; elsewhere there is no such test (a skipped one would stop the full run)
    def test_a_file_that_another_program_keeps_to_itself_is_faulty_and_comes_back(home, tmp_path, monkeypatch):
        file = home / "agents" / "developer.json"
        alone = ("$file = [IO.File]::Open($env:HELD_FILE, 'Open', 'ReadWrite', 'None'); [Console]::Out.WriteLine('open'); "
                 "[void][Console]::In.ReadToEnd(); $file.Close()")
        monkeypatch.setenv("HELD_FILE", str(file))
        with started(home, tmp_path) as service:
            assert service.board()["problems"] == []
            with held(["powershell", "-NoProfile", "-NonInteractive", "-Command", alone]):
                board = service.until(lambda one: one["problems"])
                assert [one["id"] for one in board["problems"]] == ["developer"] and not board["stale"]
                assert agents(board)["windows-editor"]["doing"] and service.get("/")
            service.until(lambda one: not one["problems"])
        said = service.log.read_text(encoding="utf-8", errors="replace")
        assert "1 file(s) could not be opened or read" in said and "Traceback" not in said and str(home) not in said

    def test_a_file_of_the_work_log_that_another_program_keeps_to_itself_is_faulty_and_comes_back(home, tmp_path, monkeypatch):
        file = write_run(home)
        alone = ("$file = [IO.File]::Open($env:HELD_FILE, 'Open', 'ReadWrite', 'None'); [Console]::Out.WriteLine('open'); "
                 "[void][Console]::In.ReadToEnd(); $file.Close()")
        monkeypatch.setenv("HELD_FILE", str(file))
        with started(home, tmp_path) as service:
            service.until(lambda one: one["runs"])
            with held(["powershell", "-NoProfile", "-NonInteractive", "-Command", alone]):
                board = service.until(lambda one: one["problems"])
                assert codes(board) == [(file.stem, "bad_run")] and board["runs"] == [] and not board["stale"] and agents(board)["developer"]["doing"]
            service.until(lambda one: one["runs"] and not one["problems"])
        said = service.log.read_text(encoding="utf-8", errors="replace")
        assert "runs: 1 file(s) could not be opened or read" in said and "Traceback" not in said and str(home) not in said
