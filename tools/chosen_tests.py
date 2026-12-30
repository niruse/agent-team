"""Which test files a commit asks for, one name in a line (docs/parallel-tests.md, "A run of chosen files").

    git commit --allow-empty -m "Try the sheets" -m "Run-tests: tests/test_sheets_browser.py tests/test_clear_view_browser.py"
    python tools/chosen_tests.py

The line stands at the end of the last commit's message. Only files of this repository that are named
tests/test_<something>_browser.py are taken: whatever else is written there stops the run with an error and reaches no command.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINE = re.compile(r"^Run-tests:(.*)$", re.MULTILINE)
NAME = re.compile(r"tests/test_[a-z0-9_]*browser\.py")
MOST = 6          # more than these are nearly the full run: start that one


def chosen(message: str, root: Path = ROOT) -> list[str]:
    names = list(dict.fromkeys(name for line in LINE.findall(message) for name in line.split()))
    if not names:
        raise ValueError('the last commit has no line "Run-tests: tests/test_..._browser.py"')
    if len(names) > MOST:
        raise ValueError(f"{len(names)} files are named, {MOST} at most: start the full run instead")
    for name in names:
        if not NAME.fullmatch(name) or not (root / name).is_file():
            raise ValueError(f"not a file of browser tests in this repository: {name!r}")
    return names


def main() -> int:
    message = subprocess.run(["git", "log", "-1", "--format=%B"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    try:
        print(*chosen(message), sep="\n")
    except ValueError as wrong:
        print(f"chosen tests: {wrong}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
