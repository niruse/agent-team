"""The only code that talks to Google. It reads file metadata and nothing else.

Scope: drive.metadata.readonly. File content is never downloaded; the board's live state is in
each file's description.
"""
from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone

import requests
from google.auth import exceptions as auth_errors
from google.auth.transport.requests import AuthorizedSession
from google.oauth2 import service_account

from .runs import MAX_FILES, RECENT, is_ours
from .sources import SourceError

log = logging.getLogger("agent_team.drive")

DRIVE = "https://www.googleapis.com/drive/v3/files"
SCOPES = ["https://www.googleapis.com/auth/drive.metadata.readonly"]
FIELDS = "nextPageToken,files(id,name,description,modifiedTime,mimeType)"
FOLDER = "application/vnd.google-apps.folder"
ID_RE = re.compile(r"^[A-Za-z0-9_-]{10,100}$")
TIMEOUT = (5, 15)   # seconds to connect, seconds to read
PAGE_SIZE = 200
MAX_PAGES = 5       # 1000 files in one folder is far more than a board holds
AGENTS, TASKS, RUNS = "agents", "tasks", "runs"
LOOK_AGAIN = 600     # seconds until an optional folder that was not there is looked for once more


class DriveError(SourceError):
    """Drive could not be read. `status` is Google's HTTP answer, 0 when there was none."""


def check_id(value: object) -> str:
    if not isinstance(value, str) or not ID_RE.match(value):
        raise DriveError("bad Drive id")
    return value


class DriveClient:
    def __init__(self, account_info: dict | None = None, session=None) -> None:
        """`session` is anything with requests' `get`; tests pass a fake one."""
        if session is None:
            try:
                creds = service_account.Credentials.from_service_account_info(account_info, scopes=SCOPES)
            except (ValueError, TypeError, KeyError) as exc:  # the message may quote the key: keep its type only
                raise DriveError(f"service account key was refused ({type(exc).__name__})") from None
            session = AuthorizedSession(creds)
        self.session = session
        self._folders: dict[str, str] = {}
        self._looked = 0.0

    def _page(self, params: dict) -> dict:
        try:
            resp = self.session.get(DRIVE, params=params, timeout=TIMEOUT)
        except (requests.RequestException, auth_errors.GoogleAuthError) as exc:
            raise DriveError(f"no answer from Drive ({type(exc).__name__})") from exc
        if resp.status_code >= 400:
            raise DriveError(f"Drive answered {resp.status_code}", resp.status_code)
        try:
            data = resp.json()
        except ValueError as exc:
            raise DriveError("Drive's answer was not JSON", resp.status_code) from exc
        if not isinstance(data, dict):
            raise DriveError("Drive's answer was not an object", resp.status_code)
        return data

    def children(self, folder_id: str, folders_only: bool = False, since: datetime | None = None) -> list[dict]:
        """One files.list for a folder (following nextPageToken). Metadata only. With `since`, for the work log: one page,
        the newest names first, with one more than are used, so that it is seen when there are more; and a second one,
        never a third, when other names took places in the first."""
        check_id(folder_id)
        query = f"'{folder_id}' in parents and trashed = false"
        if folders_only:
            query += f" and mimeType = '{FOLDER}'"
        if since:
            query += f" and modifiedTime > '{since.astimezone(timezone.utc):%Y-%m-%dT%H:%M:%S}'"
        files: list[dict] = []
        token = None
        for page in range(MAX_PAGES):
            params = {
                "q": query, "fields": FIELDS, "pageSize": MAX_FILES + 1 if since else PAGE_SIZE, "orderBy": "name desc" if since else "name",
                "supportsAllDrives": "true", "includeItemsFromAllDrives": "true",
            }
            if token:
                params["pageToken"] = token
            data = self._page(params)
            listed = data.get("files", [])
            if isinstance(listed, list):
                files.extend(f for f in listed if isinstance(f, dict))
            token = data.get("nextPageToken")
            if since and (page or all(is_ours(f.get("name"), since + RECENT) for f in files)):
                return files
            if not isinstance(token, str) or not token:
                return files
        log.warning("drive: a folder has more than %d files; the rest are not shown", MAX_PAGES * PAGE_SIZE)
        return files

    def _subfolders(self, root_id: str) -> dict[str, str]:
        if not self._folders:
            found: dict[str, str] = {}
            for item in self.children(root_id, folders_only=True):
                name = item.get("name")
                if name in (AGENTS, TASKS, RUNS) and item.get("mimeType") == FOLDER:
                    if name in found:
                        log.warning("drive: more than one folder is named %s; using the first", name)
                        continue
                    found[name] = check_id(item.get("id"))
            self._folders, self._looked = found, time.monotonic()
        return self._folders

    def read_board(self, root_id: str, agents: bool = True, tasks: bool = True) -> dict[str, list[dict]]:
        """The files of the `agents` and `tasks` subfolders: {"agents": [...], "tasks": [...]}."""
        wanted = [name for name, on in ((AGENTS, agents), (TASKS, tasks)) if on]
        out: dict[str, list[dict]] = {AGENTS: [], TASKS: []}
        if not wanted:
            return out
        try:
            folders = self._subfolders(root_id)
            for name in wanted:
                if name not in folders:
                    raise DriveError(f"the board has no '{name}' folder", 404)
                out[name] = [f for f in self.children(folders[name]) if f.get("mimeType") != FOLDER]
        except DriveError:
            self._folders = {}  # look the folders up again next time: one may have been replaced
            raise
        return out

    def read_runs(self, root_id: str, since: datetime) -> list[dict]:
        """The files of the optional folder `runs` that were changed since then. One request, or none without the folder."""
        if self._folders and RUNS not in self._folders and time.monotonic() - self._looked >= LOOK_AGAIN:
            self._folders = {}
        try:
            folder = self._subfolders(root_id).get(RUNS)
            return [f for f in self.children(folder, since=since) if f.get("mimeType") != FOLDER] if folder else []
        except DriveError:
            self._folders = {}
            raise


class DriveSource:
    """The board in a Google Drive folder, as a board source (see sources.py)."""

    mode = "live"

    def __init__(self, account_info: dict | None, folder_id: str, client: DriveClient | None = None) -> None:
        self._account, self._folder, self._client = account_info, folder_id, client
        self._log_client = client      # one of its own: the work log is read at the same time as the board

    def read(self, agents: bool = True, tasks: bool = True) -> dict[str, list[dict]]:
        if self._client is None:  # made on the first read, so a bad key is a failed read, not a failed start
            self._client = DriveClient(self._account)
        return self._client.read_board(self._folder, agents=agents, tasks=tasks)

    def read_runs(self, since: datetime) -> list[dict]:
        if self._log_client is None:
            self._log_client = DriveClient(self._account)
        return self._log_client.read_runs(self._folder, since)
