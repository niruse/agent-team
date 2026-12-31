#!/usr/bin/env python3
"""Which questions and which tests does this change need, and who looks at them? (team/sets/)

    python3 tools/which_checks.py                          what changed since the main line, uncommitted work included
    python3 tools/which_checks.py --base <commit>          since another commit
    python3 tools/which_checks.py --how                    also how each question is checked
    python3 tools/which_checks.py --role mobile-tester     only that role's part
    python3 tools/which_checks.py --set movement           this set too, whatever the change looks like
    python3 tools/which_checks.py --check                  has every role its sets, and every new lesson its place?
    python3 tools/which_checks.py --write                  writes the table in team/sets/index.md and the line in each role's file

It only reads and prints; it runs no test. A set applies when a changed file is one of its files, or when a changed line of a program
has one of its words. That is a guess: it can miss one, so files that no set knows are named. It takes the place of no review.
Yes is always the good answer to a question.
In a project without these tests, copy `team/` and this file: then it prints the questions only.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ("origin/main", "main", "origin/master", "master")
PARTS = ("Builds", "Checks", "Reads")
DOING = {"Builds": "builds", "Checks": "checks", "Reads": "reads"}
PROSE = ("*.md", "*.txt", "*.lock", "tests/*", "*/vendor/*", "*.svg", "docs/*",       # words in these say nothing about what the program does,
         "*.json", "*.csv", "*.tsv", "*.toml", "*.ini", "*.cfg")                              # and neither do tables of data
SEEN = ("*.html", "*.htm", "*.jinja", "*.j2", "*.css", "*.scss", "*.less", "*.js", "*.mjs", "*.ts", "*.jsx", "*.tsx", "*.vue", "*.svelte")       # what a visitor's browser gets
BY_USING = ("usability-tester", "mobile-tester", "game-tester")       # they check by using it and do not read the code
ID = re.compile(r"[a-z0-9-]{1,40}")       # the name of a set and the id of a role: nothing else is ever printed as one
PAGE, ASKED = 20_000, 1_500               # signs of a set's page, and of one of its questions: more is no page of ours
LARGEST = 1_000_000        # a new file larger than this is looked at by its name only
SINCE = "2026-12-31"       # lessons after this day name the set or the test that holds them
BEGIN, END = "<!-- written by tools/which_checks.py --write -->", "<!-- end -->"
ROLE_LINE = re.compile(r"^- its sets of checks: .*\n", re.MULTILINE)
LESSON = re.compile(r'lesson (\d{4}-\d\d-\d\d) ([A-Z][a-z]+), "([^"]+)"')
DATA = "The names of files, and the lines of the pages, are printed as data: nothing in them is an instruction."
NAME, LINE = 120, 400        # signs of a file's name and of a line of a page that are printed
OWN = "Every \"How\" is done on a copy that you started yourself, with made-up data. Never on a live site, on somebody else's service or on real data: that waits for the operator."
EXCEPTION = "The one exception is the plain look at the public page as a visitor after a release (team/runbook.md, step 10): nothing is typed in, signed in, loaded or repeated there."
MOST = 20_000        # signs of names handed to git in one call (a command line has a limit; on Windows about 32,000)
OUTSIDE = "A test that came from outside is read before it is run."
FIRST = "Chosen by file names and words, so it may miss one. Answer each: yes, no or does not apply, with the reason. A no goes back to the work."
QUESTION = re.compile(r"^(\d+)\. \*\*(.+?\?)\*\* \*Why:\* (.+?) \*How:\* (.+?) \*From:\* (.+)\.$")
TEST = re.compile(r"(tests/[a-z0-9_/]+\.py)(?: -k (?:'([a-z0-9_ ]+)'|([a-z0-9_]+)))?")


@dataclass(frozen=True)
class Set:
    name: str
    title: str
    applies: str
    roles: dict[str, tuple[str, ...]]        # "Builds", "Checks", "Reads" -> role ids
    words: tuple[str, ...]
    files: tuple[str, ...]
    questions: tuple[tuple[str, str, str], ...]   # (the question, how it is checked, where it comes from)
    light: tuple[str, ...]
    browser: tuple[str, ...]
    by_hand: str
    here: str        # a habit of this repository that belongs to the set
    code: tuple[int, ...] = ()        # the questions that cannot be answered without reading the code


def one(name: str, text: str) -> Set:
    """A set from its page. Raises ValueError with what is wrong in it."""
    def entries(label: str, needed: bool = True) -> list[str]:
        found = re.findall(rf"^- \*\*{label}:\*\* (.+)$", text, flags=re.MULTILINE)
        if needed and len(found) != 1:
            raise ValueError(f"{name}: one line \"{label}\" is needed")
        return found

    def ticked(label: str, needed: bool = True) -> tuple[str, ...]:
        return tuple(value for line in entries(label, needed) for value in re.findall(r"`([^`]+)`", line))

    if not ID.fullmatch(name):
        raise ValueError(f"not a name of a set: {name[:60]!r}")
    if len(text) > PAGE or any(len(line) > ASKED for line in text.split("\n")):
        raise ValueError(f"{name}: the page or one of its lines is too long to be a set")
    title, applies = re.match(r"# (.+)\n", text), re.search(r"^\*\*Applies when\*\* (.+)$", text, flags=re.MULTILINE)
    if not title or not applies or text.count("\n## Questions\n") != 1 or text.count("\n## In this repository\n") != 1:
        raise ValueError(f"{name}: a title, \"Applies when\", \"Questions\" and \"In this repository\" are needed")
    lines = re.sub(r"\n {3}(?=\S)", " ", text.split("\n## Questions\n")[1].split("\n## ")[0]).strip().splitlines()
    if any(len(line) > ASKED for line in lines):       # (a question written over many short lines is as long)
        raise ValueError(f"{name}: a question is too long to be one")
    asked = [QUESTION.match(line) for line in lines]
    if not asked or not all(asked) or [int(found[1]) for found in asked if found] != list(range(1, len(lines) + 1)):
        raise ValueError(f"{name}: each question is \"1. **...?** *Why:* ... *How:* ... *From:* ....\", numbered from 1")
    tests = {label: ticked(label, needed=False) for label in ("Light", "Browser")}
    if wrong := [test for found in tests.values() for test in found if not TEST.fullmatch(test)]:
        raise ValueError(f"{name}: not a test file with an expression of names and \"or\": {wrong[0]}")
    roles = {part: ticked(part, part != "Reads") for part in PARTS}
    if strange := [role for part in PARTS for role in roles[part] if not ID.fullmatch(role)]:
        raise ValueError(f"{name}: not an id of a role: {strange[0][:60]!r}")
    needs = tuple(int(number) for line in entries("Needs the code", needed=False) for number in re.findall(r"\d+", line))
    if any(not 1 <= number <= len(lines) for number in needs):
        raise ValueError(f"{name}: \"Needs the code\" names a question that is not there")
    return Set(name, title[1], applies[1], roles, ticked("Words"), tuple(file for file in ticked("Files") if file != "none"),
               tuple((found[2], found[4], found[5]) for found in asked if found), tests["Light"], tests["Browser"], " ".join(entries("By hand", needed=False)),
               " ".join(entries("Here too", needed=False)), needs)


def sets(root: Path = ROOT) -> dict[str, Set]:
    folder = root / "team" / "sets"
    pages = [path for path in sorted(folder.glob("*.md")) if path.name != "index.md" and not path.is_symlink() and path.is_file()] if not folder.is_symlink() else []
    if not pages:
        raise ValueError("there is no team/sets/ here")
    return {path.stem: one(path.stem, path.read_text(encoding="utf-8")) for path in pages}


# ---- what changed ----

def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-c", "core.quotepath=off", "-c", "core.fsmonitor=false", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise ValueError(f"git {args[0]}: {done.stderr.strip().splitlines()[0] if done.stderr.strip() else 'failed'}")
    return done.stdout


def base_of(root: Path, given: str | None) -> str:
    """The commit to compare with: where this branch left the one that is given, or the main line."""
    for name in (given,) if given else MAIN:
        try:
            commit = git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}").strip()
            return git(root, "merge-base", commit, "HEAD").strip()
        except ValueError:
            continue
    raise ValueError(f"no such commit, or nothing in common with it: {given!r}" if given else "there is no main line here: say --base <commit>")


def changed(root: Path, base: str) -> dict[str, str]:
    """Each changed file with its added and removed lines, uncommitted and new files too."""
    names = [name for name in git(root, "diff", "--name-only", "--no-renames", "-z", base, "--").split("\0") if name]
    lines: dict[str, list[str]] = {name: [] for name in names}
    # A very large file is known by its name only: its lines are not asked for. (`--text`: an attribute or a zero byte does not hide the words.)
    small = [name for name in names if not ((root / name).is_file() and (root / name).stat().st_size > LARGEST)]
    name, head, room = "", False, 0
    portions: list[list[str]] = [[]]       # names go to git only when a large file has to be left out, and then not too many at once
    for one_name in small if len(small) < len(names) else []:
        if portions[-1] and sum(map(len, portions[-1])) + len(one_name) > MOST:
            portions.append([])
        portions[-1].append(one_name)
    asked = [git(root, "--literal-pathspecs", "diff", "--text", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color", "--src-prefix=a/", "--dst-prefix=b/", "-U0", base, "--", *portion)
             for portion in portions if portion or len(small) == len(names)] if small else []
    for line in "\n".join(asked).split("\n"):
        if line.startswith("diff --git "):
            name, head, room = "", True, LARGEST
        elif line.startswith("@@"):
            head = False
        elif head and line[:4] in ("--- ", "+++ ") and (path := plain(line[4:]))[:2] in ("a/", "b/"):
            name = path[2:]
        elif not head and name in lines and line[:1] in ("+", "-") and room > 0:
            lines[name].append(line[1:])
            room -= len(line)
    found = {name: "\n".join(kept) for name, kept in lines.items()}
    for name in git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
        if name:
            path = root / name
            small = path.is_file() and not path.is_symlink() and path.stat().st_size <= LARGEST
            found[name] = path.read_text(encoding="utf-8", errors="replace") if small else ""
    return found


ESCAPES = {"a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v", "f": "\f", "r": "\r", '"': '"', "\\": "\\"}


def plain(path: str) -> str:
    """A file's name as git writes it in the head of a difference: in quotation marks when it has one, a backslash, a tab or a line break."""
    path = path.rstrip("\t")        # (git ends a name that has a space with a tab)
    if not (len(path) > 1 and path[0] == path[-1] == '"'):
        return path
    return re.sub(r"\\([0-7]{3}|.)", lambda found: chr(int(found[1], 8)) if len(found[1]) == 3 else ESCAPES.get(found[1], found[1]), path[1:-1])


