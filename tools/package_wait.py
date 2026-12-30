"""How long a new version waits before we use it (rule 9): the one place that reads PACKAGE_WAIT_DAYS.

Used by tools/lock.py and tools/toolbox.py. The board service does not read it. An urgent security fix may be used
sooner, one at a time: by a row in docs/packages.md that names the package, the version, the one it replaces and the advisory.
"""
import os
import re
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import NamedTuple

NAME, DEFAULT, MOST = "PACKAGE_WAIT_DAYS", 7, 90
DOCUMENT = Path(__file__).resolve().parent.parent / "docs" / "packages.md"
SECTION = "## Used before the waiting time was over\n"
HEADING = ("| Package | Version | Instead of | Advisory | Written on |", "|---|---|---|---|---|")
DASHES = re.compile(r"\|(?:[ \t]*:?-+:?[ \t]*\|)+[ \t]*")
ADVISORY = re.compile(r"GHSA(?:-[0-9a-z]{4}){3}|CVE-[0-9]{4}-[0-9]{4,}|(?:PYSEC|RUSTSEC|MAL)-[0-9]{4}-[0-9]+")
VERSION = r"v?[0-9]+(?:\.[0-9]+)+(?:[-+.][0-9A-Za-z.+-]+)?|[0-9a-f]{40}"        # as in team/toolbox.md: one version or one commit, never a range
ANY = rf"{VERSION}|[0-9][^\s|*]*"                                             # a package of PyPI may also be at 1!2.0 or at 25
ROW = re.compile(rf"\| ([A-Za-z0-9][A-Za-z0-9._-]*) \| ({ANY}) \| ({ANY}) \| (\S+) \| (\S+) \|")


HEADER = "# Every version here had been out for {} days or more (PACKAGE_WAIT_DAYS), except the urgent ones in docs/packages.md."


class Urgent(NamedTuple):
    advisory: str
    instead_of: str        # the version that we had, which the advisory is about


class Invalid(Exception):
    """The setting or a row cannot be read. Nothing is guessed."""


def days(env: Mapping[str, str] = os.environ) -> int:
    raw = env.get(NAME, "").strip()
    if not raw:
        return DEFAULT
    if not re.fullmatch(r"[0-9]{1,3}", raw) or int(raw) > MOST:
        raise Invalid(f"{NAME} must be a whole number from 0 to {MOST}.")
    return int(raw)


def warning(wait: int) -> str | None:
    if wait < DEFAULT:
        return f"WARNING: the waiting time is {wait} days, less than the default {DEFAULT}. Only the operator may lower it."
    return None


def day(text: str) -> date | None:
    try:
        return date.fromisoformat(text) if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text) else None
    except ValueError:
        return None


def plain_lines(document: str, name: str) -> list[str]:
    """The lines of a Markdown document, those in a block of code empty. Markdown has many ways to hide a line from a reader,
    and a row that nobody sees must never permit anything. They are not followed here: a document that uses one is refused."""
    lines, fence, written = [], "", document.split("\n")                 # not splitlines(): it also breaks a line where no reader sees a break
    for number, line in enumerate(written, 1):
        text = line.lstrip()
        mark = re.match(r"`{3,}|~{3,}", text)
        if mark and text != line:
            raise Invalid(f"{name} line {number}: a block of code begins and ends at the start of its line.")
        if fence:
            if mark and mark[0].startswith(fence) and not line.strip(fence[0] + " \t"):
                fence = ""
            lines.append("")
        elif mark:
            if "`" in line[len(mark[0]):]:
                raise Invalid(f"{name} line {number}: a backtick after the start of a block of code.")
            fence = mark[0]
            lines.append("")
        elif re.search(r"<[A-Za-z/!?]", line):                           # anywhere in it, also between backticks: no exceptions to get wrong
            raise Invalid(f"{name} line {number}: HTML and comments can hide a row, so this document has none.")
        else:
            if text.startswith("|") and not (lines and lines[-1].lstrip().startswith("|")):
                # a title or a footnote that runs on over a table ends at an empty line (spaces and tabs only), and rows without their line of dashes are no table
                below = written[number] if number < len(written) else ""
                if number > 1 and written[number - 2].strip(" \t") or DASHES.fullmatch(line) or not DASHES.fullmatch(below) or below.count("|") != line.count("|"):
                    raise Invalid(f"{name} line {number}: a table begins after an empty line, with its heading and the line of dashes.")
            lines.append(line)
    if fence:
        raise Invalid(f"{name}: a block of code never ends.")
    return lines


def plain(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def entry(name: str, version: str, advisory: str) -> tuple[tuple[str, str], str]:
    if not ADVISORY.fullmatch(advisory):
        raise Invalid(f"{name} {version}: an advisory number is needed, such as GHSA-xxxx-xxxx-xxxx, CVE-2030-12345, PYSEC-2030-1, RUSTSEC-2030-0001 or MAL-2030-1.")
    return (plain(name), version), advisory


def urgent(document: str) -> dict[tuple[str, str], Urgent]:
    """{(package, version): why, and instead of what} of the rows in docs/packages.md."""
    found, above = {}, ""
    for line in "\n".join(plain_lines(document, "docs/packages.md")).partition(SECTION)[2].split("\n## ")[0].split("\n"):
        before, above = above, line
        if "|" in line and line not in HEADING:
            row = ROW.fullmatch(line)
            if not row or not day(row[5]) or not before.startswith("|"):          # a row that is not below another is no part of the table
                raise Invalid(f'docs/packages.md, "{SECTION[3:].strip()}": this row cannot be read: {line}. '
                              "It stands in the table and has a package, its version, the version it replaces, an advisory number and a real date.")
            key, advisory = entry(row[1], row[2], row[4])
            found[key] = Urgent(advisory, row[3])
    return found


def with_row(document: str, name: str, version: str, why: Urgent, today: date) -> str:
    """The document with one more row at the end of the table."""
    before, section, after = document.partition(SECTION)
    table, heading, rows = after.partition("\n".join(HEADING) + "\n")
    if not section or not heading:
        raise Invalid(f'docs/packages.md has no table under "{SECTION[3:].strip()}".')
    kept = re.match(r"(?:\|.*\n)*", rows)[0]
    new = before + section + table + heading + kept + f"| {name} | {version} | {why.instead_of} | {why.advisory} | {today} |\n" + rows[len(kept):]
    if urgent(new).get((plain(name), version)) != why:
        raise Invalid(f'docs/packages.md: a row written under "{SECTION[3:].strip()}" would not be seen. Is the table in a comment or a block of code?')
    return new
