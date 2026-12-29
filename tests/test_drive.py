"""The Drive client against a fake HTTP session: no network."""
import pytest
import requests

from app import drive
from app.drive import DriveClient, DriveError
from tests.conftest import FOLDER_ID, agent_file, task_file

AGENTS_ID, TASKS_ID = "agents-folder-id-01", "tasks-folder-id-001"


class FakeResponse:
    def __init__(self, payload=None, status=200, bad_json=False):
        self.payload, self.status_code, self.bad_json = payload, status, bad_json

    def json(self):
        if self.bad_json:
            raise ValueError("not json")
        return self.payload


def folder(name, file_id):
    return {"id": file_id, "name": name, "mimeType": drive.FOLDER}


class FakeSession:
    """Answers files.list by the folder id inside `q`. `pages` maps a folder id to its pages."""

    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": dict(params), "timeout": timeout})
        folder_id = params["q"].split("'")[1]
        answer = self.pages[folder_id]
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, FakeResponse):
            return answer
        index = int(params.get("pageToken", "0"))
        body = {"files": answer[index]}
        if index + 1 < len(answer):
            body["nextPageToken"] = str(index + 1)
        return FakeResponse(body)


def board_session(**over):
    pages = {
        FOLDER_ID: [[folder("agents", AGENTS_ID), folder("tasks", TASKS_ID), folder("rules", "rules-folder-id-001")]],
        AGENTS_ID: [[agent_file()]],
        TASKS_ID: [[task_file()]],
    }
    pages.update(over)
    return FakeSession(pages)


def test_reads_both_folders_with_metadata_only():
    session = board_session()
    files = DriveClient(session=session).read_board(FOLDER_ID)
    assert [f["name"] for f in files["agents"]] == ["developer"]
    assert [f["name"] for f in files["tasks"]] == ["T-002 שרת"]
    assert len(session.calls) == 3  # the root (to find the folders), agents, tasks
    for call in session.calls:
        assert call["url"] == drive.DRIVE                      # files.list only: never a file's content
        assert call["params"]["fields"] == drive.FIELDS
        assert "alt" not in call["params"]
        assert call["timeout"] == drive.TIMEOUT
        assert "trashed = false" in call["params"]["q"]


def test_scope_is_metadata_read_only():
    assert drive.SCOPES == ["https://www.googleapis.com/auth/drive.metadata.readonly"]


def test_folder_ids_are_remembered_so_a_refresh_is_one_call_per_folder():
    session = board_session()
    client = DriveClient(session=session)
    client.read_board(FOLDER_ID)
    client.read_board(FOLDER_ID)
    assert len(session.calls) == 5


def test_pagination_is_followed():
    session = board_session(**{TASKS_ID: [[task_file(name="T-001 א")], [task_file(name="T-002 ב")],
                                          [task_file(name="T-003 ג")]]})
    files = DriveClient(session=session).read_board(FOLDER_ID)
    assert [f["name"][:5] for f in files["tasks"]] == ["T-001", "T-002", "T-003"]
    assert [c["params"].get("pageToken") for c in session.calls[-3:]] == [None, "1", "2"]


def test_pagination_stops_at_the_page_cap():
    session = board_session(**{TASKS_ID: [[task_file()]] * (drive.MAX_PAGES + 5)})
    files = DriveClient(session=session).read_board(FOLDER_ID)
    assert len(files["tasks"]) == drive.MAX_PAGES


def test_a_feature_that_is_off_is_not_read():
    session = board_session()
    files = DriveClient(session=session).read_board(FOLDER_ID, agents=False)
    assert files["agents"] == [] and len(files["tasks"]) == 1
    assert len(session.calls) == 2
    assert DriveClient(session=board_session()).read_board(FOLDER_ID, agents=False, tasks=False) == \
        {"agents": [], "tasks": []}


def test_subfolders_inside_a_board_folder_are_skipped_and_junk_is_dropped():
    session = board_session(**{AGENTS_ID: [[agent_file(), folder("old", "old-folder-id-0001"), "junk", None]]})
    files = DriveClient(session=session).read_board(FOLDER_ID)
    assert [f["name"] for f in files["agents"]] == ["developer"]


@pytest.mark.parametrize("answer, status", [
    (FakeResponse(status=500), 500),
    (FakeResponse(status=403), 403),
    (FakeResponse(bad_json=True), 200),
    (FakeResponse(payload=["not", "an", "object"]), 200),
    (requests.Timeout("slow"), 0),
    (requests.ConnectionError("down"), 0),
])
def test_failures_become_drive_errors(answer, status):
    client = DriveClient(session=board_session(**{AGENTS_ID: answer}))
    with pytest.raises(DriveError) as caught:
        client.read_board(FOLDER_ID)
    assert caught.value.status == status


def test_missing_board_folder_is_an_error_and_is_looked_up_again():
    session = FakeSession({FOLDER_ID: [[folder("agents", AGENTS_ID)]], AGENTS_ID: [[agent_file()]]})
    client = DriveClient(session=session)
    with pytest.raises(DriveError):
        client.read_board(FOLDER_ID)
    session.pages[FOLDER_ID] = [[folder("agents", AGENTS_ID), folder("tasks", TASKS_ID)]]
    session.pages[TASKS_ID] = [[task_file()]]
    assert len(client.read_board(FOLDER_ID)["tasks"]) == 1


def test_bad_ids_are_refused_before_any_request():
    session = board_session()
    with pytest.raises(DriveError):
        DriveClient(session=session).read_board("x' or name contains '")
    assert session.calls == []
    bad = FakeSession({FOLDER_ID: [[folder("agents", "bad id'"), folder("tasks", TASKS_ID)]]})
    with pytest.raises(DriveError):
        DriveClient(session=bad).read_board(FOLDER_ID)


def test_a_bad_service_account_key_is_a_drive_error_that_does_not_quote_the_key():
    with pytest.raises(DriveError) as caught:
        DriveClient({"client_email": "reader", "private_key": "SECRET-KEY-TEXT", "token_uri": "https://x"})
    assert "SECRET-KEY-TEXT" not in str(caught.value)
