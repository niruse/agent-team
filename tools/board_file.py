#!/usr/bin/env python3
"""Write one file of a board that stands in a local folder, whole and in one step.

    python tools/board_file.py BOARD agents developer --from state.json
    python tools/board_file.py BOARD tasks T-007 --from state.json --now

BOARD is the board's folder (BOARD_PATH). The state, one JSON object, comes from a file, or from standard input with
`--from -`. `--now` puts this computer's time in `updated`, so that no time is guessed.

The state is written to a new file beside the old one, which then takes its name with `os.replace`. Whoever reads
at that moment gets the whole old state or the whole new one. If anything is wrong, nothing is changed. The file keeps
the rights it had; a new one can be read and written only by the user who runs this.

It writes `agents`, `tasks` and `meetings`, the folders whose files are rewritten all the time. Not `rules`, `projects`
and the two permission folders: what the operator decided is not changed by a quick command.
Standard library only. Who may write which file is in team/board-format.md; this tool does not know who runs it.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import stat
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

NAMES = {
    "agents": re.compile(r"[a-z][a-z0-9_-]{0,31}"),
    "tasks": re.compile(r"T-[0-9]{1,6}"),
    "meetings": re.compile(r"M-[0-9]{1,6}(?:-[0-9]{1,6})?"),
}
# Windows opens a device under these names, also with an ending.
DEVICES = re.compile(r"con|prn|aux|nul|com\d|lpt\d")
LONGEST = 4000          # characters, as the service accepts them (app/board.py, MAX_DESCRIPTION)
TRIES, PAUSE = 40, 0.05  # Windows refuses to replace a file while somebody reads it: two seconds of patience


class Wrong(Exception):
    """What was asked for cannot be written. The board is as it was."""


def state(text: str, now: bool = False) -> str:
    """The state as one line of JSON."""
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise Wrong("the state has to be one JSON object: {...}")
        if now:
            data["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        line = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        line.encode("utf-8")
    except (ValueError, RecursionError) as exc:
        raise Wrong(f"the state is not JSON: {exc}") from None
    if len(line) > LONGEST:
        raise Wrong(f"the state has {len(line)} characters; the board shows at most {LONGEST}")
    return line


def place(board: Path, kind: str, name: str) -> Path:
    if not NAMES[kind].fullmatch(name) or DEVICES.fullmatch(name):
        raise Wrong({"agents": "an agent's name is its id: small letters, digits, - and _",
                     "tasks": 'a task\'s name is its number, like T-007; its title goes in the state: "title"',
                     "meetings": "a meeting's name is its number, like M-001, and a line's M-001-07"}[kind])
    folder = board / kind
    if folder.is_symlink() or folder.is_junction() or not folder.is_dir():
        raise Wrong(f"the board has no folder {kind} (a link does not count)")
    target = folder / f"{name}.json"
    others = [path.name for path in folder.iterdir() if path.name.lower().endswith(".json") and path.name != target.name
              and re.split(r"[\s.]", path.name.lower())[0] == name.lower()]
    if others:
        raise Wrong(f"{kind} has another file for {name}: {others[0]!r}. Rename that one to {target.name} first")
    return target


def replace(source: Path, target: Path) -> None:
    for left in range(TRIES - 1, -1, -1):
        try:
            return os.replace(source, target)
        except PermissionError:
            if not left:
                raise
            time.sleep(PAUSE)


def write(target: Path, line: str) -> None:
    # The dot and the ending keep the service from reading it, should it be left behind by a power cut.
    fresh = target.with_name(f".{target.stem}.{secrets.token_hex(6)}.tmp")
    try:
        old = target.lstat()
        mode = stat.S_IMODE(old.st_mode) & 0o777 if stat.S_ISREG(old.st_mode) else 0o600
    except FileNotFoundError:
        mode = 0o600       # a new file is its writer's alone
    try:
        with open(fresh, "xb", opener=lambda path, flags: os.open(path, flags, 0o600)) as file:
            file.write(line.encode("utf-8") + b"\n")
            file.flush()
            os.fsync(file.fileno())
        os.chmod(fresh, mode)
        replace(fresh, target)
    finally:
        fresh.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write one file of a board in a local folder, whole and in one step.")
    parser.add_argument("board", type=Path, help="the board's folder (BOARD_PATH)")
    parser.add_argument("kind", choices=sorted(NAMES))
    parser.add_argument("name", help="developer, T-007, M-001 or M-001-07")
    parser.add_argument("--from", dest="source", required=True, metavar="FILE", help="the file with the state; - for standard input")
    parser.add_argument("--now", action="store_true", help="put this computer's time in `updated`")
    asked = parser.parse_args(argv)
    try:
        target = place(asked.board, asked.kind, asked.name)
        raw = sys.stdin.buffer.read() if asked.source == "-" else Path(asked.source).read_bytes()
        write(target, state(raw.decode("utf-8-sig"), asked.now))
    except (Wrong, OSError, UnicodeDecodeError) as exc:
        why = "the state is not UTF-8 text" if isinstance(exc, UnicodeDecodeError) else exc
        print(f"board_file: nothing was written: {why}", file=sys.stderr)
        return 1
    print(f"board_file: wrote {asked.kind}/{target.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
