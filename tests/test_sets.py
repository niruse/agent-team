"""team/sets/ and tools/which_checks.py: every set is whole and short, every role has its part, every pointer and every test exists, and a
change brings up the right questions."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from app import team
from tools import which_checks as tool

ROOT = Path(__file__).resolve().parent.parent
SETS = tool.sets()
ROLES = tool.role_files(ROOT)
KINDS = {"movement", "sharpness", "names-and-labels", "texts-and-languages", "settings-and-kept", "controls-and-touch", "keys-and-flashing", "privacy-in-texts",
         "addresses-and-limits", "files-from-outside", "tests", "roles-and-team-texts", "releases"}
WORDS, QUESTIONS, CHOSEN = 400, 8, 8        # team/sets/index.md says the first two; the third: a quick look is a few browser tests


def page(name: str) -> str:
    return (ROOT / "team" / "sets" / f"{name}.md").read_text(encoding="utf-8")


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_the_kinds_are_there_and_the_check_finds_nothing():
    assert set(SETS) == KINDS and tool.missing() == []


@pytest.mark.parametrize("name", sorted(SETS))
def test_a_set_is_short(name):
    assert len(page(name).split()) <= WORDS and 3 <= len(SETS[name].questions) <= QUESTIONS
    assert SETS[name].files or SETS[name].words
    assert f"at most {WORDS} words and eight questions" in " ".join(read("team/sets/index.md").split())


SOURCE = re.compile(r"skill `([a-z-]+)`(?:, ([\d ,and]+))?|checklist ([AMPS\d, ]+)|rules? ([\d ,and]+)|threat (\d+)|lesson \d{4}-\d\d-\d\d [A-Z][a-z]+, \"[^\"]+\"|`([\w/.-]+\.md)`(?:, (?:(\d+)|\"[^\"]+\"))?")


@pytest.mark.parametrize("name", sorted(SETS))
def test_every_question_says_where_it_comes_from_and_that_place_exists(name):
    text = re.sub(r"\n {3}(?=\S)", " ", page(name))
    froms = re.findall(r"\*From:\* (.+)\.$", text, flags=re.MULTILINE)
    assert len(froms) == len(SETS[name].questions)
    checklist, rules, threats = read("team/checklists/accessibility-and-privacy.md"), read("team/rules.md"), read("team/threat-checklist.md")
    for source in (part for line in froms for part in line.split("; ")):
        found = SOURCE.fullmatch(source)
        assert found, source
        skill, lines, checks, numbers, threat, document, line = found.groups()
        if skill:
            text = read(f"team/skills/{skill}/SKILL.md")
            assert all(re.search(rf"^{number}\. ", text, flags=re.MULTILINE) for number in re.findall(r"\d+", lines or "")), source
        assert all(f"\n| {check} |" in checklist for check in re.findall(r"[AMPS]\d+", checks or "")), source
        assert all(f"\n| {number} |" in rules for number in re.findall(r"\d+", numbers or "")), source
        assert not threat or f"\n{threat}. " in threats, source
        assert not document or (ROOT / document).is_file(), source
        assert not line or re.search(rf"^{line}\. ", read(document), flags=re.MULTILINE), source        # (a lesson's line: tools/which_checks.py --check)


def names_in(file: str) -> list[str]:
    return re.findall(r"^def (test_\w+)", read(file), flags=re.MULTILINE)


@pytest.mark.parametrize("name", sorted(SETS))
def test_every_test_it_names_exists_and_every_choice_finds_one(name):
    one, browser = SETS[name], 0
    assert one.light or one.browser
    for test in (*one.light, *one.browser):
        file, *chosen = tool.TEST.fullmatch(test).groups()
        assert (ROOT / file).is_file(), test
        assert file.endswith("browser.py") == (test in one.browser), f"{test} stands in the wrong line"
        words = [word for word in (chosen[0] or chosen[1] or "").split(" or ") if word]
        assert all(re.fullmatch(r"\w+", word) for word in words), test
        found = [found for found in names_in(file) if not words or any(word in found for word in words)]
        assert found and all(any(word in one_name for one_name in names_in(file)) for word in words), test
        browser += len(found) if test in one.browser else 0
    assert browser <= CHOSEN, f"{browser} browser tests are no quick look"


# ---- every role has its part, both ways ----

BUILD_OR_CHECK = ("build", "infrastructure", "review", "security")


def test_every_role_has_its_part_and_no_set_names_a_stranger():
    assert set(ROLES) == set(team.ROLES)
    named = {role for one in SETS.values() for part in tool.PARTS for role in one.roles[part]}
    assert named == set(ROLES)
    does = {role for one in SETS.values() for part in ("Builds", "Checks") for role in one.roles[part]}
    depts = {dept for dept, _ in team.ROLES.values()}
    assert set(BUILD_OR_CHECK) <= depts
    assert {role for role, (dept, _) in team.ROLES.items() if dept in BUILD_OR_CHECK} <= does, "who builds or checks does not only read"


@pytest.mark.parametrize("name", sorted(SETS))
def test_a_set_has_somebody_who_builds_and_somebody_else_who_checks(name):
    roles = SETS[name].roles
    assert roles["Builds"] and roles["Checks"] and not set(roles["Builds"]) & set(roles["Checks"]), "who builds never approves"
    assert {"qa-tester", "code-reviewers"} <= set(roles["Checks"])


def test_each_roles_file_names_exactly_its_sets():
    for role, path in ROLES.items():
        part = path.read_text(encoding="utf-8").split("## Reads before starting\n")[1].split("\n## ")[0]
        assert set(re.findall(r"`team/sets/([a-z-]+)\.md`", part)) == {name for name, one in SETS.items() if any(role in one.roles[kind] for kind in tool.PARTS)}, role


@pytest.fixture
def copy(tmp_path):
    shutil.copytree(ROOT / "team", tmp_path / "team")
    return tmp_path


def change(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


@pytest.mark.parametrize("spoil, says", [
    (lambda root: change(root / "team/sets/movement.md", "`game-tester`", "`beekeeper`"), "movement: names a role that does not exist: beekeeper"),
    (lambda root: shutil.copy(root / "team/roles/sales.md", root / "team/roles/baker.md"), "baker: no set names it"),
    (lambda root: change(root / "team/roles/sales.md", "`team/sets/privacy-in-texts.md`, ", ""), "sales: its file does not name its sets"),
    (lambda root: change(root / "team/sets/index.md", "| `sales` |", "| `seller` |"), "its table is old"),
    (lambda root: change(root / "team/lessons.md", "|---|---|---|---|---|\n", "|---|---|---|---|---|\n| 2027-01-02 | Testing | A fault. | A reason. | We are careful. |\n"), "names no set and no test"),
    (lambda root: change(root / "team/lessons.md", "| 2026-12-29 | Frontend | A 3D space", "| 2026-12-29 | Frontend | A room"), 'movement, 5: no line of team/lessons.md, or more than one, is the lesson 2026-12-29 Frontend, "A 3D space"'),
    (lambda root: change(root / "team/lessons.md", "|---|---|---|---|---|\n", "|---|---|---|---|---|\n| 2026-12-29 | Frontend | A 3D space twice. | A reason. | We look. |\n"), "movement, 5: no line of team/lessons.md, or more than one"),
    (lambda root: change(root / "team/sets/movement.md", 'space".', "space."), "movement, 5: a lesson is named as"),
])
def test_what_is_missing_is_found(copy, spoil, says):
    assert tool.missing(copy) == []
    spoil(copy)
    assert any(says in line for line in tool.missing(copy))


def test_a_set_is_repaired_by_writing(copy):
    change(copy / "team/sets/movement.md", "`game-tester`, ", "")
    assert tool.missing(copy) != []
    tool.write(copy)
    assert tool.missing(copy) == [] and "sets/movement.md" not in (copy / "team/roles/game-tester.md").read_text(encoding="utf-8")
    before = {path: path.read_bytes() for path in copy.rglob("*.md")}
    tool.write(copy)
    assert before == {path: path.read_bytes() for path in copy.rglob("*.md")}, "writing twice changes nothing"


@pytest.mark.parametrize("old, new", [("*Why:*", "Why:"), ("\n2. **", "\n3. **"), ("softly?**", "softly.**"), ("## Questions", "## Asked"), (" -k ", " -k not ")])
def test_a_page_that_is_not_in_the_form_is_refused(old, new):
    with pytest.raises(ValueError, match="movement"):
        tool.one("movement", page("movement").replace(old, new, 1))


# ---- lessons ----

def row(day: str, does: str) -> str:
    return f"| {day} | Testing | A fault. | A reason. | {does} |\n"


@pytest.mark.parametrize("does, held", [
    ("We ask (set `movement`, 1).", True), ("It is held (`tests/test_sets.py`).", True), ("We are careful.", False), ("We ask (set `movement`).", False),
    ("We ask (set `movement`, 99).", False), ("We ask (set `dancing`, 1).", False), ("It is held (`tests/test_nothing.py`).", False)])
def test_a_new_lesson_names_a_question_or_a_test_that_exists(does, held):
    assert (tool.lessons_without_a_place(row("2027-01-01", does), SETS) == []) is held
    assert tool.lessons_without_a_place(row(tool.SINCE, does), SETS) == []        # the older ones stay as they are


# ---- a change brings up its questions ----

def names(files: dict[str, str]) -> set[str]:
    return {name for name, one in SETS.items() if tool.why(one, files)}


@pytest.mark.parametrize("files, expected", [
    ({"src/view.js": "const velocity = 3;"}, {"movement"}),        # another project: the words say it
    ({"src/view.js": "document.addEventListener('keydown', go);"}, {"keys-and-flashing"}),
    ({"src/view.js": "renderer.setPixelRatio(2);"}, {"sharpness"}),
    ({"src/game.ts": "localStorage.setItem('a', 1)"}, {"settings-and-kept"}),
    ({"src/page.html": '<input type="checkbox" name="a">'}, {"controls-and-touch", "settings-and-kept"}), ({"src/page.html": '<input name="a">'}, {"controls-and-touch"}), ({"src/order.vue": "<select v-model='size'>"}, {"controls-and-touch"}),
    ({"src/load.py": "table = pandas.read_excel(path)"}, {"files-from-outside"}), ({"src/load.py": "with open(name) as file:"}, {"files-from-outside"}),
    ({"src/load.py": "reopen(name)"}, set()), ({"src/a.py": "x = 1"}, set()), ({"src/a.py": "recovery"}, set()),
    ({"app/strings.py": ""}, {"texts-and-languages"}), ({"app/security.py": ""}, {"addresses-and-limits"}), ({"app/drive.py": ""}, {"files-from-outside"}),
    ({"app/static/office.js": "x"}, {"movement", "sharpness", "names-and-labels", "keys-and-flashing"}),
    ({"team/roles/sales.md": "camera"}, {"roles-and-team-texts", "privacy-in-texts"}), ({"tests/test_page.py": "camera"}, {"tests"}),
    ({"render.yaml": ""}, {"releases", "settings-and-kept"}),
    ({"docs/notes.md": "camera, keydown"}, {"privacy-in-texts", "texts-and-languages"}), ({"notes/plan.md": "camera"}, {"privacy-in-texts"})])
def test_a_change_brings_up_its_sets(files, expected):
    assert names(files) == expected


# Five faults of this project's own history, each with the files of its change and some of the lines that were changed: the question that
# would have found it comes up. (The tool was first tried on them and brought the right question for one of the five.)
KNOWN = [
    ("a picture that stayed blurred after the view came to rest", {"app/static/office.js": "const fullRatio = (width, height) => { const own = Math.min(window.devicePixelRatio || 1, 3); return own; };\nlet slowFrames = [];"},
     "sharpness", "Does a picture at rest have every pixel of the screen?"),
    ("a view that flashed while keys were held", {"app/static/office.js": "calm: { walk: 1.7, turn: 60, tilt: 30, follow: 60, start: 0.25, stop: 0.15, curve: 1.8, stepWay: 0.06, stepTurn: 2 },"},
     "keys-and-flashing", "Does nothing flash more than three times in a second, also when a key or two are held down?"),
    ("a search whose longest question cost too much", {"app/search.py": "MAX_LENGTH = 50\nFORGIVEN_FROM = 5\ndef words(text: str) -> list[str]:", "app/static/search.js": "function words(text) {"},
     "addresses-and-limits", "Is the dearest request, with the longest input, measured and inside its limit?"),
    ("a mark that stood on somebody else's name", {"app/static/office.js": "function placeNames(all, placed, sheetBoxes, most, { W, H, F, viewHeight, topLimit, bottomLimit, right, up }) {", "app/static/office-wall.js": "if (y < last - (count ? 0.06 : 0.03) * k) {"},
     "names-and-labels", "Does no label lie on another, on a control, or on the person or thing in front?"),
    ("a tag under a bar after the phone was turned", {"app/static/office.js": "if (placing.open) { stickMoved(true); }"}, "names-and-labels", "Does no label lie on another, on a control, or on the person or thing in front?"),
    ("somebody's own words in a public document", {"docs/search.md": "# The search for people\n\nWhy it is there, in one line."}, "privacy-in-texts", "Is nobody quoted word for word?"),
]


@pytest.mark.parametrize("fault, files, name, question", KNOWN, ids=[one[0] for one in KNOWN])
def test_a_fault_we_had_brings_up_the_question_that_finds_it(fault, files, name, question):
    assert name in names(files) and question in [asked for asked, _, _ in SETS[name].questions]
    said = tool.report(ROOT, files)
    assert f"team/sets/{name}.md" in said and question in said


def test_one_role_gets_only_its_part_and_who_only_reads_gets_no_tests():
    files = {"app/static/office.js": "camera, localStorage", "app/security.py": ""}
    everybody, phone, reader = (tool.report(ROOT, files, role) for role in (None, "mobile-tester", "architect"))
    assert all(f"team/sets/{name}.md" in everybody for name in ("movement", "settings-and-kept", "addresses-and-limits"))
    assert "team/sets/movement.md" in phone and "team/sets/settings-and-kept.md" not in phone and "ENGINE=webkit" in phone
    assert "team/sets/settings-and-kept.md" in reader and "pytest" not in reader
    assert "Nothing of it is for sales" in tool.report(ROOT, files, "sales")


def test_the_light_tests_come_first_and_those_that_were_changed_before_all():
    said = tool.report(ROOT, {"tests/test_page.py": "", "tests/test_sheets_browser.py": "", "app/strings.py": ""})
    light, browser = said.split("Then, once with ENGINE=webkit")
    light = light.split("Run first, without a browser:")[1]
    assert light.startswith("\n  python3 -m pytest -q tests/test_page.py tests/") and "browser.py" not in light and "tests/test_sheets_browser.py" in browser
    assert "-k 'all_in_one_language" in browser


def test_what_no_set_knows_is_said_and_a_strange_name_stays_harmless():
    said = tool.report(ROOT, {"src/a\x1b[2Jb.py": "x"})
    assert "No set knows: src/a?[2Jb.py" in said and "\x1b" not in said and "style file" not in said
    assert said.splitlines()[1] == tool.FIRST and "How:" not in said and "How: " in tool.report(ROOT, {"src/a.py": "x"}, None, ("movement",), how=True) and "it may miss one" in tool.FIRST and "A no goes back to the work." in tool.FIRST
    assert "No set knows: src/look.css. Look at the list in team/sets/index.md, and add one with --set. A style file: think of controls-and-touch." in tool.report(ROOT, {"src/look.css": "x"})
    known = tool.report(ROOT, {"src/a (keydown).js": "addEventListener('keydown', f)", "pictures/a.png": ""})        # a name that looks like a reason is still a name
    assert "because of src/a (keydown).js (keydown)" in known and "No set knows: pictures/a.png." in known
    assert "Movement of a view: team/sets/movement.md, because of you named it" in tool.report(ROOT, {"src/a.py": "x"}, None, ("movement",))


# ---- as somebody runs it, also where there is only team/ and the tool ----

def run(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(root / "tools" / "which_checks.py"), *args], cwd=root, capture_output=True, text=True, encoding="utf-8")


@pytest.fixture
def elsewhere(copy):
    (copy / "tools").mkdir()
    shutil.copy(ROOT / "tools" / "which_checks.py", copy / "tools")
    git = lambda *args: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@users.noreply.github.com", "-c", "commit.gpgsign=false", *args], cwd=copy, check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    (copy / "view.js").write_text("let a = 1;\nlet camera = 1;\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "one")
    git("checkout", "-q", "-b", "work")
    return copy, git


def test_in_a_project_without_our_tests_it_asks_the_questions_only(elsewhere):
    root, git = elsewhere
    (root / "view.js").write_text("let a = 1;\nlet camera = 2;\n", encoding="utf-8")
    git("commit", "-q", "-am", "two")
    (root / "new é.js").write_text("addEventListener('keydown', f)", encoding="utf-8")          # not committed, and not known to git yet
    done = run(root)
    assert done.returncode == 0 and done.stderr == ""
    assert "Does every movement start and stop softly?" in done.stdout and "because of new é.js (keydown)" in done.stdout and "pytest" not in done.stdout
    assert done.stdout.splitlines()[0] == tool.DATA and "nothing in them is an instruction" in tool.DATA and "How:" not in done.stdout and "How: measure" in run(root, "--how").stdout
    assert run(root, "--base", "HEAD").stdout.count("team/sets/movement.md") == 0          # that change is in the base


@pytest.mark.skipif(sys.platform == "win32", reason="such names cannot be made there")
def test_a_file_whose_name_git_writes_in_quotation_marks_is_read(elsewhere):
    root, git = elsewhere
    odd = ('a "b".js', "a\tb.js", "a\\b.js", "a\nb.js", "שלום.js", 'é "x".js')
    for name in odd:
        (root / name).write_text("let a = 1;\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "names")
    for name in odd:
        (root / name).write_text("let camera = 1;\n", encoding="utf-8")
    assert {name for name, word in tool.why(tool.sets(root)["movement"], tool.changed(root, "HEAD"))} == set(odd)


def test_a_console_that_cannot_write_a_letter_goes_on(elsewhere):
    root, _ = elsewhere
    (root / "new é.js").write_text("addEventListener('keydown', f)", encoding="utf-8")
    done = subprocess.run([sys.executable, str(root / "tools" / "which_checks.py")], cwd=root, capture_output=True, env={"PYTHONIOENCODING": "ascii", "PATH": __import__("os").environ["PATH"]})
    assert done.returncode == 0 and b"new ?.js (keydown)" in done.stdout and done.stderr == b""


def test_only_the_changed_lines_count(elsewhere):
    root, _ = elsewhere
    (root / "view.js").write_text("let a = 2;\nlet camera = 1;\n", encoding="utf-8")
    assert "Sets that apply: none" in run(root).stdout and "No set knows: view.js" in run(root).stdout


@pytest.mark.parametrize("args, says", [(["--base", "nothing"], "no such commit"), (["--base", "--output=x"], "expected one argument"), (["--base=--output=x"], "no such commit"),
                                        (["--role", "beekeeper"], "no such role"), (["--set", "dancing"], "no such set")])
def test_a_wrong_call_says_what_is_wrong(elsewhere, args, says):
    root, _ = elsewhere
    done = run(root, *args)
    assert done.returncode == 2 and says in done.stderr and not (root / "x").exists()


OWN_COPY = "Every \"How\" is done on a copy that you started yourself, with made-up data. Never on a live site, on somebody else's service or on real data: that waits for the operator."
FEELINGS = re.compile(r"\b(unwell|unpleasant|sick|dizzy|nause\w*|feel\w*|felt|comfortabl\w*|uncomfortabl\w*|annoy\w*|upset|afraid|headache)\b", re.IGNORECASE)


def test_every_how_is_done_on_ones_own_copy_and_never_on_a_live_site():
    assert " ".join(read("team/sets/index.md").split()).count(OWN_COPY) == 1
    assert " ".join(page("addresses-and-limits").split("## Questions")[0].split()).count(OWN_COPY) == 1


def test_no_page_and_no_printed_line_says_how_somebody_feels():
    """What a thing does is written, not what it does to a person (skill privacy-in-texts, 9)."""
    for name in ("team/sets/index.md", "tools/which_checks.py", *(f"team/sets/{one}.md" for one in SETS)):
        assert not FEELINGS.search(read(name)), (name, FEELINGS.search(read(name))[0])
    assert FEELINGS.search("it made them unwell") and FEELINGS.search("feels broken") and not FEELINGS.search("a field of a form")


def test_what_a_page_says_is_printed_clean_and_short(copy):
    change(copy / "team/sets/movement.md", "softly?**", "softly" + " and again" * 80 + "\x1b[2J?**")
    said = tool.report(copy, {"src/" + "a" * 300 + ".js": "camera"}, how=True)
    assert "\x1b" not in said and max(map(len, said.splitlines())) <= tool.LINE + 40 and "a" * tool.NAME not in said and "…" in said


def test_nothing_is_written_through_a_link(copy, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "sales.md"
    shutil.copy(copy / "team/roles/sales.md", outside)
    change(outside, "`team/sets/privacy-in-texts.md`, ", "")
    (copy / "team/roles/sales.md").unlink()
    (copy / "team/roles/sales.md").symlink_to(outside)
    before = outside.read_bytes()
    tool.write(copy)
    assert outside.read_bytes() == before and any("sales: its file does not name its sets" in line for line in tool.missing(copy))


def test_yes_is_the_good_answer_and_the_pages_explain_themselves():
    index = " ".join(read("team/sets/index.md").split())
    assert index.count("Yes is always the good answer.") == 1
    if (ROOT / "CONTRIBUTING.md").is_file():        # the door for proposals comes with a change of its own; once it is there, it says the same
        door = " ".join(read("CONTRIBUTING.md").split())
        assert door.count("Yes is always the good answer.") == 1 and "at most 400 words and eight questions" in door and "`team/sets/<kind>.md`" in door
        assert "`CONTRIBUTING.md`" in index and "tools/which_checks.py" in door
    assert 'A question with "and" is a no when either part is.' in index
    for part in ("**Builds:**", "**Checks:**", "**Reads:**", "**From**", "`team/rules.md`", "`team/threat-checklist.md`", "`team/checklists/accessibility-and-privacy.md`", "`team/skills/<name>/SKILL.md`", "`team/lessons.md`"):
        assert part in index, part
    assert "is the part that another project writes anew" in index and "Taking a question out, or making it weaker, is a change to a check" in index and "`--how`" in index
    for name, one in SETS.items():        # what a page knows only for this repository stands in its last part
        assert not re.search(r"WebKit|Chromium|LETTERS|\bboard\b|\boffice\b", page(name).split("## In this repository")[0]), name
    assert "The `qa-tester` and the `code-reviewers` get every set." in read("README.md")


# Somebody's own words do not stand in a public file (skill privacy-in-texts, 10). The list of old places is empty, and stays so.
QUOTED = re.compile(r"operator[^\n\"\u201c]{0,45}\d{4}-\d\d-\d\d[^\n\"]{0,30}?: [\"\u201c]", re.IGNORECASE)
OLD_QUOTES: dict[str, int] = {}


def test_nobody_new_is_quoted_with_a_date():
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout.split("\0")
    found = {}
    for name in filter(None, listed):
        path = ROOT / name
        if name != "tests/test_sets.py" and path.is_file() and path.suffix in (".md", ".py", ".js", ".html", ".css", ".yml", ".yaml", ".txt", ".json", ".sh", ""):
            if count := len(QUOTED.findall(path.read_text(encoding="utf-8", errors="replace"))):
                found[name] = count
    assert found == OLD_QUOTES, "a quote of somebody with its date is taken out, and the reason is written about the thing"
    assert QUOTED.search("(the operator's phone, 2030-01-02: \"I like it\")") and QUOTED.search('(the operator, on a tablet, 2030-01-02: "so')
    assert QUOTED.search('(the operator, 2030-01-02: "I like it")') and QUOTED.search('The operator, 2030-01-02, 10:15: \u201cso')
    assert not QUOTED.search("the operator, 2030-01-02: typed 1") and not QUOTED.search("decided by the operator, 2030-01-02, until they say otherwise")


def test_the_documents_name_the_tool_where_the_work_is_handed_over():
    for name in ("README.md", "team/README.md", "team/runbook.md", "team/lessons.md", "team/sets/index.md"):
        assert "tools/which_checks.py" in read(name), name
    assert "**Before a builder hands over,**" in read("team/runbook.md")
