"""The page in a real browser (headless Chromium through Playwright for Node).

This is where a broken `board.js` or `board.css` fails the suite, and where the page's behaviour
over time is checked: refresh in place, lateness on the page's own clock while paused, a faulty
answer shown as a fault, 429 back-off, 401.

Needs `node` and the `playwright` package for Node (set PLAYWRIGHT_PATH to its folder if it is not
on Node's module path). Without them these tests are skipped, unless REQUIRE_BROWSER_TESTS=1, which
turns the skip into a failure (use it in CI).
"""
import json
import os
import shutil
import socket
import subprocess
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import uvicorn

from app import sources, strings
from app.main import create_app
from app.sources import SourceError
from app.store import BoardStore
from tests.conftest import he, FakeDrive, agent_file, live_settings, task_file, quiet_demo

ROOT = Path(__file__).parent.parent
RUNNER = ROOT / "tests" / "browser" / "run.js"
CANDIDATES = [os.environ.get("PLAYWRIGHT_PATH", ""), "playwright", "/opt/npm-tools/node_modules/playwright"]


def playwright_path() -> str | None:
    if not shutil.which("node"):
        return None
    for candidate in filter(None, CANDIDATES):
        found = subprocess.run(["node", "-e", f"require.resolve({json.dumps(candidate)})"], capture_output=True)
        if found.returncode == 0:
            return candidate
    return None


PLAYWRIGHT_VERSION = "1.63.0"   # the version of the Node `playwright` package these tests were written against


def playwright_version(path: str | None) -> str | None:
    if path is None:
        return None
    found = subprocess.run(["node", "-e", f"console.log(require({json.dumps(path + '/package.json')}).version)"],
                           capture_output=True, text=True)
    return found.stdout.strip() if found.returncode == 0 else None


PLAYWRIGHT = playwright_path()
FOUND_VERSION = playwright_version(PLAYWRIGHT)
USABLE = PLAYWRIGHT is not None and FOUND_VERSION == PLAYWRIGHT_VERSION
if not USABLE and os.environ.get("REQUIRE_BROWSER_TESTS") == "1":
    raise RuntimeError(f"REQUIRE_BROWSER_TESTS=1 but node or playwright {PLAYWRIGHT_VERSION} is missing (found: {FOUND_VERSION})")
pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")


def iso(seconds_from_now: float) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds_from_now)).isoformat(timespec="seconds")


class Server:
    """The real app on a local port, with a control address the browser runner calls to change
    what the board source returns or what /api/board answers."""

    def __init__(self, **settings) -> None:
        self.source = FakeDrive(
            agents=[agent_file(name="developer", updated=iso(-60)), agent_file(name="tester", state="idle", updated=iso(-60))],
            tasks=[task_file(name="T-001 משימה ראשונה", deadline=iso(3600), updated=iso(-60)),
                   task_file(name="T-002 תאחר בקרוב", status="todo", deadline=iso(13), updated=iso(-60)),
                   task_file(name="T-003 כבר מאחרת", deadline=iso(-600), doing="x" * 300, updated=iso(-60))])
        self.force: tuple[int, str] | None = None
        config = live_settings(cache_seconds=5, rate_per_minute=6000, **settings)
        self.app = create_app(config, BoardStore(config, source=self.source))
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        # Kept open far longer than a test takes: uvicorn closes an idle connection after 5 s, and a request
        # sent on it at that very moment fails with "socket hang up" (review Z4), which says nothing about the page.
        self.server = uvicorn.Server(uvicorn.Config(self.asgi, host="127.0.0.1", port=self.port, log_level="warning", interface="asgi3",
                                                   timeout_keep_alive=300))
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    async def asgi(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] == "/__control":
            self.control(scope["query_string"].decode().removeprefix("do="))
            return await self.answer(send, 200, "ok")
        if scope["type"] == "http" and scope["path"] == "/api/board" and self.force:
            return await self.answer(send, *self.force)
        await self.app(scope, receive, send)

    @staticmethod
    async def answer(send, status: int, text: str) -> None:
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"text/plain; charset=utf-8"), (b"cache-control", b"no-store")]})
        await send({"type": "http.response.body", "body": text.encode()})

    def control(self, what: str) -> None:
        if what == "review":
            self.source.tasks[0] = task_file(name="T-001 משימה ראשונה", status="review", deadline=iso(3600))
        elif what == "garbage":
            self.force = (200, "this is not a board")
        elif what in ("401", "429", "500"):
            self.force = (int(what), "no")
        elif what == "ok":
            self.force = self.source.error = None
        elif what == "stale":       # the server answers again, but its own source does not
            self.force, self.source.error = None, SourceError("down", 503)
        else:
            raise ValueError(what)

    def __enter__(self) -> "Server":
        self.thread.start()
        for _ in range(100):
            if self.server.started:
                return self
            time.sleep(0.05)
        raise RuntimeError("the test server did not start")

    def __exit__(self, *exc) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=10)

    def run(self, steps: list[dict], viewport: str = "390x844", **extra: str) -> dict:
        env = {**os.environ, **extra, "PLAYWRIGHT_PATH": PLAYWRIGHT, "VIEWPORT": viewport, "SCHEME": "light"}
        done = subprocess.run(["node", str(RUNNER), f"http://127.0.0.1:{self.port}", json.dumps(steps)],
                              capture_output=True, text=True, timeout=180, env=env)
        assert done.returncode == 0, done.stderr[-2000:]
        return json.loads(done.stdout.strip().splitlines()[-1])


