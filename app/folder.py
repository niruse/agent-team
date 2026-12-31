"""The board in a folder of this computer, as a board source (see sources.py). It only ever reads.

One file per record, `agents/<id>.json` and `tasks/<id>.json`, and the live state is the **content** of the file, the
same JSON that a Drive board keeps in the file's description. A file on a disk has no description that works the
same on Windows, Mac and Linux, and content can be replaced whole in one step (`os.replace`), so that nobody ever
reads half a state. A task's title stands in the field `title`, because a file name cannot hold every title (`?` and `:`
are forbidden on Windows) and a new title would otherwise leave a second file behind.

Everything in the folder is outside input:
- No link is followed, neither the two folders nor a file, and a second name (hard link) of a file that also stands
  elsewhere is refused. Where the system can, each step is opened relative to the folder that is already open, so a
  folder swapped for a link in the middle of a read leads nowhere either. Windows has no such way to open a file. There the
  folder is looked at again after each file is opened, and one gap stays: a folder that is swapped for a link and back
  again between two of these looks. Whoever can do that can already write in the board's folder.
- Size and number have a limit, and nothing but a plain file is opened.
- A file that cannot be read is still a record, without a state: board.py lists it and counts it as a problem.
- No path is ever written into an error or the log, only the names `agents` and `tasks` and numbers.
"""
from __future__ import annotations

import errno
import json
import logging
import os
import re
import stat
import time
import unicodedata
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

from .board import MAX_DESCRIPTION, MAX_ITEMS
from .runs import MAX_FILES, RECENT, is_ours
from .sources import SourceError

log = logging.getLogger("agent_team.folder")

