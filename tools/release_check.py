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

    - Tests: run 12345678901 on 1a2b3c4

The line "Tests" names a run of .github/workflows/tests.yml (docs/parallel-tests.md). GitHub is asked about it, and it
counts only when it ran this release's own code, all of it, and passed. Without such a run the release stops.

Without "Kind: fix" and a reason a release is a version, and every checking role is required. A verdict counts
when it is "pass", "pass with lows" or "pass with findings" and nothing that role answers for has changed since the commit it was given on.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.request
from fnmatch import fnmatch
from pathlib import Path

VIEW = "app/view.py"       # turns the board into what both pages show: texts, screens and what comes from outside, so all four roles answer for it
SCREENS = ("app/static/*", "app/templates/*", VIEW)
TEXTS = ("app/strings.py", "app/team.py", "app/sources.py", "app/templates/*", VIEW)
DATA = ("app/board.py", "app/store.py", "app/drive.py", "app/folder.py", "app/runs.py", "app/logreader.py")
DEPENDENCIES = ("requirements*", "app/static/vendor/*")
INPUT = ("app/main.py", "app/security.py", "app/config.py", "app/language.py", "app/board.py", "app/drive.py", "app/folder.py", "app/runs.py", "app/logreader.py", VIEW, "render.yaml", ".github/*", *DEPENDENCIES)
CODE = ("app/*", "tests/*", "tools/*", ".github/*", "render.yaml", "requirements*", "pytest.ini")
DOCS = ("*.md", "docs/*")
PACKAGES = ("tools/lock.py", "tools/package_wait.py", "tools/toolbox.py", "team/toolbox.md", "docs/packages.md",
            "tests/android/machine.env", "tests/android/terms.py", "tests/android/emulator.sh", "tests/android/alone.py", "tests/android/adb.py",
            "tests/browser/playwright.sha512", "tests/browser/vendor/*")      # what decides which packages and outside tools are let in
GATE = ("team/*",       # rules, permissions, roles, skills, checklists, lessons: every agent reads them as its orders, and a new file there is guarded from its first day
        "tools/permissions.py", "tools/worklog.py", "tools/release_check.py", "tools/hooks/*",
        "tools/parts.py", "tests/conftest.py", "pytest.ini",       # these three decide which tests there are: one left out there is missing from the full run, and it is green
        "tools/which_checks.py", "tools/roles.py", "tests/test_sets.py",       # they write into the role files and say which questions a change is asked: what every agent reads comes from them
        "tests/android/alone.py", "tests/android/emulator.sh")       # what the team may do alone, and what stops a release; the last two cut the phone's network off and prove it
BINDING = ("team/*", "docs/packages.md")       # documents that permit or forbid: a change in one is never "documentation only"
RECORDS = ("docs/checks/*", "docs/review*.md")       # what the checkers themselves write: it never calls for a check

