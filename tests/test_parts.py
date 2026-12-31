"""The tests on several machines: the split, the check that nothing was left out, and the workflow's own rules (docs/parallel-tests.md)."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_browser import PLAYWRIGHT_VERSION
from tools import chosen_tests, parts

ROOT = Path(__file__).parent.parent
WORKFLOW = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
WORKFLOWS = ROOT / ".github" / "workflows"
CODE = re.sub(r"(?m)(^|\s)#.*$", "", WORKFLOW)                  # without the comments
PARTS = re.findall(r"(?m)^          - (\S+)$", CODE)
COMMIT = "a" * 40
SOME = {"t.py::light": "", **{f"t.py::test_{test}[{engine}-{way}]": engine for engine in ("chromium", "webkit") for test in "abc" for way in range(7)}}


def result(part: str, tests=SOME, **over) -> dict:
    mine = sorted(parts.chosen(tests, part))
    return {"part": part, "commit": COMMIT, "list": parts.digest(tests), "tests": mine, "ran": {name: ["passed", 1.0, 1] for name in mine}, **over}


def whole(tests=SOME, over=("light", *(f"{engine}-{n}-of-3" for engine in ("chromium", "webkit") for n in (1, 2, 3)))) -> list[dict]:
    return [result(part, tests) for part in over]


EXPECTED = {"commit": COMMIT, "list": parts.digest(SOME), "tests": sorted(SOME)}


# ---- the split ----

def test_the_parts_together_are_every_test_once_and_the_order_does_not_matter():
    names = [name for one in whole() for name in one["tests"]]
    assert sorted(names) == sorted(SOME)
    assert all(parts.chosen(dict(reversed(SOME.items())), one["part"]) == set(one["tests"]) for one in whole())


def test_the_parts_are_even_in_number_and_in_the_variants_of_each_test():
    sizes = [len(parts.chosen(SOME, f"webkit-{n}-of-4")) for n in range(1, 5)]
    assert max(sizes) - min(sizes) <= 1
    for test in "abc":
        each = [sum(f"test_{test}[" in name for name in parts.chosen(SOME, f"webkit-{n}-of-4")) for n in range(1, 5)]
        assert max(each) - min(each) <= 1


@pytest.mark.parametrize("part", ["", "all", "webkit", "webkit-0-of-3", "webkit-4-of-3", "firefox-1-of-3", "webkit-1-of-3 "])
def test_a_part_that_does_not_exist_is_an_error_and_not_an_empty_part(part):
    with pytest.raises(ValueError):
        parts.chosen(SOME, part)


# ---- the check at the end ----

def test_a_whole_run_is_in_order():
    assert parts.problems(EXPECTED, whole(), COMMIT) == []


def spoil(change) -> list[str]:
    results = whole()
    change(results)
    return parts.problems(EXPECTED, results, COMMIT)


def ends(ended: str, name: str = "t.py::light"):
    return lambda results: results[0]["ran"].update({name: [ended, 1.0, 1]})


@pytest.mark.parametrize("change, why", [
    (lambda r: r.pop(), "ran in no part"),                                                    # a job was skipped, or its file is missing
    (lambda r: r[0]["ran"].clear(), "ran in no part: t.py::light"),                           # it was chosen and never ran
    (lambda r: r.append(result("webkit-1-of-3")), "ran in 2 parts"),
    (lambda r: r[1].update(commit="b" * 40), "ran another commit"),
    (lambda r: r[1].update(list="x"), "saw another list of tests"),
    (lambda r: r[0]["ran"].update({"t.py::other": ["passed", 1.0, 1]}), "not in the list"),
    (lambda r: r[0]["ran"].update({"t.py::light": ["passed", 1.0, 2]}), "started 2 times"),   # tried again until it passed
    (ends("failed"), "failed: t.py::light"), (ends("skipped"), "skipped: t.py::light"), (ends("expected to fail"), "expected to fail"),
])
def test_what_stops_the_run(change, why):
    found = spoil(change)
    assert found and all(why in one for one in found), found


def test_only_the_named_private_tests_may_be_skipped():
    name = parts.LOCAL_ONLY[0]
    tests = {name: ""}
    one = result("light", tests)
    one["ran"][name][0] = "skipped"
    expected = {"commit": COMMIT, "list": parts.digest(tests), "tests": [name]}
    assert parts.problems(expected, [one], COMMIT) == []
    one["ran"][name][0] = "failed"
    assert parts.problems(expected, [one], COMMIT) != []


def test_every_test_that_may_be_skipped_exists():
    for name in parts.LOCAL_ONLY:
        file, _, test = name.partition("::")
        assert f"def {test}(" in (ROOT / file).read_text(encoding="utf-8"), name


def test_nothing_at_all_is_not_in_order():
    assert parts.problems({"commit": COMMIT, "list": parts.digest([]), "tests": []}, [], COMMIT) != []
    assert parts.problems({**EXPECTED, "commit": ""}, whole(), COMMIT) != []


SMALL = """
import pytest