def task(snap: dict, task_id: str) -> dict:
    return next(t for t in snap["tasks"] if t["id"] == task_id)


def test_the_script_parses():
    done = subprocess.run(["node", "--check", str(ROOT / "app" / "static" / "board.js")], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_the_page_over_time_in_chromium():
    with Server() as server:
        result = server.run([
            {"goto": "/", "snap": "start"},
            {"control": "review", "waitPoll": True, "snap": "changed"},
            {"click": "#refresh-toggle", "snap": "paused"},
            {"wait": 17000, "snap": "paused_late"},                  # T-002's deadline passes while paused
            {"click": "#refresh-toggle"}, {"control": "garbage", "waitPoll": True, "snap": "garbage"},
            {"control": "500", "waitPoll": True, "snap": "offline"},
            {"control": "ok", "waitPoll": True, "snap": "recovered"},
            {"control": "429", "waitPoll": True, "snap": "slow"},
            {"control": "401", "waitPoll": True, "snap": "auth"},
        ])
    snaps = result["snaps"]

    # the script and the stylesheet really loaded and ran (a broken one fails here)
    start = snaps["start"]
    assert result["failed"] == []
    assert start["toggle"] == {"visible": True, "pressed": "false", "text": he("refresh_pause")}
    assert start["css"]["bodyBackground"] == "rgb(246, 243, 236)" and start["css"]["cardRadius"] == "10px"
    assert start["css"]["cardBorders"] == ["1px", "1px"]                       # C1: no stripe
    assert start["css"]["lateCardBackground"] == "rgb(251, 227, 223)"          # the late tint stays
    assert start["css"]["lateBadgeBackground"] == "rgb(163, 36, 27)"
    assert start["css"]["srOnlyWidth"] == "1px" and start["css"]["direction"] == "rtl" and start["overflow"] == 0
    assert start["banners"] == ["faults"] and start["live"] == "" and start["refreshState"] == ""

    # D3: the late task with a faulty field is late, first, counted and flagged
    assert [t["id"] for t in start["tasks"]] == ["T-003", "T-001", "T-002"]
    late = task(start, "T-003")
    assert late["overdue"] == "true" and late["late"] == "באיחור של 10 דקות" and late["fault"] == "שדה לא תקין: " + he("field_doing")
    assert start["summary"] == "משימה אחת באיחור" and start["title"].startswith("(1 באיחור)")

    # a refresh patches the page and announces the change
    changed = snaps["changed"]
    assert task(changed, "T-001")["statusText"] == he("status_review")
    assert changed["live"] == "משימה T-001 עברה למצב " + he("status_review")

    # paused: no more requests, and lateness still advances on the page's own clock (D9)
    paused, paused_late = snaps["paused"], snaps["paused_late"]
    assert paused["toggle"]["pressed"] == "true" and paused["refreshNow"] and paused["refreshState"] == he("refresh_off")
    assert task(paused, "T-002")["overdue"] == "false"
    assert paused_late["apiCalls"] == paused["apiCalls"]
    assert task(paused_late, "T-002")["overdue"] == "true" and task(paused_late, "T-002")["late"] == he("task_late_soon")
    assert paused_late["summary"] == "2 משימות באיחור" and paused_late["title"].startswith("(2 באיחור)")
    assert "משימה T-002 באיחור" in paused_late["live"]

    # an answer that is not a board is a fault, said so and logged; it is not "no connection" (D9)
    garbage = snaps["garbage"]
    assert "script" in garbage["banners"] and "offline" not in garbage["banners"]
    assert any("board:" in line for line in result["console"])
    assert len(garbage["tasks"]) == 3                                          # the data stays

    # a server error is "no connection"; it clears on recovery
    assert "offline" in snaps["offline"]["banners"] and "offline" not in snaps["recovered"]["banners"]
    assert "script" in snaps["offline"]["banners"]            # an error answer is not a good answer: the fault stays
    assert "script" not in snaps["recovered"]["banners"]      # S3: a later good answer clears the fault banner

    # 429: the page says it slowed down (D16); 401: polling stops and the pause button goes (D16)
    assert snaps["slow"]["refreshState"] == he("refresh_slow")
    auth = snaps["auth"]
    assert "auth" in auth["banners"] and auth["toggle"]["visible"] is False and auth["refreshNow"] is True

    # nothing but the one deliberate fault report reached the console; no CSP violation ever
    unexpected = [line for line in result["console"] if "board:" not in line and "status of 4" not in line
                  and "status of 5" not in line]
    assert unexpected == [] and not any("CSP" in line for line in result["console"])


def test_auto_refresh_off_and_the_done_cap_in_chromium():
    with Server(feature_auto_refresh=False) as server:
        server.source.tasks = [task_file(name=f"T-{n:03d} הסתיימה", status="done", actual_min=5, deadline=iso(-3600),
                                         finished=iso(-3600 - n * 60)) for n in range(1, 9)]
        result = server.run([{"goto": "/", "snap": "start"}, {"wait": 7000, "snap": "later"},
                             {"click": "#done-more", "snap": "all"}, {"click": "#refresh-now", "wait": 800, "snap": "manual"}])
    start, later, everything, manual = (result["snaps"][k] for k in ("start", "later", "all", "manual"))
    assert start["toggle"] is None and start["refreshNow"] and start["refreshState"] == he("refresh_off")
    assert later["apiCalls"] == 0                                              # the flag really stops polling
    assert [t["hidden"] for t in start["tasks"]] == [False] * 5 + [True] * 3 and start["doneMore"] == "עוד 3 משימות שהושלמו"
    assert not any(t["hidden"] for t in everything["tasks"]) and everything["doneMore"] == ""
    assert everything["tasks"][5]["focused"]                                   # focus moved to the first newly shown card
    assert manual["apiCalls"] == 1 and not any(t["hidden"] for t in manual["tasks"])   # the choice survives a refresh
    assert result["console"] == [] and result["failed"] == []


def test_letters_that_are_not_on_the_machine_stop_the_test(monkeypatch):
    """Without this a machine that lacks them ran the tests of the wide letters in others, and they passed."""
    monkeypatch.setenv("LETTERS", "No Such Letters")
    with Server() as server, pytest.raises(AssertionError, match='the letters "No Such Letters" are not on this machine'):
        server.run([{"goto": "/", "snap": "start"}])


@pytest.mark.parametrize("letters", ["", "DejaVu Sans"], ids=["these letters", "wide letters"])
def test_the_whole_team_on_a_phone_leaves_the_tasks_within_reach(monkeypatch, letters):
    """The list page with the demo board on a quiet day: everybody who does something, three of those who are free, a button for the rest."""
    monkeypatch.setenv("LETTERS", letters)
    board = quiet_demo(datetime.now(timezone.utc), "he")
    with Server(feature_auto_refresh=False) as server:
        server.source.agents, server.source.tasks = board["agents"], board["tasks"]
        result = server.run([{"goto": "/", "snap": "start"}, {"click": "#idle-more", "snap": "all"}, {"click": "#refresh-now", "wait": 800, "snap": "later"}])
    start, everybody, later = (result["snaps"][k] for k in ("start", "all", "later"))
    free = len(sources.DEMO_TEAM) - 14       # twelve at work, and two off (rule 21, PARALLEL_WORK)
    assert len(start["agentsShown"]) == 12 + 3 + 2 and start["idleMore"] == f"עוד {free - 3} פנויים"
    # About three screens of a phone, not eight. How many exactly depends on the letters, so also: 17 cards take not much more than their part of the 38
    assert start["tasksTop"] < min(3.5 * 844, 0.6 * everybody["tasksTop"]) and start["sideways"] <= 0
    assert len(everybody["agentsShown"]) == len(sources.DEMO_TEAM) and everybody["idleMore"] == ""
    assert everybody["focusedAgent"] == everybody["agents"][15]                  # the keyboard goes on from the first new card
    assert len(later["agentsShown"]) == len(sources.DEMO_TEAM)                   # the choice survives a refresh
    assert result["console"] == [] and result["failed"] == []


def test_the_playwright_version_is_the_pinned_one():
    """Review S8: the browser tests run against one known version, not whatever is on the machine."""
    assert FOUND_VERSION == PLAYWRIGHT_VERSION


@pytest.mark.parametrize("viewport, width", [("390x844", 390), ("320x700", 320)])
def test_no_sideways_scroll_with_text_at_200_percent_on_a_board_with_late_tasks(viewport, width):
    """Review S2: the badge row wraps instead of widening the page."""
    with Server() as server:
        server.source.tasks = [
            task_file(name="T-001 משימה מאחרת מאוד עם שם ארוך", deadline=iso(-86400 * 3), updated=iso(-60)),
            task_file(name="T-002 מאחרת וגם חסומה", status="blocked", deadline=iso(-7200), updated=iso(-60)),
            task_file(name="T-003 מאחרת עם שדה לא תקין", deadline=iso(-600), doing="x" * 300, updated="אתמול"),
            {"name": "T-004 לא קריאה", "description": "not json"},
        ]
        server.source.agents.append(agent_file(name="manager", state="blocked", updated=iso(-60)))
        result = server.run([{"goto": "/", "snap": "normal"}, {"fontSize": "200%", "snap": "large"}], viewport=viewport)
    normal, large = result["snaps"]["normal"], result["snaps"]["large"]
    assert normal["overflow"] == 0 and large["overflow"] == 0, (width, normal["overflow"], large["overflow"])
    assert [t["late"] != "" for t in large["tasks"]] == [True, True, True, False]     # the late badges are still shown
    assert large["tasks"][1]["badge"] == he("status_blocked") and large["tasks"][3]["badge"] == he("chip_invalid")
    assert result["console"] == []


# --- the accessibility review's veto on 098020f ---------------------------------------------------------

LISTEN = """(() => { window.__said = []; const live = document.querySelector('#live');
      new MutationObserver(() => { if (live.textContent) { window.__said.push(live.textContent); } }).observe(live, { childList: true, characterData: true, subtree: true }); return true; })()"""


@pytest.mark.parametrize("page", ["/", "/office"])
def test_the_connection_is_back_is_said_only_when_it_is_and_the_data_is_fresh(page):
    """The accessibility review of the first H2 fix: it was said when the lost connection turned into a 401 or into old data."""
    take = {"probe": "window.__said.splice(0)"}
    with Server() as server:
        said = server.run([{"goto": page}, {"wait": 1200}, {"probe": LISTEN}, {"control": "500"}, {"wait": 6500}, take, {"control": "stale"}, {"wait": 11500}, take,
                           {"control": "ok"}, {"wait": 11500}, take, {"control": "500"}, {"wait": 6500}, take, {"control": "401"}, {"wait": 6500}, take])["probes"][1:]
    lost, old, fresh, again, refused = (" ".join(texts) for texts in said)
    assert he("banner_offline").rstrip(".") in lost and he("banner_offline").rstrip(".") in again
    assert he("live_fresh") not in old and he("live_stale") in old
    assert he("live_fresh") in fresh
    assert he("live_fresh") not in refused and he("banner_auth").rstrip(".") in refused


@pytest.mark.parametrize("page", ["/", "/office"])
def test_h2_connection_access_and_page_faults_are_said_once_when_they_come_and_when_they_go(page):
    """Each used to change the page without a word to a screen reader."""

    steps = [{"goto": page}, {"wait": 1200}, {"probe": LISTEN}, {"wait": 5500}, {"probe": "window.__said.splice(0)"},
             {"control": "500"}, {"wait": 6500}, {"probe": "window.__said.splice(0)"}, {"wait": 6000}, {"probe": "window.__said.splice(0)"},
             {"control": "ok"}, {"wait": 6500}, {"probe": "window.__said.splice(0)"},
             {"control": "garbage"}, {"wait": 6500}, {"probe": "window.__said.splice(0)"}, {"control": "ok"}, {"wait": 6500}, {"probe": "window.__said.splice(0)"},
             {"control": "401"}, {"wait": 6500}, {"probe": "window.__said.splice(0)"}]
    with Server() as server:
        server.source.tasks = [task_file(name="T-001 משימה", deadline=iso(3600), updated=iso(-60))]
        said = server.run(steps)["probes"]
    _, quiet, lost, still, back, fault, passed, refused = said
    assert quiet == [] and still == []                                       # no news, not a word
    assert lost == [he("banner_offline").rstrip(".")] and back == [he("live_fresh")]
    assert fault == [he("banner_script").rstrip(".")] and passed == [he("live_fixed")]
    assert refused == [he("banner_auth").rstrip(".")]


@pytest.mark.parametrize("viewport", ["320x568", "390x844", "1280x800"])
def test_h3_a_long_doing_text_can_be_read_whole_on_the_list(viewport):
    long = "כותבת בדיקות לטופס ההזמנה ובודקת שכל השדות נשמרים גם כשחוזרים אחורה, " * 2 + "סוף"
    with Server() as server:
        server.source.agents = [agent_file(name="writer", state="working", doing=long, updated=iso(-60))]
        server.source.tasks = [task_file(name="T-001 משימה", status="doing", deadline=iso(3600), doing=long, updated=iso(-60))]
        cut = server.run([{"goto": "/"}, {"probe": "[...document.querySelectorAll('.card__doing')].filter((e) => !e.hidden).map((e) => [e.textContent.endsWith('סוף'), e.scrollHeight - e.clientHeight])"}],
                         viewport=viewport)["probes"][0]
    assert cut == [[True, 0], [True, 0]]
