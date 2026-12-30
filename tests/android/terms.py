"""Before anything of the Android SDK is downloaded: did the operator accept these terms, and are they still the same?

    python tests/android/terms.py        # exit code 0: yes. Otherwise it says why not, and nothing may be downloaded

It accepts nothing itself. It reads Google's public index and the page of the terms; neither is a part of the SDK.
"""
from __future__ import annotations

import hashlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ElementTree
from datetime import date
from pathlib import Path

FILES = "https://dl.google.com/android/repository/"
PAGE = "https://developer.android.com/studio/terms"


def machine(text: str | None = None) -> dict[str, str]:
    text = (Path(__file__).parent / "machine.env").read_text(encoding="utf-8") if text is None else text
    return dict(re.findall(r"^([A-Z0-9_]+)=(\S*)$", text, flags=re.MULTILINE))


def fetch(address: str) -> str:
    with urllib.request.urlopen(address, timeout=60) as answer:
        if not answer.geturl().startswith("https://"):
            raise ValueError(f"{address} was sent on to an address without https")
        return answer.read().decode("utf-8")


def index_of(file: str) -> str:
    """The index that lists a file: the general one, or the one of its kind of system image."""
    return FILES + (file.rsplit("/", 1)[0] + "/sys-img2-3.xml" if "/" in file else "repository2-3.xml")


def problems(said: dict[str, str], today: date) -> list[str]:
    try:
        accepted = date.fromisoformat(said["ACCEPTED"])
    except ValueError:
        return ["the operator has not accepted the terms of the Android SDK (ACCEPTED in tests/android/machine.env)"]
    terms = date.fromisoformat(said["TERMS_DATE"])
    if not terms <= accepted <= today:
        return [f"ACCEPTED ({accepted}) is before the terms themselves ({terms}), or in the future"]
    found = []
    if f"{terms:%B} {terms.day}, {terms.year}" not in fetch(PAGE):
        found.append(f"the terms on Google's page are no longer those of {terms}: ask the operator again")
    for kind in ("EMULATOR", "IMAGE"):
        file, tree = said[f"{kind}_FILE"], ElementTree.fromstring(fetch(index_of(said[f"{kind}_FILE"])))
        texts = [one.text or "" for one in tree.iter("license") if one.get("id") == said["LICENCE"]]
        if [hashlib.sha1(text.encode()).hexdigest() for text in texts] != [said["TERMS_SHA1"]]:
            found.append(f"the terms that come with {file} have changed: ask the operator again")
        for package in tree.iter("remotePackage"):          # an older file is no longer listed; then our own checksum is what counts
            for archive in package.iter("archive"):
                if (archive.findtext(".//url") or "") == file.rsplit("/", 1)[-1]:
                    licence, checksum = package.find("uses-license").get("ref"), archive.findtext(".//checksum")
                    if licence != said["LICENCE"]:
                        found.append(f"{file} is under another licence ({licence}): ask the operator")
                    if checksum != said[f"{kind}_SHA1"]:
                        found.append(f"{file}: Google's index has another checksum")
                    if archive.findtext(".//size") != said[f"{kind}_SIZE"]:
                        found.append(f"{file}: Google's index has another size")
                    if package.find("channelRef").get("ref") != "channel-0":
                        found.append(f"{file} is not a stable release")
    return found


def main() -> int:
    try:
        found = problems(machine(), date.today())
    except (OSError, ValueError, KeyError, AttributeError, ElementTree.ParseError) as error:
        found = [f"the terms could not be checked ({type(error).__name__}: {error})"]
    print(*(f"Android checks: {one}" for one in found) if found else ["Android checks: the terms are the ones that were accepted"], sep="\n", file=sys.stderr if found else sys.stdout)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