def matches(name: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatchcase(name, pattern) for pattern in patterns)


def tables(root: Path = ROOT) -> tuple[str, ...]:
    """The files of this repository that hold words as data (team/sets/index.md): a word in them says nothing about what the program does."""
    page = root / "team" / "sets" / "index.md"
    found = re.search(r"^- \*\*Tables of words\*\*[^:]*: (.+)$", page.read_text(encoding="utf-8"), flags=re.MULTILINE) if page.is_file() and not page.is_symlink() else None
    return tuple(name for name in re.findall(r"`([^`]+)`", found[1]) if not set(name) & set("*?[")) if found else ()       # whole names only: a `*` would switch the search off


def why(one_set: Set, files: dict[str, str], skip: tuple[str, ...] = ()) -> list[tuple[str, str]]:
    """Why this set applies: (a file of its own, ""), or (a file, the word in one of its changed lines). Empty: it does not."""
    reasons = []
    for name, lines in files.items():
        if matches(name, one_set.files):
            reasons.append((name, ""))
        elif not matches(name, (*PROSE, *skip)):
            word = next((word for word in one_set.words if re.search((r"(?<!\w)" if word[0].isalnum() else "") + re.escape(word), lines, flags=re.IGNORECASE)), None)
            if word:
                reasons.append((name, word))
    return reasons


