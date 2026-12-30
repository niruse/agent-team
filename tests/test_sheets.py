"""The four sheets (docs/office-spec.md, section 21): what the server prints. What they do is in test_sheets_browser.py."""
import re
from pathlib import Path

import pytest

from app import strings
from app.config import Settings
from tests.test_app import make_client

STATIC = Path(__file__).parent.parent / "app" / "static"
PAGES = {"/office": ["panel", "menu", "card", "a11y"], "/": ["a11y"], "/nothing": ["a11y"]}


def sheets(path: str, lang: str, **settings) -> dict[str, str]:
    html = make_client(Settings(**settings)).get(f"{path}?lang={lang}").text
    return {re.search(r'id="([^"]+)"', one)[1]: one for one in re.findall(r"<dialog.*?</dialog>", html, flags=re.S) if 'class="sheet' in one.split(">")[0]}       # (#placing is no sheet: a bar over the picture)


@pytest.mark.parametrize("lang", sorted(strings.STRINGS))
@pytest.mark.parametrize("path", PAGES)
def test_every_sheet_has_the_same_head_and_foot(path, lang):
    found = sheets(path, lang)
    assert list(found) == PAGES[path]
    for name, sheet in found.items():
        head = re.search(r'<div class="sheet__head">.*?</div>', sheet, flags=re.S)[0]
        buttons = [one for one in re.findall(r"<button[^>]*>", head) if " data-fold " not in one]        # (the menu's arrow, for a wide window)
        assert len(buttons) == 2 and " data-tall " in buttons[0] and " data-close " in buttons[1], name       # in the order of Tab
        word = strings.t("card_close", lang)
        assert f'aria-label="{word}"' in buttons[1] and f'title="{word}"' in buttons[1] and '<svg viewBox="0 0 24 24" aria-hidden="true"' in head and f">{word}<" not in sheet, name       # an X to see, the word to hear
        for part in (f'aria-label="{strings.t("sheet_taller", lang)}"', f'data-taller="{strings.t("sheet_taller", lang)}"', f'data-smaller="{strings.t("sheet_smaller", lang)}"'):
            assert part in buttons[0], name
        foot = f'<div class="sheet__rest" aria-hidden="true" data-words="{strings.t("sheet_more", lang)}"></div>'
        assert sheet.count('class="sheet__rest"') == 1 and foot in sheet, name
        after = sheet.split(foot)[1]                    # nothing that is seen comes after the foot
        assert set(re.findall(r"<(\w+)", after)) == {"p"} and after.count("<p ") == after.count('class="sr-only'), name


def test_with_the_rows_of_buttons_the_movement_sheet_has_them_too():
    found = sheets("/office", "en", feature_clear_view=False)
    assert list(found) == ["panel", "settings", "card", "a11y"] and " data-tall " in found["settings"] and 'class="sheet__rest"' in found["settings"]


@pytest.mark.parametrize("path", PAGES)
def test_switched_off_there_is_one_height_and_the_signs_stay(path):
    for name, sheet in sheets(path, "en", feature_tall_sheets=False).items():
        assert "data-tall" not in sheet and sheet.count("data-close") == 1 and 'class="sheet__rest"' in sheet, name


def test_the_styles_of_the_sheets_come_last_and_know_no_left_and_no_right():
    for path in PAGES:
        styles = re.findall(r'rel="stylesheet" href="/static/r-[0-9a-f]+/([^"]+)"', make_client().get(path).text)
        assert styles[-1] == "sheets.css" and "a11y.css" in styles
    css = re.sub(r"/\*.*?\*/", "", (STATIC / "sheets.css").read_text(encoding="utf-8"), flags=re.S)
    assert not re.search(r"\b(left|right)\b|url\(|@import|\d+vh\b", css)            # `dvh` follows the browser's bar, `vh` does not
    assert css.count("{") == css.count("}")


def test_the_sign_for_more_above_stands_in_the_sheets_margin_and_on_no_word():
    """In the middle of the line it covered a part of a badge or of a button."""
    css = (STATIC / "sheets.css").read_text(encoding="utf-8")
    sign = css[css.index('.sheet__head::after {'):]; sign = sign[:sign.index("}")]
    assert "text-align: start" in sign and "font-size: 14px" in sign and "padding-inline-start: 2px" in sign and "background" not in sign          # 14 px of the margin's 16, at every text size


def test_the_two_places_that_say_how_high_the_lower_height_is_agree_with_the_script():
    css, script = (STATIC / "sheets.css").read_text(encoding="utf-8"), (STATIC / "sheets.js").read_text(encoding="utf-8")
    where = "(max-width: 899px) and (min-height: 460px)"
    assert f"@media {where} {{" in css and f'matchMedia("{where}")' in script
    assert "--half: 58;" in css and ".a11y { --half: 70; }" in css and 'getPropertyValue("--half")' in script
    assert 'sheet.id !== "card" && Number(root.getAttribute("data-text")) >= 150 ? "tall"' in script and ':not([data-size="half"], #card)' in css        # the card opens low at every size
    assert re.findall(r'data-text="(\d+)"', css) == ["150", "175", "200"] * 3          # the strip above a tall sheet, its height, and the size of the X