AGENTS, TASKS, RUNS = "agents", "tasks", "runs"
ENDING = ".json"
BARE_TASK_RE = re.compile(r"T-[0-9]{1,6}")
MAX_BYTES = 4 * MAX_DESCRIPTION + 3     # the longest state the board accepts, in the widest letters, and a byte order mark
MAX_LOOKED = 10_000                     # names looked at in one folder; of these the first MAX_ITEMS files are read
MORE = "names were looked at and there are more; the rest is not shown"
SECOND_LOOK = 0.05                      # seconds until a file that was empty or in use is looked at once more
# Opening a folder and its files relative to an open folder: Linux and Mac have it, Windows does not.
BY_HANDLE = os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd and os.scandir in os.supports_fd
_FOLDER = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0)
_NO_LINK = getattr(os, "O_NOFOLLOW", 0)
_FILE = (os.O_RDONLY | _NO_LINK | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOCTTY", 0) | getattr(os, "O_CLOEXEC", 0)
         | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOINHERIT", 0))


class FolderError(SourceError):
    """The folder could not be read. The message never holds a path."""


class _Refused(Exception):
    """A link, a second name of another file, or something that is not a plain file."""


class _Busy(Exception):
    """In use, or replaced at this moment: worth a second look."""


def _why(exc: Exception) -> str:
    if isinstance(exc, FileNotFoundError):
        return "it is not there"
    if isinstance(exc, PermissionError):
        return "it may not be read"
    if isinstance(exc, NotADirectoryError) or getattr(exc, "errno", None) == errno.ELOOP:
        return "it is a link or not a folder"
    return type(exc).__name__


def _is_link(path: str) -> bool:
    return os.path.islink(path) or os.path.isjunction(path)


@contextmanager
def _opened(root: str, part: str) -> Iterator[int | str]:
    """The folder `part` of the board: an open handle where the system has that, its path on Windows."""
    handles: list[int] = []
    what = "the folder of BOARD_PATH"
    try:
        try:
            if BY_HANDLE:
                handles.append(os.open(root, _FOLDER))       # the operator chose this one: it may be a link
                what = f"the board's '{part}' folder"
                handles.append(os.open(part, _FOLDER | _NO_LINK, dir_fd=handles[0]))
                at: int | str = handles[1]
            else:
                real = os.path.realpath(root, strict=True)
                what = f"the board's '{part}' folder"
                at = os.path.join(real, part)
                if _is_link(at) or not stat.S_ISDIR(os.lstat(at).st_mode):
                    raise NotADirectoryError
        except (OSError, ValueError) as exc:
            raise FolderError(f"{what} could not be opened: {_why(exc)}", 404 if isinstance(exc, FileNotFoundError) else 0) from None
        yield at
    finally:
        for handle in reversed(handles):
            os.close(handle)


def _content(at: int | str, name: str) -> bytes:
    """At most MAX_BYTES + 1 bytes of one plain file that stands in the folder itself."""
    path, how = (name, {"dir_fd": at}) if isinstance(at, int) else (os.path.join(at, name), {})
    before = os.stat(path, follow_symlinks=False, **how)       # looked at before it is opened: opening a device can do something
    if not stat.S_ISREG(before.st_mode) or before.st_nlink > 1:
        raise _Refused
    handle = os.open(path, _FILE, **how)
    try:
        now = os.fstat(handle)
        if not stat.S_ISREG(now.st_mode) or now.st_nlink > 1:
            raise _Refused
        if isinstance(at, str):       # no handles: is it the file that was looked at, and is the folder still the same one?
            if not os.path.samestat(before, now):
                raise _Busy
            if os.path.normcase(os.path.realpath(at)) != os.path.normcase(at):
                raise _Refused
        data = b""
        while len(data) <= MAX_BYTES and (more := os.read(handle, MAX_BYTES + 1 - len(data))):
            data += more
        return data
    finally:
        os.close(handle)


def _text(data: bytes) -> str:
    """The state as text. What is too long stays too long, and what is not UTF-8 is not JSON either: board.py says so."""
    if len(data) > MAX_BYTES:
        return "?" * (MAX_DESCRIPTION + 1)
    try:
        return data.decode("utf-8-sig")       # Windows editors put a byte order mark in front
    except UnicodeDecodeError:
        return "?"


def _task_name(stem: str, text: str) -> str:
    """`T-007` and the title from the state. A file that is named like on Drive, `T-007 Export button`, keeps its name."""
    if BARE_TASK_RE.fullmatch(stem) and len(text) <= MAX_DESCRIPTION:
        try:
            state = json.loads(text)
        except (ValueError, RecursionError):       # board.py reads the same text and reports it
            return stem
        if isinstance(state, dict) and isinstance(state.get("title"), str):
            return f"{stem} {state['title']}"
    return stem


class FolderSource:
    """The board in a local folder."""

    mode = "live"

    def __init__(self, path: str) -> None:
        self._root = os.path.abspath(path)       # a later change of the working directory changes nothing
        self._said: dict[tuple[str, str], int] = {}
        self._since = 0.0

    def read(self, agents: bool = True, tasks: bool = True) -> dict[str, list[dict]]:
        return {AGENTS: self._part(AGENTS) if agents else [], TASKS: self._part(TASKS) if tasks else []}

    def read_runs(self, since: datetime) -> list[dict]:
        """The files of the optional folder `runs` that were changed since then, the newest name first."""
        self._since = since.timestamp()
        try:
            records = self._part(RUNS)[::-1]
        except FolderError as exc:
            if exc.status == 404:       # there is no work log. That the whole board is gone was said by read()
                return []
            raise
        # A record without a name is one that was left out (runs.py counts it): the folder has more names than are looked at.
        return [*records, {}] if self._said.get((RUNS, MORE)) else records

    def _say(self, part: str, count: int, what: str) -> None:
        """One line when it begins or its number changes, not one every ten seconds."""
        if count and self._said.get((part, what)) != count:
            log.warning("folder: %s: %d %s", part, count, what)
        self._said[part, what] = count

    def _names(self, at: int | str, part: str) -> list[str]:
        names, others, looked = [], 0, 0
        with os.scandir(at) as entries:
            for entry in entries:
                looked += 1
                if looked > MAX_LOOKED:
                    break
                if entry.name.startswith("."):       # hidden, and what the writing tool has not finished yet
                    continue
                if entry.is_dir(follow_symlinks=False):
                    continue
                if entry.name.lower().endswith(ENDING):
                    if part != RUNS or self._changed(entry):
                        names.append(entry.name)
                else:
                    others += 1
        self._say(part, others, "file(s) whose name does not end in .json; they are not read")
        self._say(part, MAX_LOOKED if looked > MAX_LOOKED else 0, MORE)
        if part == RUNS:       # the newest count there, and their names begin with the day
            now = datetime.fromtimestamp(self._since, timezone.utc) + RECENT
            names.sort(key=lambda name: (is_ours(name[:-len(ENDING)], now), name))
            return names[-MAX_FILES - 1:]       # one more than are used, so that it is seen when there are more
        self._say(part, max(0, len(names) - MAX_ITEMS), f"file(s) more than the {MAX_ITEMS} that are shown, the last ones by name")
        return sorted(names)[:MAX_ITEMS]

    def _changed(self, entry: os.DirEntry) -> bool:
        try:
            return entry.stat(follow_symlinks=False).st_mtime >= self._since
        except OSError:       # taken away just now, or not to be looked at: opening it says which
            return True

    def _part(self, part: str) -> list[dict]:
        found: dict[str, bytes | None] = {}       # None: there is such a file, and it cannot be read
        refused = failed = 0
        with _opened(self._root, part) as at:
            try:
                names = again = self._names(at, part)
            except OSError as exc:
                raise FolderError(f"the board's '{part}' folder could not be listed: {_why(exc)}") from None
            for last in (False, True):
                look, again = again, []
                for name in look:
                    try:
                        found[name] = _content(at, name)
                        if not found[name].strip():
                            again.append(name)       # somebody is writing it without the tool: emptied, not yet filled
                    except FileNotFoundError:        # taken away since it was listed
                        found.pop(name, None)
                    except (_Busy, PermissionError):  # Windows says "no permission" while a file is being replaced
                        found[name] = None
                        again.append(name)
                        failed += last
                    except _Refused:
                        found[name] = None
                        refused += 1
                    except (OSError, ValueError):
                        found[name] = None
                        failed += 1
                if last or not again:
                    break
                time.sleep(SECOND_LOOK)
        self._say(part, refused, "file(s) refused: a link, a second name of a file, or not a plain file")
        self._say(part, failed, "file(s) could not be opened or read")
        records = []
        for name in names:
            if name not in found:
                continue
            stem = unicodedata.normalize("NFC", name[:-len(ENDING)])       # a Mac may hand out letters in parts
            text = None if found[name] is None else _text(found[name])
            records.append({"name": _task_name(stem, text) if part == TASKS and text else stem, "description": text})
        return records