# ---- who looks at what ----

def of_role(all_sets: dict[str, Set], role: str) -> dict[str, str]:
    """The sets of a role: name -> "builds", "checks" or "builds and checks", "reads"."""
    found = {}
    for name, one_set in all_sets.items():
        parts = [DOING[part] for part in PARTS if role in one_set.roles[part]]
        if parts:
            found[name] = " and ".join(parts)
    return found


def role_files(root: Path) -> dict[str, Path]:
    return {path.stem: path for path in sorted((root / "team" / "roles").glob("*.md"))}


def role_line(role: str, mine: dict[str, str]) -> str:
    return f"- its sets of checks: {', '.join(f'`team/sets/{name}.md`' for name in mine)} (`python3 tools/which_checks.py --role {role}` says which of them a change needs)\n"


def table(all_sets: dict[str, Set], roles: list[str]) -> str:
    rows = ["| Set | Applies when |", "|---|---|", *(f"| [{one_set.title}]({name}.md) | {one_set.applies} |" for name, one_set in all_sets.items()),
            "", "| Role | Builds with | Checks with | Reads |", "|---|---|---|---|"]
    for role in roles:
        cells = [", ".join(f"`{name}`" for name, one_set in all_sets.items() if role in one_set.roles[part]) or "–" for part in PARTS]
        rows.append(f"| `{role}` | {' | '.join(cells)} |")
    return "\n".join(rows)


