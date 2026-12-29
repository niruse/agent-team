#!/usr/bin/env python3
"""Was a release checked by every role that has to check it? (team/runbook.md, step 7.)

    python3 tools/release_check.py                      # what is on origin/main against HEAD
    python3 tools/release_check.py --base A --commit B

    python3 tools/release_check.py --install-hook       # once in a clone

It runs before every push to main (tools/hooks/pre-push, copied into .git/hooks). It is a guard against forgetting, not a security
barrier: it believes what the check file says, and `git push --no-verify` goes round it.

The check file: one per release, docs/checks/<name>.md, added in the release itself.

    # Release: names in two languages
    - Kind: fix
    - Reason: names stayed in Hebrew on the English page

    | Role | Commit | Verdict | Date |
    |---|---|---|---|
    | qa-tester | 1a2b3c4 | pass | 2026-12-30 |
    | mobile-tester | - | not checked, accepted by the operator | 2026-12-30 |

Without "Kind: fix" and a reason a release is a version, and every checking role is required. A verdict counts
when it is "pass", "pass with lows" or "pass with findings" and nothing that role answers for has changed since the commit it was given on.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

VIEW = "app/view.py"       # turns the board into what both pages show: texts, screens and what comes from outside, so all four roles answer for it
SCREENS = ("app/static/*", "app/templates/*", VIEW)
TEXTS = ("app/strings.py", "app/team.py", "app/sources.py", "app/templates/*", VIEW)
DATA = ("app/board.py", "app/store.py", "app/drive.py")
DEPENDENCIES = ("requirements*", "app/static/vendor/*")
INPUT = ("app/main.py", "app/security.py", "app/config.py", "app/language.py", "app/board.py", "app/drive.py", VIEW, "render.yaml", *DEPENDENCIES)
CODE = ("app/*", "tests/*", "tools/*", "render.yaml", "requirements*")
DOCS = ("*.md", "docs/*")
RECORDS = ("docs/checks/*", "docs/review*.md")       # what the checkers themselves write: it never calls for a check

# A small fix: what it touches, the role that must also check it, and the files that say so.
# The same table as in team/runbook.md; tests/test_release_check.py keeps the two equal.
FIX = {
    "Text or language": ("translator", TEXTS),
    "Anything seen or used on a phone": ("mobile-tester", SCREENS),
    "Screens or personal data": ("accessibility-and-privacy", (*SCREENS, *DATA)),
    "Input, sign-in or secrets": ("security-defender", INPUT),
}
# A version: every checking role, with the files it answers for (a change there makes an older verdict too old).
VERSION = {
    "qa-tester": CODE, "code-reviewers": CODE, "usability-tester": (*SCREENS, *TEXTS), "performance-tester": ("app/*",),
    "penetration-tester": INPUT, "vulnerability-researcher": INPUT, "documentation-writer": DOCS,
    **{role: files for role, files in FIX.values()},
}
LEGAL = ("legal-advisor", (*TEXTS, *DATA, *DEPENDENCIES, "LICENSE*", "docs/packages.md"))
ANSWERS_FOR = {**VERSION, LEGAL[0]: LEGAL[1]}
ACCEPTED = "accepted by the operator"
GOOD = ("pass", "pass with lows", "pass with findings")       # word for word: "pass, no: failed" is not one of them


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise SystemExit(f"release check: git {' '.join(args[:2])} failed: {done.stderr.strip()}")
    return done.stdout


def matching(files: list[str], patterns) -> list[str]:
    return [name for name in files if any(fnmatch(name, pattern) for pattern in patterns)]


def names(*args: str) -> list[str]:
    """File names exactly as they are. Without -z git puts names that are not plain ASCII in quotes and escapes, and
    a file with such a name matched no line of the table."""
    return [name for name in git("diff", "--name-only", "-z", *args).split("\0") if name]


def changed(base: str, commit: str) -> list[str]:
    files = names("--no-renames", base, commit)
    return [name for name in files if not matching([name], RECORDS)]


def too_big_for_a_fix(base: str, commit: str) -> list[str]:
    """What a small fix may not add: a feature (every feature has a flag, rule 1), a route, a dependency."""
    def added(path: str, pattern: str) -> set[str]:
        lines = git("diff", "--unified=0", base, commit, "--", path).splitlines()
        plus, minus = ({m for line in lines if line.startswith(sign) for m in re.findall(pattern, line)} for sign in "+-")
        return plus - minus
    flags, routes = added("app/config.py", r"FEATURE_[A-Z_]+"), added("app/main.py", r"@app\.[a-z_]+\(([^,)]+)")
    packages = matching(changed(base, commit), DEPENDENCIES)
    return [f"a feature ({name})" for name in sorted(flags)] + [f"a route ({name})" for name in sorted(routes)] + [f"a dependency ({name})" for name in packages]


def nobodys(files: list[str]) -> list[str]:
    """Files of the app that no line of the table names. They call for every role of the table, and make its verdicts too old."""
    known = [pattern for _, patterns in FIX.values() for pattern in patterns]
    return [name for name in files if name.startswith("app/") and not matching([name], known)]


def required(files: list[str], kind: str) -> list[str]:
    if not [name for name in files if not matching([name], DOCS)]:
        return []                                                # documentation only
    if kind == "version":
        return [*VERSION, *([LEGAL[0]] if matching(files, LEGAL[1]) else [])]
    strange = nobodys(files)
    return ["qa-tester", *(role for role, patterns in FIX.values() if strange or matching(files, patterns))]       # a file nobody placed: ask everybody


def read_record(base: str, commit: str) -> tuple[str, dict[str, tuple[str, str]], list[str]]:
    """(kind, {role: (commit, verdict)}, what is wrong with the file)."""
    records = [name for name in names("--diff-filter=AM", base, commit, "--", "docs/checks") if name.endswith(".md") and not name.endswith("/README.md")]
    if len(records) != 1:
        return "version", {}, [f"one check file is needed in docs/checks/, found {len(records)}"]
    text = git("show", f"{commit}:{records[0]}")
    field = lambda name: (re.search(rf"^- {name}:\s*(.*\S)", text, flags=re.MULTILINE) or [None, ""])[1]
    kind, wrong = field("Kind").lower() or "version", []
    if kind not in ("fix", "version"):
        kind, wrong = "version", [f"Kind is \"fix\" or \"version\", not \"{kind}\""]
    if kind == "fix" and not field("Reason"):
        kind, wrong = "version", ["a fix needs its reason; without one it is a version"]
    rows = {}
    for line in text.splitlines():
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 4 and re.fullmatch(r"[a-z][a-z0-9-]+", cells[0]):
            if not re.fullmatch(r"\d{4}-\d\d-\d\d", cells[3]):
                wrong.append(f"{cells[0]}: no date")
            if cells[0] in rows:
                wrong.append(f"{cells[0]}: two lines")
            rows[cells[0]] = (cells[1], cells[2].lower())
    return kind, rows, wrong


def missing(role: str, row: tuple[str, str] | None, commit: str) -> str:
    """Why this role's check does not count, or ''."""
    if row is None:
        return "did not check it"
    given_on, verdict = row
    if verdict.startswith("not checked"):
        return "" if ACCEPTED in verdict else f'"not checked" needs the words "{ACCEPTED}"'
    if verdict not in GOOD:
        return f"verdict: {verdict or 'none'} (what counts: {', '.join(GOOD)})"
    if not re.fullmatch(r"[0-9a-f]{7,40}", given_on) or subprocess.run(["git", "merge-base", "--is-ancestor", given_on, commit], capture_output=True).returncode:
        return f"its commit ({given_on or 'none'}) is not part of this release"
    later = changed(given_on, commit)
    since = matching(later, ANSWERS_FOR.get(role, ("*",)))
    if role in {asked for asked, _ in FIX.values()}:
        since += nobodys(later)
    return f"checked {given_on[:7]}, and since then changed: {', '.join(since[:4])}{' ...' if len(since) > 4 else ''}" if since else ""


