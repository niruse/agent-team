"""A clear view of the office (docs/office-spec.md, section 22): the frame the server prints, and the rule by itself, run in
Node without a browser. What it comes to on a real page is in test_clear_view_browser.py."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from app import strings
from app.config import Settings
from tests.test_app import make_client
from tests.test_page import Page

STATIC = Path(__file__).parent.parent / "app" / "static"
RULE = STATIC / "clear-view.js"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="needs node")


def office(lang="en", **settings) -> str:
    return make_client(Settings(**settings)).get(f"/office?lang={lang}").text


# ---- the frame ----

@pytest.mark.parametrize("lang", sorted(strings.STRINGS))
@pytest.mark.parametrize("new", [False, True], ids=["today", "new"])
def test_everything_but_five_things_stands_in_the_menu(lang, new):
    html = office(lang, feature_new_look=new)
    menu, s = re.search(r'<dialog id="menu".*?</dialog>', html, flags=re.S)[0], lambda key: strings.t(key, lang)
    picture = re.search(r'<div class="huds">.*?</main>', html, flags=re.S)[0]
    assert re.findall(r'<(?:button|a)\b[^>]*?(?:id="([^"]+)"|class="[^"]*(to-list)")', picture.split('<div id="stage">')[0]) == [("a11y-open", ""), ("", "to-list"), ("menu-open", ""), ("alert", ""), ("quick", "")]
    # in the order of Tab: the row, the scene, and then what lies in the lower corners
    assert picture.index('id="quick"') < picture.index('id="scene"') < picture.index('id="stick"') < picture.index('id="view-buttons"')
    for one in ('id="view-toggle"', 'id="ceo-go"', 'id="everyone"', 'id="nav-list"', 'name="move" value="stick"', 'name="move" value="tap" checked', 'id="drag-invert"', 'class="lang"', 'id="menu-a11y"', 'id="banners"'):
        assert menu.count(one) == html.count(one) == 1, one
    heads = re.findall(r"<h3[^>]*>([^<]+)</h3>", menu)
    assert heads == [s(key) for key in ("menu_notices", "menu_view", "move_setting", "lang_label")]
    for gone in ("move-ask", "move-open", 'id="settings"', "<details", 'class="pad"><span'):
        assert gone not in html, gone
    ids = [e["attrs"]["id"] for e in Page(html).elements if e["attrs"].get("id")]
    assert len(ids) == len(set(ids))
    assert f'aria-label="{s("menu")}"' in picture and f'aria-label="{s("office_view_walk")}"' in picture


@pytest.mark.parametrize("flag, gone", [("feature_lang_switch", "menu-g-lang"), ("feature_a11y_menu", "menu-a11y"), ("feature_view_buttons", "view-buttons")])
def test_a_feature_that_is_off_takes_its_part_away(flag, gone):
    assert gone in office() and gone not in office(**{flag: False})


def test_switched_off_the_rows_are_back_and_nothing_of_the_menu_is_loaded():
    html = office(feature_clear_view=False)
    for back in ('id="move-open"', 'id="move-ask"', 'id="settings"', '<details id="notices"'):
        assert back in html, back
    for gone in ("clear-view", 'id="menu"', 'id="menu-open"', 'id="quick"'):
        assert gone not in html, gone


def test_the_numbers_of_the_rule_are_in_one_place():
    office_js, css = ((STATIC / name).read_text(encoding="utf-8") for name in ("office.js", "clear-view.css"))
    assert "BUDGET" not in office_js and not re.search(r"0\.(12|16)\b", css)
    assert re.search(r"BUDGET = \{ low: 0\.12, narrow: 0\.16, wide: 0\.10 \}", RULE.read_text(encoding="utf-8"))
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    assert not re.search(r"\b(left|right)\b|url\(|@import", css) and css.count("{") == css.count("}")


# ---- the rule ----

# The controls as they stand on the page, worked out: 8 px from the edges and from one another; words take more room.
LAYOUT = """
const rule = globalThis.officeClear, box = (name, left, top, width, height) => ({ name, left, top, right: left + width, bottom: top + height });
const ask = ([W, H, how, text, wish, alert]) => {
  const b = text >= 150 ? 56 : 44, word = (letters) => 62 + letters * 8 * text / 100, seen = [];
  const at = (step) => {
    seen.push(step);
    const out = [box('a11y', 8, 8, b, b), box('menu', 16 + b, 8, step ? b : word(4), b)], quick = step ? b : word(15), stick = rule.stickAt(step, wish);
    if (step < 5) { out.push(box('quick', W - 8 - quick, 8, quick, b)); }
    if (step < 6 && how === 'stick') { out.push(box('walk', 8, H - 8 - stick, stick, stick), box('look', W - 8 - stick, H - 8 - stick, stick, stick)); }
    if (step < 6 && how === 'tap') { for (let i = 0; i < 6; i++) { const cols = step < 2 ? 3 : 2, rows = 6 / cols; out.push(box('view-' + i, W - 8 - cols * 48 + 4 + 48 * (i % cols), H - 8 - rows * 48 + 4 + 48 * Math.floor(i / cols), 44, 44)); } }
    return out;
  };
  const answer = () => rule.choose(W, H, at, (step) => (alert ? box('alert', 24 + b + (step ? b : word(4)), 8, step ? b : 120, b) : null));
  const one = answer(), two = answer();
  return { ...one, stick: rule.stickAt(one.step, wish), again: JSON.stringify(one) === JSON.stringify(two), kind: rule.kind(W, H), seen };
};
"""


def node(code: str):
    script = f"(0, eval)(require('fs').readFileSync({json.dumps(str(RULE))}, 'utf8')); {code}"
    done = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr[-1500:]
    return json.loads(done.stdout)


def ask(*cases):
    return node(LAYOUT + f"console.log(JSON.stringify({json.dumps(cases)}.map(ask)));")


# The table of section 22.6: the window; joysticks, their share in percent, where the alert is; tapping; joysticks with the text at 200%.
TABLE = [
    ((852, 295), 104, 11, "box", 96), ((750, 295), 96, 11, "box", 88), ((667, 331), 96, 11, "box", 88), ((844, 390), 124, 11, "box", 104), ((568, 320), 88, 12, "menu", 88),
    ((320, 568), 104, 15, "menu", 96), ((390, 664), 124, 14, "box", 124), ((390, 844), 124, 11, "box", 124), ((768, 1024), 124, 6, "box", 124), ((1280, 800), 124, 4, "box", 124), ((1280, 295), 124, 10, "box", 124),
]


@needs_node
def test_the_rule_comes_to_the_table_of_the_spec():
    for (window, stick, percent, alert, large) in TABLE:
        plain, told, tap, big = ask([*window, "stick", 100, 124, False], [*window, "stick", 100, 124, True], [*window, "tap", 100, 124, False], [*window, "stick", 200, 124, False])
        assert (plain["stick"], round(plain["share"] * 100), told["alert"], big["stick"]) == (stick, pytest.approx(percent, abs=1), alert, large), window
        assert plain["step"] == told["step"], "an alert makes nothing smaller"
        assert all(one["share"] <= one["budget"] and one["again"] and one["step"] < 6 for one in (plain, told, tap, big)), window
        assert (plain["step"] == 0) is (window[0] >= 600 and window[1] >= 460)
    assert ask([568, 320, "stick", 200, 124, False])[0]["step"] == 5                  # the quick button goes into the menu
    assert [one["step"] for one in ask([320, 200, "stick", 100, 124, False], [320, 200, "tap", 100, 124, False])] == [6, 6]       # 400% zoom: tapping and keys


@needs_node
def test_it_goes_down_the_steps_one_by_one_and_stops_at_the_first_that_fits():
    one = ask([750, 295, "stick", 100, 124, False])[0]
    assert one["seen"] == [1, 2, 3] * 2 and one["step"] == 3


@needs_node
def test_a_small_wish_is_never_made_larger_and_no_joystick_is_under_88():
    found = ask(*[[w, h, "stick", 100, wish, False] for w, h in ((852, 295), (390, 844), (568, 320)) for wish in (96, 124, 144)])
    assert all(88 <= one["stick"] <= 144 and one["share"] <= one["budget"] for one in found)
    assert [one["stick"] for one in found[:6]] == [96, 104, 104, 96, 124, 144]


@needs_node
def test_what_is_covered_twice_counts_once_and_what_is_outside_does_not_count():
    code = "const s = globalThis.officeClear.share, b = (left, top, right, bottom) => ({ left, top, right, bottom }); console.log(JSON.stringify([s([], 10, 10), s([b(0, 0, 5, 10)], 10, 10), s([b(0, 0, 5, 10), b(0, 0, 5, 10)], 10, 10), s([b(0, 0, 6, 6), b(4, 4, 10, 10)], 10, 10), s([b(-5, -5, 5, 5)], 10, 10), s([b(0, 0, 2, 2), b(0, 8, 2, 10), b(1, 1, 3, 9)], 10, 10)]));"
    assert node(code) == pytest.approx([0, 0.5, 0.5, 0.68, 0.25, 0.22])


@needs_node
def test_a_control_in_the_middle_does_not_fit_however_small_it_is():
    code = """const r = globalThis.officeClear, at = (left, top, name = 'x') => () => [{ name, left, top, right: left + 10, bottom: top + 10 }], none = () => null;
      console.log(JSON.stringify([r.choose(800, 300, at(400, 200), none).step, r.choose(800, 300, at(400, 20), none).step, r.choose(800, 300, at(100, 200), none).step, r.choose(400, 800, at(10, 400), none).step, r.choose(400, 800, at(10, 700), none).step, r.choose(800, 300, at(400, 200, 'menu'), none).step]));"""
    assert node(code) == [6, 1, 1, 6, 1, 1]
