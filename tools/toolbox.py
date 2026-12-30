#!/usr/bin/env python3
"""May these tools be switched on? Reads the table in team/toolbox.md (rule 22). Installs and changes nothing.

    python3 tools/toolbox.py --task T-007 -- path-finder "page-reader approved 2030-03-04 for T-007"
    python3 tools/toolbox.py --project ../a-game/toolbox.txt -- path-finder
    python3 tools/toolbox.py --list games

The entries stand after "--": what a card says is then never read as an option of this command. The operator's yes
names what it covers: the task, or, in a project's toolbox.txt, the project (the name of the folder the file is in).

Every tool is off until its id stands on the task's card or in the project's toolbox.txt. One entry that is
refused refuses them all (exit code 1). A guard against forgetting, not a lock: nothing stops an agent that
installs a tool without asking here.
"""
import argparse
import difflib
import os
import re
import sys
from collections.abc import Mapping
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import package_wait  # noqa: E402

TABLE = Path(__file__).resolve().parent.parent / "team" / "toolbox.md"
COLUMNS = ("Id", "For", "Roles", "Link", "Kind", "Needs", "Result", "Version", "Published", "Licence", "Checked")
KINDS = ("rules", "package", "service")
NEEDS = ("computer", "money", "sends data")
MAX_AGE_DAYS = 90
RULES_ONLY = "rules only"
WORKING = "Way of working"        # its rules can contradict each other, so a task gets one at most
ID = r"[a-z0-9]+(?:-[a-z0-9]+)*"
TASK = r"T-[0-9]{1,6}"
ENTRY = re.compile(rf"({ID})(?: approved ([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}) for ({TASK}|[A-Za-z0-9._-]+))?")
RESULT = re.compile(r"(waiting|checked|rejected)(?:: (\S.*))?")
day = package_wait.day


class Refused(Exception):
    """Holds every reason, not only the first."""


def exact(version: str) -> bool:
    """One version or one commit: 1.2.x and 1.2-latest move, so they are none."""
    return bool(re.fullmatch(package_wait.VERSION, version)) and not {"x", "latest"} & set(re.split(r"[-+.]", version.lower()))


def row_faults(tool: dict, today: date) -> list[str]:
    result, note = tool["state"], tool["note"]
    if not result:
        return ["Result is not a known value"]
    faults, checked = [], result == "checked"
    if not re.fullmatch(ID, tool["Id"]):
        faults.append("Id is not small letters, digits and hyphens")
    if tool["Kind"] not in KINDS and (checked or tool["Kind"]):
        faults.append("Kind is not a known value")
    if any(need not in NEEDS for need in tool["needs"]) or (checked and not tool["Needs"]):
        faults.append("Needs is not a known value")
    if (checked or tool["Link"]) and not re.fullmatch(r"https://\S+", tool["Link"]):
        faults.append("Link is not an https address")
    if tool["Version"] == "none" and tool["Kind"] == "package" or tool["Version"] != "none" and (checked or tool["Version"]) and not exact(tool["Version"]):
        faults.append("Version is not one exact version")
    if (checked or result == "rejected" or tool["Checked"]) and not (tool["checked"] and tool["checked"] <= today):
        faults.append("Checked is not a date up to today")
    if tool["Published"] and not tool["published"] or checked and tool["Kind"] == "package" and not tool["published"]:
        faults.append("Published is not a date")
    elif tool["published"] and tool["checked"] and tool["published"] > tool["checked"]:
        faults.append("Published is later than Checked")
    faults += [f"{name} is empty" for name in ("For", "Roles") + (("Licence",) if checked else ()) if not tool[name]]
    if checked and not note:
        faults.append("a checked tool has no limit")
    elif checked and tool["Kind"] == "rules" and not note.startswith(RULES_ONLY):
        faults.append(f'the limit of rules does not begin with "{RULES_ONLY}"')
    if result == "rejected" and not note:
        faults.append("a rejected tool has no reason")
    return faults


