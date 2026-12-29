"""Shared helpers. No test touches the network: Drive is a fake session or a fake client."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

import pytest
from starlette.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.store import BoardStore

NOW = datetime(2026, 12, 29, 5, 0, 0, tzinfo=timezone.utc)   # 07:00 in Israel
FOLDER_ID = "board-folder-id-0001"
ACCOUNT = {"client_email": "board-reader@users.noreply.github.com", "private_key": "not-a-real-key",
           "token_uri": "https://oauth2.googleapis.com/token"}


def desc(**fields) -> str:
    return json.dumps(fields, ensure_ascii=False)


def agent_file(name="developer", **over) -> dict:
    fields = {"role": "מפתח", "dept": "בנייה", "state": "working", "task": "T-002",
              "doing": "כותב קוד", "updated": "2026-12-29T06:40:00+02:00"}
    fields.update(over)
    return {"id": "drive-file-id-agent-" + name, "name": name, "description": desc(**fields),
            "mimeType": "text/markdown"}


def task_file(name="T-002 שרת", **over) -> dict:
    fields = {"status": "doing", "owner": "developer", "reviewer": "tester", "estimate_min": 30,
              "deadline": "2026-12-29T07:20:00+02:00", "started": "2026-12-29T06:45:00+02:00",
              "finished": None, "actual_min": None, "doing": "כותב בדיקות",
              "updated": "2026-12-29T06:50:00+02:00"}
    fields.update(over)
    return {"id": "drive-file-id-task-" + name[:5], "name": name, "description": desc(**fields),
            "mimeType": "text/markdown"}


class Clock:
    """A clock the test moves by hand: monotonic seconds and wall time together."""

    def __init__(self) -> None:
        self.seconds = 1000.0

    def monotonic(self) -> float:
        return self.seconds

    def now(self) -> datetime:
        from datetime import timedelta
        return NOW + timedelta(seconds=self.seconds - 1000.0)

    def tick(self, seconds: float) -> None:
        self.seconds += seconds


class FakeDrive:
    """A board source for tests: returns the records it was given, or raises what it was told to."""

    mode = "live"

    def __init__(self, agents=None, tasks=None) -> None:
        self.agents = [agent_file()] if agents is None else agents
        self.tasks = [task_file()] if tasks is None else tasks
        self.error: Exception | None = None
        self.calls: list[dict] = []

    def read(self, agents=True, tasks=True):
        self.calls.append({"agents": agents, "tasks": tasks})
        if self.error:
            raise self.error
        return {"agents": self.agents if agents else [], "tasks": self.tasks if tasks else []}


def live_settings(**over) -> Settings:
    base = {"service_account": ACCOUNT, "board_folder_id": FOLDER_ID, "board_source": "drive"}
    base.update(over)
    return Settings(**base)


def make_client(settings: Settings | None = None, drive: FakeDrive | None = None, clock: Clock | None = None):
    settings = settings or Settings()
    clock = clock or Clock()
    store = BoardStore(settings, source=drive, monotonic=clock.monotonic, now=clock.now)
    app = create_app(settings, store)
    return TestClient(app, base_url="https://testserver", follow_redirects=False)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture(autouse=True)
def _faked_system_clock(monkeypatch, request):
    """BOARD_TEST_NOW=<ISO time> runs the whole suite with the service's system clock set to that
    moment (see README, "Run the tests"). No test may depend on the real time of day.
    The browser tests are left on the real clock: they need time to pass, not a time of day."""
    import os
    moment = os.environ.get("BOARD_TEST_NOW")
    if moment and "test_browser" not in request.node.nodeid:
        fixed = datetime.fromisoformat(moment)
        monkeypatch.setattr("app.clock.utc_now", lambda: fixed)


def banners(html: str) -> list[str]:
    """The banners that are shown (not hidden) in a rendered page, in page order."""
    return [name for name, hidden in re.findall(r'data-banner="([a-z]+)"( hidden)?>', html) if not hidden]
