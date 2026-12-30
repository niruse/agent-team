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
    assert heads == [s(key) for key in ("menu_view", "move_setting", "names", "menu_look", "lang_label")]
    for gone in ("move-ask", "move-open", 'id="settings"', "<details", 'class="pad"><span'):
        assert gone not in html, gone
    ids = [e["attrs"]["id"] for e in Page(html).elements if e["attrs"].get("id")]
    assert len(ids) == len(set(ids))
    assert f'aria-label="{s("menu")}"' in picture and f'aria-label="{s("office_view_walk")}"' in picture


@pytest.mark.parametrize("lang", sorted(strings.STRINGS))
def test_every_setting_has_its_values_and_starts_with_the_first(lang):
    html = office(lang)
    found = {}
    for name, value, checked, text in re.findall(r'<input type="radio" name="(\w+)" value="(\w+)"( checked)?>([^<]+)</label>', re.search(r'<dialog id="menu".*?</dialog>', html, flags=re.S)[0]):
        found.setdefault(name, []).append((value, bool(checked), text))
    s = lambda key: strings.t(key, lang)
    assert {name: [value for value, *_ in values] for name, values in found.items()} == {"move": ["stick", "tap"], "hand": ["right", "left"], "size": ["small", "medium", "large"], "strength": ["outline", "half", "full"], "names": ["auto", "all", "few", "trouble"]}
    assert {name: [value for value, checked, _ in values if checked] for name, values in found.items()} == {"move": ["tap"], "hand": ["right"], "size": ["medium"], "strength": ["outline"], "names": ["auto"]}
    assert [text for *_, text in found["names"]] == [s(f"names_{one}") for one in ("auto", "all", "few", "trouble")] and [text for *_, text in found["size"]] == [s(f"size_{one}") for one in ("small", "medium", "large")]
    hint = re.search(r'<p class="hint" id="walk-hint" hidden>([^<]+)</p>', html)
    assert hint[1] == s("walk_hint").replace("'", "&#39;") and html.count('id="hide-all"') == html.count('id="display-reset"') == html.count(" data-fold ") == 1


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
    css = css.replace('[data-hand="left"]', "")                                # the visitor's own left hand
    assert not re.search(r"\b(left|right)\b|url\(|@import", css) and css.count("{") == css.count("}")


# ---- what a visitor sets ----

@needs_node
def test_only_known_values_are_taken_from_what_was_kept():
    first = {"hand": "right", "size": "medium", "strength": "outline", "names": "auto", "beside": True, "walked": False, "quick": False, "place": {}}
    kept = [None, 7, "text", [], {}, {"hand": "both", "size": 144, "strength": None, "names": "<b>", "beside": "no", "walked": 1, "quick": "yes", "place": [1], "other": 1}, {"hand": "left", "size": "large", "strength": "full", "names": "few", "beside": False, "walked": True, "quick": True, "place": {"upright": {"look": [1, 0.25]}}}]
    *odd, good = node(f"console.log(JSON.stringify({json.dumps(kept)}.map(globalThis.officeClear.clean)));")
    assert odd == [first] * 6 and good == {"hand": "left", "size": "large", "strength": "full", "names": "few", "beside": False, "walked": True, "quick": True, "place": {"upright": {"look": [1, 0.25]}}}


@needs_node
def test_how_many_names_and_signs_there_are_for_each_setting():
    code = """const r = globalThis.officeClear.room, brief = (m) => [m.names, m.signs, m.space, m.others].map((v) => (v === Infinity ? 'all' : v));
      console.log(JSON.stringify([['low', false, 'auto'], ['low', true, 'auto'], ['narrow', false, 'auto'], ['wide', true, 'auto'], ['low', false, 'few'], ['wide', true, 'few'], ['low', false, 'all'], ['low', false, 'trouble']].map((one) => brief(r(...one, 36)))));"""
    assert node(code) == [[4, 2, 0.1, True], [8, "all", "all", True], [6, 4, 0.1, True], ["all", "all", "all", True], [2, 1, 0.1, True], [18, "all", "all", True], ["all", "all", "all", True], [4, 2, 0.1, False]]