def load(text: str, today: date) -> dict[str, dict]:
    """The table, by id. Any fault in it refuses everything: a table that cannot be trusted switches nothing on."""
    tools, faults, field, headed = {}, [], "", False
    try:
        lines = package_wait.plain_lines(text, "team/toolbox.md")
    except package_wait.Invalid as error:
        raise Refused(*error.args) from error
    for number, line in enumerate(lines, 1):
        if line.startswith("## "):
            field, headed = line[3:].strip(), False
        if not line.lstrip().startswith("|"):
            headed = False               # the table ends here, for a reader too
            continue
        cells = tuple(cell.strip() for cell in line.strip()[1:-1].split("|"))
        if line[0] != "|":
            faults.append(f"line {number}: a row that does not begin at the start of its line.")
        elif not line.strip().endswith("|") or len(cells) != len(COLUMNS):
            faults.append(f"line {number}: not {len(COLUMNS)} columns.")
        elif cells == COLUMNS:
            headed = True
        elif not headed:
            faults.append(f"line {number}: a row without the table's heading above it.")
        elif not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            tool = dict(zip(COLUMNS, cells))
            state = RESULT.fullmatch(tool["Result"])
            tool |= {"field": field, "state": state and state[1], "note": state and state[2] or "", "checked": day(tool["Checked"]), "published": day(tool["Published"]),
                     "roles": [] if tool["Roles"] == "-" else tool["Roles"].split(", "),
                     "needs": [] if tool["Needs"] in ("", "-") else tool["Needs"].split(", ")}
            faults += [f"line {number}: {fault}." for fault in row_faults(tool, today)]
            if tool["Id"] in tools:
                faults.append(f"line {number}: {tool['Id']} is listed twice.")
            tools[tool["Id"]] = tool
    if not tools and not faults:
        faults.append("no tools found.")
    if faults:
        raise Refused(*(f"team/toolbox.md {fault}" for fault in faults))
    return tools


def entries(card: list[str] | None, project: str = "", task: str = "", name: str = "") -> list[tuple[str, str]]:
    """What is on for a task: the card's list (a card without the field has none) and the project's file. Each entry comes
    with what a yes in it has to cover: the task, or the project."""
    if card is not None and not isinstance(card, list):
        raise Refused('The card\'s "tools" is not a list of entries.')
    lines = (line.split("#")[0].strip() for line in project.split("\n"))
    return [*((entry, task) for entry in card or []), *((line, name) for line in lines if line)]


def early(tool: dict, wait: int, urgent: Mapping) -> str | None:
    """None: its version had been out long enough when it was checked. Otherwise the advisory that lets it in sooner, or ""."""
    if tool["Kind"] != "package" or (tool["checked"] - tool["published"]).days >= wait:
        return None
    row = urgent.get((tool["Id"], tool["Version"]))
    return row.advisory if row else ""


def allow(asked: list[tuple[str, str]], tools: dict[str, dict], today: date, wait: int = package_wait.DEFAULT, urgent: Mapping = {}) -> list[dict]:
    """The tools behind the entries, or Refused with every reason."""
    faults, approved = [], {}
    for entry, place in asked:
        match = isinstance(entry, str) and ENTRY.fullmatch(entry)
        given = match and match[2] and day(match[2])
        if not match or (match[2] and not (given and given <= today)):
            shown = f'"{entry}"' if isinstance(entry, str) else repr(entry)
            faults.append(f'{shown} is not an entry. Write the id, or "<id> approved <date> for <task or project>" with the date of the operator\'s yes.')
        elif match[2] and match[3] != place:
            faults.append(f"{match[1]}: the operator's yes is for {match[3]}, not for {place or 'a task without a number (--task)'}. A yes covers one task or one project.")
        else:
            approved[match[1]] = max(filter(None, (approved.get(match[1]), given)), default=None)      # the newest yes
    for name, yes in approved.items():
        tool = tools.get(name)
        if tool is None:
            near = difflib.get_close_matches(name, tools, 1)
            faults.append(f"{name} is not in team/toolbox.md." + (f" Did you mean {near[0]}?" if near else ""))
        elif tool["state"] == "waiting":
            faults.append(f"{name} has not passed the security check yet{': ' + tool['note'] if tool['note'] else ''}. Ask the vulnerability researcher.")
        elif tool["state"] == "rejected":
            faults.append(f"{name} was rejected on {tool['Checked']}: {tool['note']}.")
        elif (today - tool["checked"]).days > MAX_AGE_DAYS:
            faults.append(f"{name} was checked on {tool['Checked']}, more than {MAX_AGE_DAYS} days ago. It needs a new check.")
        elif early(tool, wait, urgent) == "":
            faults.append(f"{name} {tool['Version']} was published on {tool['Published']}, less than {wait} days before its check ({package_wait.NAME}). "
                          f"It can be checked again from {tool['published'] + timedelta(days=wait)}.")
        elif yes and yes < tool["checked"]:
            faults.append(f"{name}: the operator's yes ({yes}) is older than the check ({tool['Checked']}). Ask again.")
        elif tool["needs"] and not yes:
            faults.append(f"{name} needs the operator's yes ({', '.join(tool['needs'])}). None is recorded.")
    if faults:
        raise Refused(*faults)
    return [tools[name] for name in approved]