# A small fix: what it touches, the role that must also check it, and the files that say so.
# The same table as in team/runbook.md; tests/test_release_check.py keeps the two equal.
FIX = {
    "Text or language": ("translator", TEXTS),
    "Anything seen or used on a phone": ("mobile-tester", SCREENS),
    "Screens or personal data": ("accessibility-and-privacy", (*SCREENS, *DATA)),
    "Input, sign-in or secrets": ("security-defender", INPUT),
    "What lets a package or an outside tool in": ("vulnerability-researcher", PACKAGES),
    "What binds the agents (every file under `team/`), or the release check itself": ("security-defender", GATE),
}
OF_THE_APP = {role for role, patterns in FIX.values() if any(pattern.startswith("app/") for pattern in patterns)}
# A version: every checking role, with the files it answers for (a change there makes an older verdict too old).
VERSION = {
    "qa-tester": CODE, "code-reviewers": CODE, "usability-tester": (*SCREENS, *TEXTS), "performance-tester": ("app/*",),
    "penetration-tester": INPUT, "documentation-writer": DOCS,
    **{role: files for role, files in FIX.values()},
    "security-defender": (*INPUT, *GATE),        # two lines of the table are this role's: it answers for both
    "vulnerability-researcher": (*INPUT, *PACKAGES),
}
LEGAL = ("legal-advisor", (*TEXTS, *DATA, *DEPENDENCIES, "LICENSE*", "docs/packages.md", "tests/android/machine.env", "tests/android/terms.py"))
ANSWERS_FOR = {**VERSION, LEGAL[0]: LEGAL[1]}
TESTS = ".github/workflows/tests.yml"
SMALL_RUNS = (".github/workflows/tests-light.yml", ".github/workflows/tests-part.yml", ".github/workflows/folder-systems.yml")          # they never count; one that failed on the released commit is said
LAST_JOB = "every test ran once"          # the job of that workflow that proves nothing was left out
RUN_NEEDED = True                         # a release without a full run that passed on GitHub is stopped (the operator, 2026-12-30). Only the operator changes this back
WHAT_TO_DO = ('what to do: push this commit to a branch test/<name>, wait until the last job, "every test ran once", is green, and write '
              '"- Tests: run <number> on <commit>" in the check file (docs/parallel-tests.md, "Start a run")')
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
    flags, routes = added("app/config.py", r"FEATURE_[A-Z0-9_]+"), added("app/main.py", r"@app\.[a-z_]+\(([^,)]+)")
    packages = matching(changed(base, commit), DEPENDENCIES)
    return [f"a feature ({name})" for name in sorted(flags)] + [f"a route ({name})" for name in sorted(routes)] + [f"a dependency ({name})" for name in packages]


def nobodys(files: list[str]) -> list[str]:
    """Files of the app that no line of the table names. They call for every role that answers for files of the app, and make its verdicts too old."""
    known = [pattern for _, patterns in FIX.values() for pattern in patterns]
    return [name for name in files if name.startswith("app/") and not matching([name], known)]


def required(files: list[str], kind: str) -> list[str]:
    if not [name for name in files if matching([name], BINDING) or not matching([name], DOCS)]:
        return []                                                # documentation only
    if kind == "version":
        return [*VERSION, *([LEGAL[0]] if matching(files, LEGAL[1]) else [])]
    strange = nobodys(files)
    return list(dict.fromkeys(["qa-tester", *(role for role, patterns in FIX.values() if strange and role in OF_THE_APP or matching(files, patterns))]))       # a file nobody placed: ask everybody


def read_record(base: str, commit: str) -> tuple[str, dict[str, tuple[str, str]], list[str], str]:
    """(kind, {role: (commit, verdict)}, what is wrong with the file, its "Tests" line)."""
    records = [name for name in names("--diff-filter=AM", base, commit, "--", "docs/checks") if name.endswith(".md") and not name.endswith("/README.md")]
    if len(records) != 1:
        return "version", {}, [f"one check file is needed in docs/checks/, found {len(records)}"], ""
    text = git("show", f"{commit}:{records[0]}")
    field = lambda name: (re.search(rf"^- {name}:[ \t]*(.*\S)", text, flags=re.MULTILINE) or [None, ""])[1]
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
    return kind, rows, wrong, field("Tests")


def ask(path: str) -> dict:
    """GitHub's public answer about a public repository: no key is used, and none is needed."""
    with urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{path}", headers={"Accept": "application/vnd.github+json"}), timeout=30) as answer:
        return json.load(answer)


