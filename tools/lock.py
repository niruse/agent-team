"""Write the fully pinned, hashed lock files from the two short requirements files.

    python tools/lock.py            # rewrites requirements.lock and requirements-dev.lock
    python tools/lock.py --urgent some-package==1.2.3 GHSA-xxxx-xxxx-xxxx

Uses only pip and the standard library. pip resolves the complete set (direct and indirect
packages) for the top-level pins; the sha256 of every file of each resolved release is then taken
from the package index's JSON API, so the lock installs on any platform that has a matching file.
Builds install with `pip install --require-hashes -r requirements.lock`, which refuses anything
that is not listed here or whose hash differs.

A version that has not been out for PACKAGE_WAIT_DAYS is held back and an older one is taken (rule 9). Its age is
the age of its newest file on the index, because the lock accepts every file of the release. --urgent takes one
version sooner, for a security fix; it is printed, and written in docs/packages.md, where later runs find it.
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
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import package_wait  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INDEX = "https://pypi.org/pypi/{name}/{version}/json"
PAIRS = (("requirements.txt", "requirements.lock"), ("requirements-dev.txt", "requirements-dev.lock"))


def resolve(requirements: Path, held: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """(name, version) of everything pip would install for this file without the versions held back, sorted by name."""
    with tempfile.TemporaryDirectory() as tmp:
        report, without = Path(tmp) / "report.json", Path(tmp) / "held-back.txt"
        without.write_text("".join(f"{name}!={version}\n" for name, version in held), encoding="utf-8")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--dry-run", "--ignore-installed",
                        "--report", str(report), "-r", str(requirements), "-c", str(without)], check=True, cwd=ROOT)
        items = json.loads(report.read_text(encoding="utf-8"))["install"]
    found = {(i["metadata"]["name"], i["metadata"]["version"]) for i in items}
    return sorted(found, key=lambda pair: pair[0].lower())


def files(name: str, version: str) -> list[dict]:
    """The files of a release, as the index describes them, without the withdrawn ones."""
    with urllib.request.urlopen(INDEX.format(name=name, version=version), timeout=30) as response:
        found = [f for f in json.load(response)["urls"] if not f.get("yanked")]
    if not found:
        raise SystemExit(f"no files with hashes for {name}=={version}")
    return found


def published(found: list[dict]) -> datetime:
    return max(datetime.fromisoformat(f["upload_time_iso_8601"]) for f in found)


def old_enough(source: Path, releases: dict, held: dict, early: dict, wait: int, now: datetime) -> list[tuple[str, str]]:
    """What to lock for this file. A version that is too new goes into `held`, and pip is asked again without it."""
    while True:
        try:
            pairs = resolve(source, list(held))
        except subprocess.CalledProcessError as error:
            names = ", ".join(f"{name} {version}" for name, version in held) or "none"
            raise SystemExit(f"pip found no set of versions for {source.name}. Held back for being too new: {names}.") from error
        fresh = {}
        for pair in pairs:
            if pair not in releases:
                releases[pair] = files(*pair)
            until = published(releases[pair]) + timedelta(days=wait)
            if until > now and (package_wait.plain(pair[0]), pair[1]) not in early:
                fresh[pair] = until
        if not fresh:
            return pairs
        for (name, version), until in fresh.items():
            if named(name, version):
                raise SystemExit(f"{name}=={version} is named in the requirements and is too new until {until:%Y-%m-%d %H:%M} UTC ({package_wait.NAME}={wait}). "
                                 "Name an older version, or use --urgent for a security fix.")
        if held.keys() & fresh.keys():
            raise SystemExit(f"pip took a version that was held back: {', '.join(' '.join(pair) for pair in fresh)}. Nothing was written.")
        held |= fresh


def named(name: str, version: str) -> bool:
    """Is this very version written in one of the two short files? Then no older one can be taken in silence."""
    pins = "\n".join((ROOT / source).read_text(encoding="utf-8") for source, _ in PAIRS)
    return any(package_wait.plain(pin) == package_wait.plain(name) and at == version
               for pin, at in re.findall(r"^([A-Za-z0-9._-]+)(?:\[[^\]]*\])?==([^\s;#]+)", pins, flags=re.MULTILINE))


def lock(args: list[str], now: datetime) -> None:
    parser = argparse.ArgumentParser(description="Write the pinned, hashed lock files.")
    parser.add_argument("--urgent", nargs=2, action="append", default=[], metavar=("PACKAGE==VERSION", "ADVISORY"),
                        help="take this version of this package although it is new, for this security advisory")
    options = parser.parse_args(args)
    wait, book = package_wait.days(), ROOT / "docs" / "packages.md"
    text = book.read_text(encoding="utf-8")
    early, asked = package_wait.urgent(text), []
    for pin, advisory in options.urgent:
        name, _, version = pin.partition("==")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or not re.fullmatch(r"[0-9][^\s|*]*", version):
            raise package_wait.Invalid(f"--urgent: {pin} is not one version of one package, such as some-package==1.2.3.")
        key, advisory = package_wait.entry(name, version, advisory)
        if key not in early:
            asked.append((key, advisory))
        early[key] = advisory
    releases, held, locks = {}, {}, {}
    for source, target in PAIRS:
        locks[target] = (source, old_enough(ROOT / source, releases, held, early, wait, now))
    taken = {package_wait.plain(name): version for _, pairs in locks.values() for name, version in pairs}
    for (name, version), until in held.items():
        instead = taken.get(package_wait.plain(name))
        print(f"held back: {name} {version}, until {until:%Y-%m-%d %H:%M} UTC ({package_wait.NAME}={wait}). "
              + (f"Taken instead: {instead}." if instead else "It is not needed without it."))
    for (name, version), found in releases.items():
        key = (package_wait.plain(name), version)
        if key in early and taken.get(key[0]) == version and published(found) + timedelta(days=wait) > now:
            print(f"URGENT: {name} {version} is used before its waiting time is over, for {early[key]}.")
    for (name, version), advisory in asked:
        if taken.get(name) != version:
            raise SystemExit(f"--urgent: {name} {version} would not be used; nothing was written.")
        if published(releases[next(pair for pair in releases if (package_wait.plain(pair[0]), pair[1]) == (name, version))]) + timedelta(days=wait) <= now:
            raise SystemExit(f"--urgent: {name} {version} is old enough and needs no exception; run without it. Nothing was written.")
        text = package_wait.with_row(text, name, version, advisory, now.date())
    for target, (source, pairs) in locks.items():
        lines = [f"# Generated by tools/lock.py from {source}. Do not edit by hand.",
                 f"# Install with: pip install --require-hashes -r {target}"]
        for pair in pairs:
            hashes = sorted({f["digests"]["sha256"] for f in releases[pair]})
            lines.append(f"{pair[0]}=={pair[1]} \\")
            lines.extend(f"    --hash=sha256:{h}" + (" \\" if i < len(hashes) - 1 else "") for i, h in enumerate(hashes))
        (ROOT / target).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{target}: {len(pairs)} packages")
    if asked:
        book.write_text(text, encoding="utf-8")


def main(args: list[str], now: datetime) -> None:
    try:
        lock(args, now)
    except package_wait.Invalid as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main(sys.argv[1:], datetime.now(timezone.utc))
