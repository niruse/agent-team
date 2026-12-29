"""Shared helpers. No test touches the network: Drive is a fake session or a fake client."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

import pytest
from starlette.testclient import TestClient

from app import sources, strings
from app.config import Settings
from app.main import create_app
from app.store import BoardStore

NOW = datetime(2026, 12, 29, 5, 0, 0, tzinfo=timezone.utc)   # 07:00 in Israel
DEMO_AGENTS, DEMO_TASKS = len(sources.DEMO_TEAM), len(sources.demo_files(NOW)["tasks"])       # the demo board grows with the team
FOLDER_ID = "board-folder-id-0001"
ACCOUNT = {"client_email": "board-reader@users.noreply.github.com", "private_key": "not-a-real-key",
           "token_uri": "https://oauth2.googleapis.com/token"}


# The suite was written when the service spoke Hebrew only. Those tests still run on Hebrew pages, so what
# they check has not moved; the tests in test_language*.py are about both languages and the default.
HE = "he"


def he(key: str) -> str:
    return strings.t(key, HE)


def he_settings(**over) -> Settings:
    return Settings(**{"default_lang": HE, **over})


def said(response) -> str:
    """What an error answer says: the line of the small page, or the whole plain text."""
    if response.headers["content-type"].startswith("text/plain"):
        return response.text
    found = re.search(r'<p class="error__text">(.*?)</p>', response.text)
    return found.group(1) if found else ""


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
    base = {"service_account": ACCOUNT, "board_folder_id": FOLDER_ID, "board_source": "drive", "default_lang": HE, "open_board": True}
    base.update(over)
    return Settings(**base)


def make_client(settings: Settings | None = None, drive: FakeDrive | None = None, clock: Clock | None = None):
    settings = settings or Settings(default_lang=HE)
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


# ---- the browser tests run in two engines (rule 14) ----------------------------------------------------
import os
import subprocess

ENGINES = ("chromium", "webkit")       # webkit is the engine of every browser on an iPhone
BROWSER_MODULES = ("test_browser", "test_office_browser", "test_language_browser")
_installed: dict[str, bool] = {}


def engine_installed(name: str) -> bool:
    """Whether Playwright's build of this engine is on the machine (asked once per engine)."""
    if name not in _installed:
        from tests.test_browser import PLAYWRIGHT       # the same package the runners use (found once, version checked there)
        script = f"const fs = require('fs'); process.exit(fs.existsSync(require({json.dumps(PLAYWRIGHT or 'playwright')})[{json.dumps(name)}].executablePath()) ? 0 : 1)"
        try:
            _installed[name] = subprocess.run(["node", "-e", script], capture_output=True, timeout=60).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            _installed[name] = False
    return _installed[name]


def pytest_generate_tests(metafunc):
    if metafunc.module.__name__.rsplit(".", 1)[-1] in BROWSER_MODULES:
        only = os.environ.get("ENGINE")
        metafunc.parametrize("_engine", [only] if only else list(ENGINES), indirect=True)


@pytest.fixture(autouse=True)
def _engine(request, monkeypatch):
    """Each browser test runs once per engine; the runner reads ENGINE. With REQUIRE_BROWSER_TESTS=1 a missing
    engine is a failure, otherwise that engine's tests are skipped."""
    name = getattr(request, "param", None)
    if name is None:
        yield None
        return
    if name not in ENGINES:
        pytest.fail(f"ENGINE must be one of {ENGINES}, not {name!r}")
    if not engine_installed(name):
        if os.environ.get("REQUIRE_BROWSER_TESTS") == "1":
            pytest.fail(f"REQUIRE_BROWSER_TESTS=1 but Playwright's {name} is not installed")
        pytest.skip(f"Playwright's {name} is not installed")
    monkeypatch.setenv("ENGINE", name)
    yield name
