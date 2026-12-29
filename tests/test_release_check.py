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
        done = subprocess.run([sys.executable, str(SCRIPT), "--base", base or self.base], cwd=self.path, capture_output=True, text=True)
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
    for name in ("app/strings.py", "app/board.py", "LICENSE", "docs/packages.md"):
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


def test_a_fix_without_a_reason_is_a_version(repo):
    commit = repo.change({"app/strings.py": "b"})
    repo.record({role: (commit, "pass") for role in ("qa-tester", "translator")}, "- Kind: fix")
    code, said = repo.gate()
    assert code == 1 and "needs its reason" in said and "code-reviewers" in said


def test_documentation_only_needs_no_role(repo):
    repo.change({"README.md": "b", "docs/office-spec.md": "b", "team/rules.md": "b"})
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


def test_every_role_of_the_gate_exists():
    assert set(gate.ANSWERS_FOR) <= set(team.ROLES)