@needs_node
def test_the_settings_of_the_page_are_those_of_the_rule():
    sets, sizes, fill = node("const r = globalThis.officeClear; console.log(JSON.stringify([r.clean({}), r.SIZES, r.FILL]));")
    assert sizes == {"small": 96, "medium": 124, "large": 144} and fill == {"outline": 0, "half": 0.5, "full": 1}
    chosen = dict(re.findall(r'name="(hand|size|strength|names)" value="(\w+)" checked', office()))
    assert chosen == {name: sets[name] for name in chosen} and len(chosen) == 4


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


# ---- a joystick the visitor moves (22.4) ----

@needs_node
@pytest.mark.parametrize("bad", ['7', '{"upright": 3}', '{"upright": {"walk": [0.5]}}', '{"upright": {"walk": [2, 0]}}', '{"upright": {"walk": ["0", 0]}}', '{"flat": {"walk": [0, 0]}}', '{"upright": {"other": [0, 0]}}'])
def test_a_kept_place_counts_only_when_it_is_one(bad):
    assert node(f"console.log(JSON.stringify(globalThis.officeClear.clean({{ place: {bad} }}).place));") == {}


@needs_node
def test_the_nearest_free_place_is_free_inside_and_the_nearest():
    """Against a slow search over every whole pixel, in many windows made by chance (always the same ones)."""
    found = node("""const { nearest, PLACE } = globalThis.officeClear; let seed = 7; const any = (n) => { seed = (seed * 16807) % 2147483647; return seed % n; };
      const out = { bad: 0, none: 0, tried: 0 };
      for (let round = 0; round < 60; round++) {
        const room = { left: 8, right: 160 + any(200), top: 8, bottom: 160 + any(200) }, size = 40 + any(50), taken = Array.from({ length: 1 + any(3) }, () => { const left = any(300), top = any(300); return { left, top, right: left + 30 + any(90), bottom: top + 30 + any(90) }; });
        const x = any(400) - 20, y = any(400) - 20, at = nearest(x, y, size, room, taken); let best = Infinity;
        const free = (l, t) => l >= room.left && t >= room.top && l + size <= room.right && t + size <= room.bottom && !taken.some((b) => l < b.right + PLACE.gap && l + size > b.left - PLACE.gap && t < b.bottom + PLACE.gap && t + size > b.top - PLACE.gap);
        for (let l = 8; l < 360; l++) { for (let t = 8; t < 360; t++) { if (free(l, t)) { best = Math.min(best, Math.hypot(l - x, t - y)); } } }
        out.tried += 1; if (!at) { out.none += 1; if (best < Infinity) { out.bad += 1; } continue; }
        if (!free(at.left, at.top) || Math.abs(Math.hypot(at.left - x, at.top - y) - best) > 1) { out.bad += 1; }
      }
      console.log(JSON.stringify(out));""")
    assert found["bad"] == 0 and found["tried"] == 60 and found["none"] < 30


# ---- the browser runners' one exception ----

@needs_node
@pytest.mark.parametrize("text, leaving, left_out", [
    ("/127.0.0.1:44485/api/board?lang=he due to access control checks.", True, True),            # as WebKit said it in a run on GitHub
    ("Fetch API cannot load http://127.0.0.1:44485/api/board?lang=en due to access control checks.", True, True),
    ("/127.0.0.1:44485/api/board?lang=he due to access control checks.", False, False),          # nobody is leaving: a finding
    ("/127.0.0.1:44486/api/board?lang=he due to access control checks.", True, False),           # another address
    ("/127.0.0.1:44485/static/office.js due to access control checks.", True, False), ("/127.0.0.1:44485/api/board?lang=he due to something else.", True, False),
    ("TypeError: undefined is not an object", True, False)])
def test_only_a_board_request_cut_off_by_leaving_the_page_is_no_finding(text, leaving, left_out):
    runner = Path(__file__).parent / "browser" / "leaving.js"
    ran = subprocess.run(["node", "-e", f"console.log(require({json.dumps(str(runner))}).cutOff({json.dumps(text)}, 'http://127.0.0.1:44485', {json.dumps(leaving)}))"], capture_output=True, text=True, timeout=30, check=True)
    assert ran.stdout.strip() == json.dumps(left_out)