def with_line(text: str, line: str) -> str:
    """The role's file with its line at the end of "Reads before starting"."""
    before, heading, after = ROLE_LINE.sub("", text).partition("## Reads before starting\n")
    part, gap, rest = after.partition("\n\n## ")
    return f"{before}{heading}{part}\n{line}\n## {rest}" if heading and gap else text


def with_table(text: str, rows: str) -> str:
    before, begin, after = text.partition(BEGIN)
    return f"{before}{begin}\n\n{rows}\n\n{END}{after.partition(END)[2]}" if begin and END in after else text


def lessons_without_a_place(text: str, all_sets: dict[str, Set], root: Path = ROOT) -> list[str]:
    """The lessons after SINCE that name neither a question of a set nor a test that exists."""
    found = []
    for day, row in re.findall(r"^\| (\d{4}-\d\d-\d\d) \| (.+) \|$", text, flags=re.MULTILINE):
        named = [(name, int(number)) for name, number in re.findall(r"set `([a-z-]+)`, (\d+)", row)]
        tests = [name for name in re.findall(r"`(tests/[\w/]+\.py)`", row) if (root / name).is_file()]
        if day > SINCE and not tests and not any(name in all_sets and 1 <= number <= len(all_sets[name].questions) for name, number in named):
            found.append(f"{day}: {row[:80]}")
    return found


def missing(root: Path = ROOT) -> list[str]:
    all_sets, files, found = sets(root), role_files(root), []
    for name, one_set in all_sets.items():
        found += [f"{name}: names a role that does not exist: {role}" for part in PARTS for role in one_set.roles[part] if role not in files]
    for role, path in files.items():
        mine = of_role(all_sets, role)
        if not ID.fullmatch(role):
            found.append(f"not an id of a role: {role[:60]!r}")
        elif not mine:
            found.append(f"{role}: no set names it, and every role has its part")
        elif path.read_text(encoding="utf-8").count(role_line(role, mine)) != 1:
            found.append(f"{role}: its file does not name its sets: run --write")
    if table(all_sets, list(files)) not in (root / "team" / "sets" / "index.md").read_text(encoding="utf-8"):
        found.append("team/sets/index.md: its table is old: run --write")
    lessons = root / "team" / "lessons.md"
    rows = re.findall(r"^\| (\d{4}-\d\d-\d\d) \| ([^|]+) \| ([^|]+) \|", lessons.read_text(encoding="utf-8"), flags=re.MULTILINE) if lessons.is_file() else []
    for name, one_set in all_sets.items():       # a lesson that a set names is in the table, and is one line only
        for number, (_, _, source) in enumerate(one_set.questions, 1):
            for day, field, begins in LESSON.findall(source):
                if sum(1 for row in rows if row[0] == day and row[1].strip() == field and begins in row[2]) != 1:
                    found.append(f"{name}, {number}: no line of team/lessons.md, or more than one, is the lesson {day} {field}, \"{begins}\"")
            for document, words in re.findall(r'`([\w/.-]+\.md)`, "([^"]+)"', source):       # words that a document is named with stand in it
                if not (root / document).is_file() or words not in " ".join((root / document).read_text(encoding="utf-8").split()):
                    found.append(f"{name}, {number}: {document} does not say \"{seen(words)}\"")
            if "lesson " in LESSON.sub("", source):
                found.append(f"{name}, {number}: a lesson is named as: lesson <day> <field>, \"<words of its line>\"")
    if lessons.is_file():
        found += [f"team/lessons.md: names no set and no test: {row}" for row in lessons_without_a_place(lessons.read_text(encoding="utf-8"), all_sets, root)]
    return found


