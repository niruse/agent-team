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


def shown_lines(document: str) -> list[str]:
    """The lines of a Markdown document as a reader sees them: what stands in a comment or in a block of code is empty.
    In doubt a line is left out: a row that nobody sees must never permit anything."""
    lines, fence, comment = [], "", False
    for line in document.split("\n"):              # not splitlines(): it also breaks a line where no reader sees a break
        mark = re.match(r"\s*(`{3,}|~{3,})", line)
        if fence:
            if mark and mark[1].startswith(fence) and not line.strip(fence[0] + " \t"):
                fence = ""
            lines.append("")
        elif mark and not comment:
            fence = mark[1]
            lines.append("")
        else:
            seen = ""
            while line:
                before, found, line = line.partition("-->" if comment else "<!--")
                seen += "" if comment else before
                comment = comment != bool(found)
            lines.append(seen)
    return lines


def plain(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def entry(name: str, version: str, advisory: str) -> tuple[tuple[str, str], str]:
    if not ADVISORY.fullmatch(advisory):
        raise Invalid(f"{name} {version}: an advisory number is needed, such as GHSA-xxxx-xxxx-xxxx, CVE-2030-12345, PYSEC-2030-1 or RUSTSEC-2030-0001.")
    return (plain(name), version), advisory


def urgent(document: str) -> dict[tuple[str, str], Urgent]:
    """{(package, version): why, and instead of what} of the rows in docs/packages.md."""
    found = {}
    for line in "\n".join(shown_lines(document)).partition(SECTION)[2].split("\n## ")[0].split("\n"):
        if "|" in line and line not in HEADING:
            row = ROW.fullmatch(line)
            if not row or not day(row[5]):
                raise Invalid(f'docs/packages.md, "{SECTION[3:].strip()}": this row cannot be read: {line}. '
                              "It has a package, its version, the version it replaces, an advisory number and a real date.")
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
