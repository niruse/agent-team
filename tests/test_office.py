"""The 3D office, server side: the page, its flag, the new agent fields, the vendored library."""
import hashlib
import json
import re
from pathlib import Path

import pytest

from app import board, sources, strings
from app.config import Settings, load_settings
from tests.conftest import DEMO_AGENTS, DEMO_TASKS, he, he_settings, said, NOW, FakeDrive, agent_file, live_settings, make_client
from tests.test_page import Page

ROOT = Path(__file__).parent.parent
APP = ROOT / "app"
SCRIPT = (APP / "static" / "office.js").read_text(encoding="utf-8")
TEMPLATE = (APP / "templates" / "office.html").read_text(encoding="utf-8")
CSS = (APP / "static" / "office.css").read_text(encoding="utf-8")
VENDORED = APP / "static" / "vendor" / "three.module.min.js"
THREE_VERSION = "0.170.0"
THREE_SHA256 = "08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7"
LICENCE_SHA256 = "4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454"
TOKEN = "correct-horse-battery-staple-0123456789"


# --- the page and its flag ----------------------------------------------------------------------

def test_office_page_is_served_with_its_frame():
    """With the rows of buttons (FEATURE_CLEAR_VIEW off). The frame with one menu is in test_clear_view.py."""
    response = make_client(he_settings(feature_clear_view=False)).get("/office")
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/html")
    p = Page(response.text)
    assert p.one("title")["text"] == he("office_title") and p.one("h1")["text"] == he("office_title")
    canvas = p.one("canvas", id="scene")
    assert canvas["attrs"]["tabindex"] == "0" and canvas["attrs"]["aria-label"] == he("office_title")
    assert canvas["attrs"]["aria-describedby"] == "keys" and p.one("p", id="keys")["text"] == he("office_keys")
    assert "hidden" in canvas["attrs"]                                   # until its first frame is drawn
    assert p.one("div", id="skeleton")["text"].strip() == he("office_loading")
    assert p.one("a", id="nav-list")["attrs"]["href"] == "/" and p.one("a", id="nav-list")["text"] == he("nav_list")
    assert p.one("button", id="ceo-go")["text"] == he("office_ceo_go")
    assert p.one("dialog", id="panel")["attrs"]["aria-labelledby"] == "panel-h"
    assert p.one("dialog", id="card")["attrs"]["aria-labelledby"] == "card-h"
    assert p.one("h2", id="panel-h")["text"] == he("office_everyone")
    no3d = p.one("p", id="no-3d")
    assert no3d["hidden"] and he("office_no_3d") in no3d["text"] and he("nav_list") in no3d["text"]
    assert he("office_no_3d") in p.one("noscript")["text"]
    assert [i["attrs"]["value"] for i in p.find("input", name="move")] == ["tap", "stick"]
    assert p.one("h2", id="settings-h")["text"] == he("move_setting")
    assert p.one("button", id="move-open")["text"] == he("move_setting") + ": " + he("move_tap")   # on the scene (O8)
    assert p.one("button", id="view-toggle")["text"] == he("office_view_walk")
    notices = p.one("details", id="notices")
    assert "hidden" not in notices["attrs"] and p.one("summary")["text"] == he("banner_demo").split(":")[0]   # one compact line (O5)
    assert "open" not in notices["attrs"]
    pads = p.one("div", **{"class": "pads"})
    assert "hidden" in pads["attrs"] and pads["attrs"]["dir"] == "ltr"        # the joysticks are not there unless chosen; walking first in every language
    live = p.one("p", id="live")
    assert live["attrs"]["role"] == "status" and live["text"] == ""
    body = p.one("body")
    assert json.loads(body["attrs"]["data-strings"]) == strings.page_strings("he")
    assert json.loads(body["attrs"]["data-board"])["features"]["office"] is True