def main(args: list[str], today: date, table: Path = TABLE) -> int:
    parser = argparse.ArgumentParser(description="May these tools be switched on? (team/toolbox.md, rule 22) Write -- before the entries.", allow_abbrev=False, add_help=False)
    parser.add_argument("entry", nargs="*", help='a tool\'s id, or "<id> approved <date> for <task or project>"')
    parser.add_argument("--task", action="append", help="the number of the task, for example T-007")
    parser.add_argument("--project", action="append", help="the project's toolbox.txt")
    parser.add_argument("--list", action="append", metavar="FIELD", help="show the tools of a field, for example games")
    if args in (["-h"], ["--help"]):            # only alone: beside an entry it would end with 0 and nothing asked
        parser.print_help()
        return 0
    options = parser.parse_args(args)
    try:
        for name in ("task", "project", "list"):
            given = getattr(options, name) or [None]
            if len(given) > 1:
                raise Refused(f"--{name} stands there {len(given)} times.")
            setattr(options, name, given[0])
        if options.task is not None and not re.fullmatch(TASK, options.task):
            raise Refused(f'--task: "{options.task}" is not the number of a task, such as T-007.')
        tools = load(table.read_text(encoding="utf-8"), today)
        if options.list is not None:
            if options.entry or options.project is not None or options.task is not None:
                raise Refused("--list only shows a field. Ask about tools without it.")
            found = [tool for tool in tools.values() if options.list.lower() in tool["field"].lower()]
            if not found:
                raise Refused(f"No field has \"{options.list}\" in its name. The fields: {', '.join(dict.fromkeys(t['field'] for t in tools.values()))}.")
            for tool in found:
                print(f"{tool['Id']}: {tool['For']}. {tool['Result']}")
            return 0
        place = Path(os.path.abspath(options.project)) if options.project is not None else None
        if place and (place.is_symlink() or place.parent.is_symlink()):
            raise Refused(f"--project: {place} is reached by a link, so it is not clear which project it belongs to.")
        if place and re.fullmatch(TASK, place.parent.name, flags=re.IGNORECASE):
            raise Refused(f"--project: the folder {place.parent.name} has a name like the number of a task.")
        project = place.read_text(encoding="utf-8") if place else ""
        wait, urgent = package_wait.days(), package_wait.urgent(package_wait.DOCUMENT.read_text(encoding="utf-8"))
        if low := package_wait.warning(wait):
            print(low, file=sys.stderr)
        allowed = allow(entries(options.entry, project, options.task or "", place.parent.name if place else ""), tools, today, wait, urgent)
    except (Refused, package_wait.Invalid, OSError, UnicodeDecodeError) as error:
        print(*(error.args if isinstance(error, (Refused, package_wait.Invalid)) else [error]), "Nothing is switched on.", sep="\n", file=sys.stderr)
        return 1
    for tool in allowed:
        may = "may be read. Install nothing, run nothing from it." if tool["Kind"] == "rules" else f"allowed. Kind: {tool['Kind']}."
        print(f"{tool['Id']}: {may} Version: {tool['Version']}. Limit: {tool['note']}. Roles: {', '.join(tool['roles'])}. {tool['Link']}")
        if advisory := early(tool, wait, urgent):
            print(f"URGENT: {tool['Id']} {tool['Version']} is used before its waiting time is over, for {advisory}. "
                  "The vulnerability researcher confirmed that number; this command works offline and did not.")
    ways = [tool["Id"] for tool in allowed if tool["field"] == WORKING and tool["Kind"] == "rules"]
    if len(ways) > 1:
        print(f"Warning: more than one way of working is on: {', '.join(ways)}. They can contradict each other; choose one.", file=sys.stderr)
    if not allowed:
        print("No tool was asked for: everything is off.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], date.today()))
