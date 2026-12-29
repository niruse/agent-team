"""The board source is an interface: Drive and demo are two implementations, and a third plugs in."""
import json

import pytest

from app import drive, sources
from app.config import load_settings
from app.sources import DemoSource, SourceError, make_source
from app.store import BoardStore
from tests.conftest import DEMO_AGENTS, DEMO_TASKS, ACCOUNT, FOLDER_ID, Clock, live_settings, make_client

DRIVE_ENV = {"GOOGLE_SERVICE_ACCOUNT_JSON": json.dumps(ACCOUNT), "BOARD_FOLDER_ID": FOLDER_ID}


def test_default_source_is_picked_as_before():
    assert load_settings({}).board_source == "demo"
    assert load_settings(DRIVE_ENV).board_source == "drive"


def test_board_source_can_be_named():
    assert load_settings({**DRIVE_ENV, "BOARD_SOURCE": "drive"}).board_source == "drive"
    assert load_settings({**DRIVE_ENV, "BOARD_SOURCE": "Demo"}).board_source == "demo"
    assert load_settings({"BOARD_SOURCE": "elsewhere"}).board_source == "elsewhere"


def test_bad_board_source_values_fall_back_to_demo():
    s = load_settings({"BOARD_SOURCE": "drive"})        # no key: cannot be drive
    assert s.board_source == "demo" and s.notes
    s = load_settings({**DRIVE_ENV, "BOARD_SOURCE": "../x"})
    assert s.board_source == "demo" and s.service_account is None and s.notes


def test_demo_source_drops_the_key_and_never_constructs_the_drive_code(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("the Drive code path was constructed in demo mode")

    monkeypatch.setattr(drive.DriveSource, "__init__", boom)
    monkeypatch.setattr(drive.DriveClient, "__init__", boom)
    monkeypatch.setattr(drive, "AuthorizedSession", boom)
    settings = load_settings({**DRIVE_ENV, "BOARD_SOURCE": "demo", "VIEW_TOKEN": ""})
    assert settings.demo and settings.service_account is None and settings.board_folder_id == ""
    assert isinstance(make_source(settings), DemoSource)
    client = make_client(settings)                       # the store builds its own source from the settings
    data = client.get("/api/board").json()
    assert data["mode"] == "demo" and len(data["agents"]) == DEMO_AGENTS
    assert client.get("/").status_code == 200


def test_demo_data_is_made_up_and_self_contained():
    text = json.dumps(DemoSource().read(), ensure_ascii=False)
    assert "id\"" not in text.replace('"description"', "")   # records carry names and descriptions only
    assert DemoSource().read(agents=False)["agents"] == [] and len(DemoSource().read(agents=False)["tasks"]) == DEMO_TASKS


def test_drive_source_is_built_only_when_chosen_and_fails_softly():
    source = make_source(live_settings())
    assert isinstance(source, drive.DriveSource) and source.mode == "live"
    with pytest.raises(SourceError):                     # the fake key is refused on the first read, not at start
        source.read()


def test_unknown_source_name_falls_back_to_demo():
    assert isinstance(make_source(live_settings(board_source="nowhere")), DemoSource)


def test_a_third_source_plugs_in_without_touching_the_rest(monkeypatch):
    class NotebookSource:
        """Stands for any other storage: it only has to return records."""

        mode = "live"

        def __init__(self, settings, now):
            self.reads = 0

        def read(self, agents=True, tasks=True):
            self.reads += 1
            record = {"role": "כותבת", "dept": "תוכן", "state": "working", "task": "T-900",
                      "doing": "כותבת ממקור אחר", "updated": "2026-12-29T06:59:00+02:00"}
            task = {"status": "review", "owner": "writer", "reviewer": "editor", "estimate_min": 5,
                    "deadline": "2026-12-29T09:00:00+02:00", "started": None, "finished": None,
                    "actual_min": None, "doing": "", "updated": "2026-12-29T06:59:00+02:00"}
            return {"agents": [{"name": "writer", "description": json.dumps(record)}] if agents else [],
                    "tasks": [{"name": "T-900 מקור שלישי", "description": json.dumps(task)}] if tasks else []}

    monkeypatch.setitem(sources.SOURCES, "notebook", NotebookSource)
    settings = load_settings({"BOARD_SOURCE": "notebook", "OPEN_BOARD": "on"})
    assert settings.board_source == "notebook"
    client = make_client(settings, clock=Clock())
    data = client.get("/api/board").json()
    assert data["mode"] == "live" and data["stale"] is False and data["problems"] == []
    assert [a["id"] for a in data["agents"]] == ["writer"]
    assert [(t["id"], t["title"], t["status"]) for t in data["tasks"]] == [("T-900", "מקור שלישי", "review")]
    page = client.get("/").text
    assert 'data-id="writer"' in page and 'data-id="T-900"' in page and 'data-banner="demo" hidden' in page


def test_a_failing_third_source_gets_the_same_stale_handling():
    class Flaky:
        mode = "live"
        fail = False

        def read(self, agents=True, tasks=True):
            if self.fail:
                raise SourceError("the notebook is closed", 503)
            return {"agents": [], "tasks": []}

    clock, source = Clock(), Flaky()
    store = BoardStore(live_settings(board_source="flaky"), source=source, monotonic=clock.monotonic, now=clock.now)
    assert store.snapshot()["stale"] is False
    source.fail = True
    clock.tick(60)
    assert store.snapshot()["stale"] is True
