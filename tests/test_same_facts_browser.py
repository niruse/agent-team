"""The list page and the office say the same about a task, also where there is no 3D (rule 20: the list is the office for whoever cannot use the scene)."""
import pytest

from tests.conftest import agent_file, task_file
from tests.test_axe_browser import lang  # noqa: F401  (the page's language, a fixture)
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE, iso
from tests.test_office_browser import Office, clean, say

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")

# What the finish of each task has to say: a time ahead, that nobody knows, or nothing.
def kinds() -> dict:      # (made when the test runs: five seconds past a minute, so that "10 minutes late" stays so while both pages are read)
    return {
        "said": (dict(deadline=iso(7200), expected=iso(3600)), "wall_finish"), "said-tomorrow": (dict(deadline=iso(7200), expected=iso(90000)), "wall_finish"),
        "said-another-year": (dict(deadline=iso(7200), expected=iso(400 * 86400)), "wall_finish"),
        "late-said": (dict(deadline=iso(-605), expected=iso(1800)), "wall_finish"), "late-past": (dict(deadline=iso(-605), expected=iso(-60)), "wall_finish_unknown"),
        "late-silent": (dict(deadline=iso(-605)), "wall_finish_unknown"), "estimated": (dict(deadline=iso(7200), started=iso(-605), estimate_min=60), "wall_finish"),
        "past-over-estimate": (dict(deadline=iso(7200), expected=iso(-60), started=iso(-605), estimate_min=60), ""), "silent": (dict(deadline=iso(7200)), ""), "done": (dict(deadline=iso(7200), expected=iso(3600), status="done", finished=iso(-60)), ""),
    }


LISTED = """((root) => Object.fromEntries([...root.querySelectorAll('.card.task')].map((c) => { const text = (q) => { const e = c.querySelector(q); return e && !e.hidden ? e.textContent.trim() : ''; };
  return [c.dataset.id, { title: text('.title__text'), deadline: text('.fact--deadline time'), late: text('.badge--late'), finish: text('.card__finish'), lines: c.querySelectorAll('.card__finish').length }]; })))"""
CARD = """(() => { const item = document.querySelector('#card .card__tasks li'), badge = item.querySelector('.badge--late'), time = item.querySelector('time'), spans = [...item.children].filter((e) => e.tagName === 'SPAN' && e !== badge).map((e) => e.textContent.trim());
  return { id: item.querySelector('bdi').textContent, title: item.querySelector('span span').textContent, deadline: time.textContent, late: badge ? badge.textContent : '', finish: spans[2] || '' }; })()"""


@pytest.mark.parametrize("new", [True, False], ids=["new", "today"])
@pytest.mark.parametrize("env", [{}, {"NOWEBGL": "1"}], ids=["3D", "no 3D"])
def test_a_task_says_the_same_on_the_list_page_and_on_the_office_card(lang, new, env):
    """Field by field: the title, the deadline, how late, the expected finish. The page as the server sends it, and as its script writes it again."""
    KINDS = kinds()
    agents = [agent_file(name=f"one-{kind}", role=f"Role {kind}", dept="Team", state="working", task=f"T-{n:03d}", doing="Work", updated=iso(-60)) for n, kind in enumerate(KINDS)]
    tasks = [task_file(name=f"T-{n:03d} Task {kind}", **{"owner": f"one-{kind}", "status": "doing", "updated": iso(-60), "started": iso(-1200), "estimate_min": 5, **facts}) for n, (kind, (facts, _)) in enumerate(KINDS.items())]
    steps = [{"goto": "/office"}, {"probe": f"(async () => {LISTED}(new DOMParser().parseFromString(await (await fetch('/')).text(), 'text/html')))()"}]
    for kind in KINDS:
        steps += [{"probe": f"(() => {{ location.hash = '#a-one-{kind}'; }})()", "wait": 500}, {"probe": CARD}]
    steps += [{"probe": "(() => { location.href = '/'; })()", "wait": 1500}, {"waitPoll": True}, {"wait": 300}, {"probe": f"{LISTED}(document)"}]
    with Office(agents=agents, tasks=tasks, feature_new_look=new) as office:
        result = office.run(steps, **env)
    sent, *cards, written = [one for one in result["probes"] if one is not None]
    for n, (kind, (_, says)) in enumerate(KINDS.items()):
        card, one, again = cards[n], sent[f"T-{n:03d}"], written[f"T-{n:03d}"]
        assert card["id"] == f"T-{n:03d}"
        for field in ("title", "deadline", "late", "finish"):
            assert card[field] == one[field] == again[field], (kind, field)
        begins = say(says).split("{")[0] if says and new else ""
        assert (one["finish"].startswith(begins) and one["finish"]) if begins else one["finish"] == "", (kind, one)
        assert kind != "said-another-year" or not new or iso(400 * 86400)[:4] in one["finish"]
        assert one["lines"] == again["lines"] == (1 if new else 0)                 # switched off, the list page has not even an empty line of it
