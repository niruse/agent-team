"""The gate before a release: which roles must have checked it, tried on made-up changes in a repository of its own."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from app import team
from tools import release_check as gate

ROOT = Path(__file__).parent.parent
SCRIPT = ROOT / "tools" / "release_check.py"


def without_the_run(text: str) -> str:
    """The checker as it is, but for the run on GitHub: for the tests about the roles, which have no GitHub to ask."""
    assert text.count("\nRUN_NEEDED = True ") == 1
    return text.replace("\nRUN_NEEDED = True ", "\nRUN_NEEDED = False ")


class Repo:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.git("init", "-q", "-b", "main")
        self.base = self.change({"app/main.py": "", "app/config.py": "", "app/static/office.css": "a", "app/strings.py": "a", "README.md": "a"})

    def git(self, *args: str) -> str:
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "agent-team@users.noreply.github.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "agent-team@users.noreply.github.com"}
        return subprocess.run(["git", *args], cwd=self.path, env=env, capture_output=True, text=True, check=True).stdout.strip()

    def change(self, files: dict[str, str]) -> str:
        for name, text in files.items():
            (self.path / name).parent.mkdir(parents=True, exist_ok=True)
            (self.path / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def record(self, rows: dict[str, tuple[str, str]], head: str = "") -> str:
        lines = [f"| {role} | {commit} | {verdict} | 2026-12-30 |" for role, (commit, verdict) in rows.items()]
        return self.change({"docs/checks/one.md": "\n".join(["# Release", head, "", "| Role | Commit | Verdict | Date |", "|---|---|---|---|", *lines])})

    def gate(self, base: str = "") -> tuple[int, str]:
        script = self.path.parent / f"{self.path.name}-release_check.py"       # beside the repository, not in it
        script.write_text(without_the_run(SCRIPT.read_text(encoding="utf-8")), encoding="utf-8")
        done = subprocess.run([sys.executable, str(script), "--base", base or self.base], cwd=self.path, capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr


FIX = "- Kind: fix\n- Reason: a colour was wrong"


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def test_everything_in_order(repo):
    commit = repo.change({"app/static/office.css": "b"})
    repo.record({role: (commit[:7], "pass with lows") for role in gate.VERSION})
    code, said = repo.gate()
    assert code == 0 and "in order" in said and "version" in said


def test_a_version_needs_every_checking_role_whatever_changed(repo):
    commit = repo.change({"tests/test_x.py": "b"})
    for role in gate.VERSION:
        repo.record({other: (commit, "pass") for other in gate.VERSION if other != role})
        code, said = repo.gate()
        assert code == 1 and f"MISSING  {role}: did not check it" in said and said.count("MISSING") == 1, role


def test_the_legal_advisor_is_asked_when_visitors_texts_personal_data_or_licences_change(repo):
    assert "legal-advisor" not in gate.required(["app/static/office.js"], "version")
    for name in ("app/strings.py", "app/board.py", "LICENSE", "docs/packages.md", "tests/android/machine.env"):
        assert "legal-advisor" in gate.required(["app/static/office.js", name], "version"), name


@pytest.mark.parametrize("changed, roles", [
    ({"app/strings.py": "b"}, {"translator"}),
    ({"app/static/office.css": "b"}, {"mobile-tester", "accessibility-and-privacy"}),
    ({"app/main.py": "b = 1"}, {"security-defender"}),
    ({"tests/test_x.py": "b"}, set()),
    ({"app/something_new.py": "b"}, {"translator", "mobile-tester", "accessibility-and-privacy", "security-defender"}),
])
def test_a_small_fix_needs_the_qa_tester_and_the_roles_its_files_call_for(repo, changed, roles):
    commit = repo.change(changed)
    repo.record({}, FIX)
    code, said = repo.gate()
    assert code == 1 and set(re.findall(r"MISSING  ([a-z-]+):", said)) == roles | {"qa-tester"}
    repo.record({role: (commit, "pass") for role in roles | {"qa-tester"}}, FIX)
    assert repo.gate()[0] == 0


def test_a_verdict_is_too_old_only_when_something_of_that_role_changed_since(repo):
    first = repo.change({"app/strings.py": "b"})
    second = repo.change({"app/static/office.css": "b"})
    everybody = {role: (second, "pass") for role in ("qa-tester", "mobile-tester", "accessibility-and-privacy")}
    repo.record({**everybody, "translator": (first, "pass")}, FIX)
    assert repo.gate()[0] == 0                                    # the style sheet is not the translator's
    repo.record({**everybody, "translator": (first, "pass"), "mobile-tester": (first, "pass")}, FIX)
    code, said = repo.gate()
    assert code == 1 and "mobile-tester: checked" in said and "app/static/office.css" in said and said.count("MISSING") == 1


@pytest.mark.parametrize("name", ["app/view.py", "app/something_new.py"])
def test_what_both_pages_show_makes_four_verdicts_too_old(repo, name):
    """The QA tester on 926351b (Q2): app/view.py was in nobody's list, so a change to it left old verdicts standing."""
    first = repo.change({"app/strings.py": "b"})
    second = repo.change({name: "b"})
    roles = ("translator", "mobile-tester", "accessibility-and-privacy", "security-defender")
    repo.record({"qa-tester": (second, "pass"), **{role: (first, "pass") for role in roles}}, FIX)
    code, said = repo.gate()
    assert code == 1 and all(f"{role}: checked" in said for role in roles) and said.count("MISSING") == 4


