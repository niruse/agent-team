"""The two languages in real browsers, Chromium and WebKit (rules 12, 14 and 15; T-018)."""
import json
import os
import re
import subprocess

import pytest

from app import strings
from app.sources import DemoSource
from app.store import BoardStore
from app.main import create_app
from tests.conftest import live_settings
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT, PLAYWRIGHT_VERSION, ROOT, USABLE, Server

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")
HEBREW, LATIN = re.compile("[\u0590-\u05ff]"), re.compile(r"[A-Za-z]{2,}")
LANGS, PHONE, DESKTOP = ("en", "he"), "390x844", "1280x800"
OTHER = {"en": "he", "he": "en"}


class Site(Server):
    """The service as a visitor meets it: English by default, the built-in sample board."""

    def __init__(self, **settings):
        super().__init__(**{"default_lang": "en", **settings})
        config = live_settings(**{"default_lang": "en", "cache_seconds": 5, "rate_per_minute": 6000, **settings})
        self.app = create_app(config, BoardStore(config, source=DemoSource()))

    def visit(self, steps, viewport=PHONE, touch=False, scheme="light"):
        env = {**os.environ, "PLAYWRIGHT_PATH": PLAYWRIGHT, "VIEWPORT": viewport, "SCHEME": scheme, "TOUCH": "1" if touch else "0"}
        done = subprocess.run(["node", str(ROOT / "tests" / "browser" / "lang.js"), f"http://127.0.0.1:{self.port}", json.dumps(steps)],
                              capture_output=True, text=True, timeout=240, env=env)
        assert done.returncode == 0, done.stderr[-2500:]
        return json.loads(done.stdout.strip().splitlines()[-1])


def option(lang):
    return f'.lang__option[lang="{lang}"]'


def all_in(lang, snap):
    """Everything a person reads on the page, the canvas included, is in this one language."""
    assert (snap["lang"], snap["dir"], snap["direction"]) == (lang, strings.DIRECTION[lang], strings.DIRECTION[lang])
    for word in snap["words"] + snap["canvasWords"] + [snap["title"]]:
        if lang == "en":
            assert not HEBREW.search(word), word
        else:
            assert set(LATIN.findall(word)) <= {"Enter", "Shift", "Alt"}, word


@pytest.mark.parametrize("viewport", [PHONE, DESKTOP])
@pytest.mark.parametrize("path", ["/", "/office", "/no-such-page"])
@pytest.mark.parametrize("lang", LANGS)
def test_each_page_is_all_in_one_language_also_after_a_refresh(lang, path, viewport):
    # In the office the switch stands in the menu: the menu is opened, and all it says is read as well.
    open_menu = [{"reach": option(lang), "snap": "menu"}] if path == "/office" else []
    poll = [] if path == "/no-such-page" else [{"poll": True, "snap": "refreshed"}]
    with Site() as site:
        result = site.visit([{"goto": f"{path}?lang={lang}", "snap": "first"}, *open_menu, *poll], viewport=viewport)
    if open_menu:
        assert all_in(lang, result["snaps"].pop("first")) is None and strings.t("menu_view", lang) in result["snaps"]["menu"]["words"]
    for snap in result["snaps"].values():
        all_in(lang, snap)
        assert snap["overflow"] <= 0 and len(snap["words"]) >= 2
        assert [(o["text"], o["current"]) for o in snap["options"]] == [("English", "true" if lang == "en" else None), ("עברית", "true" if lang == "he" else None)]
        for o in snap["options"]:                                       # on the screen, not covered, large enough for a finger
            assert o["visible"] and o["onTop"] and o["box"]["left"] >= 0 and o["box"]["right"] <= snap["width"]
            assert o["box"]["bottom"] - o["box"]["top"] >= 44 and o["box"]["right"] - o["box"]["left"] >= 44
        assert not [b for b in snap["buttons"] if b["cut"] or b["box"]["left"] < 0 or b["box"]["right"] > snap["width"]]
    assert set(result["polls"]) <= {f"?lang={lang}"} and result["console"] == []