@pytest.fixture
def _engine(request):
    return request.param

@pytest.fixture
def broken():
    yield
    raise RuntimeError

@pytest.mark.parametrize('_engine', ['chromium', 'webkit'], indirect=True)
@pytest.mark.parametrize('n', range(5))
def test_page(_engine, n): pass
def test_light(): pass
def test_fails(): assert 0
def test_clean_up(broken): pass
@pytest.mark.skip
def test_skipped(): pass
"""


@pytest.fixture
def project(tmp_path):
    """A small project of its own: two tests with a browser's name on them, a failing one, and one of every other kind."""
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "parts.py").write_bytes((ROOT / "tools" / "parts.py").read_bytes())
    (tmp_path / "test_it.py").write_text(SMALL)
    for command in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=agent-team@users.noreply.github.com", "commit", "-q", "-m", "x"]):
        subprocess.run(["git", *command], cwd=tmp_path, check=True)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True, check=True).stdout.strip()

    def run(name: str, *args: str) -> dict:
        (tmp_path / "results").mkdir(exist_ok=True)
        place = tmp_path / ("expected.json" if name == "expected" else f"results/{name}.json")
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "tools.parts", f"--part-results={place}", *args], cwd=tmp_path, capture_output=True)
        return json.loads(place.read_text())
    return tmp_path, commit, run


def test_the_plugin_and_the_check_with_a_real_pytest(project):
    place, commit, run = project
    assert len(run("expected", "--collect-only")["tests"]) == 14
    light = run("light", "--part", "light")
    assert {name.split("::")[1]: how[0] for name, how in light["ran"].items()} == {"test_light": "passed", "test_fails": "failed", "test_clean_up": "failed", "test_skipped": "skipped"}
    for part in ("chromium-1-of-2", "chromium-2-of-2", "webkit-1-of-2"):
        assert run(part, "--part", part)["commit"] == commit

    def check(*more):
        return subprocess.run([sys.executable, "tools/parts.py", "--expected", "expected.json", "--results", "results", "--commit", commit, *more], cwd=place, capture_output=True, text=True)
    stopped = check()
    assert stopped.returncode == 1 and stopped.stdout.count("ran in no part") == 2 and stopped.stdout.count("light: ") == 3, stopped.stdout + stopped.stderr
    run("webkit-2-of-2", "--part", "webkit-2-of-2")
    for name in ("test_fails", "test_clean_up", "test_skipped"):                              # as if these had passed too
        light["ran"][f"test_it.py::{name}"][0] = "passed"
    (place / "results" / "light.json").write_text(json.dumps(light))
    good = check()
    assert good.returncode == 0 and "in order" in good.stdout, good.stdout + good.stderr
    assert check("--jobs", "skipped").returncode == 1


# ---- the workflow ----

def test_the_workflow_runs_every_part_of_both_engines():
    count = {engine: int(re.search(rf"{engine}-1-of-(\d+)", CODE)[1]) for engine in ("chromium", "webkit")}
    assert PARTS == ["light", *(f"{engine}-{n}-of-{of}" for engine, of in count.items() for n in range(1, of + 1))]
    assert len(PARTS) <= 20                                   # what a free account may run at once


