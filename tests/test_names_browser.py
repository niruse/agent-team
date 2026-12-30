"""A board written in one language, opened in the other: no name in the wrong language anywhere (see test_names.py)."""
import pytest

from app import team
from tests import test_office_browser as office_tests
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE
from tests.test_names import FOREIGN, written_in
from tests.test_office_browser import Office, clean

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")

OTHER = {"en": "he", "he": "en"}
LIST = """[...document.querySelectorAll('.agent .card__title bdi, .meta__dept, .fact--owner bdi, .fact--reviewer bdi')].map((e) => e.textContent).filter(Boolean)"""
MARKS = """[...document.querySelectorAll('.title__text, .card__doing bdi')].filter((e) => e.textContent).map((e) => [e.lang, getComputedStyle(e).direction])"""
CARD = """[document.querySelector('#card-h bdi').textContent, ...[...document.querySelectorAll('#card .card__meta span')].map((e) => e.textContent)]"""


def foreign(texts, lang):
    return [text for text in texts if FOREIGN[lang].search(text)]


@pytest.fixture(params=["en", "he"])
def opened(request, monkeypatch):
    monkeypatch.setitem(office_tests.SPOKEN, "lang", request.param)
    return request.param


def test_the_list_page_after_a_refresh_by_the_script_too(opened):
    with Office(**written_in(OTHER[opened])) as office:
        result = office.run([{"goto": "/office"}, {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": LIST}, {"probe": MARKS},
                             {"waitPoll": True}, {"probe": LIST}, {"probe": MARKS}, {"probe": "document.title"}])
    first, marks, later, marks_later, title = result["probes"][1:]
    assert len(first) >= 80 and first == later and foreign(first, opened) == []
    assert marks == marks_later == [[OTHER[opened], "ltr" if opened == "he" else "rtl"]] * len(marks) and marks
    assert foreign([title], opened) == [] and clean(result) == []


@pytest.mark.parametrize("side_by_side", [False, True], ids=["PARALLEL_WORK off", "PARALLEL_WORK on"])
def test_the_office_has_no_name_in_the_other_language(opened, side_by_side):
    board = written_in(OTHER[opened])
    with Office(parallel_work=side_by_side, **board) as office:
        result = office.run([{"goto": "/office", "snap": "above"}, {"click": "#view-toggle", "wait": 1200, "snap": "eye"},
                             {"probe": "(() => { window.location.hash = '#a-tester'; })()", "wait": 900}, {"probe": CARD}, {"press": "Escape", "wait": 200},
                             {"click": "#ceo-go", "wait": 1200, "snap": "ceo"}])
    snaps = result["snaps"]
    names = [f["text"]["name"] for f in snaps["above"]["figures"]]
    assert len(names) == 40 and foreign(names, opened) == []                          # tags and bubbles
    for snap in ("above", "eye"):
        assert foreign([s["text"] for s in snaps[snap]["signs"]], opened) == [] and len(snaps[snap]["signs"]) >= 9
    assert foreign(snaps["ceo"]["wall"]["names"], opened) == [] and snaps["ceo"]["wall"]["names"]
    rows = snaps["ceo"]["panel"]["rows"]
    # Who is off is not in the list until it is asked for: the role that waits for a computer, and the coordinator while PARALLEL_WORK is off.
    off = {"video-maker"} if side_by_side else {"video-maker", team.PARALLEL}
    name = lambda who: team.KNOWN[who][1][team.LANGS.index(opened)]
    assert sorted(row["name"] for row in rows) == sorted(name(who) for who in team.KNOWN if who not in off) and foreign([row["name"] for row in rows], opened) == []
    assert (name(team.PARALLEL) in [row["name"] for row in rows]) is side_by_side
    assert foreign(result["probes"][1], opened) == [] and len(result["probes"][1]) >= 4
    assert foreign([snaps["ceo"]["title"]], opened) == [] and clean(result) == []


def test_what_is_said_to_a_screen_reader_when_somebody_changes(opened):
    """The people of the office tests are written in Hebrew; the sentence is in the page's language, the name too."""
    with Office() as office:
        result = office.run([{"goto": "/office"}, {"control": "developer_idle", "waitPoll": True, "snap": "said"}])
    live = result["snaps"]["said"]["live"]
    assert live and foreign([live.replace("T-001", "").replace("T-002", "")], opened) == [], live


def test_people_stand_in_the_same_places_in_both_languages(monkeypatch):
    places = []
    for lang in ("en", "he"):
        monkeypatch.setitem(office_tests.SPOKEN, "lang", lang)
        with Office(**written_in("he")) as office:
            snap = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "all"}])["snaps"]["all"]
        places.append(([(f["id"], f["x"], f["z"], f["look"]) for f in sorted(snap["figures"], key=lambda f: f["id"])], [row["id"] for row in snap["panel"]["rows"]]))
    assert places[0] == places[1]