@pytest.mark.parametrize("grown, why", [({"app/config.py": 'x = "FEATURE_SHINY"'}, "a feature (FEATURE_SHINY)"), ({"requirements.txt": "shiny==1.0"}, "a dependency (requirements.txt)"),
                                        ({"app/main.py": '@app.get("/shiny")'}, 'a route ("/shiny")')])
def test_a_fix_that_adds_something_is_a_version(repo, grown, why):
    commit = repo.change(grown)
    repo.record({role: (commit, "pass") for role in ("qa-tester", "security-defender")}, FIX)
    code, said = repo.gate()
    assert code == 1 and why in said and "code-reviewers: did not check it" in said


def test_the_whole_name_of_a_new_feature_is_said(repo):
    """It stopped at a digit: FEATURE_A11Y_MENU was "FEATURE_A"."""
    repo.change({"app/config.py": 'x = "FEATURE_A11Y_MENU"'})
    repo.record({}, FIX)
    assert "a feature (FEATURE_A11Y_MENU)" in repo.gate()[1]


@pytest.mark.parametrize("name", ["tests/browser/vendor/axe.min.js", "tests/browser/playwright.sha512"])
def test_other_projects_files_in_the_tests_are_the_vulnerability_researchers(repo, name):
    first = repo.change({"tests/test_x.py": "b"})
    second = repo.change({name: "b"})
    repo.record({**{role: (second, "pass") for role in gate.VERSION}, "vulnerability-researcher": (first, "pass")})
    code, said = repo.gate()
    assert code == 1 and "vulnerability-researcher: checked" in said and said.count("MISSING") == 1


PACKAGES = ["tools/lock.py", "tools/package_wait.py", "tools/toolbox.py", "team/toolbox.md", "docs/packages.md",
            "tests/android/machine.env", "tests/android/terms.py", "tests/android/emulator.sh", "tests/android/alone.py", "tests/android/adb.py",
            "tests/browser/playwright.sha512", "tests/browser/vendor/axe.min.js"]


@pytest.mark.parametrize("name", PACKAGES)
def test_what_lets_a_package_or_a_tool_in_is_the_vulnerability_researchers(repo, name):
    """The reviews of 02e49cf: a change to one of these asked nobody, or only the QA tester, and left the researcher's verdict standing."""
    first = repo.change({name: "a"})
    repo.record({}, FIX)
    code, said = repo.gate()
    both = {"security-defender"} if gate.matching([name], gate.GATE) else set()         # the two that cut the phone's network off, and what is under team/, are the defender's too
    assert code == 1 and set(re.findall(r"MISSING  ([a-z-]+):", said)) == {"qa-tester", "vulnerability-researcher"} | both
    second = repo.change({name: "b"})
    repo.record({**{role: (second, "pass") for role in (*gate.VERSION, "legal-advisor")}, "vulnerability-researcher": (first, "pass")})
    code, said = repo.gate()
    assert code == 1 and f"vulnerability-researcher: checked {first[:7]}, and since then changed: {name}" in said and said.count("MISSING") == 1