def test_the_workflow_has_read_only_rights_no_secrets_and_no_strangers():
    assert CODE.count("permissions") == 1 and re.search(r"(?m)^permissions:\n  contents: read *\n\n", CODE)
    triggers = CODE.split("\non:\n")[1].split("\npermissions:")[0]
    assert re.findall(r"(?m)^  (\w+):", triggers) == ["push", "workflow_dispatch"] and '["test/**", "!test/light-*", "!test/part-*", "!test/android*", "!test/folder*"]' in triggers
    for word in ("secrets", "pull_request", "id-token", "write", "deploy", "github.token", "GITHUB_TOKEN", "environment:"):
        assert word not in CODE, word
    assert CODE.count("persist-credentials: false") == CODE.count("actions/checkout@") == 2
    assert not re.search(r"(?m)^\s+ref:", CODE)                    # what is tested is the commit that the run belongs to


SMALL_RUNS = {"tests-light.yml": ["test/light-*", "test/android*"], "tests-part.yml": ["test/part-*"], "folder-systems.yml": ["test/folder*"]}
BY_HAND = {"folder-systems.yml"}
MACHINES = {"folder-systems.yml": ["windows-2025", "macos-15"]}       # standard ones, free for a public repository; the others have ubuntu-24.04


def test_the_small_runs_start_exactly_where_the_full_one_does_not():
    left_out = re.findall(r'"!([^"]+)"', CODE.split("\non:\n")[1].split("\npermissions:")[0])
    assert sorted(left_out) == sorted(branch for branches in SMALL_RUNS.values() for branch in branches)


@pytest.mark.parametrize("name", SMALL_RUNS)
def test_a_small_run_can_do_no_more_than_the_full_one(name):
    code = re.sub(r"(?m)(^|\s)#.*$", "", (WORKFLOWS / name).read_text(encoding="utf-8"))
    triggers = code.split("\non:\n")[1].split("\npermissions:")[0]
    assert re.findall(r"(?m)^  (\w+):", triggers) == ["push"] + ["workflow_dispatch"] * (name in BY_HAND) and re.findall(r'"([^"]+)"', triggers) == SMALL_RUNS[name]
    assert code.count("permissions") == 1 and re.search(r"(?m)^permissions:\n  contents: read *\n\n", code)
    for word in ("secrets", "pull_request", "id-token", "write", "deploy", "github.token", "GITHUB_TOKEN", "environment:", "upload-artifact", "npx", "npm "):
        assert word not in code, word
    machines = MACHINES.get(name, ["ubuntu-24.04"])
    assert code.count("persist-credentials: false") == code.count("actions/checkout@") == len(machines) and not re.search(r"(?m)^\s+ref:", code)
    assert re.findall(r"runs-on: (\S+)", code) == machines and code.count("timeout-minutes:") == len(machines)
    used = re.findall(r"uses: (\S+)", code)
    assert len(used) == 2 * len(machines) and set(used) < set(re.findall(r"uses: (\S+)", CODE))       # the same pinned commits
    installs = re.findall(r"pip install.*", code)
    assert installs and all("--require-hashes" in one and "--only-binary :all:" in one and re.search(r"-r requirements(-dev)?\.lock'?$", one) for one in installs)
    for block in re.findall(r"(?m)^( +)run: (.*(?:\n(?:\1  .*|\s*$))*)", code):
        assert "${{" not in block[1], block[1]


@pytest.mark.parametrize("name", SMALL_RUNS)
def test_the_gate_cannot_take_a_small_run_for_the_full_one(name):
    from tools import release_check
    assert release_check.TESTS == ".github/workflows/tests.yml" != f".github/workflows/{name}"
    assert sorted(release_check.SMALL_RUNS) == sorted(f".github/workflows/{one}" for one in SMALL_RUNS)
    assert release_check.LAST_JOB not in (WORKFLOWS / name).read_text(encoding="utf-8")
    assert release_check.required([f".github/workflows/{name}"], "fix") == ["qa-tester", "security-defender"]


