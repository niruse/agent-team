"""Write the fully pinned, hashed lock files from the two short requirements files.

    python tools/lock.py            # rewrites requirements.lock and requirements-dev.lock
    python tools/lock.py --urgent some-package==1.2.3 GHSA-xxxx-xxxx-xxxx

Uses only pip and the standard library. pip resolves the complete set (direct and indirect
packages) for the top-level pins; the sha256 of every file of each resolved release is then taken
from the package index's JSON API, so the lock installs on any platform that has a matching file.
Builds install with `pip install --require-hashes -r requirements.lock`, which refuses anything
that is not listed here or whose hash differs.

A version that has not been out for PACKAGE_WAIT_DAYS is held back and an older one is taken (rule 9). Its age is
the age of its newest file on the index, because the lock accepts every file of the release. The time is the index's
own, not this computer's. --urgent takes one version sooner, for a security fix that OSV (osv.dev) lists for the locked
version and not for the new one, when no version that is old enough is free of it; it is printed, and written in docs/packages.md, where later runs find it and ask again.

What is locked already stays: a file that was added to it later is left out until it is old enough, and nothing goes
below a locked version unless one of the short files names the lower one.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import NamedTuple

from pip._vendor.packaging.version import InvalidVersion, Version

sys.path.insert(0, str(Path(__file__).resolve().parent))
import package_wait  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INDEX = "https://pypi.org/pypi/{name}/{version}/json"
ADVISORIES = "https://api.osv.dev/v1/query"
PAIRS = (("requirements.txt", "requirements.lock"), ("requirements-dev.txt", "requirements-dev.lock"))
Pair = tuple[str, str]


class Release(NamedTuple):
    files: dict[str, datetime]      # {sha256: when it was put on the index}, without the withdrawn ones
    asked: datetime                 # when the index answered, by its own clock

    def until(self, wait: int) -> datetime:
        return max(self.files.values()) + timedelta(days=wait)


class Locked(NamedTuple):
    version: str
    hashes: frozenset[str]


def number(name: str, version: str) -> Version:
    try:
        return Version(version)
    except InvalidVersion as error:
        raise SystemExit(f"{name}: {version} is not a version that can be compared. Nothing was written.") from error


def loosened(requirements: Path, free: Locked, name: str) -> str:
    """The lines of a requirements file and of those it names, with the version of one package left open upwards."""
    lines = []
    for line in requirements.read_text(encoding="utf-8").splitlines():
        if more := re.fullmatch(r"-r\s+(\S+)\s*", line):
            lines.append(loosened(requirements.parent / more[1], free, name))
        elif (pin := re.match(r"([A-Za-z0-9._-]+)(\[[^\]]*\])?==[^\s;#]+", line)) and package_wait.plain(pin[1]) == package_wait.plain(name):
            lines.append(f"{pin[1]}{pin[2] or ''}>={free.version}{line[pin.end():]}")
        else:
            lines.append(line)
    return "\n".join(lines)


def resolve(requirements: Path, held: list[tuple[str, str]], text: str | None = None) -> list[tuple[str, str]]:
    """(name, version) of everything pip would install for this file (or for `text` in its place) without the versions
    held back, sorted by name."""
    with tempfile.TemporaryDirectory() as tmp:
        report, without = Path(tmp) / "report.json", Path(tmp) / "held-back.txt"
        if text is not None:
            requirements = Path(tmp) / "requirements.txt"
            requirements.write_text(text, encoding="utf-8")
        without.write_text("".join(f"{name}!={version}\n" for name, version in held), encoding="utf-8")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--dry-run", "--ignore-installed",
                        "--only-binary=:all:",          # a source package is built to learn what it needs: its code would run before its age is known
                        "--report", str(report), "-r", str(requirements), "-c", str(without)], check=True, cwd=ROOT)
        items = json.loads(report.read_text(encoding="utf-8"))["install"]
    found = {(i["metadata"]["name"], i["metadata"]["version"]) for i in items}
    return sorted(found, key=lambda pair: pair[0].lower())


def release(name: str, version: str, here: datetime) -> Release:
    with urllib.request.urlopen(INDEX.format(name=name, version=version), timeout=30) as response:
        told, listed = response.headers.get("Date"), json.load(response)["urls"]
    found = {}
    for file in listed:
        if file.get("yanked"):
            continue
        try:
            digest, when = file["digests"]["sha256"], datetime.fromisoformat(file["upload_time_iso_8601"])
            if when.tzinfo is None:
                raise ValueError("no time zone")
            if not re.fullmatch(r"[0-9a-f]{64}", digest):         # it is written into the lock file, where another line would be an order to pip
                raise ValueError("not a sha256")
            found[digest] = when.astimezone(timezone.utc)
            found[digest] + timedelta(days=package_wait.MOST)     # a year that cannot be counted with
        except (KeyError, TypeError, ValueError, OverflowError) as error:
            raise SystemExit(f"{name} {version}: the index gives no readable date or hash for {file.get('filename', 'a file')}. Nothing was written.") from error
    if not found:
        raise SystemExit(f"no files with hashes for {name}=={version}")
    return Release(found, index_time(told, here))


def index_time(told: str | None, here: datetime) -> datetime:
    """The time by the index's own answer. A computer whose clock is ahead would let a new version in."""
    try:
        there = parsedate_to_datetime(told or "")
        far = abs(there - here) > timedelta(days=1)
    except (TypeError, ValueError) as error:
        raise SystemExit(f"The index did not say what time it is (Date: {told}). Nothing was written.") from error
    if far:
        raise SystemExit(f"This computer's clock says {here:%Y-%m-%d %H:%M} UTC and the index says {there:%Y-%m-%d %H:%M} UTC, more than a day apart. Nothing was written.")
    return there