OF_THE_TEAM = ["team/roles/devops.md", "team/roles/a-new-role.md", "team/skills/privacy-in-texts/SKILL.md", "team/checklists/accessibility-and-privacy.md",
               "team/lessons.md", "team/design-rules.md", "team/threat-checklist.md", "team/README.md"]       # what every agent reads as its orders


@pytest.mark.parametrize("name", [*OF_THE_TEAM, "team/rules.md", "team/permissions.md", "team/board-format.md", "team/decisions.md", "team/runbook.md", "team/scheduled-work.md", "team/roles/manager.md", "tools/permissions.py", "tools/worklog.py", "tools/release_check.py", "tools/hooks/pre-push", "tools/hooks/claude-code.json"])
def test_the_rules_and_the_gate_itself_are_the_security_defenders(repo, name):
    """T5 of the review of 2f8303d: a small fix there asked only the QA tester, and an older verdict of the defender stayed valid."""
    first = repo.change({name: "a", "app/main.py": "b"})           # both of the defender's lines at once: asked once
    repo.record({}, FIX)
    code, said = repo.gate()
    assert code == 1 and re.findall(r"MISSING  ([a-z-]+):", said) == ["qa-tester", "security-defender"]
    second = repo.change({name: "b"})
    everybody = {role: (second, "pass") for role in (*gate.VERSION, "legal-advisor")}
    for head in (FIX, ""):
        repo.record({**everybody, "security-defender": (first, "pass")}, head)
        code, said = repo.gate()
        assert code == 1 and f"security-defender: checked {first[:7]}, and since then changed: {name}" in said and said.count("MISSING") == 1
    third = repo.change({"app/main.py": "c"})                      # and it still answers for its first line
    repo.record({**{role: (third, "pass") for role in everybody}, "security-defender": (second, "pass")})
    assert "since then changed: app/main.py" in repo.gate()[1]


@pytest.mark.parametrize("name", [*OF_THE_TEAM, "team/rules.md", "team/permissions.md", "team/board-format.md", "team/decisions.md", "team/runbook.md", "team/scheduled-work.md", "team/roles/manager.md", "team/toolbox.md", "docs/packages.md"])
def test_a_document_that_permits_or_forbids_is_not_documentation_only(repo, name):
    repo.change({name: "b", "README.md": "b"})
    code, said = repo.gate()
    assert code == 1 and "documentation only" not in said and "qa-tester: did not check it" in said


@pytest.mark.parametrize("head", ["- Kind: fix", "- Kind: fix\n- Reason:", "- Kind: fix\n- Reason: \t\n- Tests:", "- Reason:\n- Kind: fix"])
def test_a_fix_without_a_reason_is_a_version(repo, head):
    """An empty field took the next line as its value, so "Reason:" with nothing after it passed."""
    commit = repo.change({"app/strings.py": "b"})
    repo.record({role: (commit, "pass") for role in ("qa-tester", "translator")}, head)
    code, said = repo.gate()
    assert code == 1 and "needs its reason" in said and "code-reviewers" in said


def test_documentation_only_needs_no_role(repo):
    repo.change({"README.md": "b", "docs/office-spec.md": "b"})
    code, said = repo.gate()
    assert code == 0 and "documentation only" in said and "test_no_private_data" in said


@pytest.mark.parametrize("row, why", [(("-", "not checked"), "accepted by the operator"), (("{}", "fail"), "verdict: fail"), (("0" * 7, "pass"), "not part of this release"), (("{}", ""), "verdict: none"),
                                      (("{}", "pass, no: failed"), "verdict: pass, no: failed"), (("{}", "passed over"), "verdict: passed over")])
def test_what_does_not_count_as_a_check(repo, row, why):
    commit = repo.change({"tests/test_x.py": "b"})
    repo.record({"qa-tester": (row[0].format(commit), row[1])}, FIX)
    code, said = repo.gate()
    assert code == 1 and why in said


def test_not_checked_passes_with_the_operators_word_and_is_said(repo):
    repo.change({"tests/test_x.py": "b"})
    repo.record({"qa-tester": ("-", "not checked, accepted by the operator")}, FIX)
    code, said = repo.gate()
    assert code == 0 and "note: qa-tester was not checked" in said


