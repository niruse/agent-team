"""Takes the pictures to look at first, of the office with one menu (docs/office-spec.md, sections 21 and 22).

    .venv/bin/python -m tests.browser.pictures <folder> [--new-look] [--engine webkit]

Needs node and Playwright, as the browser tests do. Made-up people only. It checks nothing: it is for the eye.
"""
import argparse
import os
from pathlib import Path

from tests import test_office_browser as office_tests
from tests.test_axe_browser import keep
from tests.test_clear_view_browser import BY_STICK

# name, window, text size, joysticks
SCREENS = [("sideways", "852x295", 100, True), ("upright", "390x664", 100, False), ("small-text-200", "320x568", 200, False), ("wide", "1280x800", 100, False), ("wide-menu", "1280x800", 100, False)]


def steps(folder: Path, name: str, text: int, sticks: bool) -> list:
    shot = lambda what: str(folder / f"{name}-{what}.png")
    shut = {"probe": "(() => { localStorage.setItem('office-display', JSON.stringify({ beside: %s })); })()" % str(name.startswith("wide-menu")).lower()}
    return [{"goto": "/office"}, keep('{"text": %d}' % text), shut, *(BY_STICK if sticks else [{"goto": "/office"}]), {"wait": 800, "shot": shot("1-above")},
            {"click": "#quick", "wait": 1500, "shot": shot("2-eye-level")}, {"click": "#menu-open", "wait": 1200, "shot": shot("3-menu")}, {"press": "Escape", "wait": 400},
            {"probe": "(() => { location.hash = '#a-backend-developer'; })()", "wait": 2000, "shot": shot("4-card")}, {"press": "Escape", "wait": 600, "shot": shot("5-at-a-desk")}]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--new-look", action="store_true")
    parser.add_argument("--engine", choices=("chromium", "webkit"), default="chromium")
    parser.add_argument("--language", nargs="+", choices=("en", "he"), default=["en", "he"])
    parser.add_argument("--only", nargs="+", choices=[one[0] for one in SCREENS])
    options = parser.parse_args()
    folder = options.folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    office_tests.CLEAR["on"], office_tests.LOOK["new"] = True, options.new_look
    os.environ["ENGINE"] = options.engine
    for language in options.language:
        for name, window, text, sticks in SCREENS:
            if options.only and name not in options.only:
                continue
            office_tests.SPOKEN["lang"], wide = language, name.startswith("wide")
            named = f"{name}-{language}-{'new' if options.new_look else 'today'}"
            with office_tests.Office(**office_tests.whole_team()) as office:
                result = office.run(steps(folder, named, text, sticks), viewport=window, TOUCH="0" if wide else "1", DPR="" if wide else "2")
            print(named, "; ".join(office_tests.clean(result)) or "no error on the page", flush=True)


if __name__ == "__main__":
    main()
