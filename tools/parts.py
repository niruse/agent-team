"""Splits the tests over several machines, and proves afterwards that nothing was left out (docs/parallel-tests.md).

As a pytest plugin, one part at a time:

    python -m pytest -p tools.parts --part light           --part-results=light.json
    python -m pytest -p tools.parts --part webkit-3-of-8   --part-results=webkit-3-of-8.json
    python -m pytest -p tools.parts --collect-only         --part-results=expected.json      # the whole list, runs nothing

(With "=": as two words, pytest takes a results file that is already there for a place of tests.)

Then the check over what the parts wrote:

    python tools/parts.py --expected expected.json --results <folder> --commit <full id> [--jobs success]

It fails when a test ran in no part or in two, when one did not pass, or when a part ran another commit or saw
another list of tests. Without `--part` the plugin changes nothing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

LIGHT = "light"                     # every test that needs no browser
PART = re.compile(r"([a-z]+)-(\d+)-of-(\d+)")
# What a public machine cannot run, by exact name: they need something private. They may be skipped there, nothing
# else may, and they are run where the project is worked on before a release.
LOCAL_ONLY = (
    "tests/test_no_private_data.py::test_deny_list_words_are_nowhere_in_files_images_or_history",      # the list of private words
    "tests/test_original_code.py::test_no_block_of_code_is_shared_with_the_other_project",               # the other project
    "tests/test_original_code.py::test_no_block_of_code_in_history_is_shared_with_the_other_project",
)


def deal(names: list[str], parts: int) -> dict[str, int]:
    """{test: part, from 1}. The same list always gives the same answer, in whatever order it comes. The variants of
    one test cost about the same, so they are dealt out one after another; within a test the order is by hash, or
    every second variant (one language, one engine) could land on the same machine."""
    def key(name: str) -> tuple[str, str]:
        return name.split("[")[0], hashlib.sha256(name.encode()).hexdigest()
    return {name: place % parts + 1 for place, name in enumerate(sorted(names, key=key))}


def chosen(tests: dict[str, str], part: str) -> set[str]:
    """The tests of one part. `tests` is {test: engine, or "" for a test without a browser}."""
    if part == LIGHT:
        return {name for name, engine in tests.items() if not engine}
    found = PART.fullmatch(part)
    if not found or not 1 <= int(found[2]) <= int(found[3]):
        raise ValueError(f"a part is \"{LIGHT}\" or like \"webkit-3-of-8\", not {part!r}")
    mine = [name for name, engine in tests.items() if engine == found[1]]
    if not mine:
        raise ValueError(f"no test runs in {found[1]!r}")
    return {name for name, place in deal(mine, int(found[3])).items() if place == int(found[2])}


def digest(names) -> str:
    return hashlib.sha256("\n".join(sorted(names)).encode()).hexdigest()


# ---- the pytest plugin ----

def pytest_addoption(parser):
    parser.addoption("--part", default="", help='"light", or for example "webkit-3-of-8"')
    parser.addoption("--part-results", default="", help="write what ran, and how it ended, to this file")


def pytest_configure(config):
    config.pluginmanager.register(Part(config), "one-part-of-the-tests")


class Part:
    def __init__(self, config) -> None:
        self.config, self.part, self.file = config, config.getoption("--part"), config.getoption("--part-results")
        self.all: list[str] = []
        self.mine: list[str] = []
        self.ran: dict[str, list] = {}

    def pytest_collection_modifyitems(self, config, items):
        import pytest
        tests = {item.nodeid: getattr(item, "callspec", None) and item.callspec.params.get("_engine") or "" for item in items}
        if len(tests) != len(items):
            raise pytest.UsageError("two tests have the same name")
        self.all = list(tests)
        if self.part:
            try:
                mine = chosen(tests, self.part)
            except ValueError as wrong:
                raise pytest.UsageError(str(wrong))
            config.hook.pytest_deselected(items=[item for item in items if item.nodeid not in mine])
            items[:] = [item for item in items if item.nodeid in mine]
        self.mine = [item.nodeid for item in items]

    def pytest_runtest_logreport(self, report):
        """The worst of set-up, test and clean-up is how the test ended."""
        ended, seconds, times = self.ran.get(report.nodeid, ["passed", 0.0, 0])
        if hasattr(report, "wasxfail"):
            ended = "expected to fail"
        elif report.outcome != "passed" and ended != "failed":
            ended = report.outcome
        self.ran[report.nodeid] = [ended, round(seconds + report.duration, 2), times + (report.when == "setup")]

    def pytest_sessionfinish(self, session):
        if not self.file:
            return
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=session.config.rootpath, capture_output=True, text=True).stdout.strip()
        said = {"part": self.part, "commit": commit, "list": digest(self.all), "tests": self.mine, "ran": self.ran}
        Path(self.file).write_text(json.dumps(said, indent=1), encoding="utf-8")


# ---- the check at the end ----

def problems(expected: dict, results: list[dict], commit: str) -> list[str]:
    found, where = [], {}
    if not expected["tests"]:
        found.append("the list of tests is empty")
    if expected["commit"] != commit:
        found.append(f"the list of tests is of another commit ({expected['commit'][:7] or 'none'})")
    for one in results:
        if one["commit"] != commit:
            found.append(f"{one['part']}: ran another commit ({one['commit'][:7] or 'none'})")
        if one["list"] != expected["list"]:
            found.append(f"{one['part']}: saw another list of tests")
        for name, (ended, _, times) in one["ran"].items():
            where.setdefault(name, []).append(one["part"])
            if times != 1:
                found.append(f"{one['part']}: started {times} times: {name}")
            if ended != "passed" and not (ended == "skipped" and name.split("[")[0] in LOCAL_ONLY):
                found.append(f"{one['part']}: {ended}: {name}")
    found += [f"ran in no part: {name}" for name in expected["tests"] if name not in where]
    found += [f"ran in {len(parts)} parts ({', '.join(parts)}): {name}" for name, parts in where.items() if len(parts) > 1]
    found += [f"not in the list of tests: {name}" for name in where if name not in set(expected["tests"])]
    return found


def report(expected: dict, results: list[dict], commit: str, wrong: list[str]) -> list[str]:
    ran = [(seconds, name, one["part"], ended) for one in results for name, (ended, seconds, _) in one["ran"].items()]
    lines = [f"{'STOPPED' if wrong else 'in order'}: commit {commit}, {len(expected['tests'])} tests in the list, {len(ran)} ran in {len(results)} parts"]
    lines += [f"  WRONG  {one}" for one in wrong]
    lines += [f"  not run here, run it where the project is worked on: {name}" for _, name, _, ended in sorted(ran) if ended == "skipped"]
    lines += [f"  {sum(row[1] for row in one['ran'].values()) / 60:5.1f} minutes, {len(one['ran']):3} tests: {one['part']}" for one in sorted(results, key=lambda one: one["part"])]
    lines += ["  the slowest:"] + [f"  {seconds:6.1f} s  {name}" for seconds, name, _, _ in sorted(ran, reverse=True)[:15]]
    return lines


def main() -> int:
    options = argparse.ArgumentParser(description="Did every test run exactly once, on this commit, and pass?")
    for name in ("--expected", "--results", "--commit"):
        options.add_argument(name, required=True)
    options.add_argument("--jobs", default="success", help="how the jobs of the parts ended, together")
    given = options.parse_args()
    expected = json.loads(Path(given.expected).read_text(encoding="utf-8"))
    results = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(Path(given.results).rglob("*.json"))]
    wrong = problems(expected, results, given.commit)
    if given.jobs != "success":
        wrong.insert(0, f"a job of the parts did not succeed ({given.jobs})")
    print(*report(expected, results, given.commit, wrong), sep="\n")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