def test_owners_without_an_agent_file_keep_their_names_after_a_refresh(opened):
    from tests.conftest import agent_file, task_file
    from tests.test_browser import iso
    board = {"agents": [agent_file(name="sales", role="מכירות", dept="עסקים", state="idle", updated=iso(-60))],
             "tasks": [task_file(name="T-501 משימה", owner="tester", reviewer="translator", deadline=iso(3600), updated=iso(-60))]}
    people = "[...document.querySelectorAll('.fact--owner bdi, .fact--reviewer bdi')].map((e) => e.textContent)"
    with Office(**board) as office:
        result = office.run([{"goto": "/office"}, {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": people},
                             {"probe": "document.querySelector('.fact--owner bdi').textContent = '?'"}, {"waitPoll": True}, {"probe": people}])
    assert result["probes"][1] == result["probes"][3] == {"en": ["Tester", "Translator"], "he": ["בדיקות", "תרגום"]}[opened]


@pytest.mark.parametrize("where", ["list", "card"])
def test_the_dots_between_the_parts_keep_the_pages_direction(opened, where):
    """The translator's review of cb87af0: a department in the other language carried its dot to the wrong side."""
    from tests.conftest import agent_file
    from tests.test_browser import iso
    yard = {"en": "חצר", "he": "Yard"}[opened]
    # every dot is drawn by an element whose direction is the page's; and the parts stand on the line in their order
    probe = """((root) => {
      const line = document.querySelector(root), dots = [], parts = [...line.children].filter((e) => !e.hidden && e.textContent);
      line.querySelectorAll('*').forEach((e) => ['::before', '::after'].forEach((side) => { const c = getComputedStyle(e, side).content; if (/\u00b7/.test(c)) { dots.push(e.getAttribute('dir') || e.tagName); } }));
      const at = parts.map((e) => { const range = document.createRange(); range.selectNodeContents(e); const r = range.getClientRects()[0]; return [Math.round(r.top / 8), r.left]; });
      return { dots, at, rtl: getComputedStyle(line).direction === 'rtl' };
    })(%r)""" % (".agent .card__meta" if where == "list" else "#card .card__meta")
    with Office(agents=[agent_file(name="gardener", role="x", dept=yard, state="working", task=None, doing="", updated=iso(-60))], tasks=[]) as office:
        steps = [{"goto": "/office"}]
        steps += [{"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}] if where == "list" else [{"probe": "(() => { window.location.hash = '#a-gardener'; })()", "wait": 900}]
        line = office.run([*steps, {"probe": probe}], viewport="1280x800")["probes"][-1]
    assert line["dots"] and set(line["dots"]) == {"SPAN"} and len(line["at"]) >= 3
    first = [spot[1] for spot in line["at"] if spot[0] == line["at"][0][0]]
    assert first == sorted(first, reverse=line["rtl"])


def test_unreadable_known_roles_say_the_same_after_a_refresh(opened):
    title = "[document.querySelector('.agent .card__title').textContent, document.querySelector('.agent .badge--state').textContent]"
    with Office(agents=[{"name": "qa-tester", "description": "not json"}], tasks=[]) as office:
        result = office.run([{"goto": "/office"}, {"click": "#ceo-go", "wait": 900, "snap": "list"}, {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500},
                             {"probe": title}, {"waitPoll": True}, {"probe": title}])
    name = {"en": "QA tester", "he": "בדיקות איכות"}[opened]
    assert result["snaps"]["list"]["panel"]["rows"][0]["name"] == name
    assert result["probes"][1] == result["probes"][2] == [name, office_tests.say("chip_invalid")]


def test_the_header_with_nothing_read_yet_after_a_refresh(opened):
    from app.sources import SourceError
    text = "document.querySelector('#updated').textContent.trim()"
    with Office(agents=[], tasks=[]) as office:
        office.source.error = SourceError("down", 503)
        result = office.run([{"goto": "/office"}, {"probe": text}, {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": text}, {"waitPoll": True}, {"probe": text}])
    wanted = {"en": "Updated at an unknown time", "he": "זמן העדכון לא ידוע"}[opened]
    assert [result["probes"][n] for n in (0, 2, 3)] == [wanted] * 3


@pytest.mark.parametrize("page", ["list", "office"])
@pytest.mark.parametrize("count", [3, 4])
def test_three_changes_at_once_are_said_in_the_singular(opened, page, count):
    from tests.conftest import task_file
    from tests.test_browser import iso

    def tasks(status):
        return [task_file(name=f"T-50{n} משימה", status=status, deadline=iso(3600), updated=iso(-60)) for n in range(count)]

    class Changing(Office):
        def control(self, what):
            self.source.tasks = tasks(what)

    with Changing(agents=[], tasks=tasks("todo")) as office:
        steps = [{"goto": "/office"}] + ([{"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}] if page == "list" else [])
        live = office.run([*steps, {"control": "doing"}, {"waitPoll": True}, {"wait": 5200}, {"probe": "document.querySelector('#live').textContent"}])["probes"][-1]
    last = {3: {"en": "and 1 more change", "he": "ועוד שינוי אחד"}, 4: {"en": "and 2 more changes", "he": "ועוד 2 שינויים"}}[count][opened]
    assert live.endswith(". " + last), live


def test_a_doing_text_in_the_other_language_starts_at_the_pages_side(opened):
    """Like the title above it. It stood at the other side of the card, and not in the same way in both engines."""
    from tests.conftest import agent_file, task_file
    from tests.test_browser import iso
    text = {"en": "כותבת בדיקות", "he": "Writing the tests"}[opened]
    board = {"agents": [agent_file(name="qa-tester", doing=text, updated=iso(-60))], "tasks": [task_file(name="T-501 " + text, doing=text, deadline=iso(3600), updated=iso(-60))]}
    gaps = """((roots) => roots.flatMap((root) => [...document.querySelectorAll(root)]).map((line) => {
      const range = document.createRange(); range.selectNodeContents(line); const r = range.getBoundingClientRect(), b = line.getBoundingClientRect(), page = document.documentElement.dir;
      return Math.round(page === 'rtl' ? b.right - r.right : r.left - b.left); }))(%s)"""
    with Office(**board) as office:
        result = office.run([{"goto": "/office"}, {"probe": "(() => { window.location.hash = '#a-qa-tester'; })()", "wait": 900}, {"probe": gaps % "['#card .card__doing']"},
                             {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": gaps % "['.agent .card__doing', '.task .card__doing']"}], viewport="1280x800")
    assert result["probes"][1] == [0] and result["probes"][3] == [0, 0]


def test_a_renamed_department_has_one_sign_and_one_block(opened):
    from tests.conftest import agent_file
    from tests.test_browser import iso
    from tests.test_names import OLD_AND_NEW
    people = [agent_file(name=f"p{n}", role=str(n), dept=dept, state="working", task=None, doing="", updated=iso(-60)) for n, dept in enumerate(OLD_AND_NEW)]
    with Office(agents=people, tasks=[]) as office:
        snap = office.run([{"goto": "/office", "snap": "start"}])["snaps"]["start"]
    name = {"en": "Development", "he": "פיתוח"}[opened]
    assert snap["stats"]["zones"] == [name] and [s["text"] for s in snap["signs"]].count(name) == 1
    assert len({f["look"]["dept"] for f in snap["figures"]}) == 1


def test_the_scripts_tell_the_language_of_a_text_as_the_server_does(opened):
    from tests.conftest import agent_file
    from tests.test_browser import iso
    texts = {"QA של הטופס החדש": "he", "The טופס form": "en", "12:30": ""}
    board = {"agents": [agent_file(name=f"p{n}", role=f"r{n}", doing=text, updated=iso(-60)) for n, text in enumerate(texts)], "tasks": []}
    marks = "[...document.querySelectorAll('.agent .card__doing bdi')].map((e) => e.lang)"
    with Office(**board) as office:
        result = office.run([{"goto": "/office"}, {"probe": "(() => { window.location.hash = '#a-p0'; })()", "wait": 900}, {"probe": "document.querySelector('#card .card__doing bdi').lang"},
                             {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": marks}, {"waitPoll": True}, {"probe": marks}])
    wanted = ["" if code == opened else code for code in texts.values()]
    assert result["probes"][3] == result["probes"][4] == wanted and result["probes"][1] == wanted[0]


def test_a_mixed_text_is_laid_out_by_most_of_its_letters_everywhere(opened):
    """The translator on 926351b (the direction went by the first letter), and N2 of the mobile review (a Hebrew line of
    "To improve" stood at the far edge of the English card, its dot cut)."""
    from tests.conftest import agent_file, task_file
    from tests.test_browser import iso
    from tests.test_names import MIXED
    board = {"agents": [agent_file(name="gardener", role=MIXED[:22], doing=MIXED, task="T-900", lessons=[MIXED, "Ask first"], updated=iso(-60))],
             "tasks": [task_file(name="T-900 " + MIXED, doing=MIXED, deadline=iso(3600), updated=iso(-60))]}
    held = "[...document.querySelectorAll('%s')].filter((e) => !e.children.length && e.textContent.startsWith('PayPal') && e.checkVisibility()).map((e) => getComputedStyle(e).direction)"
    dots = "[...document.querySelectorAll('#card li')].map((e) => getComputedStyle(e).direction)"
    long = "PayPal Stripe Google Apple Payments בודקים עכשיו את כל ארבעת הספקים האלה ביחד בסביבת הניסוי"        # its first line alone is mostly Latin
    board["agents"].append(agent_file(name="painter", role="PayPal צבעים ובדיקות", doing=long, updated=iso(-60)))
    drawn = """(() => { const real = CanvasRenderingContext2D.prototype.fillText; window.drawn = [];
      CanvasRenderingContext2D.prototype.fillText = function (text, ...rest) { if (text.includes('PayPal')) { window.drawn.push(this.direction); } return real.call(this, text, ...rest); }; })()"""
    with Office(**board) as office:
        result = office.run([{"goto": "/office"}, {"probe": drawn}, {"click": "#view-toggle", "wait": 1200}, {"probe": "window.drawn.length"}, {"click": "#ceo-go", "wait": 1200}, {"probe": "window.drawn"},
                             {"probe": "(() => { window.location.hash = '#a-gardener'; })()", "wait": 900}, {"probe": held % "#card *"}, {"probe": dots},
                             {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": held % "main *, .card *"},
                             {"waitPoll": True}, {"probe": held % "main *, .card *"}])
    _, _, canvas, _, card, lines, _, first, later = result["probes"]
    assert canvas and set(canvas) == {"rtl"}
    assert len(card) >= 4 and set(card) == {"rtl"}
    assert len(lines) >= 3 and set(lines) == {"ltr" if opened == "en" else "rtl"}
    assert len(first) >= 4 and first == later and set(first) == {"rtl"} and clean(result) == []


def test_a_role_that_waits_for_a_computer_is_off_with_the_reason_on_both_pages(opened):
    """Rule 21. The scripts draw the same as the server's first page."""
    from app import strings
    from tests.conftest import agent_file
    from tests.test_browser import iso
    why = strings.t("computer_off", opened)
    board = {"agents": [agent_file(name="video-maker", state="working", task=None, updated=iso(-60)), agent_file(name="developer", task=None, updated=iso(-60))], "tasks": []}
    marks = "[...document.querySelectorAll('.agent')].map((e) => [e.dataset.id, e.dataset.state, e.querySelector('.meta__computer').textContent, e.querySelector('.meta__computer').checkVisibility()])"
    with Office(**board) as office:
        result = office.run([{"goto": "/office", "snap": "office"}, {"probe": "(() => { window.location.hash = '#a-video-maker'; })()", "wait": 900}, {"probe": CARD},
                             {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": marks}, {"waitPoll": True}, {"probe": marks}])
    assert [f["id"] for f in result["snaps"]["office"]["figures"]] == ["developer"]
    _, card, _, first, later = result["probes"]
    assert card[1:3] == [strings.t("state_off", opened), why]
    assert first == later == [["developer", "working", "", False], ["video-maker", "off", why, True]] and clean(result) == []


def test_the_list_has_everything_an_office_card_has_and_keeps_it_open(opened):
    """M1 of the accessibility review: rank, tokens, actions, returns and "To improve" were only in the 3D office."""
    from app import strings
    from tests.conftest import agent_file
    from tests.test_browser import iso
    board = {"agents": [agent_file(name="manager", rank="manager", tokens=200507, actions=18, returns=2, lessons=["Ask first", "לשאול קודם"], updated=iso(-60)),
                        agent_file(name="developer", returns=0, updated=iso(-60)), agent_file(name="tester", updated=iso(-60))], "tasks": []}
    read = """[...document.querySelectorAll('.agent')].map((e) => { const more = e.querySelector('details'); return { id: e.dataset.id, rank: e.querySelector('.meta__rank').textContent, there: more.checkVisibility(), open: more.open,
      who: more.querySelector('summary').textContent, facts: [...more.querySelectorAll('.fact')].map((f) => f.lastElementChild.textContent), lessons: [...more.querySelectorAll('li')].map((l) => l.textContent), wide: document.documentElement.scrollWidth - innerWidth }; })"""
    with Office(**board) as office:
        result = office.run([{"goto": "/office"}, {"probe": f"(() => {{ window.location.href = '/?lang={opened}'; }})()", "wait": 1500}, {"probe": read},
                             {"click": '[data-id="manager"] summary', "wait": 200}, {"waitPoll": True}, {"probe": read}], viewport="320x568")
    s = strings.lang_strings(opened)
    _, first, later = result["probes"]
    by = {row["id"]: row for row in later}
    assert [{**row, "open": None} for row in first] == [{**row, "open": None} for row in later]          # the server's page and the script's are the same
    assert by["manager"]["facts"] == ["200,507", "18", s["returns_two"]] and by["manager"]["lessons"] == ["Ask first", "לשאול קודם"] and by["manager"]["open"]
    assert by["manager"]["rank"] == s["rank_manager"] and by["developer"]["rank"] == s["rank_worker"] and by["developer"]["facts"] == [s["returns_none"]]
    assert by["manager"]["who"].startswith(s["card_more"]) and not by["tester"]["there"] and {row["wide"] for row in later} == {0} and clean(result) == []
