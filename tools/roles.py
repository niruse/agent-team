#!/usr/bin/env python3
"""Is every role of the team in every place where it has to be?

    python3 tools/roles.py             says what is missing, for each role
    python3 tools/roles.py --write     also adds the missing entries to the tables of the two READMEs

A new role needs the operator's yes first. Then write two things by hand:

1. `team/roles/<id>.md`, in the form of the others;
2. in `app/team.py` one line in `ROLES` (the id, the department, and the name in every language of the page) and one in
   `WORDS` (what a visitor would type to find the role, in every language).

Then run this with --write, name the role in the pages of `team/sets/` that concern it, and run tools/which_checks.py --write. The demo's board, the office and the lists take the role from that line. Only when it applies:
a line in `DEMO_JOBS` in `app/sources.py`, for a role that is at work in the demo and not on a break; and for a role that needs
somebody's own computer its id in `COMPUTER` in `app/team.py` and a row in the README's table (tests/test_computer_roles.py).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import sources, team  # noqa: E402

SECTIONS = ("## Does", "## Never", "## Reads before starting", "## Review and hand-off")
SHARED = ("- Approves its own work", "- Touches a board file that is not its own agent file or its own card.", "- `team/rules.md`")
SEATS = 8          # desks in one block of the office; a department with more people takes a second of the nine blocks
# The two tables: the file, the heading above it, and how a role is written in it.
TABLES = {
    "README.md": ("### All the roles\n", lambda role, name: f"[{name}](team/roles/{role}.md)"),
    "team/README.md": ("## Roles\n", lambda role, name: f"`{role}`"),
}


def about(text: str, field: str) -> str:
    found = re.search(rf"^- \*\*{field}:\*\* (.*\S)", text, flags=re.MULTILINE)
    return found[1].strip("`") if found else ""


def files(root: Path) -> dict[str, str]:
    return {path.stem: path.read_text(encoding="utf-8") for path in sorted((root / "team" / "roles").glob("*.md"))}


def section(root: Path, name: str) -> str:
    """What stands between the heading of a table and the next heading."""
    after = (root / name).read_text(encoding="utf-8").partition(TABLES[name][0])[2]
    return re.split(r"^#", after, maxsplit=1, flags=re.MULTILINE)[0]


def row_of(part: str, dept: str) -> str | None:
    """The line of a department in a table: its first cell begins with the department's English name."""
    return next((line for line in part.splitlines() if re.match(rf"\| {re.escape(dept)}\b", line)), None)


def missing(root: Path = ROOT, table: dict | None = None, demo: dict | None = None, words: dict | None = None) -> list[str]:
    """One sentence for each thing that is missing or does not agree."""
    table, demo, texts, found = team.ROLES if table is None else table, sources.DEMO_TEAM if demo is None else demo, files(root), []
    words = team.WORDS if words is None else words
    for role in sorted({*texts, *table}):
        text, line = texts.get(role), table.get(role)
        if text is None:
            found.append(f"{role}: no file team/roles/{role}.md")
            continue
        if about(text, "Id") != role or about(text, "Rank") not in ("manager", "worker") or not about(text, "Purpose"):
            found.append(f"{role}: its file does not say Id, Rank and Purpose as the others do")
        found += [f"{role}: its file has no \"{part.lstrip('#- ')}\"" for part in (*SECTIONS, *SHARED) if part not in text]
        if line is None:
            found.append(f"{role}: no line in ROLES in app/team.py")
            continue
        dept, names = line
        if dept not in team.DEPARTMENTS:
            found.append(f"{role}: {dept} is not a department in app/team.py")
            continue
        english = team.DEPARTMENTS[dept][0]
        if not re.match(rf"{re.escape(english)}\b", about(text, "Department")) or text.splitlines()[0] != f"# {names[0]}":
            found.append(f"{role}: the name or the department in its file and in app/team.py differ")
        if len(names) != len(team.LANGS) or not all(names):
            found.append(f"{role}: no name in every language in app/team.py")
        typed = words.get(role, ())
        if len(typed) != len(team.LANGS) or not all(typed):
            found.append(f"{role}: no words to find it by in every language (WORDS in app/team.py)")
        if role not in demo:
            found.append(f"{role}: not in the demo (DEMO_TEAM in app/sources.py)")
        for name, (_, written) in TABLES.items():
            row = row_of(section(root, name), english)
            if row is None or written(role, names[0]) not in row:
                found.append(f"{role}: not in the row \"{english}\" of the table in {name}")
    return found


def write(root: Path = ROOT, table: dict | None = None) -> list[str]:
    """Adds the roles that are missing in the two tables, each at the end of its department's row."""
    added = []
    for name, (heading, written) in TABLES.items():
        part = changed = section(root, name)
        for role, (dept, names) in (team.ROLES if table is None else table).items():
            entry, row = written(role, names[0]), row_of(changed, team.DEPARTMENTS[dept][0])
            if row and entry not in row:
                changed = changed.replace(row, f"{row.rstrip().removesuffix('|').rstrip()}, {entry} |")
                added.append(f"{name}: {role}")
        if changed != part and (root / name).is_symlink():       # a link may lead anywhere: nothing is written through one
            added[:] = [line for line in added if not line.startswith(f"{name}: ")] + [f"{name}: is a link, nothing was written"]
        elif changed != part:
            whole = (root / name).read_text(encoding="utf-8")
            (root / name).write_text(whole.replace(heading + part, heading + changed), encoding="utf-8")
    return added


def blocks(table: dict | None = None) -> int:
    """How many blocks of desks the departments take. The office has nine; with more, small departments share one."""
    depts = [dept for dept, _ in (team.ROLES if table is None else table).values()]
    return sum(-(-depts.count(dept) // SEATS) for dept in set(depts))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Is every role of the team in every place where it has to be?", epilog="A new role needs the operator's yes first.")
    parser.add_argument("--write", action="store_true", help="add the missing entries to the tables of the two READMEs")
    if parser.parse_args(argv).write:
        for line in write():
            print(f"added to {line}")
    found = missing()
    for line in found:
        print(line)
    print("roles: something is missing" if found else f"roles: every one of the {len(team.ROLES)} is everywhere; {blocks()} blocks of desks")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
