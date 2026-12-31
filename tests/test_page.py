"""The rendered page, state by state (docs/design.md section 8 and docs/design-changes.md)."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path

from app import strings
from app.config import Settings
from app.drive import DriveError
from tests.conftest import DEMO_AGENTS, DEMO_ORDER, DEMO_STATES, DEMO_TASKS, he, he_settings, said, Clock, FakeDrive, agent_file, banners, live_settings, make_client, task_file

APP = Path(__file__).parent.parent / "app"
CSS = (APP / "static" / "board.css").read_text(encoding="utf-8")
SCRIPT = (APP / "static" / "board.js").read_text(encoding="utf-8")
TEMPLATE = (APP / "templates" / "board.html").read_text(encoding="utf-8")


class Page(HTMLParser):
    """Collects every element with its attributes and its own text, enough to assert on."""

    def __init__(self, html: str) -> None:
        super().__init__(convert_charrefs=True)
        self.elements: list[dict] = []
        self._open: list[dict] = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "attrs": dict(attrs), "text": "", "hidden": "hidden" in dict(attrs)
                or any(parent["hidden"] for parent in self._open)}
        self.elements.append(node)
        if tag not in ("meta", "link", "br"):
            self._open.append(node)

    def handle_endtag(self, tag):
        while self._open and self._open.pop()["tag"] != tag:
            pass

    def handle_data(self, data):
        for node in self._open:
            node["text"] += data

    def find(self, tag=None, cls=None, **attrs):
        return [e for e in self.elements
                if (tag is None or e["tag"] == tag)
                and (cls is None or cls in (e["attrs"].get("class") or "").split())
                and all(e["attrs"].get(k.replace("_", "-")) == v for k, v in attrs.items())]

    def one(self, *args, **kwargs):
        found = self.find(*args, **kwargs)
        assert len(found) == 1, (args, kwargs, len(found))
        return found[0]

    def shown(self, *args, **kwargs):
        return [e for e in self.find(*args, **kwargs) if not e["hidden"]]


def page(settings=None, drive=None, clock=None) -> Page:
    response = make_client(settings, drive, clock).get("/")
    assert response.status_code == 200
    return Page(response.text)


def live(agents=None, tasks=None, **settings) -> Page:
    return page(live_settings(**settings), FakeDrive(agents=agents, tasks=tasks))


def done_task(number: int, finished: str) -> dict:
    return task_file(name=f"T-{number:03d} משימה שהסתיימה", status="done", actual_min=10, finished=finished,
                     deadline="2026-12-29T06:55:00+02:00")


# --- structure --------------------------------------------------------------------------------

def test_structure_matches_the_spec():
    p = page()
    html = p.one("html")
    assert html["attrs"]["lang"] == "he" and html["attrs"]["dir"] == "rtl"
    assert len(p.find("h1")) == 1 and p.one("h1")["text"] == he("app_title")
    assert p.one("a", cls="skip")["attrs"]["href"] == "#main" and p.one("main")["attrs"]["id"] == "main"
    assert p.one("section", cls="agents")["attrs"]["aria-labelledby"] == "h-agents"
    assert p.one("section", cls="tasks")["attrs"]["aria-labelledby"] == "h-tasks"
    assert p.one("h2", id="h-agents")["text"] == he("h_agents")
    live_region = p.one("p", id="live")
    assert live_region["attrs"]["role"] == "status" and live_region["attrs"]["aria-live"] == "polite"
    assert live_region["text"] == ""                       # nothing is announced on the first load
    assert len(p.find("li", cls="agent")) == DEMO_AGENTS and len(p.find("li", cls="task")) == DEMO_TASKS
    assert len(p.find("h3")) == DEMO_AGENTS + DEMO_TASKS + 5 and len(p.find("dl", cls="facts")) == DEMO_TASKS


def test_no_inline_script_or_style_anywhere():
    for settings in (he_settings(), he_settings(feature_auto_refresh=False), he_settings(feature_agents=False)):
        p = page(settings)
        scripts = p.find("script")
        searched = ["search.js"] if settings.feature_agents else []
        assert [re.sub("^/static/r-[0-9a-f]{12}/", "", one["attrs"]["src"]) for one in scripts] == ["a11y-first.js", *searched, "board.js", "sheets.js", "a11y.js"] and {one["text"] for one in scripts} == {""}
        assert p.find("style") == []
        for element in p.elements:
            assert "style" not in element["attrs"], element["tag"]
            assert not any(name.startswith("on") for name in element["attrs"]), element["tag"]
            assert not str(element["attrs"].get("href", "")).lower().startswith("javascript:")
    assert "innerHTML" not in SCRIPT and "outerHTML" not in SCRIPT and "insertAdjacentHTML" not in SCRIPT
    assert "eval(" not in SCRIPT and "document.write" not in SCRIPT and ".style." not in SCRIPT
    assert not re.search(r"\b(left|right)\b", re.sub(r"/\*.*?\*/", "", CSS, flags=re.S))  # logical properties only


def test_script_data_is_in_data_attributes():
    body = page().one("body")
    assert json.loads(body["attrs"]["data-strings"]) == strings.page_strings("he")
    board = json.loads(body["attrs"]["data-board"])
    assert board["mode"] == "demo" and len(board["agents"]) == DEMO_AGENTS and len(board["tasks"]) == DEMO_TASKS
    assert body["attrs"]["data-sections"] == "2"


def test_ids_are_isolated_for_right_to_left():
    p = page()
    ids = p.find("bdi", cls="id")
    assert len(ids) == DEMO_TASKS and all(e["attrs"].get("dir") == "ltr" for e in ids)
    assert all("dir" not in e["attrs"] for e in p.find("p", cls="card__doing"))        # the line starts at the page's side; its text is in a <bdi>


# --- the design changes C1 to C12 --------------------------------------------------------------

def test_c1_no_stripe_on_any_card_and_the_late_tint_stays():
    assert "border-inline-start" not in CSS
    assert '.card[data-overdue="true"] { background: var(--late-bg); }' in CSS
    assert '.card[data-overdue="true"] .fact--deadline dd { font-weight: 700; }' in CSS


def test_c2_chips_are_gone_and_badges_are_for_exceptions_only():
    for text in (CSS, SCRIPT, TEMPLATE):
        assert "chip" not in text.replace("chip_invalid", "")
    for token in ("--work", "--idle", "--review", "--done"):
        assert token + ":" not in CSS and token + "-bg" not in CSS
    assert ".badge--late { background: var(--late); color: var(--surface); }" in CSS
    assert not re.search(r"\.badge[^{]*\{[^}]*border\s*:", CSS)          # no border inside the card's border
    p = page()
    badges = [(b["attrs"].get("data-kind"), b["text"]) for b in p.shown("span", cls="badge")]
    # demo board: one late task, one blocked agent, one blocked task; nothing else is badged
    assert badges == [("blocked", he("state_blocked")), (None, "באיחור של 7 דקות"),
                      ("blocked", he("status_blocked"))]


def test_c2_a_healthy_board_has_no_badge_at_all():
    p = live(agents=[agent_file(), agent_file(name="designer", state="idle")],
             tasks=[task_file(deadline="2026-12-29T09:00:00+02:00"), task_file(name="T-003 עוד", status="review",
                                                                              deadline="2026-12-29T10:00:00+02:00")])
    assert p.shown("span", cls="badge") == [] and p.shown("p", cls="banner") == []
    assert p.one("p", cls="summary")["hidden"]


def test_c3_agent_state_is_plain_text_first_in_the_meta_line():
    p = live(agents=[agent_file(), agent_file(name="designer", state="idle"), agent_file(name="tester", state="blocked"),
                     agent_file(name="manager", state="off")])
    states = {card["attrs"]["data-id"]: state for card, state in zip(p.find("li", cls="agent"), p.find("span", cls="meta__state"))}
    assert states["developer"]["text"] == he("state_working") and not states["developer"]["hidden"]
    assert states["designer"]["text"] == he("state_idle") and states["manager"]["text"] == he("state_off")
    assert states["tester"]["hidden"] and states["tester"]["text"] == ""      # blocked: the badge says it, once
    meta = p.find("p", cls="card__meta")[0]
    assert meta["text"].startswith(he("state_working"))
    assert '.meta__state::after, .meta__computer::after, .meta__rank::after, .meta__dept::after, .meta__task::after { content: " · "; font-weight: 400; }' in CSS


def test_c4_task_status_is_a_plain_first_fact_followed_by_the_deadline():
    p = live(tasks=[task_file(), task_file(name="T-009 חסומה", status="blocked")])
    facts = [e["attrs"]["class"].split()[1] for e in p.find("div", cls="fact")][:6]
    assert facts == ["fact--status", "fact--deadline", "fact--owner", "fact--reviewer", "fact--estimate", "fact--actual"]
    by_id = dict(zip([c["attrs"]["data-id"] for c in p.find("li", cls="task")], p.find("div", cls="fact--status")))
    assert by_id["T-002"]["text"] == he("label_status") + he("status_doing") and not by_id["T-002"]["hidden"]
    assert by_id["T-009"]["hidden"]                                            # blocked: the badge says it


def test_c5_late_is_a_badge_not_a_line():
    assert 'class="late"' not in TEMPLATE and ".late__mark" not in CSS and '"late"' not in SCRIPT
    p = live(tasks=[task_file(name="T-007 מאחרת", status="blocked", deadline="2026-12-29T06:48:00+02:00")])
    shown = [(b["attrs"]["class"], b["text"]) for b in p.shown("span", cls="badge")]
    assert shown == [("badge badge--late", "באיחור של 12 דקות"), ("badge badge--state", he("status_blocked"))]


def test_c6_invalid_card_has_only_the_badge():
    assert "card__invalid" not in TEMPLATE + CSS + SCRIPT and "dashed" not in CSS
    assert "card_invalid" not in strings.lang_strings("he")
    p = live(agents=[{"name": "tester", "description": "not json"}], tasks=[{"name": "T-001 שבור", "description": ""}])
    for card in p.find("li", cls="card"):
        assert card["attrs"]["data-invalid"] == "true"
    assert [(b["attrs"]["data-kind"], b["text"]) for b in p.shown("span", cls="badge")] == [("invalid", he("chip_invalid"))] * 2
    assert p.one("dl", cls="facts")["hidden"] and p.one("p", cls="card__meta")["hidden"]


def test_c7_header_says_nothing_while_polling_and_says_off_when_off():
    assert "refresh_on" not in strings.lang_strings("he")
    on = page()
    assert on.one("span", id="refresh-state")["hidden"] and on.one("span", id="refresh-state")["text"] == ""
    assert on.one("button", id="refresh-toggle")["attrs"]["aria-pressed"] == "false"
    off = page(he_settings(feature_auto_refresh=False))
    state = off.one("span", id="refresh-state")
    assert not state["hidden"] and state["text"] == he("refresh_off")
    assert off.find("button", id="refresh-toggle") == [] and off.one("button", id="refresh-now")["text"] == he("refresh_now")
    assert '#refresh-state::before { content: " · "; }' in CSS


def test_c8_no_footer():
    assert page().find("footer") == [] and ".foot" not in CSS and "foot_note" not in strings.lang_strings("he")


def test_c9_summary_shows_only_the_late_count():
    table = strings.lang_strings("he")
    assert not [k for k in table if k.startswith(("summary_working", "summary_open"))]
    p = page()
    summary = p.one("p", cls="summary")
    assert not summary["hidden"] and summary["text"] == "משימה אחת באיחור"
    assert p.one("a", cls="summary__late")["attrs"]["href"] == "#h-tasks"
    assert p.one("title")["text"] == "(1 באיחור) " + he("app_title")
    two = live(tasks=[task_file(name="T-001 א", deadline="2026-12-29T06:00:00+02:00"),
                      task_file(name="T-002 ב", deadline="2026-12-29T06:30:00+02:00")])
    assert two.one("p", cls="summary")["text"] == "2 משימות באיחור"
    assert page(he_settings(feature_tasks=False)).find("p", cls="summary") == []


def test_c10_empty_board_has_no_hint():
    for key in ("empty_board_hint", "state_loading", "state_load_failed"):
        assert key not in strings.lang_strings("he")
    response = make_client(live_settings(), FakeDrive(agents=[], tasks=[])).get("/")
    p = Page(response.text)
    empty = p.one("div", id="empty-board")
    assert not empty["hidden"] and empty["text"].strip() == he("empty_board")
    assert p.one("section", cls="agents")["hidden"] and p.one("section", cls="tasks")["hidden"]
    assert banners(response.text) == []


def test_c11_header_keeps_the_buttons_height_before_the_script_runs():
    assert re.search(r"\.top__actions \{[^}]*min-block-size: var\(--target\)", CSS)
    assert "hidden" in page().one("button", id="refresh-toggle")["attrs"]     # no dead button without script


def test_c12_finished_tasks_are_capped_at_five_newest_first():
    finished = [done_task(n, f"2026-12-29T06:{n:02d}:00+02:00") for n in range(10, 18)]      # eight finished
    p = live(tasks=finished + [task_file(name="T-900 פתוחה", deadline="2026-12-29T09:00:00+02:00")])
    cards = p.find("li", cls="task")
    assert [c["attrs"]["data-id"] for c in cards] == ["T-900"] + [f"T-0{n}" for n in range(17, 9, -1)]
    assert [c["attrs"]["data-id"] for c in cards if not c["hidden"]] == ["T-900", "T-017", "T-016", "T-015", "T-014", "T-013"]
    more = p.one("button", id="done-more")
    assert not more["hidden"] and more["text"] == "עוד 3 משימות שהושלמו"
    six = live(tasks=[done_task(n, f"2026-12-29T06:{n:02d}:00+02:00") for n in range(10, 16)])
    assert six.one("button", id="done-more")["text"] == he("tasks_more_done_one")
    five = live(tasks=[done_task(n, f"2026-12-29T06:{n:02d}:00+02:00") for n in range(10, 15)])
    assert five.one("button", id="done-more")["hidden"] and not any(c["hidden"] for c in five.find("li", cls="task"))


def test_free_employees_are_capped_at_three_and_nobody_else_is():
    people = [agent_file(name=f"free-{n}", state="idle") for n in range(5)] + [
        agent_file(name=f"busy-{n}", state=state) for n, state in enumerate(["working", "blocked", "meeting", "off"] * 3)]
    p = live(agents=people)
    hidden = [c["attrs"]["data-id"] for c in p.find("li", cls="agent") if c["hidden"]]
    assert hidden == ["free-3", "free-4"] and p.one("button", id="idle-more")["text"] == "עוד 2 פנויים"
    assert live(agents=people[1:]).one("button", id="idle-more")["text"] == he("agents_more_idle_one")
    assert live(agents=people[2:]).one("button", id="idle-more")["hidden"]


def test_c12_open_late_blocked_and_invalid_tasks_are_never_capped():
    tasks = [task_file(name=f"T-{n:03d} פתוחה", deadline="2026-12-29T09:00:00+02:00") for n in range(1, 13)]
    p = live(tasks=tasks)
    assert not any(c["hidden"] for c in p.find("li", cls="task")) and p.one("button", id="done-more")["hidden"]


# --- states ------------------------------------------------------------------------------------

def test_demo_banner():
    response = make_client().get("/")
    assert banners(response.text) == ["demo"]
    assert Page(response.text).one("p", data_banner="demo")["text"] == he("banner_demo")


def test_sorting_agents_and_tasks():
    p = page()
    states = [e["attrs"]["data-state"] for e in p.find("li", cls="agent")]
    assert states == [state for state in ("working", "blocked", "meeting", "idle", "off") for _ in range(DEMO_STATES[state])]
    # overdue first, then blocked, doing, review, todo, done
    assert [e["attrs"]["data-id"] for e in p.find("li", cls="task")] == DEMO_ORDER


def test_overdue_card():
    p = live(tasks=[task_file(name="T-007 משימה מאחרת", status="doing", deadline="2026-12-29T06:48:00+02:00")])
    card = p.one("li", cls="task")
    assert card["attrs"]["data-overdue"] == "true" and card["attrs"]["data-status"] == "doing"
    assert p.one("span", cls="badge--late")["text"] == "באיחור של 12 דקות"
    assert p.one("div", cls="fact--status")["text"].endswith(he("status_doing"))   # late is an extra fact
    deadline = [e for e in p.find("time") if e["attrs"].get("dir") == "ltr" and e["text"] == "06:48"]
    assert len(deadline) == 1 and deadline[0]["attrs"]["datetime"] == "2026-12-29T06:48:00+02:00"


def test_late_in_the_first_minute_does_not_say_zero_minutes():
    """D16."""
    p = live(tasks=[task_file(deadline="2026-12-29T06:59:30+02:00")])
    assert p.one("span", cls="badge--late")["text"] == he("task_late_soon")
    assert not any(b["text"].startswith("באיחור של 0") for b in p.find("span", cls="badge"))


def test_task_that_is_not_overdue_has_no_late_badge():
    p = live(tasks=[task_file(deadline="2026-12-30T07:20:00+02:00")])
    assert p.one("li", cls="task")["attrs"]["data-overdue"] == "false"
    assert p.one("span", cls="badge--late")["hidden"] and p.one("p", cls="summary")["hidden"]
    assert [e["text"] for e in p.find("time") if e["attrs"].get("title") == "30.12.2026 07:20"] == ["30.12 07:20"]
    assert p.one("title")["text"] == he("app_title")


def test_done_task_shows_actual_and_over_estimate():
    p = live(tasks=[task_file(status="done", estimate_min=20, actual_min=22, finished="2026-12-29T06:55:00+02:00")])
    actual = p.one("div", cls="fact--actual")
    assert not actual["hidden"] and "22 דקות" in actual["text"]
    assert not p.one("span", cls="actual__over")["hidden"]
    assert live(tasks=[task_file(status="doing")]).one("div", cls="fact--actual")["hidden"]


def test_owner_and_reviewer_are_shown_as_roles_when_known():
    p = live(agents=[agent_file(name="developer", role="מפתח")], tasks=[task_file(owner="developer", reviewer="ghost")])
    assert p.one("div", cls="fact--owner")["text"].endswith("מפתח")
    assert p.one("div", cls="fact--reviewer")["text"].endswith("ghost")


def test_unreadable_cards_are_last_and_counted_in_the_banner():
    broken_agent = {"name": "tester", "description": "not json"}
    broken_task = {"name": "T-001 קובץ שבור", "description": ""}
    response = make_client(live_settings(), FakeDrive(agents=[broken_agent, agent_file()],
                                                      tasks=[broken_task, task_file()])).get("/")
    p = Page(response.text)
    assert banners(response.text) == ["problems"]
    assert p.one("p", data_banner="problems")["text"] == "לתשומת לב: 2 קבצים לא קריאים."
    assert [a["attrs"]["data-id"] for a in p.find("li", cls="agent")] == ["developer", "tester"]
    assert [t["attrs"]["data-id"] for t in p.find("li", cls="task")] == ["T-002", "T-001"]
    assert [f["hidden"] for f in p.find("dl", cls="facts")] == [False, True]
    assert "drive-file-id" not in response.text
    one = live(agents=[{"name": "tester", "description": "x"}])
    assert one.one("p", data_banner="problems")["text"] == he("banner_problems_one")


def test_stale_page_keeps_the_data_and_changes_the_header():
    drive, clock = FakeDrive(), Clock()
    client = make_client(live_settings(), drive, clock)
    client.get("/")
    drive.error = DriveError("Drive answered 503", 503)
    clock.tick(600)
    response = client.get("/")
    p = Page(response.text)
    assert banners(response.text) == ["stale"]
    assert p.one("p", data_banner="stale")["text"] == he("banner_stale").replace("{time}", "07:00")
    assert p.one("span", id="updated")["text"] == "נתונים מ-07:00"
    assert len(p.find("li", cls="agent")) == 1 and len(p.find("li", cls="task")) == 1


def test_one_empty_list_says_so_under_its_heading():
    p = live(tasks=[])
    assert p.one("div", id="empty-board")["hidden"]
    notes = p.find("p", cls="empty")
    assert [(n["text"], n["hidden"]) for n in notes] == [(he("empty_agents"), True), (he("empty_tasks"), False)]


def test_agents_flag_off_renders_no_agents_section():
    p = page(he_settings(feature_agents=False))
    assert p.find("section", cls="agents") == [] and p.find("li", cls="agent") == [] and p.find("h2", id="h-agents") == []
    assert len(p.find("li", cls="task")) == DEMO_TASKS and p.one("body")["attrs"]["data-sections"] == "1"
    assert not p.one("p", cls="summary")["hidden"]


def test_tasks_flag_off_renders_no_tasks_section():
    p = page(he_settings(feature_tasks=False))
    assert p.find("section", cls="tasks") == [] and p.find("li", cls="task") == [] and p.find("h2", id="h-tasks") == []
    assert len(p.find("li", cls="agent")) == DEMO_AGENTS and p.one("body")["attrs"]["data-sections"] == "1"
    assert p.find("a", cls="summary__late") == [] and p.one("title")["text"] == he("app_title")
    assert p.find("button", id="done-more") == []


def test_both_sections_off():
    p = page(he_settings(feature_agents=False, feature_tasks=False))
    assert p.find("section") == [] and p.find("p", cls="summary") == []
    assert p.one("p", cls="empty--board")["text"] == he("empty_sections_off")


# --- guards the second review asked for (S4, S5) -------------------------------------------------

def test_s5_the_dark_colour_scheme_is_there():
    dark = re.search(r"@media \(prefers-color-scheme: dark\) \{\s*:root \{([^}]*)\}", CSS)
    assert dark and "color-scheme: light dark" in CSS
    for token in ("--bg", "--surface", "--text", "--muted", "--accent", "--block", "--warn", "--late", "--late-bg"):
        assert re.search(re.escape(token) + r": #[0-9A-Fa-f]{6};", dark.group(1)), token
    assert 'name="color-scheme" content="light dark"' in TEMPLATE


def test_s5_the_focus_outline_and_the_hidden_rule_are_there():
    assert ":focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }" in CSS
    assert not re.search(r"outline\s*:\s*(none|0)\b", CSS)
    assert "[hidden] { display: none !important; }" in CSS


def test_s5_nothing_is_animated_and_badges_do_not_move():
    plain = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    assert "@keyframes" not in plain and not re.search(r"(?<![-\w])animation(-[a-z-]+)?\s*:(?!\s*none)", plain)
    for rule in re.findall(r"\.badge[^{]*\{[^}]*\}", plain):
        assert "transition" not in rule and "animation" not in rule and "transform" not in rule, rule
    assert ":hover" not in plain
    assert plain.count("transition:") == 2          # the card's background fade, and its removal for reduced motion


def test_s5_badges_can_wrap():
    for rule in re.findall(r"\.badges?[ ,\[.][^{]*\{[^}]*\}", CSS):
        assert "nowrap" not in rule and "flex: none" not in rule, rule
    assert re.search(r"\.badge \{[^}]*overflow-wrap: anywhere", CSS)
    assert re.search(r"\.badges \{[^}]*flex: 0 1 auto[^}]*flex-wrap: wrap", CSS)
    assert re.search(r"\.card__head \{[^}]*flex-wrap: wrap", CSS)


def test_s5_an_unreadable_task_is_never_late():
    old = "2026-12-29T05:00:00+02:00"
    unreadable = [{"name": "משימה בלי מספר", "description": json.dumps({"status": "doing", "deadline": old})},
                  {"name": "T-050 שבורה", "description": '{"status": "doing", "deadline": "' + old + '"'}]
    client = make_client(live_settings(), FakeDrive(agents=[], tasks=unreadable + [task_file(deadline="2026-12-29T09:00:00+02:00")]))
    data = client.get("/api/board").json()
    for task in data["tasks"]:
        if task["invalid"]:
            assert task["overdue"] is False and task["late_min"] == 0, task["id"]
    assert sum(t["invalid"] for t in data["tasks"]) == 2
    p = Page(client.get("/").text)
    assert p.one("p", cls="summary")["hidden"] and p.one("title")["text"] == he("app_title")
    assert p.shown("span", cls="badge--late") == [] and 'data-overdue="true"' not in client.get("/").text


def test_s5_timing_itself_refuses_an_unreadable_task():
    from datetime import datetime, timezone
    from app import board
    now = datetime(2026, 12, 29, 5, 0, tzinfo=timezone.utc)
    late = {"status": "doing", "deadline": "2026-12-29T05:00:00+02:00"}
    assert board.timing(late, now) == (True, 120)
    assert board.timing({**late, "invalid": True}, now) == (False, 0)


def test_s4_the_fault_line_uses_hebrew_field_labels():
    from app import board
    table = strings.lang_strings("he")
    for field in board.AGENT_FIELDS + board.TASK_FIELDS + ("id",):
        assert re.search("[\u0590-\u05ff]", table[f"field_{field}"]), field
    p = live(agents=[], tasks=[task_file(doing="x" * 300, updated="yesterday", owner=5)])
    assert p.one("p", cls="card__fault")["text"] == "שדה לא תקין: תיאור העבודה, אחראי, זמן העדכון"
    assert not re.search("[a-z]", p.one("p", cls="card__fault")["text"])


def test_s4_the_faults_banner_says_its_point_once():
    for key in ("banner_faults", "banner_faults_one"):
        assert he(key).count("לא תקין") == 1
    p = live(agents=[], tasks=[task_file(doing="x" * 300), task_file(name="T-009 עוד", updated="?")])
    assert p.one("p", data_banner="faults")["text"] == "לתשומת לב: שדה לא תקין ב-2 קבצים."