def check(base: str, commit: str) -> tuple[bool, list[str]]:
    files = changed(base, commit)
    if not files:
        return True, ["nothing to check: only records changed"]
    if not required(files, "version"):
        return True, ["documentation only: no role is required; run tests/test_no_private_data.py"]
    kind, rows, wrong = read_record(base, commit)
    lines = []
    grown = too_big_for_a_fix(base, commit) if kind == "fix" else []
    if grown:
        kind = "version"
        lines.append(f"declared a fix, treated as a version: it adds {', '.join(grown)}")
    roles = required(files, kind)
    faults = wrong + [f"{role}: {why}" for role in roles if (why := missing(role, rows.get(role), commit))]
    lines.append(f"{kind}, {len(files)} files, {len(roles)} roles required: {', '.join(roles)}")
    lines += [f"MISSING  {fault}" for fault in faults]
    lines += [f"note: {role} was not checked, {ACCEPTED}" for role in roles if role in rows and rows[role][1].startswith("not checked") and ACCEPTED in rows[role][1]]
    return not faults, lines


def install_hook() -> str:
    """Copies the hook into the clone's own .git/hooks. A hook that git takes from the working tree would change with
    every branch that is checked out, a stranger's branch included."""
    source = (Path(__file__).resolve().parent / "hooks" / "pre-push").read_bytes()
    # The place without core.hooksPath, looked at before anything is changed: when another hook is there, all stays as it is.
    target = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()) / "hooks" / "pre-push"
    if target.exists() and b"release check" not in target.read_bytes():
        raise SystemExit(f"release check: {target} is another hook; nothing was changed")
    subprocess.run(["git", "config", "--local", "--unset-all", "core.hooksPath"], capture_output=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source)
    target.chmod(0o755)
    return f"release check: the hook is in {target}"


def main() -> int:
    options = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    options.add_argument("--base", default="origin/main")
    options.add_argument("--commit", default="HEAD")
    options.add_argument("--install-hook", action="store_true")
    given = options.parse_args()
    if given.install_hook:
        print(install_hook())
        return 0
    good, lines = check(given.base, given.commit)
    print("release check: " + ("in order" if good else "STOPPED"), *lines, sep="\n  ")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