def test_office_page_has_nothing_inline_and_loads_only_from_this_server():
    p = Page(make_client().get("/office").text)
    scripts = p.find("script")
    assert [(re.sub("r-[0-9a-f]{12}/", "", s["attrs"].get("src")), s["attrs"].get("type"), s["text"]) for s in scripts] == [("/static/a11y-first.js", None, ""), ("/static/clear-view.js", None, ""), ("/static/office.js", "module", ""), ("/static/sheets.js", None, ""), ("/static/a11y.js", None, "")]
    assert p.find("style") == []
    for element in p.elements:
        assert "style" not in element["attrs"] and not any(name.startswith("on") for name in element["attrs"]), element["tag"]
        for name in ("src", "href"):
            value = element["attrs"].get(name)
            assert value is None or value.startswith(("/", "#")), value
    assert not re.search(r"https?://", TEMPLATE) and not re.search(r"https?://", SCRIPT) and not re.search(r"url\(|@import", CSS)
    assert re.findall(r"import\(([^)]*)\)", SCRIPT) == ['"./office-wall.js"', '"./vendor/three.module.min.js"', '"./office-look.js"'] and not re.search(r"^import ", SCRIPT, re.M)
    assert "innerHTML" not in SCRIPT and "eval(" not in SCRIPT and "document.write" not in SCRIPT and "new Function" not in SCRIPT
    assert not re.search(r"\b(left|right)\b", re.sub(r"/\*.*?\*/", "", CSS, flags=re.S))


def test_office_has_the_same_headers_and_token_gate():
    from app import security
    open_page = make_client().get("/office")
    for name, value in security.HEADERS.items():
        assert open_page.headers[name] == value
    assert open_page.headers["cache-control"] == "no-store"
    gated = make_client(he_settings(view_token=TOKEN, client_ip_header="cf-connecting-ip"))
    assert gated.get("/office").status_code == 401 and gated.get("/office?token=wrong").status_code == 403
    signed = gated.get(f"/office?token={TOKEN}")
    assert signed.status_code == 303 and signed.headers["location"] == "/office"
    assert gated.get("/office").status_code == 200 and gated.head("/office").status_code == 200


@pytest.mark.parametrize("settings", [he_settings(feature_office=False), he_settings(feature_agents=False)])
def test_office_off_is_a_404_and_the_rest_works(settings):
    client = make_client(settings)
    gone = client.get("/office")
    assert gone.status_code == 404 and said(gone) == he("error_not_found")
    listing, api = client.get("/"), client.get("/api/board")
    assert listing.status_code == 200 and api.status_code == 200 and client.get("/healthz").status_code == 200
    assert api.json()["features"]["office"] is False
    assert 'href="/office"' not in listing.text and 'id="nav-office"' not in listing.text
    assert len(api.json()["tasks"]) == DEMO_TASKS


def test_list_page_links_to_the_office_when_it_is_on():
    p = Page(make_client().get("/").text)
    link = p.one("a", id="nav-office")
    assert link["attrs"]["href"] == "/office" and link["text"] == he("nav_office")


def test_feature_office_flag_is_read_from_the_environment():
    assert load_settings({}).feature_office is True
    assert load_settings({"FEATURE_OFFICE": "off"}).feature_office is False
    bad = load_settings({"FEATURE_OFFICE": "perhaps"})
    assert bad.feature_office is True and any("FEATURE_OFFICE" in note for note in bad.notes)


# --- the new agent fields -----------------------------------------------------------------------

def parsed(**fields):
    result = board.build_board([agent_file(**fields)], [])
    return result["agents"][0], [(p["code"], p["field"]) for p in result["problems"]]


def test_good_new_fields_are_kept():
    agent, problems = parsed(state="meeting", rank="manager", tokens=200507, actions=18, returns=2,
                             lessons=["להריץ בדיקות", "Update the docs"])
    assert problems == [] and agent["faults"] == [] and agent["invalid"] is False
    assert (agent["state"], agent["rank"], agent["tokens"], agent["actions"], agent["returns"]) == ("meeting", "manager", 200507, 18, 2)
    assert agent["lessons"] == ["להריץ בדיקות", "Update the docs"]


def test_missing_new_fields_have_quiet_defaults():
    agent, problems = parsed()
    assert problems == [] and agent["rank"] == "worker" and agent["lessons"] == []
    assert agent["tokens"] is None and agent["actions"] is None and agent["returns"] is None
    agent, problems = parsed(tokens=0, actions=0, returns=0, lessons=[], rank="worker")
    assert problems == [] and (agent["tokens"], agent["actions"], agent["returns"]) == (0, 0, 0)


@pytest.mark.parametrize("field", ["tokens", "actions", "returns"])
@pytest.mark.parametrize("value", [-1, 1.5, "12", True, [], {}, 10 ** 13, 10 ** 30, float("nan")])
def test_bad_numbers_become_null_and_a_fault(field, value):
    agent, problems = parsed(**{field: value})
    assert agent[field] is None and agent["faults"] == [field] and problems == [("bad_number", field)]
    assert agent["invalid"] is False and agent["state"] == "working"       # the rest of the record stands


