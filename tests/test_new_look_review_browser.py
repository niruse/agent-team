"""What the release review of the new look found on cf88dc0, each with the test that would have caught it."""

import json
from datetime import datetime, timedelta, timezone

import pytest

from tests.conftest import agent_file, task_file
from tests.test_axe_browser import keep, lang  # noqa: F401  (`lang`: the page's language, a fixture)
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_clear_view_browser import BY_STICK, ENTER, VIEW, WORD, _clear_view, look, over, push, wrong  # noqa: F401  (`_clear_view`, `look`: fixtures)
from tests.test_office_browser import Office, clean, near, say, whole_team

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")


def seen(result) -> list:
    return [one for one in result["probes"] if one is not None]


def test_moving_the_joysticks_ends_when_the_window_becomes_too_low_for_them():
    """There was nothing left to move, the bar stayed, and the next tap was a fault of the page."""
    state = "[document.querySelector('#placing').open, document.querySelector('#stick').checkVisibility(), document.querySelector('#menu-open').checkVisibility()]"
    with Office() as office:
        result = office.run([{"goto": "/office"}, *BY_STICK, ENTER, {"touchEl": "#place-sticks", "wait": 400}, {"probe": state}, {"size": [568, 230]}, {"touch": [150, 180]}, {"wait": 500}, {"probe": state},
                             {"touchEl": "#menu-open"}, {"probe": "document.querySelector('#menu').open"}, {"touchEl": "#menu [data-close]"}, {"size": [568, 400]}, {"wait": 500}, {"probe": state}], viewport="568x320", TOUCH="1")
    moving, low, menu, again = seen(result)
    assert moving == [True, True, True] and low == [False, False, True] and menu is True and again == [False, True, True] and clean(result) == []


@pytest.mark.parametrize("missing", ["no 3D", "office-look.js", "office-wall.js"])
def test_the_filter_of_the_list_filters_or_is_not_there(lang, missing):
    """It took the choice and showed everybody."""
    env = {"NOWEBGL": "1"} if missing == "no 3D" else {"BLOCK": missing}
    state = "({ rows: document.querySelectorAll('#panel .row').length, show: document.querySelector('#show').checkVisibility(), chosen: document.querySelector('input[name=show]:checked').value })"
    pick = {"touchElIf": "#show label:has(input[value=late])"}       # (by a finger: a sheet takes no press that did not begin on it)
    with Office(feature_new_look=True, **whole_team()) as office:
        everybody, late, by_address = seen(office.run([{"goto": "/office"}, {"wait": 500}, {"touchEl": "#everyone"}, {"probe": state}, pick, {"probe": state}, {"goto": "/office?show=late", "wait": 500}, {"touchEl": "#everyone"}, {"probe": state}], TOUCH="1", **env))
    assert everybody["rows"] > 5
    if missing == "office-wall.js":
        assert not everybody["show"] and late["rows"] == by_address["rows"] == everybody["rows"]
    else:
        assert everybody["show"] and late["chosen"] == by_address["chosen"] == "late" and 0 < late["rows"] == by_address["rows"] < everybody["rows"]


@pytest.mark.parametrize("inside", [False, True], ids=["above", "inside"])
def test_the_names_are_back_at_once_after_hide_everything(look, inside):
    """In WebKit they came back only with the next movement."""
    names = "window.__office.view().names.map((n) => n.id).sort()"
    with Office(**whole_team()) as office:
        before, bare, after = seen(office.run([{"goto": "/office"}, *BY_STICK, *([ENTER] if inside else []), {"probe": names}, {"touchEl": "#hide-all"}, {"probe": names}, {"touchEl": "#menu-open"}, {"probe": names}], TOUCH="1"))
    assert before and bare == [] and after == before


@pytest.mark.parametrize("sticks", [False, True], ids=["tap", "joysticks"])
def test_turning_the_phone_from_above_sets_the_buttons_out_as_on_arrival(look, sticks):
    """They kept the places of a plan that is zoomed in: minus and plus stood 48 px from their corner."""
    where = "({ mode: document.querySelector('#view-buttons').dataset.mode, at: ['in', 'out'].map((w) => { const r = document.querySelector('[data-view=' + w + ']').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top)]; }) })"
    start = [{"goto": "/office"}, *(BY_STICK if sticks else [])]
    with Office() as office:
        turned = seen(office.run([*start, {"size": [844, 390]}, {"wait": 700}, {"probe": where}], viewport="390x844", TOUCH="1"))[-1]
        arrived = seen(office.run([*start, {"probe": where}], viewport="844x390", TOUCH="1"))[-1]
    assert turned == arrived and turned["mode"] == "whole"


def test_the_quick_button_steps_back_also_after_a_finger_left_the_focus_on_it():
    with Office() as office:
        result = office.run([{"goto": "/office"}, *BY_STICK, {"touchEl": "#quick", "wait": 1300}, {"probe": "document.activeElement.id"}, push(900, "")], viewport="852x295", TOUCH="1")
    focus, walked = seen(result)[-2:]
    assert focus == "quick" and walked == [1, 0, 1]


@pytest.mark.parametrize("letters", ["", "DejaVu Sans"], ids=["these letters", "wide letters"])
@pytest.mark.parametrize("viewport, whole", [("375x600", 2), ("320x568", 1)])
def test_on_a_small_phone_the_filters_take_one_line_and_people_are_seen(lang, viewport, whole, letters):
    boxes = """(() => { const box = (e) => { const r = e.getBoundingClientRect(); return [r.top, r.bottom, r.width]; };
      return { rows: [...document.querySelectorAll('#panel .row')].map(box), foot: box(document.querySelector('#panel .sheet__rest'))[0], show: [...document.querySelectorAll('.show label')].map(box) }; })()"""
    with Office(feature_new_look=True, **whole_team()) as office:
        one = seen(office.run([{"goto": "/office"}, {"touchEl": "#everyone"}, {"probe": boxes}], viewport=viewport, TOUCH="1", LETTERS=letters))[-1]
    assert len({round(top) for top, _, _ in one["show"]}) == 1 and all(bottom - top >= 43.5 and wide >= 43.5 for top, bottom, wide in one["show"])
    assert sum(bottom <= one["foot"] + 2 for _, bottom, _ in one["rows"]) >= whole


HINT = "(() => { const e = document.querySelector('#walk-hint'), r = e.getBoundingClientRect(), line = parseFloat(getComputedStyle(e).lineHeight); return { seen: e.checkVisibility(), left: r.left, right: r.right, top: r.top, bottom: r.bottom, lines: Math.round((r.height - 10) / line), names: window.__office.view().names }; })()"


@pytest.mark.parametrize("viewport", ["667x331", "390x844"])
def test_no_name_stays_under_the_hint_when_it_appears(look, viewport):
    """The names of that moment were placed before it was there, and nothing moved them until something else did."""
    first = {"probe": "(async () => { document.querySelector('#view-toggle').click(); const hint = document.querySelector('#walk-hint'), frame = () => new Promise(requestAnimationFrame); for (let i = 0; i < 400 && hint.hidden; i++) { await frame(); } for (let i = 0; i < 40; i++) { await frame(); } })()", "wait": 900}
    with Office(**whole_team()) as office:
        one = seen(office.run([{"goto": "/office"}, first, {"probe": HINT}], viewport=viewport, TOUCH="1"))[-1]
    assert one["seen"] and one["names"] and [n["id"] for n in one["names"] if over(one, n)] == []


@pytest.mark.parametrize("letters", ["", "DejaVu Sans"], ids=["these letters", "wide letters"])
def test_the_hint_is_one_line_on_a_phone(lang, letters):
    with Office() as office:
        assert seen(office.run([{"goto": "/office"}, ENTER, {"probe": HINT}], viewport="390x844", TOUCH="1", LETTERS=letters))[-1]["lines"] == 1