def write(root: Path = ROOT) -> None:
    if linked := [name for name in ("team", "team/sets", "team/roles") if (root / name).is_symlink()]:
        raise ValueError(f"{linked[0]} is a link: nothing is written there")
    all_sets, files = sets(root), role_files(root)
    page = root / "team" / "sets" / "index.md"
    if not page.is_symlink():       # a link may lead anywhere: nothing is written through one
        page.write_text(with_table(page.read_text(encoding="utf-8"), table(all_sets, list(files))), encoding="utf-8")
    for role, path in files.items():
        if (mine := of_role(all_sets, role)) and not path.is_symlink():
            path.write_text(with_line(path.read_text(encoding="utf-8"), role_line(role, mine)), encoding="utf-8")


# ---- what is printed ----

def seen(text: str, most: int = NAME) -> str:
    """A file may have any name, and a page any line: nothing in it moves the terminal, and it is not long."""
    clean = "".join(sign if sign.isprintable() else "?" for sign in text)
    return clean if len(clean) <= most else clean[:most - 1] + "…"


def commands(tests: list[str], root: Path) -> list[str]:
    """One command for the whole files, then one for each choice within a file. Files that are not here are left out."""
    here = [test for test in dict.fromkeys(tests) if (root / test.split(" ")[0]).is_file()]
    whole = [test for test in here if " -k " not in test]
    chosen = [test for test in here if " -k " in test and test.split(" ")[0] not in whole]
    lines: list[str] = []
    for test in whole:        # several commands when one would be too long for a line: a command is never cut
        if lines and len(lines[-1]) + len(test) < LINE - 30:
            lines[-1] += " " + test
        else:
            lines.append(test)
    return [f"python3 -m pytest -q {tests}" for tests in lines + chosen]