def read_locks() -> dict[str, Locked]:
    """{package: what is locked now}, from both files. A package that stands in both has to be the same in both."""
    found: dict[str, Locked] = {}
    for _, target in PAIRS:
        path, here, name = ROOT / target, {}, ""
        for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
            pin, digest = re.fullmatch(r"([A-Za-z0-9._-]+)==(\S+) \\", line), re.fullmatch(r"    --hash=sha256:([0-9a-f]{64})(?: \\)?", line)
            if pin:
                name = package_wait.plain(pin[1])
                here[name] = Locked(pin[2], frozenset())
            elif digest and name:
                here[name] = here[name]._replace(hashes=here[name].hashes | {digest[1]})
            elif line.strip() and not line.startswith("#"):
                raise SystemExit(f"{target}: this line cannot be read: {line}. Nothing was written.")
        for name, one in here.items():
            if not one.hashes or found.setdefault(name, one) != one:
                raise SystemExit(f"{target}: {name} has no hashes, or is not the same in both lock files. Nothing was written.")
    return found


def is_locked(name: str, version: str, locks: dict[str, Locked]) -> bool:
    now = locks.get(package_wait.plain(name))
    return now is not None and number(name, version) == number(name, now.version)


def old_enough(source: Path, releases: dict[Pair, Release], held: dict, early: dict, locks: dict[str, Locked], wait: int, here: datetime, free: str = "") -> list[Pair]:
    """What to lock for this file. A version that is too new goes into `held`, and pip is asked again without it.
    `free`: a package that is looked at as if the file did not name its version."""
    text = loosened(source, locks[package_wait.plain(free)], free) if free else None
    while True:
        try:
            pairs = resolve(source, list(held), text)
        except subprocess.CalledProcessError as error:
            raise SystemExit(f"pip found no set of versions for {source.name}. Held back for being too new: {shown(held)}.") from error
        fresh = {}
        for pair in pairs:
            if pair not in releases:
                releases[pair] = release(*pair, here)
            until = releases[pair].until(wait)
            if until > releases[pair].asked and (package_wait.plain(pair[0]), pair[1]) not in early and not is_locked(*pair, locks):
                fresh[pair] = until
        if not fresh:
            for pair in pairs:
                acceptable(*pair, releases[pair], held, locks, free)
            return pairs
        for (name, version), until in fresh.items():
            if named(name, version, free):
                raise SystemExit(f"{name}=={version} is named in the requirements and is too new until {until:%Y-%m-%d %H:%M} UTC ({package_wait.NAME}={wait}). "
                                 "Name an older version, or use --urgent for a security fix.")
        if held.keys() & fresh.keys():
            raise SystemExit(f"pip took a version that was held back: {shown(fresh)}. Nothing was written.")
        held |= fresh


