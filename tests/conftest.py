"""Shared helpers. No test touches the network: Drive is a fake session or a fake client."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone

import pytest
from starlette.testclient import TestClient

from app import sources, strings, team
from app.config import Settings
from app.main import create_app
from app.store import BoardStore

NOW = datetime(2026, 12, 29, 5, 0, 0, tzinfo=timezone.utc)   # 07:00 in Israel
DEMO_AGENTS, DEMO_TASKS = len(sources.DEMO_TEAM), len(sources.demo_files(NOW)["tasks"])       # the demo board grows with the team
DEMO_OFF = [role for role in sources.DEMO_TEAM if role == team.PARALLEL or team.COMPUTER.get(role) == "all"]       # switches keep them off (rule 21, PARALLEL_WORK)
DEMO_STATES = Counter("off" if role in DEMO_OFF else sources.DEMO_AT_WORK.get(role, ("idle",))[0] for role in sources.DEMO_TEAM)
_DEADLINES = {task["name"][:5]: json.loads(task["description"])["deadline"] for task in sources.demo_files(NOW)["tasks"]}
# As the list shows them: the late one, the stuck one, those in work by their deadline, the one in review, the finished one.
DEMO_ORDER = ["T-103", "T-104", *sorted(_DEADLINES.keys() - {"T-103", "T-104", "T-107", "T-101"}, key=lambda task: (_DEADLINES[task], task)), "T-107", "T-101"]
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


def quiet_demo(now: datetime, lang: str) -> dict[str, list[dict]]:
    """The demo board on a quiet day: twelve at work and everybody else on a break. For the tests about a crowd in the break
    corner; on the demo itself most people are at their desks."""
    files, agents = sources.demo_files(now, lang), []
    for agent in files["agents"]:
        if agent["name"] in sources.DEMO_JOBS or agent["name"] == "business-analyst":
            agent = {**agent, "description": json.dumps({**json.loads(agent["description"]), "state": "idle", "task": None, "doing": ""}, ensure_ascii=False)}
        agents.append(agent)
    return {"agents": agents, "tasks": [task for task in files["tasks"] if int(task["name"][2:5]) < sources.DEMO_FIRST_JOB]}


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
    if moment and not request.module.__name__.endswith("browser"):
        fixed = datetime.fromisoformat(moment)
        monkeypatch.setattr("app.clock.utc_now", lambda: fixed)


def banners(html: str) -> list[str]:
    """The banners that are shown (not hidden) in a rendered page, in page order."""
    return [name for name, hidden in re.findall(r'data-banner="([a-z]+)"( hidden)?>', html) if not hidden]


# ---- the browser tests run in two engines (rule 14) ----------------------------------------------------
import os
import subprocess

ENGINES = ("chromium", "webkit")       # webkit is the engine of every browser on an iPhone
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
    if metafunc.module.__name__.endswith("browser"):       # every tests/test_*browser.py (a list by name missed a new file, 2026-12-29)
        only, marked = os.environ.get("ENGINE"), metafunc.definition.get_closest_marker("engines")
        names = [only] if only else list(ENGINES)
        if marked:       # `@pytest.mark.engines("chromium", why="...")`: the others cannot do it, and the end of every run says so by name
            _not_checked.update((name, metafunc.function.__name__, marked.kwargs["why"]) for name in ENGINES if name not in marked.args)
            names = [name for name in names if name in marked.args]
        metafunc.parametrize("_engine", names, indirect=True)


_not_checked: set[tuple[str, str, str]] = set()


def pytest_terminal_summary(terminalreporter):
    """Not a skip, which would read like a test that was forgotten, and not a pass: a line with the reason (rule 16)."""
    for engine, test, why in sorted(_not_checked):
        terminalreporter.write_line(f"not checked in {engine}: {test} ({why})")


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
