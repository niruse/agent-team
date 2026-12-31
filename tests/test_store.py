import logging

from app.config import Settings
from app.drive import DriveError
from app.sources import DemoSource
from app.store import BoardStore
from tests.conftest import DEMO_AGENTS, DEMO_TASKS, Clock, FakeDrive, agent_file, live_settings, task_file


def make(settings=None, drive=None):
    clock = Clock()
    drive = drive or FakeDrive()
    store = BoardStore(settings or live_settings(), source=drive, monotonic=clock.monotonic, now=clock.now)
    return store, drive, clock


def test_live_snapshot_has_the_agreed_shape():
    store, drive, _ = make()
    snap = store.snapshot()
    assert list(snap) == ["generated_at", "mode", "stale", "snapshot_at", "features", "refresh_seconds",
                          "agents", "tasks", "problems", "runs"]
    assert snap["mode"] == "live" and snap["stale"] is False
    assert snap["generated_at"] == snap["snapshot_at"] == "2026-12-29T05:00:00+00:00"
    assert snap["features"] == {"agents": True, "tasks": True, "auto_refresh": True, "office": True, "new_look": False, "a11y_menu": True, "view_buttons": True, "clear_view": True, "tall_sheets": True, "search": True}
    assert [a["id"] for a in snap["agents"]] == ["developer"] and [t["id"] for t in snap["tasks"]] == ["T-002"]
    assert drive.calls == [{"agents": True, "tasks": True}]


def test_snapshot_is_cached_for_cache_seconds():
    store, drive, clock = make(live_settings(cache_seconds=10))
    store.snapshot()
    clock.tick(9)
    store.snapshot()
    assert len(drive.calls) == 1
    clock.tick(1)
    store.snapshot()
    assert len(drive.calls) == 2


def test_overdue_follows_the_clock_even_between_drive_reads():
    drive = FakeDrive(tasks=[task_file(deadline="2026-12-29T07:00:05+02:00")])  # 5 seconds after the clock starts
    store, _, clock = make(live_settings(cache_seconds=3600), drive)
    assert store.snapshot()["tasks"][0]["overdue"] is False
    clock.tick(125)
    task = store.snapshot()["tasks"][0]
    assert task["overdue"] is True and task["late_min"] == 2
    assert len(drive.calls) == 1


def test_drive_failure_serves_the_last_good_snapshot_marked_stale(caplog):
    store, drive, clock = make()
    first = store.snapshot()
    drive.error = DriveError("Drive answered 503", 503)
    clock.tick(60)
    with caplog.at_level(logging.ERROR, logger="agent_team.store"):
        snap = store.snapshot()
    assert snap["stale"] is True and snap["mode"] == "live"
    assert snap["snapshot_at"] == first["snapshot_at"] == "2026-12-29T05:00:00+00:00"
    assert snap["generated_at"] == "2026-12-29T05:01:00+00:00"
    assert snap["agents"] == first["agents"] and len(snap["tasks"]) == 1
    assert snap["problems"][0]["code"] == "source_unavailable"
    assert "503" in caplog.text and "last good snapshot" in caplog.text


def test_drive_recovers_after_a_failure():
    store, drive, clock = make()
    store.snapshot()
    drive.error = DriveError("down")
    clock.tick(10)
    assert store.snapshot()["stale"] is True
    drive.error = None
    clock.tick(10)
    snap = store.snapshot()
    assert snap["stale"] is False and snap["problems"] == []
    assert snap["snapshot_at"] == "2026-12-29T05:00:20+00:00"


def test_a_failed_read_is_not_retried_before_cache_seconds():
    store, drive, clock = make()
    drive.error = DriveError("down")
    store.snapshot()
    clock.tick(3)
    store.snapshot()
    assert len(drive.calls) == 1


def test_drive_failure_with_no_snapshot_yet_is_an_empty_stale_board():
    drive = FakeDrive()
    drive.error = DriveError("down")
    store, _, _ = make(drive=drive)
    snap = store.snapshot()
    assert snap["stale"] is True and snap["snapshot_at"] is None
    assert snap["agents"] == [] and snap["tasks"] == []
    assert [p["code"] for p in snap["problems"]] == ["source_unavailable"]


def test_an_unexpected_error_is_logged_and_does_not_escape(caplog):
    drive = FakeDrive()
    drive.error = RuntimeError("a bug")
    store, _, _ = make(drive=drive)
    with caplog.at_level(logging.ERROR, logger="agent_team.store"):
        snap = store.snapshot()
    assert snap["stale"] is True and "a bug" in caplog.text


def test_a_bad_service_account_key_is_handled_like_a_drive_failure():
    store = BoardStore(live_settings())  # the fake key cannot be loaded: no network is reached
    snap = store.snapshot()
    assert snap["stale"] is True and snap["snapshot_at"] is None


def test_invalid_items_are_listed_reported_and_logged_once(caplog):
    drive = FakeDrive(agents=[agent_file(), {"name": "tester", "description": "oops"}])
    store, _, clock = make(drive=drive)
    with caplog.at_level(logging.WARNING, logger="agent_team.store"):
        snap = store.snapshot()
        clock.tick(10)
        store.snapshot()
    assert [(a["id"], a["invalid"]) for a in snap["agents"]] == [("developer", False), ("tester", True)]
    assert [(p["kind"], p["id"], p["code"]) for p in snap["problems"]] == [("agent", "tester", "not_json")]
    assert caplog.text.count("not_json") == 1


def test_demo_mode_without_a_key():
    clock = Clock()
    store = BoardStore(Settings(), source=DemoSource(now=clock.now), monotonic=clock.monotonic, now=clock.now)
    snap = store.snapshot()
    assert snap["mode"] == "demo" and snap["stale"] is False and snap["problems"] == []
    assert [a["id"] for a in snap["agents"]][0] == "manager" and len(snap["agents"]) == DEMO_AGENTS
    assert [t["id"] for t in snap["tasks"]] == [f"T-{n}" for n in range(101, 101 + DEMO_TASKS)]
    assert not any(i["invalid"] for i in snap["agents"] + snap["tasks"])
    overdue = {t["id"]: (t["overdue"], t["late_min"]) for t in snap["tasks"]}
    assert overdue == {f"T-{n}": (n == 103, 7 if n == 103 else 0) for n in range(101, 101 + DEMO_TASKS)}


def test_feature_flags_in_the_snapshot():
    bad_agent = {"name": "tester", "description": "oops"}
    drive = FakeDrive(agents=[bad_agent], tasks=[task_file(status="nope")])
    store, _, _ = make(live_settings(feature_agents=False), drive)
    snap = store.snapshot()
    assert snap["agents"] == [] and len(snap["tasks"]) == 1 and snap["features"]["agents"] is False
    assert [p["kind"] for p in snap["problems"]] == ["task"]
    assert drive.calls[0]["agents"] is False  # the folder is not even read

    store, _, _ = make(live_settings(feature_tasks=False), FakeDrive(agents=[bad_agent]))
    snap = store.snapshot()
    assert snap["tasks"] == [] and len(snap["agents"]) == 1 and [p["kind"] for p in snap["problems"]] == ["agent"]

    store, _, _ = make(live_settings(feature_auto_refresh=False, cache_seconds=20))
    assert store.snapshot()["refresh_seconds"] == 0
    store, _, _ = make(live_settings(cache_seconds=20))
    assert store.snapshot()["refresh_seconds"] == 20
