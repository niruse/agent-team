"""Review D4 and S1: nothing in app/ is copied from another project, in the files or in history.

The other project is not in this repository, so the comparison runs only where it is available:
set OTHER_PROJECT_DIR to its folder. Run it before every release from a machine that has both.
History is checked too: every version of every code file in every commit, reachable from any ref.
"""
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
RUN = 4          # this many identical consecutive code lines count as a shared block
TRIVIAL = re.compile(r'^(|\)|\]|\}|else:|try:|pass|return|"""|from __future__ import annotations|return None|continue|break)$')


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True,
                          encoding="utf-8", errors="replace").stdout


def history_code() -> dict[str, str]:
    """{"<commit>:<path>": text} for every .py and .js under app/ in every commit of every ref."""
    out = {}
    for commit in git("rev-list", "--all").split():
        for path in git("ls-tree", "-r", "--name-only", commit, "--", "app").splitlines():
            if path.endswith((".py", ".js")) and "/vendor/" not in path:
                out[f"{commit[:7]}:{path}"] = git("show", f"{commit}:{path}")
    return out


def code_lines(path) -> list[str]:
    lines = []
    text = path if isinstance(path, str) else path.read_text(encoding="utf-8", errors="replace")
    for raw in text.splitlines():
        line = raw.split("  #")[0].strip()
        if line and not line.startswith("#") and not TRIVIAL.match(line) and not line.startswith(("import ", "from ")):
            lines.append(line)
    return lines


def shared_blocks(ours: list[str], theirs: list[str]) -> list[list[str]]:
    windows = {tuple(theirs[i:i + RUN]) for i in range(len(theirs) - RUN + 1)}
    return [list(ours[i:i + RUN]) for i in range(len(ours) - RUN + 1) if tuple(ours[i:i + RUN]) in windows]


def test_the_comparison_itself_works():
    a = ["x = 1", "y = 2", "z = x + y", "print(z)", "done()"]
    assert shared_blocks(a, ["q()", *a[:4], "w()"]) == [a[:4]]
    assert shared_blocks(a, ["x = 1", "y = 3", "z = x + y", "print(z)"]) == []


def test_no_block_of_code_is_shared_with_the_other_project():
    other = os.environ.get("OTHER_PROJECT_DIR")
    if not other or not Path(other).is_dir():
        pytest.skip("OTHER_PROJECT_DIR is not set; the other project is not part of this repository")
    theirs = [line for path in Path(other).rglob("*.py") if ".venv" not in path.parts for line in code_lines(path)]
    theirs += [line for path in Path(other).rglob("*.js") if "node_modules" not in path.parts for line in code_lines(path)]
    assert len(theirs) > 500
    shared = {}
    for path in list((ROOT / "app").rglob("*.py")) + [p for p in (ROOT / "app").rglob("*.js") if "vendor" not in p.parts]:
        blocks = shared_blocks(code_lines(path), theirs)
        if blocks:
            shared[path.name] = blocks[:3]
    assert shared == {}


def test_history_is_one_commit_with_no_trace_of_the_first_limiter():
    """Review S1. Runs everywhere: the names of the code that was removed must not come back in any commit."""
    commits = git("rev-list", "--all").split()
    assert len(commits) >= 1
    for name, text in history_code().items():
        for gone in ("class TokenBucket", "def client_ip(", "def client_key("):
            assert gone not in text, (name, gone)
    assert git("fsck", "--unreachable", "--no-reflogs").strip() == ""      # nothing left behind by a rewrite


def test_no_block_of_code_in_history_is_shared_with_the_other_project():
    other = os.environ.get("OTHER_PROJECT_DIR")
    if not other or not Path(other).is_dir():
        pytest.skip("OTHER_PROJECT_DIR is not set; the other project is not part of this repository")
    theirs = [line for path in Path(other).rglob("*.py") if ".venv" not in path.parts for line in code_lines(path)]
    theirs += [line for path in Path(other).rglob("*.js") if "node_modules" not in path.parts for line in code_lines(path)]
    versions = history_code()
    assert versions and len(theirs) > 500
    shared = {name: blocks[:2] for name, text in versions.items() if (blocks := shared_blocks(code_lines(text), theirs))}
    assert shared == {}