def test_sideways_the_quick_button_has_its_word_with_joysticks_too_until_it_was_pressed(lang):
    with Office() as office:
        first, view, pressed = seen(office.run([{"goto": "/office"}, *BY_STICK, {"probe": WORD}, {"probe": VIEW}, {"touchEl": "#quick", "wait": 1300}, {"probe": WORD}], viewport="750x295", TOUCH="1"))
    assert first["word"] == say("office_view_walk") and first["inside"] and wrong(view) == [] and pressed["word"] == ""
    stick = next(c for c in view["own"] if c["name"] == "stick")
    assert stick["right"] - stick["left"] >= 88


def test_a_deadline_in_another_year_says_which_year(lang):
    """On the card and on the list page, before and after the script wrote it again."""
    far = iso(500 * 86400)
    with Office(tasks=[task_file(name="T-001 Far away", owner="developer", deadline=far, updated=iso(-60))]) as office:
        card, server = seen(office.run([{"goto": "/office"}, {"probe": "(() => { location.hash = '#a-developer'; })()", "wait": 900}, {"probe": "document.querySelector('#card .card__tasks time').textContent"},
                                        {"probe": "(async () => new DOMParser().parseFromString(await (await fetch('/')).text(), 'text/html').querySelector('.section.tasks time, section.tasks time').textContent)()"}]))
    assert far[:4] in card and far[:4] in server


def test_todays_wall_after_a_change_of_language_is_seen_from_the_other_end():
    """It is written from the other end, and the visitor was left before its empty side."""
    pose = "(({ x, z, yaw }) => [x, z, yaw])(window.__office.visitor())"
    with Office(feature_new_look=False) as office:
        before, after = seen(office.run([{"goto": "/office?lang=he"}, {"click": "#ceo-go", "wait": 1500}, {"press": "Escape", "wait": 900}, {"probe": pose}, {"probe": "(() => { document.querySelector('.lang__option[lang=en]').click(); })()", "wait": 3000}, {"probe": pose}], viewport="390x844", TOUCH="1"))
    assert near(after[0], 8 - before[0], 0.02) and near(after[1], before[1], 0.02) and near(after[2], -before[2], 0.02)


@pytest.mark.parametrize("new", [True, False], ids=["new", "today"])
def test_new_years_eve(lang, new):
    """On 31 December every new deadline is in another year: it has its day and its hour, and no year. 400 days away it has the year. The same on both pages,
    and on the CEO's screen the hour is whole on a phone."""
    eve = datetime(2026, 12, 31, 18, 0, tzinfo=timezone.utc)
    at = lambda **away: (eve + timedelta(**away)).isoformat()
    near_by, far = at(days=3), at(days=400)
    agents = [agent_file(name=name, role=name, state="blocked", task=task, doing="Work", updated=at(minutes=-1)) for name, task in (("anna", "T-001"), ("boris", "T-002"))]
    tasks = [task_file(name=f"T-00{n} Something to finish", owner=owner, status="blocked", deadline=when, expected=when, started=at(hours=-1), updated=at(minutes=-1)) for n, (owner, when) in enumerate((("anna", near_by), ("boris", far)), 1)]
    listed = "(root) => [...root.querySelectorAll('.card.task .fact--deadline time')].map((e) => e.textContent)"
    card = "document.querySelector('#card .card__tasks time').textContent"
    steps = [{"goto": "/office"}, {"probe": f"(async () => ({listed})(new DOMParser().parseFromString(await (await fetch('/')).text(), 'text/html')))()"}]
    for name in ("anna", "boris"):
        steps += [{"probe": f"(() => {{ location.hash = '#a-{name}'; }})()", "wait": 600}, {"probe": card}]
    steps += [{"press": "Escape", "wait": 400}, {"click": "#ceo-go", "wait": 1500}, {"probe": "window.__office.screen_() && window.__office.screen_().words.map((w) => w[0])"},
              {"probe": "(() => { location.href = '/'; })()", "wait": 1500}, {"waitPoll": True}, {"wait": 300}, {"probe": f"({listed})(document)"}]
    with Office(agents=agents, tasks=tasks, feature_new_look=new) as office:
        office.app.state.store._now = lambda: eve
        found = seen(office.run(steps, viewport="390x844"))
    sent, first, second, written = found[0], found[1], found[2], found[-1]
    short, full = ("3 Jan 20:00", "4 Feb 2028 20:00") if lang == "en" else ("03.01 20:00", "04.02.2028 20:00")
    assert [first, second] == sent == written == [short, full]
    if new:
        lines = [word for word in found[3] if word.startswith(say("label_deadline"))]
        assert lines and all(word.endswith("20:00") for word in lines), found[3]
        assert say("wall_finish").replace("{time}", short) in found[3]


def test_the_number_of_notices_lies_on_no_letter(lang):
    boxes = "['#menu-open .hud__word', '.menu__count'].map((q) => { const r = document.querySelector(q).getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }; })"
    for text in (100, 150, 200):
        with Office() as office:
            office.source.mode = "demo"
            word, count = seen(office.run([{"goto": "/office"}, keep('{"text": %d}' % text), {"goto": "/office"}, {"probe": boxes}], viewport="1280x800"))[-1]
        assert word["right"] > word["left"] and count["right"] > count["left"] and not over(word, count, 0), text