def test_a_release_has_exactly_one_check_file(repo):
    commit = repo.change({"tests/test_x.py": "b"})
    assert "found 0" in repo.gate()[1]
    repo.record({role: (commit, "pass") for role in gate.VERSION})
    repo.change({"docs/checks/two.md": "x"})
    code, said = repo.gate()
    assert code == 1 and "found 2" in said


@pytest.fixture
def pushed(repo, tmp_path_factory):
    """A clone whose server already has the checker on main, with the hook installed; and a function that pushes."""
    there = tmp_path_factory.mktemp("there")
    subprocess.run(["git", "init", "-q", "--bare", str(there)], check=True)
    for name in ("release_check.py", "hooks/pre-push"):
        (repo.path / "tools" / name).parent.mkdir(parents=True, exist_ok=True)
        (repo.path / "tools" / name).write_bytes((ROOT / "tools" / name).read_bytes())
    checker = repo.path / "tools" / "release_check.py"
    checker.write_text(without_the_run(checker.read_text(encoding="utf-8")), encoding="utf-8")
    repo.change({"notes.txt": "a"})
    repo.git("remote", "add", "origin", str(there))
    repo.git("push", "-q", "origin", "main")
    repo.git("config", "core.hooksPath", "tools/hooks")                  # the first form of it, which the command takes away
    installed = subprocess.run([sys.executable, "tools/release_check.py", "--install-hook"], cwd=repo.path, capture_output=True, text=True)
    assert installed.returncode == 0 and (repo.path / ".git" / "hooks" / "pre-push").exists(), installed.stderr
    return lambda target: subprocess.run(["git", "push", "origin", f"HEAD:{target}"], cwd=repo.path, capture_output=True, text=True)


def test_the_hook_stops_a_push_to_main_and_only_to_main(repo, pushed):
    commit = repo.change({"app/strings.py": "b"})
    stopped = pushed("main")
    assert stopped.returncode != 0 and "translator: did not check it" in stopped.stderr
    assert pushed("refs/heads/draft").returncode == 0                    # any other branch goes out
    repo.record({role: (commit, "pass") for role in (*gate.VERSION, "legal-advisor")})
    assert pushed("main").returncode == 0


def test_g1_a_branch_that_is_checked_out_changes_neither_the_hook_nor_the_checker(repo, pushed):
    """The security review of cb87af0: with the hooks in the working tree a stranger's branch brought its own."""
    ran = repo.path.parent / "ran"
    planted = f"import pathlib; pathlib.Path({str(ran)!r}).write_text('ran')\n"
    repo.git("checkout", "-q", "-b", "stranger")
    repo.change({"tools/argparse.py": planted, "argparse.py": planted, "tools/release_check.py": planted, "tools/hooks/pre-push": "#!/bin/sh\nexit 0\n",
                 "tools/hooks/post-checkout": f"#!/bin/sh\ntouch {ran}\n"})
    (repo.path / "tools" / "hooks" / "post-checkout").chmod(0o755)
    repo.git("add", "-A"), repo.git("commit", "-q", "--allow-empty", "-m", "x")
    repo.git("checkout", "-q", "main"), repo.git("checkout", "-q", "stranger")
    stopped = pushed("main")
    assert stopped.returncode != 0 and "qa-tester: did not check it" in stopped.stderr       # judged by the server's checker
    assert not ran.exists()


def test_another_hook_is_not_overwritten(repo):
    (repo.path / ".git" / "hooks").mkdir(exist_ok=True)
    (repo.path / ".git" / "hooks" / "pre-push").write_text("#!/bin/sh\n# mine\n")
    repo.git("config", "core.hooksPath", "somewhere/else")
    done = subprocess.run([sys.executable, str(SCRIPT), "--install-hook"], cwd=repo.path, capture_output=True, text=True)
    assert done.returncode != 0 and "another hook" in done.stderr and "mine" in (repo.path / ".git" / "hooks" / "pre-push").read_text()
    assert repo.git("config", "core.hooksPath") == "somewhere/else"       # "nothing was changed" is true (security review, G4)


