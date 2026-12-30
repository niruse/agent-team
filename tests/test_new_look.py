"""The new look of the office (T-029) is a flag: off it is today's office, on it is the new one."""
import re
from pathlib import Path

import pytest

from app.config import load_settings
from tests.conftest import he_settings
from tests.test_app import make_client
from tests.test_page import Page

STATIC = Path(__file__).parent.parent / "app" / "static"
CSS = (STATIC / "office.css").read_text(encoding="utf-8")
LOOK = (STATIC / "office-look.js").read_text(encoding="utf-8")


def test_the_flag_is_off_by_default_and_reads_like_the_others():
    assert load_settings({}).feature_new_look is False
    assert load_settings({"FEATURE_NEW_LOOK": "on"}).feature_new_look is True
    bad = load_settings({"FEATURE_NEW_LOOK": "perhaps"})
    assert bad.feature_new_look is False and any("FEATURE_NEW_LOOK" in note for note in bad.notes)


@pytest.mark.parametrize("on", [False, True])
def test_the_page_and_the_api_say_which_look_it_is(on):
    client = make_client(he_settings(feature_new_look=on))
    assert client.get("/api/board").json()["features"]["new_look"] is on
    classes = Page(client.get("/office").text).one("body")["attrs"]["class"].split()
    assert ("look-new" in classes) is on


def test_every_colour_the_new_look_reads_has_a_value_in_both_schemes():
    names = re.findall(r'"(o-[a-z-]+)"', LOOK.split("];")[0])
    light = CSS.split("body.look-new {")[1].split("}")[0]
    dark = CSS.split("body.look-new {")[2].split("}")[0]
    assert len(names) >= 15
    for name in names + ["jacket"] + [f"dept-{n}" for n in range(9)]:
        assert re.search(rf"--{name}: #[0-9A-F]{{6}}", light) and re.search(rf"--{name}: #[0-9A-F]{{6}}", dark), name


def test_the_new_look_loads_nothing_from_anywhere():
    assert "import" not in LOOK and "fetch(" not in LOOK and "http" not in LOOK and "Loader" not in LOOK