def shown(pairs) -> str:
    return ", ".join(f"{name} {version}" for name, version in pairs) or "none"


def acceptable(name: str, version: str, found: Release, held: dict, locks: dict[str, Locked], free: str = "") -> None:
    """Holding versions back must not end in something worse than what we have."""
    if number(name, version).is_prerelease and not named(name, version, free):
        raise SystemExit(f"{name} {version} is a pre-release, and it is not named in the requirements. Held back for being too new: {shown(held)}. Nothing was written.")
    now = locks.get(package_wait.plain(name))
    if not now:
        return
    if number(name, version) < number(name, now.version) and not named(name, version, free):
        raise SystemExit(f"{name} would go down from {now.version}, which is locked, to {version}. Held back for being too new: {shown(held)}. "
                         "If that is meant, name the lower version in the requirements. Nothing was written.")
    if is_locked(name, version, locks) and not now.hashes <= found.files.keys():
        raise SystemExit(f"{name} {version}: a file that is locked is no longer on the index, or was withdrawn. Find out why before anything is changed. Nothing was written.")


def advisories(name: str, version: str) -> list[set[str]]:
    """What OSV lists for this version: each advisory's number together with its other numbers."""
    asked: dict = {"package": {"name": package_wait.plain(name), "ecosystem": "PyPI"}, "version": version}
    found, page = [], ""
    while True:
        question = urllib.request.Request(ADVISORIES, data=json.dumps(asked | ({"page_token": page} if page else {})).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(question, timeout=30) as response:
                answer = json.load(response)
            if not isinstance(answer, dict) or answer.keys() - {"vulns", "next_page_token"} or not isinstance(answer.get("vulns", []), list):
                raise ValueError(f"it said {str(answer)[:200]}")          # an error in the place of an answer is not "nothing is listed"
            for one in answer.get("vulns", []):
                numbers = [one["id"], *(one.get("aliases") or [])]
                if isinstance(one.get("aliases"), str) or not all(isinstance(number, str) for number in numbers):
                    raise ValueError(f"an advisory has a number that is not text: {str(numbers)[:200]}")
                if not one.get("withdrawn"):
                    found.append(set(numbers))
            page = answer.get("next_page_token")
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            raise SystemExit(f"OSV gave no answer about {name} {version} ({error}). Nothing was written.") from error
        if not page:
            return found


def worse(name: str, version: str, before: str, advisory: str, old: list[set[str]]) -> str:
    """Why this version is no way out of the advisory that `before` has, or ''."""
    same = {number for one in old if advisory in one for number in one}
    for one in advisories(name, version):
        if same & one:
            return f"{advisory} is listed by OSV for {name} {version} too, so this version does not fix it."
        if not any(one & known for known in old) or any(number.startswith("MAL-") for number in one):
            return f"OSV lists {', '.join(sorted(one))} for {name} {version}, which is no reason to hurry from {before} to it."
    return ""


def confirm(name: str, version: str, why: package_wait.Urgent, locks: dict[str, Locked]) -> list[set[str]]:
    """The advisory is real: it is listed for the version that we had, and the new one is free of it and brings no other.
    Returns what is listed for the version that we had."""
    advisory, before = why
    if not is_locked(name, version, locks) and locks[package_wait.plain(name)].version != before:
        raise SystemExit(f"{name} {version}: its row in docs/packages.md says it is used instead of {before}, and {locks[package_wait.plain(name)].version} is locked. Nothing was written.")
    old = advisories(name, before)
    if not any(advisory in one for one in old):
        raise SystemExit(f"{advisory} is not listed by OSV for {name} {before}. Nothing was written.")
    if fault := worse(name, version, before, advisory, old):
        raise SystemExit(f"{fault} Nothing was written.")
    return old


def without(name: str, version: str, early: dict, releases: dict[Pair, Release], locks: dict[str, Locked], wait: int, here: datetime) -> set[str]:
    """The versions of this package that would be taken if this exception were not there and the short files did not name
    its version. When that cannot be found out, nothing is used early."""
    others = {key: why for key, why in early.items() if key != (package_wait.plain(name), version)}
    found = set()
    for source, _ in PAIRS:
        try:
            found |= {at for one, at in old_enough(ROOT / source, releases, {}, others, locks, wait, here, name) if package_wait.plain(one) == package_wait.plain(name)}
        except SystemExit as error:
            raise SystemExit(f"Is {name} {version} needed before its time, or would an older version do? That could not be found out: {error}") from error
    return found


def malicious(pairs) -> None:
    """Also what has been out long enough, or is locked already, may have been found to be malicious since."""
    for name, version in pairs:
        listed = advisories(name, version)
        if bad := sorted(number for one in listed for number in one if number.startswith("MAL-")):
            raise SystemExit(f"OSV lists {name} {version} as malicious ({', '.join(bad)}). Nothing was written. "
                             "If it is locked now, name another version in the requirements, or use --urgent for a newer one.")
        for one in listed:                                                # said and not a stop: whether it matters here is for a person to judge
            print(f"OSV lists {min(one, key=lambda number: (not number.startswith('GHSA-'), number))} for {name} {version}.")


def named(name: str, version: str, free: str = "") -> bool:
    """Is this very version written in one of the two short files? Then no older one can be taken in silence."""
    if free and package_wait.plain(name) == package_wait.plain(free):
        return False
    pins = "\n".join((ROOT / source).read_text(encoding="utf-8") for source, _ in PAIRS)
    return any(package_wait.plain(pin) == package_wait.plain(name) and at == version
               for pin, at in re.findall(r"^([A-Za-z0-9._-]+)(?:\[[^\]]*\])?==([^\s;#]+)", pins, flags=re.MULTILINE))


def lock(args: list[str], here: datetime) -> None:
    parser = argparse.ArgumentParser(description="Write the pinned, hashed lock files.")
    parser.add_argument("--urgent", nargs=2, action="append", default=[], metavar=("PACKAGE==VERSION", "ADVISORY"),
                        help="take this version of this package although it is new, for this security advisory")
    options = parser.parse_args(args)
    wait, book = package_wait.days(), ROOT / "docs" / "packages.md"
    if low := package_wait.warning(wait):
        print(low, file=sys.stderr)
    text, locks = book.read_text(encoding="utf-8"), read_locks()
    early, asked = package_wait.urgent(text), []
    for pin, advisory in options.urgent:
        name, _, version = pin.partition("==")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or not re.fullmatch(r"[0-9][^\s|*]*", version):
            raise package_wait.Invalid(f"--urgent: {pin} is not one version of one package, such as some-package==1.2.3.")
        key, advisory = package_wait.entry(name, version, advisory)
        if key not in early:
            if key[0] not in locks:
                raise SystemExit(f"--urgent: {name} is not locked yet, so there is nothing that {advisory} would fix. Nothing was written.")
            early[key] = package_wait.Urgent(advisory, locks[key[0]].version)
            asked.append(key)
        elif early[key].advisory != advisory:
            raise SystemExit(f"--urgent: {name} {version} stands in docs/packages.md for {early[key].advisory}, not for {advisory}. Nothing was written.")
    releases, held, chosen = {}, {}, {}
    for source, target in PAIRS:
        chosen[target] = (source, old_enough(ROOT / source, releases, held, early, locks, wait, here))
    taken = {package_wait.plain(name): (name, version) for _, pairs in chosen.values() for name, version in pairs}
    if differs := {pair for _, pairs in chosen.values() for pair in pairs if taken[package_wait.plain(pair[0])] != pair}:
        raise SystemExit(f"The two files would lock different versions: {shown(sorted(differs))}. Nothing was written.")
    for name, version in asked:
        pair = taken.get(name)
        if not pair or pair[1] != version:
            raise SystemExit(f"--urgent: {name} {version} would not be used; nothing was written.")
        if is_locked(*pair, locks) or releases[pair].until(wait) <= releases[pair].asked:
            raise SystemExit(f"--urgent: {name} {version} is locked already or old enough, and needs no exception; run without it. Nothing was written.")
        text = package_wait.with_row(text, name, version, early[name, version], releases[pair].asked.date())
    for (name, version), until in held.items():
        instead = taken.get(package_wait.plain(name))
        print(f"held back: {name} {version}, until {until:%Y-%m-%d %H:%M} UTC ({package_wait.NAME}={wait}). "
              + (f"Taken instead: {instead[1]}." if instead else "It is not needed without it."))
    hashes, waited = {}, wait
    for key, pair in taken.items():
        found, now_locked = releases[pair], is_locked(*pair, locks)
        old = {digest for digest, when in found.files.items() if when + timedelta(days=wait) <= found.asked}
        hashes[pair] = (locks[key].hashes | old) if now_locked else found.files.keys()
        if left := found.files.keys() - hashes[pair]:
            print(f"left out: {len(left)} newer file(s) of {shown([pair])}, which is locked, until {found.until(wait):%Y-%m-%d %H:%M} UTC.")
        age = (found.asked - max(found.files[digest] for digest in hashes[pair])).days
        if age >= wait:
            continue
        if (key, pair[1]) in early:
            if key not in locks:
                raise SystemExit(f"{shown([pair])}: the package is not locked yet, so there is nothing that its row in docs/packages.md would fix. Nothing was written.")
            why = early[key, pair[1]]
            listed = confirm(*pair, why, locks)
            if not now_locked:
                for other in sorted(without(*pair, early, releases, locks, wait, here)):
                    if not is_locked(pair[0], other, locks) and not worse(pair[0], other, why.instead_of, why.advisory, listed):
                        raise SystemExit(f"{shown([pair])} is not needed for {why.advisory}: {other} has been out long enough and is free of it. "
                                         "Run without --urgent and without its row in docs/packages.md, and name that version if the requirements name one. Nothing was written.")
            print(f"URGENT: {shown([pair])} is used before its waiting time is over, for {early[key, pair[1]].advisory}.")
        else:                       # locked with a lower number, or by hand: the header says how long it had really been out
            waited = min(waited, max(age, 0))
            print(f"kept: {shown([pair])} is locked, though it has been out for {max(age, 0)} days only.")
    malicious(taken.values())
    if asked:                       # before the lock files: a version without its row must never stand there
        book.write_text(text, encoding="utf-8")
    for target, (source, pairs) in chosen.items():
        lines = [f"# Generated by tools/lock.py from {source}. Do not edit by hand.",
                 f"# Install with: pip install --require-hashes -r {target}",
                 package_wait.HEADER.format(waited)]
        for pair in pairs:
            digests = sorted(hashes[pair])
            lines.append(f"{pair[0]}=={pair[1]} \\")
            lines.extend(f"    --hash=sha256:{h}" + (" \\" if i < len(digests) - 1 else "") for i, h in enumerate(digests))
        (ROOT / target).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{target}: {len(pairs)} packages")


def main(args: list[str], now: datetime) -> None:
    try:
        lock(args, now)
    except package_wait.Invalid as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main(sys.argv[1:], datetime.now(timezone.utc))