@pytest.mark.parametrize("letters", ["", "DejaVu Sans"], ids=["these letters", "wide letters"])
@pytest.mark.parametrize("choice", ["{}", '{"spacing": true}', '{"text": 150}', '{"text": 200}'])
def test_every_filter_of_the_list_is_whole_when_it_is_chosen(lang, choice, letters):
    """In a line that could be moved sideways without saying so, 3% of the last one was seen (the accessibility review of 2026-12-30). Without 3D: only the list is asked."""
    state = """(() => { const one = document.activeElement.closest('label'), panel = document.querySelector('#panel').getBoundingClientRect(), r = one.getBoundingClientRect(), head = document.querySelector('#panel .sheet__head').getBoundingClientRect(), foot = document.querySelector('#panel .sheet__rest').getBoundingClientRect(), word = document.createRange(); word.selectNodeContents(one); const w = word.getBoundingClientRect(), row = document.querySelector('#show');
      return { value: one.querySelector('input').value, whole: r.left >= panel.left && r.right <= panel.right && r.top >= head.bottom - 1 && r.bottom <= foot.top + 1, words: w.left >= r.left - 0.5 && w.right <= r.right + 0.5, moves: row.scrollWidth - row.clientWidth, page: document.documentElement.scrollWidth - innerWidth, sheet: document.querySelector('#panel').scrollWidth - document.querySelector('#panel').clientWidth, high: r.height }; })()"""
    sizes = [(320, 568), (360, 740), (390, 844), (375, 600), (667, 331), (844, 340)]
    with Office(feature_new_look=True, **whole_team()) as office:
        steps = [{"goto": "/office"}, keep(choice), {"goto": "/office?show=resting"}, {"probe": "(() => { document.querySelector('#everyone').click(); })()", "wait": 750}, {"focus": "#show input:checked"}]
        for size in sizes:                                 # (the arrows do not go round in WebKit)
            steps += [{"size": size}, {"press": ["ArrowUp"] * 3}, {"probe": state}, *[one for _ in range(3) for one in ({"press": "ArrowDown"}, {"probe": state})]]
        found = seen(office.run(steps, viewport="320x568", TOUCH="1", NOWEBGL="1", LETTERS=letters))
    assert len(found) == 4 * len(sizes)
    for i, one in enumerate(found):
        assert one["value"] == ("all", "late", "working", "resting")[i % 4] and one["whole"] and one["words"] and one["high"] >= 43.5, (sizes[i // 4], one)
        assert one["moves"] <= 0 and one["page"] <= 0 and one["sheet"] <= 0, (sizes[i // 4], one)


# For each of these people in turn, the card opened: the name over the head, the face, and the card. Still is what stays the same
# over drawn pictures, not over time: on a busy machine one picture takes longer than the whole wait.
VISITS = """(async () => { const pause = (ms) => new Promise((done) => setTimeout(done, ms)), card = document.querySelector('#card'), out = []; const still = async () => { for (let i = 0, last = ''; i < 60; i++) { await pause(50); await new Promise(requestAnimationFrame); const now = JSON.stringify([window.__office.visitor(), window.__office.slide()]); if (now === last && i > 8) { break; } last = now; } await pause(120); };
  for (const id of %s) { location.hash = '#a-' + id; await still(); const v = window.__office.view(), name = v.names.find((n) => n.id === id), one = v.people.find((p) => p.id === id), box = card.getBoundingClientRect(), f = window.__office.figures().find((g) => g.id === id);
    out.push({ id, name: name && { full: name.full, mark: name.mark, left: name.left, right: name.right, top: name.top, bottom: name.bottom }, face: one.face, text: f.bubble && f.bubble.w, away: Math.hypot(f.x - window.__office.visitor().x, f.z - window.__office.visitor().z), sheet: { top: box.top, left: box.left, right: box.right, bottom: box.bottom } }); card.close(); await pause(500); }
  return out; })()"""


@pytest.mark.parametrize("letters", ["", "DejaVu Sans"], ids=["these letters", "wide letters"])
@pytest.mark.parametrize("viewport", ["667x331", "750x295", "1280x800"])
def test_the_person_of_the_card_keeps_the_bubble_whoever_is_far_behind(lang, viewport, letters):
    """Its place was refused for the head of somebody late at the other end of the office, and the small tag beside it read as another's."""
    with Office(feature_new_look=True, **whole_team()) as office:
        who = seen(office.run([{"goto": "/office"}, {"probe": "window.__office.figures().map((f) => f.id)"}], viewport=viewport))[-1][:14]
        found = seen(office.run([{"goto": "/office"}, {"probe": VISITS % json.dumps(who)}], viewport=viewport, TOUCH="1", LETTERS=letters))[-1]
    assert len(found) == len(who) and all(one["name"] for one in found)
    assert [one["id"] for one in found if one["away"] >= 1.2 and not one["name"]["full"]] == []       # (beside the buttons it moves aside, and its words get smaller)
    for one in found:                                          # and it is still over this head, not beside it
        assert one["name"]["left"] <= (one["face"]["left"] + one["face"]["right"]) / 2 <= one["name"]["right"], one


@pytest.mark.parametrize("viewport", ["375x600", "390x664", "320x568"])
def test_the_face_is_whole_over_the_card_and_the_name_over_the_face(lang, viewport):
    with Office(feature_new_look=True, **whole_team()) as office:
        who = seen(office.run([{"goto": "/office"}, {"probe": "window.__office.figures().map((f) => f.id)"}], viewport=viewport))[-1][:14]
        found = seen(office.run([{"goto": "/office"}, {"probe": VISITS % json.dumps(who)}], viewport=viewport, TOUCH="1"))[-1]
    for one in found:
        chin = 0.1 * (one["face"]["bottom"] - one["face"]["top"])       # (its lower edge is under the chin: the eyes and the mouth are what is asked for)
        assert one["name"] and one["face"]["bottom"] - chin <= one["sheet"]["top"], (viewport, one)
        assert one["name"]["top"] >= -1 and one["name"]["bottom"] <= one["face"]["bottom"], (viewport, one)


EYE = {"colours": [120, 70, 180, 120], "tries": 6}         # a part of the picture without buttons, in both ways of holding the phone


@pytest.mark.parametrize("card", [False, True], ids=["above", "card"])
def test_the_office_is_there_at_once_after_the_phone_was_turned(look, card):
    """In WebKit it was empty for up to five seconds, until the next look at the board, which is paused here: nothing else draws, and the old page
    stays empty for good. Turned twice, then the browser's bar goes and comes. Looked at 0.15 s after each, and again until it is there: WebKit shows
    the second picture and not the first, and on a slow machine without a graphics card each takes 0.2 s."""
    opened = [{"probe": "(() => { location.hash = '#a-developer'; })()", "wait": 1500}] if card else []
    sizes = [[600, 375], [375, 600], [600, 375], [375, 600], [375, 540], [375, 600]]
    with Office() as office:
        steps = [{"goto": "/office"}, {"probe": "(() => { localStorage.setItem('board-refresh-paused', '1'); })()"}, {"goto": "/office", "wait": 1500}, *opened, EYE]
        for size in sizes:
            steps += [{"turn": size}, EYE]
        found = seen(office.run(steps, viewport="375x600", TOUCH="1", DPR="2"))
    assert len(found) == 1 + len(sizes) and all(colours > 12 for colours in found), found


def test_coming_back_from_another_app_draws_the_office_again():
    """While the refresh is paused nothing else did."""
    count = "(async () => { window.__drawn = 0; const real = WebGL2RenderingContext.prototype.clear; WebGL2RenderingContext.prototype.clear = function (what) { window.__drawn += 1; return real.call(this, what); }; const pause = (ms) => new Promise((done) => setTimeout(done, ms)), out = []; for (let i = 0, last = -1; i < 40 && last !== window.__drawn; i++) { last = window.__drawn; await pause(700); } window.__drawn = 0; await pause(400); out.push(window.__drawn); document.dispatchEvent(new Event('visibilitychange')); await pause(200); out.push(window.__drawn); window.__drawn = 0; window.dispatchEvent(new Event('pageshow')); await pause(200); out.push(window.__drawn); return out; })()"
    with Office() as office:
        rest, back, shown = seen(office.run([{"goto": "/office"}, {"probe": "(() => { localStorage.setItem('board-refresh-paused', '1'); })()"}, {"goto": "/office", "wait": 2000}, {"probe": count}], viewport="390x844"))[-1]
    assert rest == 0 and back >= 2 and shown >= 2


WALKED = "(() => { localStorage.setItem('office-display', '{\"walked\": true}'); })()"


def test_the_person_just_visited_keeps_the_bubble_and_nobody_elses_mark_stands_under_it(lang):
    """The "!" of somebody stuck at the other end stood between a head and its bubble; and once the card was closed, a small tag was on the colleague's head.
    The hint on how to walk is over: it stands where a bubble would be, and while it does a tag with a line to the head is right."""
    probe = """(async () => { const pause = (ms) => new Promise((done) => setTimeout(done, ms)), card = document.querySelector('#card'), out = [];
      const look = (id, open) => { const v = window.__office.view(), f = window.__office.figures().find((g) => g.id === id), at = window.__office.visitor(); out.push({ id, open, names: v.names, face: v.people.find((p) => p.id === id).face, away: Math.hypot(f.x - at.x, f.z - at.z) }); };
      const still = async () => { for (let i = 0, last = ''; i < 60; i++) { await pause(50); await new Promise(requestAnimationFrame); const now = JSON.stringify([window.__office.visitor(), window.__office.slide()]); if (now === last && i > 8) { break; } last = now; } await pause(120); };
      for (const id of %s) { location.hash = '#a-' + id; await still(); look(id, true); card.close(); await still(); look(id, false); }
      return out; })()"""
    with Office(feature_new_look=True, **whole_team()) as office:
        who = seen(office.run([{"goto": "/office"}, {"probe": "window.__office.figures().map((f) => f.id)"}], viewport="667x331"))[-1][:14]
        found = seen(office.run([{"goto": "/office"}, {"probe": WALKED}, {"goto": "/office"}, {"probe": probe % json.dumps(who)}], viewport="667x331", TOUCH="1"))[-1]
    assert len(found) == 2 * len(who)
    for one in found:
        own, face = next(n for n in one["names"] if n["id"] == one["id"]), one["face"]
        assert own["full"] or one["away"] < 1.2, (one["id"], one["open"])
        gap = {"left": face["left"], "right": face["right"], "top": own["bottom"], "bottom": (face["top"] + face["bottom"]) / 2}
        assert not own["full"] or [n["id"] for n in one["names"] if n["mark"] and over(gap, n)] == [], (one["id"], one["open"])


@pytest.mark.parametrize("viewport", ["568x320", "750x295"])
@pytest.mark.parametrize("text", [150, 200])
def test_in_a_low_window_the_filter_with_the_focus_is_whole(lang, viewport, text):
    """WebKit brought the small circle into sight and left the words under "More below" (the accessibility review of 9f741de)."""
    state = """(() => { const r = document.activeElement.closest('label').getBoundingClientRect(); return { value: document.activeElement.value, top: r.top - document.querySelector('#panel .sheet__head').getBoundingClientRect().bottom, bottom: document.querySelector('#panel .sheet__rest').getBoundingClientRect().top - r.bottom }; })()"""
    with Office(feature_new_look=True, **whole_team()) as office:
        steps = [{"goto": "/office"}, keep('{"text": %d}' % text), {"goto": "/office"}, {"probe": "(() => { document.querySelector('#everyone').click(); })()", "wait": 750}, {"focus": "#show input:checked"}, {"probe": state}]
        found = seen(office.run(steps + [one for _ in range(3) for one in ({"press": "ArrowDown"}, {"probe": state})], viewport=viewport, TOUCH="1", NOWEBGL="1"))
    assert [one["value"] for one in found] == ["all", "late", "working", "resting"]
    assert all(one["top"] >= -1 and one["bottom"] >= -1 for one in found), found


def test_a_size_told_one_frame_later_is_no_fault():
    """Chromium says so when the phone is turned back with a card open, and the page said that something was wrong with it."""
    tell = "(() => { dispatchEvent(new ErrorEvent('error', { message: %r })); return document.querySelector('[data-banner=script]').hidden; })()"
    with Office() as office:
        assert seen(office.run([{"goto": "/office"}, {"probe": tell % "ResizeObserver loop completed with undelivered notifications."}, {"probe": tell % "x is not defined"}]))[-2:] == [True, False]


TO = "(async () => { const told = new Promise((done) => addEventListener('hashchange', done, { once: true })); location.hash = '#a-%s'; await told; const at = window.__office.visitor(), veil = document.querySelector('.veil'); return { veil: Boolean(veil), high: at.y, card: document.querySelector('#card').open }; })()"


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("who", ["accessibility-and-privacy", "advertising-specialist"])
def test_on_the_way_from_the_plan_to_somebody_the_picture_is_never_empty(who, scheme):
    """The view flew there, and the strip over the card showed the sky or the ground outside the walls for most of the way (the mobile tester,
    2026-12-31). What is on the screen over the card, again and again in the first second: one colour in the sky, dozens in the office."""
    with Office(feature_new_look=True, **whole_team()) as office:
        looks, high, veils = seen(office.run([{"goto": "/office", "waitStill": True}, {"during": "(() => { location.hash = '#a-%s'; })()" % who, "part": [0, 64, 375, 80], "ms": 1000},
                                              {"probe": "window.__office.visitor().y"}, {"probe": "document.querySelectorAll('.veil').length"}], viewport="375x600", TOUCH="1", SCHEME=scheme))
    assert len(looks) >= 5 and min(looks) > 12, str(looks)
    assert high < 2 and veils == 0


@pytest.mark.parametrize("how", ["REDUCED", "still"])
def test_with_motion_stopped_the_way_to_somebody_is_a_plain_cut(how):
    env = {"REDUCED": "1"} if how == "REDUCED" else {}
    with Office(feature_new_look=True, **whole_team()) as office:
        there = seen(office.run([{"goto": "/office"}, keep('{"still": %s}' % ("true" if not env else "false")), {"goto": "/office", "waitStill": True}, {"probe": TO % "accessibility-and-privacy"}], viewport="375x600", TOUCH="1", **env))[-1]
    assert there["high"] < 2 and there["card"] and not there["veil"]


def test_at_eye_level_a_short_way_is_walked_with_the_eyes_and_a_long_one_is_not():
    """More than 8 m the view went through the walls."""
    look = "(() => { const at = window.__office.visitor(); return [at.x, at.z, Boolean(document.querySelector('.veil'))]; })()"
    with Office() as office:
        steps = [{"goto": "/office"}, {"probe": "window.__office.put(4, 13, 0)"}, {"wait": 300}, {"probe": TO % "developer"}, {"wait": 1200}, {"probe": look}, {"press": "Escape", "wait": 600},
                 {"probe": "window.__office.put(28, 22, 0)"}, {"wait": 300}, {"probe": TO % "developer"}, {"probe": look}]
        near, stood, far, there = [one for one in seen(office.run(steps, viewport="375x600", TOUCH="1")) if one]
    assert not near["veil"] and far["veil"]
    assert abs(there[0] - stood[0]) < 0.01 and abs(there[1] - stood[1]) < 0.01       # and there at once, at the same place


def test_the_still_picture_of_a_fade_gives_its_memory_back():
    """WebKit kept 220 MB after a hundred quick visits: a canvas that is only taken away keeps its size (the performance tester, 2026-12-31)."""
    hurry = """(async () => { const all = new Set(), pause = (ms) => new Promise((done) => setTimeout(done, ms));
      new MutationObserver((list) => list.forEach((one) => one.addedNodes.forEach((node) => { if (node.className === 'veil') { all.add(node); } }))).observe(document.querySelector('#stage'), { childList: true });
      for (const wait of [0, 60, 900]) { window.__office.put(28, 22, 0); location.hash = '#a-developer'; await new Promise((done) => addEventListener('hashchange', done, { once: true })); await pause(wait); document.querySelector('#card').close(); await pause(30); }
      await pause(900); return [...all].map((one) => [one.isConnected, one.width, one.height]); })()"""
    with Office() as office:
        found = seen(office.run([{"goto": "/office"}, {"click": "#quick", "wait": 1300}, {"probe": hurry}]))[-1]
    assert len(found) == 3 and all(one == [False, 0, 0] for one in found), found


@pytest.mark.parametrize("held", ["office.css:1500", "office.css:4500", "board.css:1500"], ids=["late", "later than the page waits", "the letters late"])
def test_a_stylesheet_that_comes_late_leaves_no_grey_office(look, held):
    """WebKit runs the script before the stylesheets are there: every colour was missing, and the whole office stayed grey, about once in seven
    first loads (seen on the live demo, 2026-12-31). The picture must be the same as when nothing is late."""
    state = "[window.__office.visitor(), window.__office.texts().colors, window.__office.texts().font, document.querySelector('#scene').width, document.querySelector('.huds').dataset.level]"
    steps = [{"goto": "/office"}, {"wait": 2500}, {"probe": state}, {"colours": [0, 64, 390, 560]}]
    with Office(**whole_team()) as office:
        usual, late = office.run(steps), office.run(steps, HOLD=held)
    (as_usual, many), (as_late, seen_) = usual["probes"], late["probes"]
    assert as_late == as_usual and abs(seen_ - many) <= 0.1 * many and many > 100 and clean(late) == clean(usual)       # (WebKit names the style that the test tool puts in for a picture)


def test_a_stylesheet_that_never_comes_leaves_words_and_a_way_on(look):
    state = "(() => ({ words: document.querySelector('#no-3d').checkVisibility(), link: document.querySelector('#no-3d a').getAttribute('href'), waiting: document.querySelector('#skeleton').checkVisibility(), scene: document.querySelector('#scene').checkVisibility() }))()"
    with Office() as office:
        found = seen(office.run([{"goto": "/office"}, {"wait": 4500}, {"probe": state}], BLOCK="office.css"))[-1]
    assert found == {"words": True, "link": "/", "waiting": False, "scene": False}


# ---- a file that does not come (2026-12-31) ----

CHOSEN = {"probe": """(() => { localStorage.setItem('office-a11y', '{"text": 130, "links": true}'); })()"""}
HEARD = "(() => { const note = document.querySelector('[data-banner=a11y]'), live = document.querySelector('#live'), menu = document.querySelector('#menu-open'); return { hidden: note.hidden, words: note.textContent.trim(), live: live ? live.textContent : null, role: note.getAttribute('role'), button: menu ? menu.getAttribute('aria-label') + ' ' + document.querySelector('#alert').getAttribute('aria-label') + ' ' + document.querySelector('#alert').textContent : null, fault: (document.querySelector('[data-banner=script]') || { hidden: true }).hidden }; })()"


@pytest.mark.parametrize("path", ["/office", "/", "/nothing"], ids=["office", "list", "error page"])
@pytest.mark.parametrize("missing", ["a11y.css", "a11y-first.js"])
def test_whoever_chose_something_is_told_when_it_could_not_be_loaded(lang, missing, path):
    words = say("live_a11y_failed")
    with Office() as office:
        plain, chosen = [office.run([{"goto": "/"}, *first, {"goto": path}, {"wait": 3500}, {"probe": HEARD}], BLOCK=missing, viewport="390x844")["probes"][-1] for first in ([], [CHOSEN])]
        right = office.run([{"goto": "/"}, CHOSEN, {"goto": path}, {"wait": 1000}, {"probe": HEARD}], viewport="390x844")["probes"][-1]
    assert plain["hidden"] and right["hidden"] and plain["fault"] and chosen["fault"]                    # nothing is missing for whoever chose nothing
    assert not chosen["hidden"] and chosen["words"] == words
    assert chosen["role"] == "alert" if chosen["live"] is None else words.rstrip(".") in chosen["live"]
    assert path != "/office" or words.rstrip(".") in chosen["button"], chosen                               # on the picture too, not only behind the menu's number


@pytest.mark.parametrize("env", [{"BLOCK": "office.css"}, {"BLOCK": "board.css"}, {"NOWEBGL": "1"}, {"BLOCK": "vendor/three"}], ids=["colours", "letters", "no WebGL", "library"])
def test_without_the_office_it_is_said_what_is_there_instead(lang, env):
    state = "({ live: document.querySelector('#live').textContent, fault: document.querySelector('[data-banner=script]').hidden, words: document.querySelector('#stage').innerText })"
    with Office() as office:
        found = seen(office.run([{"goto": "/office"}, {"wait": 4500}, {"probe": state}], **env))[-1]
    assert say("live_no_3d").rstrip(".") in found["live"] and say("banner_script").split(":")[0] not in found["live"] and found["fault"], found
    assert say("office_no_3d").split(".")[0] in found["words"] and say("office_loading") not in found["words"]


def test_a_missing_file_that_has_nothing_to_do_with_the_scene_does_not_hold_it_back():
    """The failure was over before the page listened, so it waited its three seconds (the QA tester on 40204a3)."""
    clock = {"probe": "(async () => { while (document.querySelector('#scene').hidden) { await new Promise((done) => setTimeout(done, 20)); } return performance.now(); })()"}
    with Office() as office:
        usual, missing = [min(seen(office.run([{"goto": "/office"}, clock], **env))[-1] for _ in range(2)) for env in ({}, {"BLOCK": "sheets.css"})]
    assert missing - usual < 1800, (usual, missing)


@pytest.mark.parametrize("sheet", ["card", "menu"])
@pytest.mark.parametrize("many", [5, 10, 30])
@pytest.mark.parametrize("viewport", ["390x844", "667x331", "750x295"])
def test_whoever_can_be_seen_and_is_late_or_stuck_has_a_mark_and_nobody_else(viewport, many, sheet):
    """After a card was closed some had no mark at all (the QA tester on 40204a3); and then people behind an open card had theirs in the narrow picture
    beside it, on another's name, 440 px from their place, several on one spot (the usability tester on 1068490)."""
    ids = [f"p{i:02}" for i in range(49)]
    agents = [agent_file(name=one, role=f"Role number {i}", dept=f"D{i % 7}", state="working" if i % 49 < many * 4 // 5 else ("blocked" if i < many else "idle"), task=f"T-9{i:02}", doing="x", updated=iso(-60)) for i, one in enumerate(ids)]
    tasks = [task_file(name=f"T-9{i:02} x", owner=ids[i], deadline=iso(-600 - i), updated=iso(-60)) for i in range(many * 4 // 5)]
    open_, close = ("location.hash = '#a-' + id;", "document.querySelector('#card').close();") if sheet == "card" else ("location.hash = '#a-' + id; await still(); document.querySelector('#card').close(); await still(); document.querySelector('#a11y-open').click();", "document.querySelector('#a11y').close();")
    probe = """(async () => { const pause = (ms) => new Promise((done) => setTimeout(done, ms)), out = [];
      const still = async () => { for (let i = 0, last = ''; i < 60; i++) { await pause(50); await new Promise(requestAnimationFrame); const now = JSON.stringify([window.__office.visitor(), window.__office.slide()]); if (now === last && i > 8) { break; } last = now; } await pause(120); };
      const look = (id, open) => { const v = window.__office.view(), all = window.__office.figures(), feet = window.__office.points(all.map((f) => [f.x, 0, f.z])), sheet = document.querySelector('dialog[open]'), box = sheet && sheet.getBoundingClientRect();
        out.push({ id, open, names: v.names, people: v.people.map((p) => { const i = all.findIndex((f) => f.id === p.id); return { ...p, feet: feet[i].y, half: (p.chest.right - p.chest.left) * 0.75, x: (p.chest.left + p.chest.right) / 2 }; }), sheet: box && { left: box.left, right: box.right, top: box.top, bottom: box.bottom } }); };
      for (const id of %s) { %s await still(); look(id, true); %s await still(); look(id, false); }
      return out; })()""" % (json.dumps([ids[0], ids[many // 2], ids[many - 1], ids[36], ids[41]]), open_, close)
    width, height = map(int, viewport.split("x"))
    with Office(feature_new_look=True, agents=agents, tasks=tasks) as office:
        found = seen(office.run([{"goto": "/office"}, {"probe": WALKED}, {"goto": "/office"}, {"probe": probe}], viewport=viewport, TOUCH="1"))[-1]
    assert len(found) == 10 and all(bool(one["sheet"]) == one["open"] for one in found)
    marks = 0
    for one in found:
        where, sheet_, named = (one["id"], one["open"]), one["sheet"], {n["id"]: n for n in one["names"]}
        hidden = lambda left, right, top, bottom: bool(sheet_) and sheet_["left"] <= left + 1 and sheet_["right"] >= right - 1 and sheet_["top"] <= top + 1 and sheet_["bottom"] >= bottom - 1
        for p in one["people"]:
            face, need = p["face"], p["late"] or p["stuck"]
            whole = face["left"] >= 0 and face["right"] <= width and face["top"] >= 0 and face["bottom"] <= height and (not sheet_ or not over(face, sheet_, 0))
            assert not (need and whole and face["depth"] > 0.3) or p["id"] in named, (where, p["id"])                     # whoever can be seen has one
            left, right, top, bottom = max(0, p["x"] - p["half"] - 3), min(width, p["x"] + p["half"] + 3), max(0, face["top"] - 0.4 * (face["bottom"] - face["top"]) - 3), min(height, p["feet"] + 3)
            if p["id"] in named and p["id"] != one["id"]:                                                                  # and whoever has one can be seen
                assert left < right and top < bottom and not hidden(left, right, top, bottom), (where, p["id"], named[p["id"]])
        for i, n in enumerate(one["names"]):                                                                               # none on another's name or mark
            assert [m["id"] for m in one["names"][i + 1:] if over(n, m, 1)] == [], (where, n)
        marks += sum(n["mark"] for n in one["names"])
        own, face = named.get(one["id"]), next(p["face"] for p in one["people"] if p["id"] == one["id"])
        if own and own["full"]:                                                                                            # nor on the visited face, nor between it and its bubble
            gap = {"left": face["left"], "right": face["right"], "top": own["bottom"], "bottom": (face["top"] + face["bottom"]) / 2}
            assert [n["id"] for n in one["names"] if n["id"] != one["id"] and over(gap, n)] == [], where
    assert marks or many < 30


def test_without_the_rule_of_the_clear_view_there_are_words_and_a_way_on(lang):
    """Without clear-view.js the script stopped at its first notice, and "Loading the office…" stayed for good (the code review of 1068490)."""
    state = "({ live: document.querySelector('#live').textContent, words: document.querySelector('#stage').innerText, link: document.querySelector('#no-3d a').checkVisibility(), menu: document.querySelector('#menu-open').checkVisibility() })"
    with Office() as office:
        found = seen(office.run([{"goto": "/office"}, {"wait": 500}, {"probe": state}], BLOCK="clear-view.js"))[-1]
    assert say("live_no_3d") == found["live"] and found["link"] and not found["menu"]
    assert say("office_no_3d").split(".")[0] in found["words"] and say("office_loading") not in found["words"]


def test_nothing_is_drawn_once_the_scene_was_given_up_on():
    """Opened in a tab behind, with office.css never coming, a strip of the picture appeared under the words when the tab came to the front (the code review)."""
    front = "(() => { window.behind = false; document.dispatchEvent(new Event('visibilitychange')); dispatchEvent(new Event('pageshow')); })()"
    with Office() as office:
        found = seen(office.run([{"goto": "/office"}, {"wait": 4500}, {"probe": front}, {"wait": 600}, {"probe": "[document.querySelector('#scene').hidden, document.querySelector('#no-3d').checkVisibility()]"}], BLOCK="office.css", BEHIND="1"))[-1]
    assert found == [True, True]


@pytest.mark.parametrize("missing", ["office.css", "board.css"])
def test_a_stylesheet_that_failed_is_not_waited_for(missing):
    """It had failed before the script listened, and cost the whole three seconds (the code review of 1068490)."""
    clock = {"probe": "performance.now()"}
    with Office() as office:
        usual, without = [min(seen(office.run([{"goto": "/office"}, clock], **env))[-1] for _ in range(2)) for env in ({}, {"BLOCK": missing})]
    assert without - usual < 1800, (usual, without)


@pytest.mark.parametrize("wait", [0, 60, 200, 400])
def test_page_down_on_the_way_into_the_ceo_room_turns_one_page(wait):
    """Until the visitor had arrived it did nothing (the translator on 1068490)."""
    press = """(async () => { document.querySelector('#menu').close?.(); location.hash = ''; document.querySelector('#ceo-go').click(); document.querySelector('#scene').focus(); await new Promise((done) => setTimeout(done, %d));
      document.querySelector('#scene').dispatchEvent(new KeyboardEvent('keydown', { code: 'PageDown', key: 'PageDown', bubbles: true, cancelable: true })); const at = window.__office.visitor(); return at.inCeoRoom; })()""" % wait
    with Office(feature_new_look=True, **whole_team()) as office:
        found = seen(office.run([{"goto": "/office?show=all", "waitStill": True}, {"probe": press}, {"waitStill": 20000}, {"probe": "window.__office.screen_().from"}], viewport="1280x800"))
    assert found[-1] == 0 and (wait or not found[-2]), found


def test_the_notice_of_the_error_page_stands_clear_of_the_words_under_it(lang):
    gap = "(() => { const note = document.querySelector('[data-banner=a11y]').getBoundingClientRect(), text = document.querySelector('.error__text').getBoundingClientRect(); return text.top - note.bottom; })()"
    with Office() as office:
        found = office.run([{"goto": "/"}, CHOSEN, {"goto": "/nothing"}, {"wait": 1000}, {"probe": gap}], BLOCK="a11y.css", viewport="390x844")["probes"][-1]
    assert found >= 8


def crowd(late=30, people=49):
    """A full board: so many of them late, four more stuck, the rest free, in seven departments."""
    ids = [f"p{i:02}" for i in range(people)]
    agents = [agent_file(name=one, role=f"Role number {i}", dept=f"Department {i % 7}", state="working" if i < late else ("blocked" if i < late + 4 else "idle"), task=f"T-9{i:02}", doing="x", updated=iso(-60)) for i, one in enumerate(ids)]
    return {"agents": agents, "tasks": [task_file(name=f"T-9{i:02} x", owner=ids[i], deadline=iso(-630 - 120 * i), updated=iso(-60)) for i in range(late)]}       # (two minutes apart: the order of who is later is the same at every look)


@pytest.mark.parametrize("late", [30, 45])
@pytest.mark.parametrize("viewport", ["852x295", "1280x800"])
def test_on_a_full_board_nothing_is_written_over_anything(viewport, late):
    """With 60 late people 28 pairs of marks lay on one another, and with 30 some on names (the reviews of 1068490)."""
    with Office(feature_new_look=True, **crowd(late)) as office:
        steps = [{"goto": "/office"}, {"probe": WALKED}, {"goto": "/office"}]
        for who in ("p00", "p07", "p40"):
            steps += [{"probe": f"(() => {{ location.hash = '#a-{who}'; }})()"}, {"waitStill": 20000}, {"probe": VIEW}, {"press": "Escape", "wait": 700}, {"waitStill": 20000}, {"probe": VIEW}]
        found = seen(office.run(steps, viewport=viewport, TOUCH="1"))
    assert len(found) == 6
    for v in found:
        assert [one for one in wrong(v) if one[0] in ("written over", "over one another", "name over a face")] == [], len(v["names"])


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_a_mark_or_name_of_somebody_far_away_opens_their_card(viewport):
    """More than 14 m away a press on it opened somebody else's card, or the last one's (the mobile tester on 1068490: 0 of 23)."""
    look = "(() => { const at = window.__office.visitor(), all = window.__office.figures(); return window.__office.view().names.map((n) => { const f = all.find((one) => one.id === n.id); return { id: n.id, x: (n.left + n.right) / 2, y: (n.top + n.bottom) / 2, away: Math.hypot(f.x - at.x, f.z - at.z) }; }); })()"
    there = [{"goto": "/office"}, {"probe": WALKED}, {"goto": "/office"}, {"click": "#quick", "wait": 1300}, {"probe": "window.__office.put(34, 23, 0.75)"}, {"wait": 500}]
    with Office(feature_new_look=True, **crowd()) as office:
        names = seen(office.run([*there, {"probe": look}], viewport=viewport, TOUCH="1"))[-1]
        far = sorted((one for one in names if one["away"] > 14), key=lambda one: -one["away"])[:4]
        opened = [office.run([*there, {"touch": [one["x"], one["y"]], "wait": 600}, {"probe": "document.querySelector('#card').open ? document.querySelector('#card').dataset.id : null"}], viewport=viewport, TOUCH="1")["probes"][-1] for one in far]
    assert len(far) >= 3 and opened == [one["id"] for one in far]


@pytest.mark.parametrize("choice, missing", [('{"font": true}', "board.css"), ("{}", "board.css")], ids=["readable letters", "usual letters"])
def test_without_the_main_stylesheet_the_loading_words_go_and_no_empty_button_is_there(choice, missing):
    """The readable letters bring letters of their own, so the page took everything for there; and the alert's "!" stood there without a word."""
    state = "({ words: document.querySelector('#stage').innerText, alert: document.querySelector('#alert').textContent, name: document.querySelector('#alert').getAttribute('aria-label') })"
    with Office() as office:
        found = seen(office.run([{"goto": "/"}, keep(choice), {"goto": "/office"}, {"wait": 4500}, {"probe": state}], BLOCK=missing))[-1]
    assert say("office_no_3d").split(".")[0] in found["words"] and say("office_loading") not in found["words"]
    assert found["alert"] == "" or found["name"], found


@pytest.mark.parametrize("show", ["all", "late", "working", "resting"])
@pytest.mark.parametrize("text", [100, 150, 200])
@pytest.mark.parametrize("letters", ["", "DejaVu Sans"], ids=["these letters", "wide letters"])
def test_every_text_on_the_wall_ends_inside_its_part(lang, text, show, letters):
    """"and 3 more" ran off the edge, "and 3 m" (the accessibility reviewer on 1068490); in the red card it stood on the line above it."""
    screen, S = {"probe": "window.__office.screen_()"}, 2048 / 6
    found = []
    for late in (30, 1):
        with Office(feature_new_look=True, **crowd(late)) as office:
            board = office.source.agents
            found += [{**one, "board": board} for one in office.run([{"goto": "/office"}, keep('{"text": %d}' % text), {"goto": f"/office?show={show}"}, {"click": "#ceo-go", "waitStill": 20000}, screen], viewport="1280x800", LETTERS=letters)["probes"] if one]
    assert len(found) == 2
    for one in found:
        lines = []
        for words, start, y, wide in one["words"]:
            left, right = (6 * S - start, 6 * S - start + wide) if say("nav_list") != "List view" else (start, start + wide)       # from where reading starts
            end = 3.14 * S if left < 3.2 * S else 5.94 * S
            assert right <= end + 2, (words, round(right), round(end))
            assert not (words.startswith(("and ", "ועוד ")) and "…" in words), words
            lines.append((left, right, y, words))
        more = [line for line in lines if line[3].startswith(("and ", "ועוד "))]
        if show == "all":                                                                                                   # nobody who is free is left out without a word
            free = [line for line in lines if line[3].startswith("Department ")]
            rest = [int("".join(c for c in line[3] if c.isdigit())) for line in more if free and line[2] >= free[0][2] - 1 and line[0] >= 3.14 * S]
            assert sum(int(line[3].split()[-1]) for line in free) + sum(rest) == sum(json.loads(agent["description"])["state"] == "idle" for agent in one["board"]), [line[3] for line in free + more]
        for left, right, y, words in more:
            assert [other[3] for other in lines if other[3] != words and other[0] < right and left < other[1] and abs(other[2] - y) < 0.13 * S * (text >= 130 and 1.2 or 1)] == [], words


def test_the_rows_of_names_on_the_wall_are_high_enough_to_press_when_the_counts_take_two(lang):
    """19 px at 320x568 in Hebrew (the mobile tester on 1068490)."""
    board = crowd(12)
    board["agents"] += [{"name": f"Not An Id {i}!", "description": "x"} for i in range(11)] + [agent_file(name=f"m{i}", role=f"Meeting {i}", dept="D", state=state, task=None, doing="", updated=iso(-60)) for i, state in enumerate(["meeting"] * 10 + ["off"] * 10)]
    with Office(feature_new_look=True, **board) as office:
        page = [one for one in office.run([{"goto": "/office?show=all"}, {"click": "#ceo-go", "waitStill": 20000}, {"focus": "#scene"}, {"press": "PageDown", "wait": 300}, {"probe": "window.__office.screen_()"}], viewport="320x568", TOUCH="1")["probes"] if one][-1]
    first = [one for one in page["hits"] if one["kind"] == "person"][:6]
    pitch = min(b["top"] - a["top"] for a, b in zip(first[::2], first[2::2]))
    assert pitch >= 24 and all(one["bottom"] - one["top"] >= 24 for one in page["hits"] if one["kind"] == "filter"), pitch



# ---- how sharp the picture is (the operator's iPhone, 2026-12-31: "the writing is a little blurred") ----

# The view turns for so many pictures that come `beat` ms apart (the time that the page is told), then it stands still. Each time: how many pixels
# of what was drawn stand for one of the page, and how many the canvas itself has. (The canvas is not enough: a smaller picture may be put on it.)
TURNING = """(async () => { const scene = document.querySelector('#scene'), real = window.__raf || (window.__raf = window.requestAnimationFrame.bind(window)), one = () => new Promise(real), key = (type) => scene.dispatchEvent(new KeyboardEvent(type, { code: 'ArrowLeft', key: 'ArrowLeft', bubbles: true }));
  const look = () => { const s = window.__office.stats(); return { drawn: s.pixelRatio, canvas: scene.width / scene.clientWidth, high: scene.height / scene.clientHeight, level: s.level }; };
  const beats = %s, out = []; scene.focus();
  for (const [beat, pictures] of beats) {
    let clock = performance.now() + 1e6; window.requestAnimationFrame = (draw) => real(() => draw(clock += beat));
    key('keydown'); const during = []; for (let i = 0; i < pictures; i++) { await one(); during.push(look()); } key('keyup');
    for (let i = 0; i < 200 && window.__office.stats().drawing; i++) { await one(); }
    out.push({ during: during[during.length - 1], sizes: [...new Set(during.map((d) => d.canvas))], rest: look(), drawing: window.__office.stats().drawing }); }
  return out; })()"""


def turned(beats, viewport="844x390", **env):
    with Office(feature_new_look=True, **whole_team()) as office:
        result = office.run([{"goto": "/office", "waitStill": True}, {"click": "#quick", "wait": 1300}, {"waitStill": 20000}, {"probe": TURNING % json.dumps(beats)}], viewport=viewport, TOUCH="1", **{"DPR": "3", **env})
    assert clean(result) == []
    return seen(result)[-1]


def test_thirty_pictures_a_second_are_no_reason_to_blur_the_office():
    """An average above 33 ms was taken for slowness, and the office stayed at a third of the screen's pixels for good."""
    steady, = turned([[34, 150]])
    for one in (steady["during"], steady["rest"]):
        assert one["drawn"] == one["canvas"] == 3 and one["level"] == 0, steady
    assert not steady["drawing"]


def test_a_few_long_stops_are_no_slowness():
    """A poll, a rebuild, the tab behind: three stops of half a second and more among 60 quick pictures made an average of 45 ms."""
    beats = [[16, 25], [700, 1], [16, 25], [180, 2], [16, 30], [900, 1], [16, 40]]
    for one in turned(beats):
        assert one["during"]["drawn"] == one["rest"]["drawn"] == 3 and one["during"]["level"] == 0, one


def test_a_slow_phone_moves_with_fewer_pixels_and_rests_with_all_of_them():
    slow, quick, again = turned([[60, 70], [16, 220], [34, 35]], viewport="600x330")
    assert slow["during"]["drawn"] < 3 and slow["sizes"] == [3], slow                     # (the canvas keeps its size: another one empties it)
    assert slow["rest"]["drawn"] == slow["rest"]["canvas"] == 3 and not slow["drawing"], slow
    assert quick["during"]["drawn"] == again["during"]["drawn"] == 3, (quick, again)      # what was lowered by itself is raised by itself


@pytest.mark.parametrize("viewport, dpr, most", [("844x390", "3", 3), ("390x844", "3", 3), ("1024x1366", "3", 2), ("1280x800", "2", 2), ("1280x800", "1", 1)])
def test_the_resting_picture_has_the_pixels_of_the_screen(viewport, dpr, most):
    rest = turned([[16, 5]], viewport=viewport, DPR=dpr)[0]["rest"]
    assert abs(rest["canvas"] - most) < 0.01 and abs(rest["high"] - most) < 0.01 and rest["drawn"] == most, rest
    width, height = map(int, viewport.split("x"))
    assert width * height * rest["canvas"] ** 2 <= max(4.6e6, 4 * width * height)


PAIR = """(async () => { const scene = document.querySelector('#scene'), real = window.requestAnimationFrame.bind(window), one = () => new Promise(real), key = (type) => scene.dispatchEvent(new KeyboardEvent(type, { code: 'ArrowLeft', key: 'ArrowLeft', bubbles: true }));
  let clock = performance.now() + 1e6, kept = null; const take = () => { const side = 12, wide = Math.floor(scene.width / side), high = Math.floor(scene.height / side), c = document.createElement('canvas'); c.width = scene.width; c.height = scene.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(scene, 0, 0);
    const all = x.getImageData(0, 0, c.width, c.height).data, points = new Float64Array(wide * high * 3); for (let v = 0; v < high * side; v++) { for (let u = 0; u < wide * side; u++) { const at = ((v / side | 0) * wide + (u / side | 0)) * 3, from = (v * c.width + u) * 4; for (let k = 0; k < 3; k++) { points[at + k] += all[from + k] / side / side; } } }
    kept = { points: [...points], drawn: window.__office.stats().pixelRatio, at: window.__office.visitor(), whole: %s ? scene.toDataURL() : '' }; };
  let turns = 0; window.requestAnimationFrame = (draw) => real(() => { draw(clock += 60); turns += 1; if (turns === 65 || turns > 65 && !window.__office.stats().drawing) { take(); } }); scene.focus(); key('keydown'); while (turns < 66) { await one(); } const low = kept; key('keyup');
  while (window.__office.stats().drawing) { await one(); } window.__office.put(low.at.x, low.at.z, low.at.yaw, low.at.pitch); await one(); while (window.__office.stats().drawing) { await one(); } const full = kept; await one();
  const off = low.points.map((v, i) => Math.abs(v - full.points[i])); return { low: low.drawn, full: full.drawn, mean: off.reduce((a, b) => a + b, 0) / off.length, far: off.filter((v) => v > 40).length / off.length, pictures: [low.whole, full.whole] }; })()"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_picture_with_fewer_pixels_is_the_same_picture(scheme):
    """The same tones, and every name and mark at the same place: nobody sees the change but in how fine it is."""
    with Office(feature_new_look=True, **whole_team()) as office:
        found = seen(office.run([{"goto": "/office", "waitStill": True}, {"click": "#quick", "wait": 1300}, {"waitStill": 20000}, {"probe": PAIR % "false"}], viewport="844x390", DPR="3", TOUCH="1", SCHEME=scheme))[-1]
    assert found["low"] < found["full"] == 3 and found["mean"] < 1.5 and found["far"] < 0.004, {**found, "pictures": None}


def test_a_phone_that_needs_a_third_of_a_second_for_a_picture_gets_fewer_pixels():
    """One long gap is a stop; one after another they are how slow it is (two testers on 273f230)."""
    slow, = turned([[320, 70]], viewport="600x330")
    assert slow["during"]["drawn"] < 3 == slow["rest"]["drawn"], slow


@pytest.mark.parametrize("opened, turned_", [("390x664", [750, 343]), ("750x343", [390, 664])])
def test_the_ceos_screen_is_as_fine_however_the_phone_was_held_when_the_page_opened(opened, turned_):
    """Decided by the window it stayed at two thirds for whoever opened the page upright (the performance tester on 273f230)."""
    wide = {"probe": "window.__office.screen_().wide"}
    with Office(feature_new_look=True, **whole_team()) as office:
        found = seen(office.run([{"goto": "/office", "waitStill": True}, wide, {"turn": turned_}, {"wait": 900}, wide], viewport=opened, DPR="3", TOUCH="1", SCREEN="390x844"))
    assert found == [3072, 3072]


def test_the_picture_after_a_movement_is_seen_sharp_within_half_a_second():
    """WebKit kept the blurred one for up to 4.7 seconds, although the page had drawn the sharp one (the mobile tester on 273f230, 6 of 6). What is on
    the screen half a second after the stop must be what is there once more pictures were drawn. Nothing else draws: the board's refresh is paused."""
    go = """(async () => { const scene = document.querySelector('#scene'), real = window.__raf || (window.__raf = window.requestAnimationFrame.bind(window)), one = () => new Promise(real), key = (type) => scene.dispatchEvent(new KeyboardEvent(type, { code: '%s', key: '%s', bubbles: true }));
      let clock = performance.now() + 1e6, last = 0; window.requestAnimationFrame = (draw) => real(() => draw(clock += 60)); scene.focus(); key('keydown'); for (let i = 0; i < 70; i++) { await one(); last = window.__office.stats().pixelRatio; } key('keyup'); return { moving: last }; })()"""
    part, steps = {"digest": [0, 60, 750, 200]}, []
    for way in ("ArrowLeft", "ArrowRight", "ArrowLeft"):
        steps += [{"probe": go % (way, way), "wait": 500}, part, {"probe": "(() => { window.dispatchEvent(new Event('pageshow')); })()"}, {"wait": 1200}, part]
    with Office(feature_new_look=True, **whole_team()) as office:
        found = seen(office.run([{"goto": "/office"}, {"probe": "(() => { localStorage.setItem('board-refresh-paused', '1'); })()"}, {"goto": "/office", "waitStill": True}, {"click": "#quick", "wait": 1500}, {"waitStill": 20000}, *steps], viewport="750x343", DPR="3", TOUCH="1", SCHEME="dark"))
    rounds = [found[i:i + 3] for i in range(0, len(found), 3)]
    assert len(rounds) == 3 and all(one[0]["moving"] < 3 for one in rounds)
    assert [i for i, one in enumerate(rounds) if one[1] != one[2]] == []


@pytest.mark.parametrize("moving", ["a key is held", "somebody walks"])
@pytest.mark.parametrize("viewport", ["390x844", "667x331"])
def test_the_still_picture_goes_within_a_second_whatever_else_moves(moving, viewport):
    """It lay over the new view, the card of one person beside the place of another, for as long as anybody walked or a key was held (the accessibility reviewer on b2c01c6)."""
    hold = "document.querySelector('#scene').dispatchEvent(new KeyboardEvent('keydown', { code: 'ArrowLeft', key: 'ArrowLeft', bubbles: true }));" if moving == "a key is held" else ""
    look = """(async () => { const told = new Promise((done) => addEventListener('hashchange', done, { once: true })); location.hash = '#a-designer'; await told; const there = document.querySelectorAll('.veil').length; %s
      await new Promise((done) => setTimeout(done, 1000)); const v = window.__office.stats(), walkers = window.__office.figures().filter((f) => f.phase !== 'still').length; return { there, after: document.querySelectorAll('.veil').length, drawing: v.drawing, walkers }; })()""" % hold
    walk = [{"control": "developer_idle", "waitPoll": True, "wait": 300}] if moving != "a key is held" else []
    with Office() as office:
        found = seen(office.run([{"goto": "/office", "waitStill": True}, *walk, {"probe": look}], viewport=viewport, TOUCH="1"))[-1]
    assert found["there"] == 1 and found["drawing"] and (moving == "a key is held" or found["walkers"]), found       # it was there, and something did move all the time
    assert found["after"] == 0, found


def test_a_look_at_the_board_takes_no_picture_away_from_a_movement_that_ends():
    """Nothing new on the board is one picture; the two that follow a movement come all the same, however often the board is looked at just then."""
    count = """(async () => { const scene = document.querySelector('#scene'), real = window.requestAnimationFrame.bind(window), key = (type) => scene.dispatchEvent(new KeyboardEvent(type, { code: 'ArrowLeft', key: 'ArrowLeft', bubbles: true })), pause = (ms) => new Promise((done) => setTimeout(done, ms));
      const turns = []; window.requestAnimationFrame = (draw) => real((time) => { draw(time); turns.push(window.__office.visitor().yaw); }); const out = [];
      for (const looks of [false, true]) { turns.length = 0; scene.focus(); key('keydown'); await pause(400); key('keyup'); if (looks) { for (let i = 0; i < 3; i++) { window.__office.lookAgain(); } } await pause(1500); const last = turns[turns.length - 1]; out.push(turns.filter((yaw) => yaw === last).length); }
      turns.length = 0; window.__office.lookAgain(); await pause(800); out.push(turns.length); return out; })()"""
    with Office() as office:
        plain, looked, alone = seen(office.run([{"goto": "/office"}, {"probe": "(() => { localStorage.setItem('board-refresh-paused', '1'); })()"}, {"goto": "/office", "waitStill": True}, {"click": "#quick", "wait": 1500}, {"waitStill": 20000}, {"wait": 1500}, {"probe": count}]))[-1]
    assert plain >= 3 and looked >= 3 and alone == 1, (plain, looked, alone)