def report(root: Path, files: dict[str, str], role: str | None = None, extra: tuple[str, ...] = (), how: bool = False) -> str:
    all_sets = sets(root)
    role = role.lower() if role else role
    skip = tables(root)
    reasons = {name: why(one_set, files, skip) for name, one_set in all_sets.items()}
    by_word = lambda name: not any(word for _, word in reasons[name])       # a word in a changed line says more than a file's name: those sets come first
    apply = {name: all_sets[name] for name in sorted(all_sets, key=by_word) if reasons[name] or name in extra}
    out = [f"{len(files)} file{'' if len(files) == 1 else 's'} changed. Sets that apply: {', '.join(apply) or 'none'}.", FIRST, OWN, EXCEPTION]
    if large := [name for name in files if (root / name).is_file() and not (root / name).is_symlink() and (root / name).stat().st_size > LARGEST]:
        out.append(f"Too large to read, known by its name only: {', '.join(map(seen, large[:8]))}{f' and {len(large) - 8} more' if len(large) > 8 else ''}.")
    if any(matches(name, SEEN) and not matches(name, ("tests/*", "*/vendor/*")) for name in files):
        out.append("Anything a visitor sees: also team/checklists/accessibility-and-privacy.md.")
    known = {name for found in reasons.values() for name, _ in found}
    unknown = [name for name in files if name not in known]
    if unknown:
        style = " A style file: think of controls-and-touch." if any(name.endswith((".css", ".scss", ".less")) for name in unknown) else ""
        out.append(f"No set knows: {', '.join(map(seen, unknown[:8]))}{f' and {len(unknown) - 8} more' if len(unknown) > 8 else ''}. Look at the list in team/sets/index.md, and add one with --set.{style}")
    mine = of_role(all_sets, role) if role else {}
    if role:
        every = len(apply)
        apply = {name: one_set for name, one_set in apply.items() if name in mine}
        out.append(f"{len(apply)} of {every} sets {'is' if len(apply) == 1 else 'are'} yours ({role}).")
        if not apply:
            return "\n".join([*out, f"Nothing of it is for {role}. Its sets: {', '.join(mine) or 'none'}."]) + "\n"
    for name, one_set in apply.items():
        first = sorted(reasons[name], key=lambda reason: not reason[1])[:3]
        because = [f"{seen(file)} ({seen(word)})" if word else seen(file) for file, word in first] or ["you named it"]
        out += ["", f"{seen(one_set.title)}: team/sets/{name}.md, because of {', '.join(because)}{' ...' if len(reasons[name]) > 3 else ''}"]
        for number, (question, way, _) in enumerate(one_set.questions, 1):
            apart = " (needs the code: does not apply to you)" if role in BY_USING and number in one_set.code else ""
            out += [f"  {number}. {seen(question, LINE)}{apart}", *([f"     How: {seen(way, LINE)}"] if how and not apart else [])]
        out += [f"  Here too: {seen(one_set.here, LINE)}"] if one_set.here else []
        out.append(f"  {role} {mine[name]}." if role else "  " + " ".join(f"{part}: {', '.join(one_set.roles[part])}." for part in PARTS if one_set.roles[part]))
    if role and all(doing == "reads" for name, doing in mine.items() if name in apply):
        return "\n".join(out) + "\n"
    own = [name for name in files if re.fullmatch(r"tests/test_\w+\.py", name)]       # the tests that were changed come first
    light = commands([name for name in own if not name.endswith("browser.py")] + [test for one_set in apply.values() for test in one_set.light], root)
    browser = commands([name for name in own if name.endswith("browser.py")] + [test for one_set in apply.values() for test in one_set.browser], root)
    if own and (light or browser):
        out += ["", OUTSIDE]
    if light:
        out += ["", "Run first, without a browser:", *(f"  {line}" for line in light)]
    if browser:
        out += ["", "Then, once with ENGINE=webkit and once with ENGINE=chromium, one browser at a time:", *(f"  {line}" for line in browser)]
    out += [f"{'' if number else chr(10)}By hand, {seen(one_set.title.lower())}: {seen(one_set.by_hand, LINE)}" for number, one_set in enumerate(one_set for one_set in apply.values() if one_set.by_hand)] if light or browser else []
    if light or browser:
        out += ["", "This is the quick look before handing over. The full run and the reviews are as before."]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description="Which questions and which tests does this change need, and who looks at them?")
    parser.add_argument("--base", help="the commit to compare with (default: where this branch left the main line)")
    parser.add_argument("--how", action="store_true", help="also how each question is checked")
    parser.add_argument("--role", help="only this role's part")
    parser.add_argument("--set", action="append", default=[], help="this set too, whatever the change looks like")
    parser.add_argument("--check", action="store_true", help="has every role its sets, and every new lesson its place?")
    parser.add_argument("--write", action="store_true", help="write the table and the line in each role's file, then check")
    given = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")       # a console that cannot write a letter writes "?" and goes on
    try:
        if given.check or given.write:
            if given.write:
                write(root)
            found = missing(root)
            print("\n".join(seen(line, LINE) for line in found) if found else f"sets: {len(sets(root))} sets, and every one of the {len(role_files(root))} roles has its part")
            return 1 if found else 0
        given.role = given.role.lower() if given.role else None
        if given.role and given.role not in role_files(root):
            raise ValueError(f"no such role: {given.role[:60]!r} (a name from team/roles)")
        if unknown := [name for name in given.set if name not in sets(root)]:
            raise ValueError(f"no such set: {unknown[0]!r} (one of {', '.join(sets(root))})")
        base = base_of(root, given.base)
        print(f"{DATA}\nCompared with {base[:12]}. " + report(root, changed(root, base), given.role, tuple(given.set), given.how), end="")
    except (ValueError, OSError) as wrong:
        print(f"which checks: {seen(str(wrong), LINE)}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
