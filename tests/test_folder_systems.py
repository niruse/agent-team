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
from pathlib import Path

import pytest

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
    assert board["problems"] == [] and not board["stale"] and board["mode"] == "live"
    assert {one["id"]: one["title"] for one in board["tasks"]}["T-050"] == HEBREW
    assert agents(board)["windows-editor"]["doing"] == f"CRLF {HEBREW}" and f"CRLF {HEBREW}" in page and HEBREW in page
    said = service.log.read_text(encoding="utf-8", errors="replace")
    assert "Traceback" not in said and str(home) not in said and str(tmp_path) not in said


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