@pytest.mark.parametrize("value", ["boss", "Manager", "", 5, ["manager"], {}, True])
def test_bad_rank_is_a_fault_and_counts_as_worker(value):
    agent, problems = parsed(rank=value)
    assert agent["rank"] == "worker" and agent["faults"] == ["rank"] and problems == [("bad_value", "rank")]


@pytest.mark.parametrize("value, kept", [
    ("one lesson", []), (5, []), ({"a": 1}, []),
    (["a", "b", "c", "d", "e", "f"], ["a", "b", "c", "d", "e"]),
    (["good", 5, None, ["x"]], ["good"]),
    (["x" * 300], ["x" * 199 + "…"]),
    (["cut \ud83d here"], ["cut \ufffd here"]),
])
def test_bad_lessons_are_cleaned_and_reported(value, kept):
    agent, problems = parsed(lessons=value)
    assert agent["lessons"] == kept and agent["faults"] == ["lessons"] and len(problems) == 1 and problems[0][1] == "lessons"


def test_lessons_are_cleaned_of_control_and_direction_characters():
    agent, problems = parsed(lessons=["לפני\u202eאחרי\x00", "   "])
    assert agent["lessons"] == ["לפני אחרי"] and problems == []


def test_hostile_new_fields_never_take_the_office_down():
    hostile = [agent_file(name=f"a{i}", tokens=v, actions=v, returns=v, lessons=v, rank=v, state="meeting")
               for i, v in enumerate([None, -5, "x", [], {}, [[["deep"]]], "\ud83d", 1e999, ["\ud83d"] * 50, True])]
    client = make_client(live_settings(), FakeDrive(agents=hostile, tasks=[]))
    api, page = client.get("/api/board"), client.get("/office")
    assert api.status_code == 200 and page.status_code == 200
    api.content.decode("utf-8"), page.content.decode("utf-8")
    assert all(a["state"] == "meeting" and not a["invalid"] for a in api.json()["agents"])


def test_demo_data_uses_every_place_in_the_office():
    client = make_client()
    agents = client.get("/api/board").json()["agents"]
    assert {a["state"] for a in agents} == {"working", "idle", "blocked", "meeting", "off"}     # desk, break corner, standing by a desk, hall
    assert [a["id"] for a in agents if a["rank"] == "manager"] == ["manager", "architect", "product-manager"]
    assert all(isinstance(a["tokens"], int) and isinstance(a["actions"], int) and isinstance(a["returns"], int) for a in agents)
    assert any(a["lessons"] for a in agents) and all(not a["faults"] for a in agents)
    assert {a["returns"] for a in agents} >= {0, 1, 2}                                    # all three wordings appear
    raw = json.dumps(sources.DemoSource(lambda: NOW).read(), ensure_ascii=False)
    assert "200507" in raw


# --- strings ------------------------------------------------------------------------------------

def test_office_script_and_template_use_only_known_strings():
    page = strings.page_strings("he")
    used = set(re.findall(r'\bt\("([a-z_0-9]+)"\)', SCRIPT))
    assert len(used) >= 45
    for key in used:
        assert key in page, key
    for name in re.findall(r'countText\("([a-z_]+)"', SCRIPT):
        assert name in page and f"{name}_one" in page, name
    for prefix, values in (("state_", board.STATES), ("status_", board.STATUSES), ("field_", board.AGENT_FIELDS + ("rank", "lessons", "id"))):
        assert f't("{prefix}" + ' in SCRIPT
        for value in values:
            assert prefix + value in page, prefix + value
    for key in set(re.findall(r"\bs\.([a-z_0-9]+)", TEMPLATE)):
        assert key in page, key
    assert not re.search("[\u0590-\u05ff]", SCRIPT + TEMPLATE + CSS)       # no text outside the strings module


def test_every_string_in_the_office_spec_exists_with_its_wording():
    spec = (ROOT / "docs" / "office-spec.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `([a-z_0-9]+)` \| (.+?) \| (.+?) \|$", spec.split("## 10. New strings")[1].split("\n## ")[0], flags=re.M)
    assert len(rows) >= 30
    table, english = strings.lang_strings("he"), strings.lang_strings("en")
    for key, in_english, in_hebrew in rows:
        assert english.get(key) == in_english and table.get(key) == in_hebrew, key
    assert "\u05f4" in table["office_ceo_go"] and '"' not in table["office_ceo_go"]