@pytest.mark.parametrize("path", ["/", "/office", "/no-such-page"])
@pytest.mark.parametrize("how, viewport", [("mouse", DESKTOP), ("touch", PHONE), ("keyboard", DESKTOP)])
def test_the_switch_works_by_mouse_touch_and_keyboard_and_is_remembered(how, viewport, path):
    def press(lang):
        return {"keyboard": lang} if how == "keyboard" else {how: option(lang)}
    with Site() as site:
        result = site.visit([{"goto": path, "snap": "first"}, {**press("he"), "snap": "hebrew"}, {"reload": True, "snap": "reloaded"},
                             {"goto": "/", "snap": "list"}, {"goto": "/office", "snap": "office"}, {"goto": "/?lang=en", "snap": "address"},
                             {**press("en"), "snap": "english"}, {"reload": True, "snap": "english_reloaded"}], viewport=viewport, touch=how == "touch")
    s = result["snaps"]
    back = path if path != "/no-such-page" else "/"
    all_in("en", s["first"])                                            # English first, though this browser prefers Hebrew
    for name in ("hebrew", "reloaded", "list", "office", "address"):    # the choice holds everywhere, over a reload and over ?lang=
        all_in("he", s[name])
    assert s["hebrew"]["path"] == back                                  # back on the page it was pressed on, with a clean address
    all_in("en", s["english"]); all_in("en", s["english_reloaded"])
    assert result["cookies"] == [{"name": "board-lang", "value": "en", "httpOnly": True}]       # the only thing kept about it
    if how == "keyboard":
        assert s["he-focused"]["focus"]["outline"] == "solid"           # and one sees where the focus is
    assert result["console"] == []


@pytest.mark.parametrize("path", ["/", "/office", "/no-such-page"])
@pytest.mark.parametrize("viewport", [PHONE, "320x640", DESKTOP])
@pytest.mark.parametrize("lang", LANGS)
def test_text_at_200_percent_never_scrolls_sideways(lang, viewport, path):
    with Site() as site:
        large = site.visit([{"goto": f"{path}?lang={lang}"}, {"fontSize": "200%", "snap": "large"}], viewport=viewport)["snaps"]["large"]
    assert large["overflow"] <= 0
    for o in large["options"]:
        assert o["box"]["left"] >= -0.5 and o["box"]["right"] <= large["width"] + 0.5


def test_the_layout_is_mirrored_with_the_language():
    snaps = {}
    for lang in LANGS:
        with Site() as site:
            snaps[lang] = site.visit([{"goto": f"/?lang={lang}", "snap": "list"}, {"goto": f"/office?lang={lang}"},
                                      {"mouse": "#ceo-go", "wait": 900, "snap": "ceo"}], viewport=DESKTOP)["snaps"]
    en, he = snaps["en"], snaps["he"]
    assert en["list"]["first"]["left"] < 200 and he["list"]["first"]["right"] > 1080                    # a line starts on its side
    assert en["ceo"]["sheet"]["right"] == 1280 and en["ceo"]["sheet"]["left"] == 900                    # the side column at the end of the line
    assert he["ceo"]["sheet"]["left"] == 0 and he["ceo"]["sheet"]["right"] == 380
    for name in ("west", "east", "tile"):                                                              # and the wall is seen as its mirror image
        assert abs(en["ceo"]["wall"][name]["x"] - he["ceo"]["wall"][name]["x"]) < 1.5
    assert abs(en["ceo"]["visitor"]["x"] - (8 - he["ceo"]["visitor"]["x"])) < 0.01 and en["ceo"]["visitor"]["inCeoRoom"]


@pytest.mark.parametrize("lang", LANGS)
def test_the_joysticks_keep_their_sides_and_carry_their_words(lang):
    with Site() as site:
        snap = site.visit([{"goto": f"/office?lang={lang}"}, {"touch": "#view-toggle", "wait": 800},
                           {"touch": '#menu input[name="move"][value="stick"]'}, {"touch": "#menu [data-close]", "snap": "sticks"}], touch=True)["snaps"]["sticks"]
    walk, look = snap["pads"]
    assert walk["right"] <= 170 and look["left"] >= 220
    at = [snap["words"].index(strings.t(key, lang)) for key in ("stick_walk", "stick_look")]       # (read aloud; nothing is written on the picture: section 22.4)
    assert at[0] < at[1]
    all_in(lang, snap)


def test_with_the_feature_off_there_is_no_switch_and_only_the_default_language():
    with Site(feature_lang_switch=False, default_lang="he") as site:
        result = site.visit([{"goto": "/?lang=en", "snap": "list"}, {"goto": "/office?lang=en", "snap": "office"}, {"goto": "/lang?to=en", "snap": "refused"}])
    for snap in result["snaps"].values():
        assert snap["options"] == []
        all_in("he", snap)
    assert result["cookies"] == []


def test_the_sign_in_page_can_be_read_in_both_languages():
    with Site(view_token="a-long-made-up-token-for-the-tests-only-1234") as site:
        result = site.visit([{"goto": "/office", "snap": "en"}, {"touch": option("he"), "snap": "he"}], touch=True)
    for lang, snap in result["snaps"].items():
        all_in(lang, snap)
        assert strings.t("error_unauthorized", lang) in snap["words"]