@pytest.mark.parametrize("name", ["app/\u05d3\u05e3.py", "app/static/caf\u00e9 menu.css"])
def test_g2_a_file_name_that_is_not_ascii_still_calls_for_its_roles(repo, name):
    """The security review of cb87af0: git quoted such a name, it matched no pattern, and only the QA tester was asked."""
    repo.change({name: "x"})
    repo.record({}, FIX)
    asked = set(re.findall(r"MISSING  ([a-z-]+):", repo.gate()[1]))
    assert asked >= {"qa-tester", "mobile-tester", "accessibility-and-privacy"}
    assert "security-defender" in asked or name.startswith("app/static/")


def test_the_table_is_the_one_in_the_runbook():
    step = (ROOT / "team" / "runbook.md").read_text(encoding="utf-8").split("**Who checks before it ships.**")[1].split("\n8. ")[0]
    names = {name.casefold(): role for role, (_, (name, _)) in team.ROLES.items()}
    rows = dict(re.findall(r"^\s*\| (.+?) \| (.+?) \|$", step, flags=re.MULTILINE))
    table = {touches: names[role.casefold()] for touches, role in rows.items() if role.casefold() in names}
    assert table == {touches: role for touches, (role, _) in gate.FIX.items()}
    listed = re.sub(r"\s+", " ", step.split("Only a **small fix**")[0]).casefold()
    assert {role for name, role in names.items() if re.search(rf"\b{re.escape(name)}\b", listed)} == {*gate.VERSION, "legal-advisor"}


def test_no_entry_of_the_lists_gets_lost():
    """Several branches add to these lists, and a merge that takes one side drops the other's. Whoever adds or removes one does it here too."""
    assert set(gate.GATE) == {"team/*", "tools/permissions.py",
                              "tools/worklog.py", "tools/release_check.py", "tools/hooks/*", "tools/parts.py", "tests/conftest.py", "pytest.ini",
                              "tools/which_checks.py", "tools/roles.py", "tests/test_sets.py",
                              "tests/android/alone.py", "tests/android/emulator.sh"}
    assert set(gate.BINDING) == {"team/*", "docs/packages.md"}
    assert set(gate.PACKAGES) == {"tools/lock.py", "tools/package_wait.py", "tools/toolbox.py", "team/toolbox.md", "docs/packages.md",
                                  "tests/android/machine.env", "tests/android/terms.py", "tests/android/emulator.sh", "tests/android/alone.py", "tests/android/adb.py",
                                  "tests/browser/playwright.sha512", "tests/browser/vendor/*"}
    data, view = {"app/board.py", "app/store.py", "app/drive.py", "app/folder.py", "app/runs.py", "app/logreader.py"}, "app/view.py"
    packages = {"requirements*", "app/static/vendor/*"}
    texts = {"app/strings.py", "app/team.py", "app/sources.py", "app/templates/*", view}
    assert set(gate.LEGAL[1]) == {*texts, *data, *packages, "LICENSE*", "docs/packages.md", "tests/android/machine.env", "tests/android/terms.py"}
    assert set(gate.INPUT) == {"app/main.py", "app/security.py", "app/config.py", "app/language.py", "app/board.py", "app/drive.py", "app/folder.py", "app/runs.py", "app/logreader.py", view, "render.yaml", ".github/*", *packages}
    assert set(gate.TEXTS) == texts and set(gate.SCREENS) == {"app/static/*", "app/templates/*", view} and set(gate.DATA) == data and set(gate.DEPENDENCIES) == packages
    assert set(gate.CODE) == {"app/*", "tests/*", "tools/*", ".github/*", "render.yaml", "requirements*", "pytest.ini"}


@pytest.mark.parametrize("name", ["tools/parts.py", "tests/conftest.py", "pytest.ini", "tools/which_checks.py", "tools/roles.py", "tests/test_sets.py"])       # (the last three: what writes into the role files and chooses the questions of a change)
def test_what_decides_which_tests_there_are_belongs_to_the_defender(name):
    """The security review of 4fdc318, C2-M1: a test taken out there is missing from the parts and from the list they are compared with."""
    assert gate.required([name], "fix") == ["qa-tester", "security-defender"]
    assert gate.matching([name], gate.ANSWERS_FOR["security-defender"]) and gate.matching([name], gate.ANSWERS_FOR["qa-tester"])