def test_every_string_of_the_ceo_screen_in_the_spec_exists_with_its_wording():
    """Section 16.14 writes the form for one person after a stroke: {n} late / 1 late."""
    spec = (ROOT / "docs" / "office-spec.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `([a-z_]+)`( / `_one`)?[^|]* \| (.+?) \| (.+?) \|$", spec.split("### 16.14 ")[1].split("#### New strings")[1].split("####")[0], flags=re.M)
    assert len(rows) >= 19 and sum(bool(one) for _, one, _, _ in rows) == 8
    for key, one, in_english, in_hebrew in rows:
        for table, text in ((strings.lang_strings("en"), in_english), (strings.lang_strings("he"), in_hebrew)):
            assert [table.get(key), *([table.get(key + "_one")] if one else [])] == (text.split(" / ") if one else [text]), key


# --- the vendored library (rule 9) ----------------------------------------------------------------

def test_the_vendored_library_is_exactly_the_recorded_release():
    data = VENDORED.read_bytes()
    assert hashlib.sha256(data).hexdigest() == THREE_SHA256
    assert data.startswith(b"/**\n * @license\n * Copyright 2010-2024 Three.js Authors\n * SPDX-License-Identifier: MIT")
    assert b'const t="170"' in data[:400]
    assert b"import " not in data[:2000] and not re.search(rb"\bfrom\s*[\"']", data[:5000])     # one self-contained file
    licence_bytes = (APP / "static" / "vendor" / "LICENSE.three.txt").read_bytes()
    assert hashlib.sha256(licence_bytes).hexdigest() == LICENCE_SHA256
    licence = licence_bytes.decode("utf-8")
    assert "The MIT License" in licence and "three.js authors" in licence
    packages = (ROOT / "docs" / "packages.md").read_text(encoding="utf-8")
    assert THREE_SHA256 in packages and THREE_VERSION in packages and "/three/-/three-" + THREE_VERSION + ".tgz" in packages
    assert sorted(p.name for p in (APP / "static" / "vendor").iterdir()) == ["LICENSE.three.txt", "three.module.min.js"]


def test_the_library_is_loaded_only_by_the_office():
    assert "vendor" not in (APP / "static" / "board.js").read_text(encoding="utf-8")
    assert "vendor" not in (APP / "templates" / "board.html").read_text(encoding="utf-8")
    assert "vendor" not in re.sub(r'\{% for name in \["vendor/three\.module\.min\.js"\].*?\{% endfor %\}', "", TEMPLATE, flags=re.S)       # it is only fetched early; the office script imports it itself, so a failure is caught
    assert make_client().get("/static/vendor/three.module.min.js").status_code == 200


@pytest.mark.parametrize("field, most", [("tokens", 10 ** 12), ("actions", 10 ** 7), ("returns", 10 ** 4)])
def test_each_count_has_its_own_upper_limit(field, most):
    """Review O7."""
    agent, problems = parsed(**{field: most})
    assert agent[field] == most and problems == []
    agent, problems = parsed(**{field: most + 1})
    assert agent[field] is None and agent["faults"] == [field] and problems == [("bad_number", field)]
    assert parsed(returns=1_000_000_000_000)[0]["returns"] is None           # the reviewer's value


def test_the_spec_does_not_mention_any_other_project():
    """Review O9."""
    spec = (ROOT / "docs" / "office-spec.md").read_text(encoding="utf-8").lower()
    for phrase in ("walk-through of his own", "earlier walk-through", "that material is private", "the owner already"):
        assert phrase not in spec, phrase


def test_the_scene_cannot_be_selected_or_long_pressed_on_an_iphone():
    """`-webkit-touch-callout` exists only on iOS, so no test browser reports it: it is checked where it is written."""
    css = (ROOT / "app" / "static" / "office.css").read_text(encoding="utf-8")
    rule = re.search(r"#scene, \.pads, [^{]*\{([^}]*)\}", css)
    assert rule and all(part in rule.group(0) for part in ("#scene", ".pad span", ".hud .btn", "#notices summary", ".ask"))
    for line in ("-webkit-user-select: none", "user-select: none", "-webkit-touch-callout: none"):
        assert line in rule.group(1)
    assert "overscroll-behavior: none" in css and "touch-action: manipulation" in css