def test_the_chosen_files_are_the_ones_the_commit_names(tmp_path):
    (tmp_path / "tests").mkdir()
    for name in ("test_browser.py", "test_a_browser.py", "test_app.py"):
        (tmp_path / "tests" / name).write_text("")
    take = lambda text: chosen_tests.chosen(text, tmp_path)
    assert take("Try it\n\nRun-tests: tests/test_a_browser.py  tests/test_browser.py tests/test_a_browser.py\n") == ["tests/test_a_browser.py", "tests/test_browser.py"]
    for wrong in ("Try it", "Run-tests:", "Run-tests: tests/test_app.py", "Run-tests: tests/test_none_browser.py", "Run-tests: tests/../tests/test_a_browser.py",
                  "Run-tests: tests/test_a_browser.py -p other", "Run-tests: --collect-only", "Run-tests: tests/test_a_browser.py;ls", "Run-tests: $(ls)",
                  "Run-tests: " + " ".join(f"tests/test_{n}_browser.py" for n in range(7))):
        with pytest.raises(ValueError):
            take(wrong)


def test_the_workflow_uses_free_machines_and_ends():
    assert set(re.findall(r"runs-on: (\S+)", CODE)) == {"ubuntu-24.04"}
    assert CODE.count("timeout-minutes:") == CODE.count("runs-on:") == 2
    assert re.findall(r"timeout-minutes: (\d+)", CODE) == ["120", "10"] and "A part is stopped after 120 minutes." in (ROOT / "docs" / "parallel-tests.md").read_text(encoding="utf-8")


def test_every_action_is_githubs_own_and_pinned_to_a_full_commit():
    used = re.findall(r"uses: (\S+)", CODE)
    assert len(used) == 6 and all(re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40}", one) for one in used), used


def test_no_expression_stands_inside_a_command():
    """What GitHub fills in becomes part of the script itself: it goes through the environment instead."""
    for block in re.findall(r"(?m)^( +)run: (.*(?:\n(?:\1  .*|\s*$))*)", CODE):
        assert "${{" not in block[1], block[1]
    assert CODE.count("run: ") == 5


def test_packages_are_installed_by_their_hashes_only():
    installs = re.findall(r"pip install.*", CODE)
    assert len(installs) == 2 and all("--require-hashes" in one and "--only-binary :all:" in one and one.endswith("-r requirements-dev.lock") for one in installs)
    assert "npm " not in CODE and "npx" not in CODE
    listed = (ROOT / "tests" / "browser" / "playwright.sha512").read_text(encoding="utf-8").splitlines()
    assert [line.split("  ")[1] for line in listed] == [f"{name}-{PLAYWRIGHT_VERSION}.tgz" for name in ("playwright", "playwright-core")]
    assert all(re.fullmatch(r"[0-9a-f]{128}  \S+", line) for line in listed)


def test_the_results_file_is_given_with_an_equals_sign():
    """Written as two words, pytest takes a file that is already there for a place of tests, and every test gets another name."""
    assert CODE.count("--part-results=") == CODE.count("--part-results") == 2


def test_only_the_results_are_uploaded():
    assert re.findall(r"(?m)^ +path: (.*?)\s*$", CODE) == ["${{ runner.temp }}/results/${{ matrix.part }}.json", "${{ runner.temp }}/results"]


def test_the_last_job_always_runs_and_has_the_name_the_gate_looks_for():
    from tools import release_check
    last = CODE.split("\n  every-test-ran-once:\n")[1]
    assert re.search(rf"(?m)^    name: {release_check.LAST_JOB}\s*$", last) and "if: ${{ always() }}" in last and "needs: part" in last
    assert (ROOT / release_check.TESTS).is_file()


def test_neither_site_is_deployed_from_a_test_branch():
    """Render follows the blueprint's own branch (main); no preview is made of any other."""
    blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert not re.search(r"(?mi)^\s*(branch|previews|pullRequestPreviewsEnabled|previewsEnabled)\s*:", blueprint)


def test_what_an_engine_cannot_do_is_named_and_is_no_passed_test_there():
    """Rule 16: it was counted as passed in WebKit, or would have read like a forgotten test."""
    listed = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests/test_a11y_browser.py"], cwd=Path(__file__).parent.parent, capture_output=True, text=True).stdout
    finger = [line for line in listed.splitlines() if "::test_e1_every_button_is_reached_by_finger[" in line]
    assert finger and all("chromium" in line for line in finger)
    assert "not checked in webkit: test_e1_every_button_is_reached_by_finger (" in listed
