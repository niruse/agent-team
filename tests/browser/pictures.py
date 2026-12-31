"""Takes the pictures to look at first, of the office with one menu (docs/office-spec.md, sections 21 and 22).

    .venv/bin/python -m tests.browser.pictures <folder> [--new-look] [--engine webkit]
    .venv/bin/python -m tests.browser.pictures <folder> --documents      the pictures of docs/screens, by their names there

Needs node and Playwright, as the browser tests do. Made-up people only. It checks nothing: it is for the eye.
"""
import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

from app import sources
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


def documents(folder: Path, language: str) -> None:
    """The pictures of docs/screens that show the office and the list page: the demo board in the new look, as a visitor of the demo sees it."""
    office_tests.SPOKEN["lang"], office_tests.LOOK["new"] = language, True
    shut = {"probe": "(() => { localStorage.setItem('office-display', JSON.stringify({ beside: false })); })()"}
    start = [{"goto": "/office"}, shut, {"goto": "/office"}, {"wait": 800}]
    for size, window in (("phone", "390x844"), ("desktop", "1280x800")):
        for scheme in ("light", "dark"):
            shot = lambda what: str(folder / f"lang-{what}-{language}-{size}-{scheme}.png")
            take = [{"wait": 1200, "shot": shot("office")}, {"click": "#quick", "wait": 1800, "shot": shot("eye")}]
            if scheme == "light":
                take += [{"click": "#ceo-go", "wait": 2500, "shot": shot("ceo")}, {"goto": "/office#a-backend-developer", "wait": 2500, "shot": shot("card")}]
            else:
                take[0].pop("shot")
            take += [{"goto": "/", "wait": 1200, "shot": shot("list")}]
            with office_tests.Office(**sources.demo_files(datetime.now(timezone.utc), language)) as office:
                office.source.mode = "demo"
                result = office.run(start + take, viewport=window, SCHEME=scheme, TOUCH=str(int(size == "phone")))
                if (size, scheme) == ("phone", "light"):
                    menu = [{"click": "#a11y-open", "wait": 1200, "shot": str(folder / f"a11y-menu-{language}-phone.png")}]
                    result["console"] += office.run(start + menu, viewport=window, TOUCH="1")["console"]
            print(language, size, scheme, "; ".join(office_tests.clean(result)) or "no error on the page", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--new-look", action="store_true")
    parser.add_argument("--engine", choices=("chromium", "webkit"), default="chromium")
    parser.add_argument("--language", nargs="+", choices=("en", "he"), default=["en", "he"])
    parser.add_argument("--documents", action="store_true")
    parser.add_argument("--only", nargs="+", choices=[one[0] for one in SCREENS])
    options = parser.parse_args()
    folder = options.folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    office_tests.CLEAR["on"], office_tests.LOOK["new"] = True, options.new_look
    os.environ["ENGINE"] = options.engine
    for language in options.language:
        if options.documents:
            documents(folder, language)
            continue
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