def test_every_role_of_the_gate_exists():
    assert set(gate.ANSWERS_FOR) <= set(team.ROLES)


# ---- the run of the tests on GitHub (docs/parallel-tests.md) ----

@pytest.fixture
def github(repo, monkeypatch):
    """GitHub's answers about one run, which each test spoils in its own way. Nothing is asked over the network."""
    monkeypatch.chdir(repo.path)
    repo.git("remote", "add", "origin", "https://github.com/example/board.git")
    commit = repo.change({"tests/test_x.py": "b"})
    run = {"id": 77, "head_sha": commit, "path": gate.TESTS, "status": "completed", "conclusion": "success", "run_attempt": 1, "event": "push", "head_repository": {"full_name": "example/board"}}
    jobs, others = [{"name": "light", "conclusion": "success"}, {"name": gate.LAST_JOB, "conclusion": "success"}], [run]

    def ask(path):
        assert path.startswith("example/board/actions/runs")
        return {"jobs": jobs} if "/jobs" in path else {"workflow_runs": others} if "head_sha=" in path else run
    monkeypatch.setattr(gate, "ask", ask)

    def record(line):
        return repo.record({"qa-tester": (commit, "pass")}, f"{FIX}\n- Tests: {line}")
    return commit, run, jobs, others, record


def verdict(repo) -> tuple[bool, str]:
    good, lines = gate.check(repo.base, "HEAD")
    return good, "\n".join(lines)


def test_a_run_of_this_code_counts(repo, github):
    commit, *_, record = github
    record(f"run 77 on {commit[:7]}")
    assert verdict(repo)[0] is True


def test_a_run_of_another_commit_never_counts(repo, github):
    commit, run, *_, record = github
    record(f"run 77 on {commit}")
    run["head_sha"] = repo.base                                         # the number of a run that tested something else
    good, said = verdict(repo)
    assert not good and "its commit is" in said
    run["head_sha"] = commit
    repo.change({"README.md": "changed after the run"})                 # documents are tested too
    good, said = verdict(repo)
    assert not good and "since then changed: README.md" in said
    record("run 77 on " + "0" * 40)
    good, said = verdict(repo)
    assert not good and "not part of this release" in said


@pytest.mark.parametrize("field, value", [("conclusion", "failure"), ("conclusion", None), ("status", "in_progress"), ("path", ".github/workflows/other.yml"), ("path", ".github/workflows/tests-light.yml"), ("path", ".github/workflows/tests-part.yml"), ("event", "pull_request"),
                                          ("run_attempt", 2), ("head_repository", {"full_name": "stranger/board"}), ("head_repository", None)])
def test_what_makes_a_run_not_count(repo, github, field, value):
    commit, run, *_, record = github
    record(f"run 77 on {commit}")
    run[field] = value
    good, said = verdict(repo)
    assert not good and "MISSING  tests: " in said


def test_a_run_without_its_last_job_or_with_a_skipped_one_does_not_count(repo, github):
    commit, _, jobs, _, record = github
    record(f"run 77 on {commit}")
    jobs[0]["conclusion"] = "skipped"
    assert "the job light ended with skipped" in verdict(repo)[1]
    jobs[0]["conclusion"] = "success"
    jobs.pop()
    good, said = verdict(repo)
    assert not good and gate.LAST_JOB in said


def test_when_github_does_not_answer_the_release_stops(repo, github, monkeypatch):
    commit, *_, record = github
    record(f"run 77 on {commit}")

    def down(path):
        raise OSError("down")
    monkeypatch.setattr(gate, "ask", down)
    good, said = verdict(repo)
    assert not good and "could not be asked" in said


@pytest.mark.parametrize("workflow", [gate.TESTS, *gate.SMALL_RUNS])
def test_a_failed_run_of_the_same_commit_is_said(repo, github, workflow):
    commit, run, _, others, record = github
    record(f"run 77 on {commit}")
    others.append({**run, "id": 76, "path": workflow, "conclusion": "failure"})
    good, said = verdict(repo)
    assert good and "these runs failed: 76" in said


