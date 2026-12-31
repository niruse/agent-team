"""Who on the team does a word lead to? The rule of the search for people (docs/search.md).

static/search.js is the same rule for the pages with script; tests/search_cases.json is the one table that tests both. A
change here is a change there. What somebody searched for is never logged.
"""
from __future__ import annotations

import re
import unicodedata

from . import strings, team

PARAM = "q"
MAX_LENGTH = 50       # letters of a search: written out in an address, even Hebrew ones stay inside security.MAX_QUERY
MAX_WORDS = 8         # words of a search, counted after unfolding: one sign (U+FDFA) stands for a whole sentence, and each word is compared with everything
FORGIVEN_FROM = 5     # letters: in a word this long one wrong letter is forgiven
SHORT = 3             # letters: a word this short stands inside many others, so its place at the beginning of a word goes before everything
ENDINGS = (("ies", "y"), ("es", ""), ("s", ""), ("ing", ""), ("\u05d9\u05de", ""), ("\u05d5\u05ea", ""), ("\u05d5\u05ea", "\u05d4"))       # the simple forms of a word, and what is left without them
STEM = 3              # letters that have to be left
ROUNDS = ("as it is", "its forms", "forgiving")       # the next one only when nobody at all is found in the one before
KINDS = ("name", "word", "dept", "state", "doing", "task")       # where a word is looked for, the best place first
QUOTES = re.compile("[\"'`\u00b4\u2018-\u201f\u2032\u2033\u05f3\u05f4]")       # quotation marks, geresh and gershayim: left out, not a border
FINALS = str.maketrans("\u05da\u05dd\u05df\u05e3\u05e5", "\u05db\u05de\u05e0\u05e4\u05e6")       # a final letter is the same letter


def asked(text: str | None) -> str:
    """What came in the address, as it is searched and shown in the field again."""
    return " ".join("".join(c if c.isprintable() else " " for c in text or "").split())[:MAX_LENGTH].strip()


def words(text: str) -> list[str]:
    """The words of a text without case, vowel points, accents and quotation marks."""
    plain = unicodedata.normalize("NFKD", unicodedata.normalize("NFKD", QUOTES.sub("", text)).lower())
    kept = "".join(c if unicodedata.category(c)[0] in "LN" else " " for c in plain if unicodedata.category(c)[0] != "M")
    return kept.translate(FINALS).split()


def tables() -> dict:
    """What both sides know beside the board, in every language."""
    return {
        "roles": {role: {"names": list(names), "words": [word.strip() for text in team.WORDS.get(role, ()) for word in text.split(",")]}
                  for role, (_, names) in team.KNOWN.items()},
        "depts": {key: list(names) for key, names in team.DEPARTMENTS.items()},
        "states": {state: [state, *(strings.t(f"state_{state}", lang) for lang in team.LANGS)]
                   for state in ("idle", "working", "blocked", "off", "meeting")},
    }


def _texts(agent: dict, titles: dict[str, str], known: dict) -> list[tuple[str, str]]:
    """(kind, text) of everything that somebody can be found by, the best kind first."""
    role, also = known["roles"].get(agent["id"], {}), agent.get("also") or {}
    out = [("name", text) for text in (agent.get("role"), agent["id"], *role.get("names", ()), *also.get("role", ()))]
    if agent.get("invalid"):       # nothing of the file is shown, so nothing of it is searched
        return [(kind, text) for kind, text in out if text]
    state = agent.get("state")
    out += [("word", text) for text in role.get("words", ())]
    out += [("dept", text) for text in (agent.get("dept"), *known["depts"].get((agent.get("dept_key") or "").partition(" ")[2], ()), *also.get("dept", ()))]
    out += [("state", text) for text in known["states"].get(state, ())]
    out += [("doing", "" if state == "off" else agent.get("doing")), ("task", titles.get(agent.get("task")))]
    return [(kind, text) for kind, text in out if text]


def _one_off(a: str, b: str) -> bool:
    """One letter wrong, missing or too many, or two neighbours that changed places."""
    while a and b and a[0] == b[0]:
        a, b = a[1:], b[1:]
    while a and b and a[-1] == b[-1]:
        a, b = a[:-1], b[:-1]
    return (len(a) <= 1 and len(b) <= 1) or (len(a) == 2 and a == b[::-1])


def _nearly(word: str, whole: str) -> bool:
    """`whole`, or its beginning, is the word with one letter wrong. A number is right or it is another number."""
    if len(word) < FORGIVEN_FROM or any(unicodedata.category(c)[0] == "N" for c in word):
        return False
    return any(size <= len(whole) and _one_off(word, whole[:size]) for size in (len(word) - 1, len(word), len(word) + 1))


def _forms(word: str) -> list[str]:
    """The word without a plural or an "ing": "backups" is also "backup"."""
    return [word[:-len(end)] + left for end, left in ENDINGS if word.endswith(end) and len(word) - len(end) >= STEM]


def _order(word: str, kind: int, inside: int) -> tuple[int, int, int]:
    return (inside if len(word) <= SHORT else 0, kind, inside)


def _place(word: str, texts: list[tuple[str, str, list[str]]], how: str) -> tuple[int, int, int, str] | None:
    """The best place of one word: (`_order`, the text), or None. `inside` is 0 at the beginning of a word and 1 in one."""
    best = None
    for kind, text, parts in texts:
        inside = 0 if any(part.startswith(word) for part in parts) else 1
        if (inside == 0 or any(word in part for part in parts)) and (best is None or _order(word, KINDS.index(kind), inside) < best[:3]):
            best = (*_order(word, KINDS.index(kind), inside), text)
    if best is None and how != ROUNDS[0]:
        forms = _forms(word)
        best = next(((0, KINDS.index(kind), 1, text) for kind, text, parts in texts if any(part.startswith(form) for part in parts for form in forms)), None)
    if best is None and how == "forgiving":
        best = next(((0, KINDS.index(kind), 1, text) for kind, text, parts in texts if any(_nearly(word, part) for part in parts)), None)
    return best


def find(text: str, agents: list[dict], tasks: list[dict], known: dict | None = None) -> list[dict] | None:
    """Who is found, the best first: `at`, the place in `agents`, and `by`, what they were found by when it is not the
    name. None: there is no word in the text, so nothing is searched. A form of the word, and then a wrong letter, count only
    when nobody at all is found without: otherwise "store" would also bring the storage."""
    wanted = [word[:MAX_LENGTH] for word in list(dict.fromkeys(words(text[:MAX_LENGTH])))[:MAX_WORDS]]
    if not wanted:
        return None
    wanted = [word for word in wanted if len(word) > 1] or wanted       # the "T" of "T-002" says nothing: it stands in nearly every word
    known = tables() if known is None else known
    titles: dict[str, str] = {}
    for task in tasks:
        if not task.get("invalid"):
            titles.setdefault(task["id"], f"{task['id']} {task.get('title') or ''}".strip())
    people = [[(kind, said, words(said)) for kind, said in _texts(agent, titles, known)] for agent in agents]
    for how in ROUNDS:
        found = []
        for at, texts in enumerate(people):
            places = [_place(word, texts, how) for word in wanted]
            if None not in places:
                by = list(dict.fromkeys((KINDS[kind], said) for _, kind, _, said in places if kind))
                found.append((*(max(place[part] for place in places) for part in range(3)), at, by))
        if found:
            return [{"at": at, "by": [{"kind": kind, "text": said} for kind, said in by]} for *_, at, by in sorted(found, key=lambda one: one[:4])]
    return []