def tests_run(said: str, commit: str) -> tuple[list[str], list[str]]:
    """(why the named run of the tests does not count, what else to say about it)."""
    if not said:
        return (["the check file names no full run of the tests on GitHub"] if RUN_NEEDED else []), ([] if RUN_NEEDED else ["note: no run of the tests on GitHub is named"])
    named = re.fullmatch(r"run (\d{1,20}) on ([0-9a-f]{7,40})", said)
    if not named:
        return [f'the line is "run <number> on <commit>", not "{said}"'], []
    number, given_on = named.groups()
    if subprocess.run(["git", "merge-base", "--is-ancestor", given_on, commit], capture_output=True).returncode:
        return [f"its commit ({given_on}) is not part of this release"], []
    if later := changed(given_on, commit):
        return [f"ran on {given_on[:7]}, and since then changed: {', '.join(later[:4])}{' ...' if len(later) > 4 else ''}"], []
    full = git("rev-parse", "--verify", f"{given_on}^{{commit}}").strip()
    place = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", git("remote", "get-url", "origin").strip())
    if not place:
        return ["origin is not a repository on GitHub"], []
    try:
        run = ask(f"{place[1]}/actions/runs/{number}")
        jobs = ask(f"{place[1]}/actions/runs/{number}/jobs?per_page=100")["jobs"]
        others = ask(f"{place[1]}/actions/runs?head_sha={full}&per_page=100")["workflow_runs"]
        faults = [f"run {number}: {what} is {got}, not {wanted}" for what, got, wanted in (
            ("its commit", run["head_sha"], full),
            ("its workflow", run["path"].split("@")[0], TESTS),
            ("its repository", run["head_repository"]["full_name"].lower(), place[1].lower()),
            ("its state", run["status"], "completed"),
            ("its result", run["conclusion"], "success"),
            ("its attempt", run["run_attempt"], 1),          # a run repeated until it is green says nothing: start a new one
            (f'the job "{LAST_JOB}"', [job["conclusion"] for job in jobs if job["name"] == LAST_JOB], ["success"]),
        ) if got != wanted]
        if run["event"] not in ("push", "workflow_dispatch"):
            faults.append(f"run {number}: started by {run['event']}")
        faults += [f"run {number}: the job {job['name']} ended with {job['conclusion']}" for job in jobs if job["conclusion"] != "success" and job["name"] != LAST_JOB]
        failed = [str(one["id"]) for one in others if one["path"].split("@")[0] in (TESTS, *SMALL_RUNS) and one["conclusion"] == "failure" and str(one["id"]) != number]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return [f"GitHub could not be asked about run {number} ({type(error).__name__}: {error})"], []
    return faults, [f"note: on the same commit these runs failed: {', '.join(failed)}. Say why in the check file"] if failed else []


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
    if role in OF_THE_APP:
        since += nobodys(later)
    return f"checked {given_on[:7]}, and since then changed: {', '.join(since[:4])}{' ...' if len(since) > 4 else ''}" if since else ""


def check(base: str, commit: str) -> tuple[bool, list[str]]:
    files = changed(base, commit)
    if not files:
        return True, ["nothing to check: only records changed"]
    if not required(files, "version"):
        return True, ["documentation only: no role is required; run tests/test_no_private_data.py"]
    kind, rows, wrong, run = read_record(base, commit)
    lines = []
    grown = too_big_for_a_fix(base, commit) if kind == "fix" else []
    if grown:
        kind = "version"
        lines.append(f"declared a fix, treated as a version: it adds {', '.join(grown)}")
    roles = required(files, kind)
    refused, notes = tests_run(run, commit)
    faults = wrong + [f"tests: {why}" for why in refused] + [f"{role}: {why}" for role in roles if (why := missing(role, rows.get(role), commit))]
    if matching(files, GATE) and rows.get("security-defender", ("", ""))[1].startswith("not checked"):       # no yes covers this one: team/permissions.md, "Checks"
        faults.append(f"security-defender: \"not checked\" never counts for a release that changes {', '.join(matching(files, GATE)[:4])}")
    lines.append(f"{kind}, {len(files)} files, {len(roles)} roles required: {', '.join(roles)}")
    lines += [f"MISSING  {fault}" for fault in faults]
    lines += [WHAT_TO_DO] if refused else []
    lines += [f"note: {role} was not checked, {ACCEPTED}" for role in roles if role in rows and rows[role][1].startswith("not checked") and ACCEPTED in rows[role][1]]
    return not faults, lines + notes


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