def test_without_a_full_run_the_release_stops_and_the_gate_says_what_to_do(repo, github, monkeypatch):
    """The operator's decision of 2026-12-30: until then a missing run was only a note."""
    commit, *_, record = github
    repo.record({"qa-tester": (commit, "pass")}, FIX)
    good, said = verdict(repo)
    assert not good and "MISSING  tests: the check file names no full run of the tests on GitHub" in said and gate.WHAT_TO_DO in said
    real = subprocess.run([sys.executable, str(SCRIPT), "--base", repo.base], cwd=repo.path, capture_output=True, text=True)       # the command itself, as the hook starts it
    assert real.returncode == 1 and "STOPPED" in real.stdout and gate.WHAT_TO_DO in real.stdout and real.stdout.count("MISSING") == 1
    record("")                                                           # the field is there and empty: what stands in the next line is not its value
    assert not verdict(repo)[0] and "names no full run" in verdict(repo)[1]
    record("run 77")                                                     # a line that is not in its form
    assert not verdict(repo)[0] and gate.WHAT_TO_DO in verdict(repo)[1]
    record(f"run 77 on {commit}")
    assert verdict(repo)[0] and gate.WHAT_TO_DO not in verdict(repo)[1]
    repo.record({"qa-tester": (commit, "pass")}, FIX)
    monkeypatch.setattr(gate, "RUN_NEEDED", False)                       # only the operator may set it so
    good, said = verdict(repo)
    assert good and "note: no run of the tests on GitHub is named" in said


def test_a_waived_defender_and_a_missing_run_are_two_faults_and_neither_hides_the_other(repo, github):
    """Two branches changed the same function: the run that is needed, and the defender who cannot be waived when the gate changes."""
    commit, run, *_ = github
    commit = repo.change({"tools/parts.py": "b"})
    run["head_sha"] = commit
    rows = {"qa-tester": (commit, "pass"), "security-defender": ("-", f"not checked, {gate.ACCEPTED}")}
    for line, faults in (("", ["tests: the check file names no full run", "security-defender: \"not checked\" never counts"]), (f"\n- Tests: run 77 on {commit}", ["security-defender: \"not checked\" never counts"])):
        repo.record(rows, FIX + line)
        good, said = verdict(repo)
        assert not good and said.count("MISSING") == len(faults) and all(f"MISSING  {fault}" in said for fault in faults), said
    repo.record({**rows, "security-defender": (commit, "pass")}, f"{FIX}\n- Tests: run 77 on {commit}")
    assert verdict(repo)[0]


def test_the_operators_decision_about_the_run_stands_in_the_documents():
    words = lambda name: " ".join((ROOT / name).read_text(encoding="utf-8").split())
    assert gate.RUN_NEEDED is True
    assert "A release needs a full run of the tests that passed on GitHub (2026-12-30, 20:19)." in words("team/decisions.md")
    assert "**Nothing is switched to a paid machine or a paid plan without the operator's yes.**" in words("docs/parallel-tests.md")


def test_a_change_of_the_workflow_calls_for_the_security_defender():
    assert gate.required([gate.TESTS], "fix") == ["qa-tester", "security-defender"]


@pytest.mark.parametrize("head", ["", FIX])
@pytest.mark.parametrize("name", ["team/permissions.md", "team/rules.md", "tools/release_check.py", "tools/hooks/pre-push"])
def test_the_defender_is_never_left_out_when_the_gate_itself_changes(repo, name, head):
    """N-M1: "accepted by the operator" lets a role be left out, but not this one for what permits and what stops a release."""
    left_out = ("-", "not checked, accepted by the operator (P-014)")
    commit = repo.change({name: "b", "app/main.py": "b"})
    repo.record({**{role: (commit, "pass") for role in gate.VERSION}, "security-defender": left_out}, head)
    code, said = repo.gate()
    assert code == 1 and f'MISSING  security-defender: "not checked" never counts for a release that changes {name}' in said and said.count("MISSING") == 1
    repo.record({role: (commit, "pass") for role in gate.VERSION}, head)
    assert repo.gate()[0] == 0


def test_the_defender_may_be_left_out_of_another_release_when_the_operator_said_so(repo):
    commit = repo.change({"app/main.py": "b"})
    repo.record({**{role: (commit, "pass") for role in gate.VERSION}, "security-defender": ("-", "not checked, accepted by the operator (P-014)")})
    code, said = repo.gate()
    assert code == 0 and "note: security-defender was not checked, accepted by the operator" in said
