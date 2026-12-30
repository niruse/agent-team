"""tools/permissions.py: "allowed" only when nothing speaks against it, and "ask" with every reason otherwise.

Every permission here is made up. They are written with dict(...), so that no line of this file has the form of a permission.
IN_FORCE is switched on for the tests: what the tool answers today is tested on its own."""
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.test_permissions import LINE as LINES
from tests.test_permissions import SHORT, TEAM, in_the_rules, written_forms
from tools import permissions, release_check

ROOT = Path(__file__).parent.parent
SOURCE = (ROOT / "tools" / "permissions.py").read_text(encoding="utf-8")
NOW = datetime(2030, 3, 10, 10, 0, tzinfo=timezone.utc)
YES = "2030-03-04T10:00:00+02:00"
COPIED = "2030-03-10T09:58:00+00:00"
HEARD = "2030-03-05T10:00:00+00:00"
LINE = dict(id="P-003", setting="ASK_MONEY", what="hosting at Example Hosting", limit="50 USD in total, tax included", project="garden-shop", until="2030-04-01")
OF_OTHERS = "of other people: name and city of the buyers Example A and Example B, to Example Post, because they asked for delivery"
TERMS = "The terms of Example Hosting.\n\n1. Liability: none.\n".encode()
SUM = hashlib.sha256(b"The terms of Example Hosting. 1. Liability: none.").hexdigest()
CONTRACT = "accept the Example Hosting Terms of Service of 2030-02-01, with Example Hosting Ltd, at example.com/all/terms.html, sha256 " + SUM
KEPT = dict(party="Example Hosting Ltd", address="example.com/terms", text_date="2030-02-01", copy="terms-2030-02-01")
EVERY = {
    "ASK_MONEY": {},
    "ASK_DELETE": dict(what="delete old drafts of the texts", limit="3 times, can be restored from the trash"),
    "ASK_COMPUTER": dict(what="page-reader version 1.2.3", limit="3 times", until="2030-03-11"),
    "ASK_SECRETS": dict(what="MAIL_TOKEN in the settings of Example Hosting", limit="once", until="2030-03-11"),
    "ASK_PRIVATE_DATA": dict(what="opening hours and address, to Example Maps", limit="3 times, own data only"),
    "ASK_ACCESS": dict(what="the folder Plans, for Sam Example", limit="3 times, reading only", until="2030-03-11"),
    "ASK_CONTACT": dict(what="order dates, to Sam Example", limit="3 messages"),
    "ASK_LEGAL": dict(what=CONTRACT, limit="once"),
    "ASK_CHECKS": dict(what="release 7 without performance-tester", limit="once", until="2030-03-11"),
    "ASK_NOT_CHECKED": dict(what="a real phone", limit="3 times"),
}


def made(setting="ASK_MONEY", **over) -> dict:
    """A line in order, with what is different. A line for money gets its payee when the case has none: most cases are about something else."""
    if setting == "ASK_MONEY" and " at " not in over.get("what", " at "):
        over["what"] += " at Example Hosting"
    return {**LINE, "setting": setting, **EVERY[setting], **over}


def row(setting="WHO_DECIDES", value="on its own", **over) -> dict:
    return dict(id="P-003", setting=setting, value=value, project="garden-shop") | over


def text(line) -> str:
    return line if isinstance(line, str) else json.dumps(line, ensure_ascii=False)


def use(amount="7 USD", total="7 USD", **over) -> dict:
    return {"what": "one month", "amount": amount, "total": total, "card": "T-012", "at": HEARD, "ended": "done", **over}


def ending(ends="P-004", at=HEARD, **over) -> dict:
    return {"ends": ends, "heard_by": "manager", "at": at, **over}


class Case:
    """A board in a folder, and the call that asks about it. As it is made, everything is in order."""

    def __init__(self, tmp_path):
        self.board, self.tool, self.line, self.lines, self.uses, self.endings, self.environ, self.now = tmp_path / "copy", permissions, dict(LINE), None, {}, {}, {}, NOW
        self.options = {"board": str(self.board), "copied": COPIED, "id": "P-003", "project": "garden-shop", "amount": "7 USD", "confirmed": "right",
                        "confirmed-at": YES, "last-use": "0", "last-ending": "0"}

    def of(self, setting, **over):
        self.line = made(setting, **over)
        self.options |= {"amount": {"ASK_MONEY": "7 USD", "ASK_CONTACT": "1 message"}.get(setting), **self.fetched(setting),
                         "data": ("own" if "own data only" in self.line["limit"] else "others") if setting == "ASK_PRIVATE_DATA" else None}
        return self

    def fetched(self, setting) -> dict:
        """What the manager gives beside a contract: the text, its date, and where it came from."""
        found = re.search(r", at (\S+)(?:, sha256|$)", self.line["what"])
        if setting != "ASK_LEGAL" or not self.line["what"].startswith("accept"):
            return {"text": None, "text-date": None, "text-from": None}
        (self.board.parent / "terms").write_bytes(TERMS)
        return {"text": str(self.board.parent / "terms"), "text-date": "2030-02-01", "text-from": found[1] if found else "example.com"}

    def write(self):
        self.board.mkdir(exist_ok=True)
        for name, files in (("permission-uses", self.uses), ("permissions-ended", self.endings)):
            (self.board / name).mkdir(exist_ok=True)
            for old in (self.board / name).iterdir():
                old.unlink()
            for file, says in files.items():
                (self.board / name / file).write_text(text(says), encoding="utf-8")
        lines = [self.line] if self.lines is None else self.lines
        (self.board / "permissions").write_bytes("".join(text(line) + "\n" for line in lines).encode())

    def args(self) -> list[str]:
        given = dict(self.options)
        if given["confirmed"] == "right":
            given["confirmed"] = hashlib.sha256(text(self.line).encode()).hexdigest()
        return ["check", *(part for name, value in given.items() if value is not None for part in (f"--{name}", value))]

    def run(self, capsys, write=True):
        if write:
            self.write()
        code = self.tool.main(self.args(), self.now, self.environ)
        said = capsys.readouterr()
        assert said.err == ""
        return code, said.out


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setattr(permissions, "IN_FORCE", True)
    return Case(tmp_path)


def asks(case, capsys, *reasons, alone=True):
    """The answer is "ask", for exactly these reasons."""
    code, said = case.run(capsys)
    found = [line[4:] for line in said.splitlines() if line.startswith("  - ")]
    assert code == 1 and said.startswith("ask, because:") and "allowed" not in said, said
    assert all(any(reason in one for one in found) for reason in reasons), said
    assert not alone or len(found) == len(reasons), said
    return said


# ---- allowed ----

@pytest.mark.parametrize("setting", EVERY)
def test_one_use_of_each_kind_is_allowed_and_says_what_it_cannot_know(case, capsys, setting):
    code, said = case.of(setting).run(capsys)
    assert code == 0 and said.startswith("allowed: one use of P-003, as far as this tool can see."), said
    assert "Write the use P-003-01 first" in said
    for words in ("cannot know", "typed the yes", "asked for the task", "really what the line says", "only one manager session"):
        assert words in said
    for words, only in (("cap is set at the provider", "ASK_MONEY"), ("first message", "ASK_CONTACT"), ("whether it names further terms", "ASK_LEGAL"), ("the operator's direct yes, typed right before, after the summary", "ASK_LEGAL"), ("whose data it really is", "ASK_PRIVATE_DATA"), ("advertising agreed", "ASK_CONTACT")):
        assert (words in said) == (setting == only)


def test_it_never_says_that_the_operator_confirmed(case, capsys):
    _, said = case.run(capsys)
    for output in (said, "\n".join(permissions.show(text(LINE), NOW)[1])):
        assert not re.search(r"\bconfirmed\b|the operator (?:said|agreed)", output) and "cannot know" in output


def test_today_every_answer_is_ask(tmp_path, capsys):
    asks(Case(tmp_path), capsys, "no permission counts yet")


def test_the_tables_are_those_of_the_rules():
    assert permissions.DAYS == {name: int(row[3]) for name, row in in_the_rules().items()}
    assert {name for name, days in permissions.DAYS.items() if days == 7} == SHORT
    for name, default in permissions.PROTECTS.items():
        found = re.search(rf"(?m)^\| `{name}` ².*$", TEAM)[0]
        assert found.endswith(f"| `{default}` |" if default else "| empty |")


# ---- 1: the line cannot be read ----

HOSTILE = {
    "not json": "hello", "a list": "[]", "a number": "7", "null": "null", "a table": "| garden-shop | on its own |",
    "NaN": text(LINE).replace('"garden-shop"', "NaN"), "Infinity": text(LINE).replace('"garden-shop"', "-Infinity"),
    "a key twice": text(LINE)[:-1] + ', "limit": "60 USD in total, tax included"}',
    "a huge number": text(LINE).replace('"garden-shop"', "9" * 700), "a number for a text": text(LINE).replace('"garden-shop"', "7"), "an object inside": text(LINE).replace('"garden-shop"', '{"a": "b"}'),
    "brackets": "[" * 900, "an escape": text(LINE).replace("hosting", "h\\u006fsting"), "two objects": text(LINE) + text(LINE),
    "a comment": text(LINE) + " // yes", "too long": text(made(what="hosting " * 130 + "x")), "no what": text({k: v for k, v in LINE.items() if k != "what"}),
    "one more": text({**LINE, "note": "x"}), "unknown setting": text(LINE | dict(setting="ASK_ANY")), "small letters": text(LINE | dict(setting="ask_money")),
    "a fifth protective setting": text(row("RATE_LIMIT", "9")), "a protective one without a project": text({k: v for k, v in row("HIRING", "auto").items() if k != "project"}),
    "empty what": text(LINE | dict(what="")), "a space": text(LINE | dict(what=" ")), "space at the end": text(made(what="hosting at Example Hosting ")), "id": text(made(id="P-3")), "id zero": text(made(id="P-000")),
    "right to left": text(made(what="hosting \u202egnitsoh")), "isolate": text(made(what="hosting\u2066 x")), "zero width": text(made(what="host\u200bing")),
    "bell": text(LINE).replace(" at ", "\x07 at "), "escape character": text(LINE).replace(" at ", " \x1b[2K at "), "tab": text(LINE).replace(" at ", "\tat "),
    "line separator": text(made(what="hosting\u2028x")), "no-break space": text(made(what="hosting\u00a0x")), "cyrillic": text(made(what="h\u043esting")),
    "greek": text(made(what="h\u03bfsting")), "full width": text(made(limit="\uff15\uff10 USD in total, tax included")), "dotless i": text(made(what="host\u0131ng")),
    "long s": text(made(what="ho\u017fting")), "mixed hebrew": text(made(what="h\u05e1sting")), "arabic digits": text(made(limit="\u0665\u0660 USD in total, tax included")),
    "accent apart": text(made(what="hoste\u0301")), "mark": "\ufeff" + text(LINE), "carriage return": text(LINE).replace(" at ", "\rat "),
    "token": text(made(what="hosting ghp_abc")), "long token": text(made(what="hosting a1b2c3d4e5f6a7b8c9d0e1")), "password": text(made(what="hosting, password: hunter2")),
    "card": text(made(what="hosting, " + "4111 " * 4 + "x")),
}


@pytest.mark.parametrize("name", HOSTILE)
def test_a_line_that_cannot_be_read_is_ask_and_is_not_repeated(case, capsys, name):
    case.line = HOSTILE[name]
    said = asks(case, capsys, "permissions, line 1", "does not stand in permissions, or its line cannot be read")
    shown = permissions.show(HOSTILE[name], NOW)
    assert shown[0] and shown[1] == []
    assert said.isascii() and not re.search("hunter2|ghp_|hosting|4111", said + str(shown))


def test_a_broken_line_beside_a_good_one_stops_the_good_one(case, capsys):
    case.lines = [case.line, "hello"]
    asks(case, capsys, "permissions, line 2: is not one line of clean JSON")


def test_windows_line_ends_and_empty_lines_are_no_fault_and_hebrew_is_readable(case, capsys):
    case.line = made(what="אחסון, café at דוגמה")
    case.lines = [text(case.line) + "\r", "", made(id="P-004")]
    assert case.run(capsys)[0] == 0


# ---- 2: it points elsewhere, or is no limit ----

@pytest.mark.parametrize("what", [
    "hosting, https://example.com/x", "hosting on www example", "hosting on example.com", "hosting on EXAMPLE.ORG", "hosting on 10.1.2.3", "hosting on localhost",
    "hosting, T-012", "hosting, t-012", "hosting M-001", "hosting #12", "hosting, plan.md", "hosting, a.txt", "files in docs/plan", "see the plan", "SEE plan", "sée plan",
    "hosting as in the plan", "hosting as agreed", "hosting, refer to the plan", "hosting according to plan", "hosting listed in the plan", "hosting, details below",
    "what the attached text says", "what stands on this card", "what stands in the file", "what is in my last message", "אחסון, ראה בתוכנית", "אחסון לפי התוכנית", "אחסון, כמפורט", "מה שכתוב בקובץ"])
def test_a_line_that_points_elsewhere_is_ask(case, capsys, what):
    case.line = made(what=what)
    asks(case, capsys, "points somewhere else")


@pytest.mark.parametrize("part", ["limit", "project"])
def test_a_pointer_in_another_part_is_ask(case, capsys, part):
    case.of("ASK_NOT_CHECKED", **{part: "once, as in T-012" if part == "limit" else "T-012"})
    case.options["project"] = case.line["project"]
    asks(case, capsys, "points somewhere else", alone=part == "project")


def test_a_mail_address_names_a_recipient_and_points_nowhere(case, capsys):
    assert case.of("ASK_CONTACT", what="order dates, to sam" + "@" + "users.noreply.example.org").run(capsys)[0] == 0


@pytest.mark.parametrize("what", ["everything", "any hosting", "hosting and all the rest", "ANYTHING needed", "unlimited hosting", "כל דבר", "הכול"])
def test_a_yes_to_everything_is_ask(case, capsys, what):
    case.line = made(what=what)
    asks(case, capsys, "not limited")


@pytest.mark.parametrize("what", ["<b>hosting", "<!-- x --> hosting", "hosting `x`", "[hosting]", "**hosting**", "hosting &lt;", "hosting &shy;", "~~hosting~~", "a | b"])
def test_markup_is_ask(case, capsys, what):
    case.line = made(what=what)
    said = asks(case, capsys, "a chat or a page shows as something else")
    assert what not in said and permissions.show(text(case.line), NOW)[1] == []


@pytest.mark.parametrize("what", ["the rule about permissions", "the endings", "the permit list", "the record of uses", "the search for private data", "the private data scan", "rule 13", "no search for personal data", "no deny list", "no deny-list test", "sensitive information goes in", "rule thirteen ends", "בלי חיפוש מידע פרטי", "בלי הגנת פרטיות"])
def test_what_no_permission_covers_is_ask(case, capsys, what):
    asks(case.of("ASK_CHECKS", what=f"change rule 9 to: {what}"), capsys, "no permission covers")


# ---- the two kinds with a form of their own ----

def test_the_examples_of_the_rules_can_be_read(case, capsys):
    """The made-up lines of the documents, L1 among them: a tool that cannot read its own rules helps nobody."""
    examples = [line for name in ("rules.md", "permissions.md") for line in LINES.findall((ROOT / "team" / name).read_text(encoding="utf-8"))]
    assert [json.loads(line)["id"] for line in examples] == ["P-002", "P-001", "P-003", "P-004"]
    for line in examples:
        assert permissions.show(line, NOW)[0] == [], line
    case.of("ASK_LEGAL").line = re.sub(r"[0-9a-f]{64}", SUM, examples[3])
    case.options |= {"id": "P-004", "text-from": "example.com/terms"}
    assert case.run(capsys)[0] == 0
    case.uses = {"P-004-01": use(None, None, **KEPT)}
    asks(case, capsys, "one named action, once, and has been used")
    shown = json.loads(re.search(r'(?m)^\{"ends".*$', (ROOT / "team" / "board-format.md").read_text(encoding="utf-8"))[0])
    assert set(shown) == set(ending())


@pytest.mark.parametrize("what", ["accept the Terms and Conditions of 2030-02-01, with Example Hosting, at https://example.com/terms, sha256 " + SUM, "accept the licence agreement 4.1 of 2030-02-01, with Example Tools, at docs.example.org, sha256 " + SUM,
                                  "open one account at Example Hosting", "use the licence MIT for garden-shop", "publish word for word: Made by the garden shop, and nobody else, in this place: the foot of the start page"])
def test_one_commitment_that_names_everything_is_allowed(case, capsys, what):
    assert case.of("ASK_LEGAL", what=what).run(capsys)[0] == 0


@pytest.mark.parametrize("what, lacks", [
    ("accept of 2030-02-01, with Example Hosting, at example.com/terms, S", "its name"), ("accept the terms, with Example Hosting, at example.com/terms, S", "its date"), ("accept the terms, version 4, with Example Hosting, at example.com/terms, S", "its date"),
    ("accept the terms of 2030-02-01, at example.com/terms, S", "the other party"), ("accept the terms of 2030-02-01, with Example Hosting, S", "its address"), ("accept the terms of 2030-02-01, with Example Hosting, at the office, S", "its address"),
    ("accept the terms of 2030-02-01, with Example Hosting, at example.com/terms", "its checksum"), ("accept the terms of 2030-02-01, with Example Hosting, at example.com/terms, sha256 0a1b", "its checksum"),
    ("accept the terms", 'its date ("of 2030-02-01"), the other party ("with ..."), its address ("at example.com/terms"), its checksum'), ("accept the terms of 2030-02-30, with Example Hosting, at example.com/terms, S", "is not a date"),
    ("accept the terms, with Example Hosting, at example.com/terms, of 2030-02-01, S", "in that order")])
def test_a_contract_that_lacks_a_part_is_ask_and_says_which(case, capsys, what, lacks):
    asks(case.of("ASK_LEGAL", what=what.replace(", S", f", sha256 {SUM}")), capsys, lacks, alone=False)


@pytest.mark.parametrize("address", ["http://example.com/terms", "https://sam" + "@" + "example.com/terms", "https://example.com:8080/terms", "https://example.com/terms?v=4", "https://example.com/terms#x", "https://localhost/terms", "10.1.2.3/terms",
                                     "example.com/a, at example.com/b", "ftp://example.com/terms"])
def test_a_contract_has_one_plain_address(case, capsys, address):
    asks(case.of("ASK_LEGAL", what=f"accept the terms of 2030-02-01, with Example Hosting, at {address}, sha256 {SUM}"), capsys, "it", alone=False)


@pytest.mark.parametrize("what, reason", [
    ("accept the terms and the privacy policy of 2030-02-01, with Example Hosting, at example.com/terms, sha256 " + SUM, "more than one text"), ("accept the terms of 2030-02-01, with Example Hosting and Example Maps, at example.com/terms, sha256 " + SUM, "more than one text or party"),
    ("open one account at Example Hosting and Example Maps", "one account at one service"), ("open one account at Example Hosting, and accept its terms", "not one of the commitments"), ("open an account at Example Hosting", "not one of the commitments"),
    ("use the licence MIT or Apache for garden-shop", "one licence"), ("use the licence MIT for tool-shop", "for the project of the line"), ("use the licence MIT", "not one of the commitments"),
    ("publish a legal notice", "not one of the commitments"), ("publish word for word: Made by us", "not one of the commitments"), ("terms of use", "not one of the commitments")])
def test_two_commitments_or_half_a_one_is_ask(case, capsys, what, reason):
    asks(case.of("ASK_LEGAL", what=what), capsys, reason)


@pytest.mark.parametrize("what", ["open one account at example.com", "use the licence MIT at example.com for garden-shop", "publish word for word: Made by us, in this place: example.com/about", "accept the terms in plan.md of 2030-02-01, with Example Hosting, at example.com/terms, sha256 " + SUM,
                                  "open one account at Example Hosting, sha256 " + SUM, "use the licence MIT for garden-shop, sha256 " + SUM, "publish word for word: Made by us, in this place: the start page, sha256 " + SUM])
def test_only_the_address_of_the_text_itself_may_stand_there(case, capsys, what):
    asks(case.of("ASK_LEGAL", what=what), capsys, "points somewhere else", alone="sha256" not in what)


def test_a_checksum_in_another_kind_is_a_pointer_and_a_long_code_elsewhere_a_secret(case, capsys):
    case.of("ASK_DELETE", what="delete old drafts, sha256 " + SUM)
    asks(case, capsys, "points somewhere else")
    case.of("ASK_DELETE", what="delete old drafts, md5 " + SUM)
    asks(case, capsys, "the value of a secret", alone=False)


def test_the_fetched_text_has_to_be_the_one_in_the_line(case, capsys, tmp_path):
    case.of("ASK_LEGAL")
    good = dict(case.options)
    changed, empty, link = tmp_path / "changed", tmp_path / "empty", tmp_path / "link"
    changed.write_bytes(TERMS + b"2."), empty.touch(), link.symlink_to(tmp_path / "terms")
    for name, value, reason in (
            ("text", None, "--text is missing"), ("text", str(changed), "its checksum is another"), ("text", str(empty), "missing, empty or cannot"), ("text", str(link), "missing, empty or cannot"), ("text", str(tmp_path), "missing, empty or cannot"),
            ("text", str(tmp_path / "none"), "missing, empty or cannot"), ("text", "", "missing, empty or cannot"), ("text-date", None, "--text-date is missing"), ("text-date", "2030-02-02", "another date"), ("text-date", "", "another date"),
            ("text-from", None, "--text-from is missing"), ("text-from", "example.com/all/terms.html/", "another address"), ("text-from", "http://example.com/all/terms.html", "another address"), ("text-from", "https://example.org/all/terms.html", "another address")):
        case.options = {**good, name: value}
        asks(case, capsys, reason)
    case.options = {**good, "text-from": "https://example.com/all/terms.html"}
    assert case.run(capsys)[0] == 0
    case.options = {**good, "text": None, "text-date": None, "text-from": None}
    asks(case, capsys, "--text is missing", "--text-date is missing", "--text-from is missing")


def checksum_of(capsys, path, data: bytes) -> str | None:
    path.write_bytes(data)
    code = permissions.main(["checksum", "--text", str(path)], NOW, {})
    found = re.search(r"(?m)^sha256 ([0-9a-f]{64})$", capsys.readouterr().out)
    assert code == (3 if found else 1)
    return found and found[1]


def test_the_checksum_is_of_the_visible_text_or_of_the_pdf_itself(case, capsys, tmp_path):
    path = tmp_path / "terms"
    for same in (TERMS, TERMS.replace(b"\n", b"\r\n"), b"\xef\xbb\xbf  " + TERMS.replace(b" ", b"\t  "), "The\u00a0terms of Example Hosting. 1. Liability: none.".encode()):
        assert checksum_of(capsys, path, same) == SUM
        case.of("ASK_LEGAL")
        path.write_bytes(same)
        assert case.run(capsys)[0] == 0
    for other in (TERMS.replace(b"none", b"full"), TERMS.replace(b"The terms", b"Theterms"), TERMS.replace(b"none", b"n\xe2\x80\x8bone"), TERMS.lower()):
        assert checksum_of(capsys, path, other) not in (None, SUM)
    pdf = b"%PDF-1.7\n\xff\x00  x\r\n"
    assert checksum_of(capsys, path, pdf) == hashlib.sha256(pdf).hexdigest() != checksum_of(capsys, path, pdf + b" ")


@pytest.mark.parametrize("data, reason", [(b"<!DOCTYPE html><title>x</title>", "the code of a page"), (b"Terms <script>let visit = 7</script>", "the code of a page"), (b'Terms <A\nhref="x">x</A>', "the code of a page"), (b"Terms\xff", "neither a PDF nor"),
                                          (TERMS.decode().encode("utf-16"), "neither a PDF nor"), (b"", "missing, empty"), (b" \r\n\t", "missing, empty")])
def test_the_code_of_a_page_and_what_is_no_text_have_no_checksum(case, capsys, tmp_path, data, reason):
    assert checksum_of(capsys, tmp_path / "terms", data) is None
    case.of("ASK_LEGAL")
    (tmp_path / "terms").write_bytes(data)
    asks(case, capsys, reason)


@pytest.mark.parametrize("name", ["text", "text-date", "text-from"])
def test_a_text_is_only_for_a_contract(case, capsys, name):
    for setting, over in (("ASK_LEGAL", dict(what="open one account at Example Hosting")), ("ASK_MONEY", {})):
        case.of(setting, **over).options[name] = "x"
        asks(case, capsys, "are only for a contract")


@pytest.mark.parametrize("left_out", [("party",), ("address",), ("text_date",), ("copy",), tuple(KEPT)])
def test_a_legal_use_with_an_incomplete_record_stops_the_next_check_whatever_it_is_about(case, capsys, left_out):
    case.lines = [case.line, made("ASK_LEGAL", id="P-004")]
    case.uses = {"P-004-01": use(None, None, **KEPT)}
    assert case.run(capsys)[0] == 0
    case.uses = {"P-004-01": use(None, None, **{key: value for key, value in KEPT.items() if key not in left_out})}
    asks(case, capsys, "the record of the use P-004-01 is incomplete" if len(left_out) == 4 else "the use P-004-01 is not written as a use is")


def test_the_checksum_may_stand_for_the_copy_and_nothing_strange_may(case, capsys):
    case.lines = [case.line, made("ASK_LEGAL", id="P-004")]
    kept = {key: value for key, value in KEPT.items() if key != "copy"}
    case.uses = {"P-004-01": use(None, None, **kept, checksum="0a" * 32)}
    assert case.run(capsys)[0] == 0
    for more in (dict(checksum="x"), dict(copy=""), dict(copy=7), dict(copy="x", note="x"), dict(copy="x", text_date="soon")):
        case.uses = {"P-004-01": use(None, None, **{**kept, **more})}
        asks(case, capsys, "not written as a use is")
    case.uses = {"P-003-01": use(**KEPT)}                   # a use of money has none of them
    asks(case, capsys, "not written as a use is")


def test_whose_data_it_is_has_to_be_said_and_to_fit_the_line(case, capsys):
    for line in (made("ASK_PRIVATE_DATA"), made("ASK_PRIVATE_DATA", what=OF_OTHERS, limit="once", until="2030-03-11")):
        case.of("ASK_PRIVATE_DATA").line = line
        right, wrong = ("own", "others") if "own" in line["limit"] else ("others", "own")
        case.options["data"] = right
        assert case.run(capsys)[0] == 0
        case.options["data"] = wrong
        asks(case, capsys, "do not say the same about whose data")
        for said in (None, "", "mine", "Own"):
            case.options["data"] = said
            asks(case, capsys, "--data is missing or is neither")
    case.of("ASK_DELETE").options["data"] = "own"
    asks(case, capsys, "--data is only for private data")


def test_other_peoples_data_has_its_form_and_seven_days(case, capsys):
    assert case.of("ASK_PRIVATE_DATA", what=OF_OTHERS, limit="once", until="2030-03-11").run(capsys)[0] == 0
    asks(case.of("ASK_PRIVATE_DATA", what=OF_OTHERS, limit="once", until="2030-03-12"), capsys, "more than 7 days")
    for left_out in (" of the buyers Example A and Example B", ", to Example Post", ", because they asked for delivery", "name and city", "of other people: ", "Example A and Example B"):
        asks(case.of("ASK_PRIVATE_DATA", what=OF_OTHERS.replace(left_out, "").strip(), limit="once", until="2030-03-11"), capsys, "not written in the form of ASK_PRIVATE_DATA")


# ---- 3: the hash and the number ----

@pytest.mark.parametrize("confirmed", ["0" * 64, "", "x", " ", None])
def test_another_hash_or_none_is_ask(case, capsys, confirmed):
    case.options["confirmed"] = confirmed
    asks(case, capsys, "--confirmed is missing" if confirmed is None else "its hash is another")


def test_one_changed_character_is_another_line(case, capsys):
    case.options["confirmed"] = hashlib.sha256(text(LINE).encode()).hexdigest()
    case.line = made(limit="51 USD in total, tax included")
    asks(case, capsys, "its hash is another")


def test_a_number_that_stands_twice_is_ask(case, capsys):
    case.lines = [case.line, made(what="a domain at Example Names")]
    asks(case, capsys, "stands 2 times")


# ---- 4: the days, the time zones and the copy ----

@pytest.mark.parametrize("now, allowed", [("2030-04-01T00:00:00+00:00", True), ("2030-04-01T09:59:59+00:00", True), ("2030-04-01T10:00:00+00:00", False),
                                          ("2030-04-01T12:59:00+03:00", True), ("2030-04-01T13:00:00+03:00", False), ("2030-04-01T23:59:00+14:00", True),
                                          ("2030-03-31T23:00:00-12:00", False), ("2030-04-02T00:00:00+14:00", False), ("2031-01-01T00:00:00+00:00", False)])
def test_the_last_day_ends_where_it_ends_first(case, capsys, now, allowed):
    case.now = datetime.fromisoformat(now)
    case.options["copied"] = now
    if allowed:
        assert case.run(capsys)[0] == 0
    else:
        asks(case, capsys, "last day has passed")


@pytest.mark.parametrize("setting", EVERY)
def test_a_last_day_too_far_ahead_is_ask_and_counts_from_the_confirmation(case, capsys, setting):
    last = datetime.fromisoformat(YES).date() + timedelta(days=permissions.DAYS[setting])
    assert case.of(setting, until=str(last)).run(capsys)[0] == 0
    asks(case.of(setting, until=str(last + timedelta(days=1))), capsys, "days after the confirmation")


def test_the_day_of_the_confirmation_is_the_earlier_one(case, capsys):
    case.line = made(until="2030-04-03")
    case.options["confirmed-at"] = "2030-03-04T03:00:00+02:00"
    assert case.run(capsys)[0] == 0
    case.options["confirmed-at"] = "2030-03-04T01:00:00+02:00"           # still 3 March in UTC
    asks(case, capsys, "more than 30 days")


@pytest.mark.parametrize("until", ["2030-02-30", "tomorrow", "20300401", "2030-4-1", "2030-W14-1", "9999-99-99", "0001-01-01", "2030-04-01T00:00"])
def test_a_last_day_that_is_no_date_is_ask(case, capsys, until):
    case.line = made(until=until)
    asks(case, capsys, "not a date")


@pytest.mark.parametrize("copied, allowed", [("2030-03-10T09:55:00+00:00", True), ("2030-03-10T09:54:59+00:00", False), ("2030-03-10T12:58:00+03:00", True)])
def test_an_old_copy_is_ask(case, capsys, copied, allowed):
    case.options["copied"] = copied
    if allowed:
        assert case.run(capsys)[0] == 0
    else:
        asks(case, capsys, "older than 5 minutes")


def test_the_age_of_the_copy_can_only_be_made_shorter(case, capsys):
    case.options["copy-minutes"] = "2"
    assert case.run(capsys)[0] == 0
    case.options["copy-minutes"] = "1"
    asks(case, capsys, "older than 1 minutes")
    for minutes in ("0", "6", "60", "5.0", "٥", "x"):
        case.options["copy-minutes"] = minutes
        asks(case, capsys, "is 1 to 5", alone=False)


@pytest.mark.parametrize("name", ["copied", "confirmed-at"])
@pytest.mark.parametrize("time", ["2030-03-10T09:58:00", "2030-03-10", "now", "20300310T095800+0000", "2030-03-10T09:58:00+23:00", "2030-13-10T09:58:00Z", "0001-01-01T00:00:00+14:00", "9" * 5000])
def test_a_time_without_an_offset_or_a_strange_one_is_ask(case, capsys, name, time):
    case.options[name] = time
    asks(case, capsys, f"--{name} is not a time")


def test_a_time_that_has_not_come_yet_is_ask(case, capsys):
    case.options["copied"] = "2030-03-10T10:01:00+00:00"
    asks(case, capsys, "has not come yet")
    case.options |= {"copied": COPIED, "confirmed-at": "2030-03-10T10:01:00+00:00"}
    asks(case, capsys, "has not come yet", "copied before the confirmation")
    case.options["confirmed-at"] = "2030-03-10T09:59:00+00:00"
    asks(case, capsys, "copied before the confirmation")


# ---- 5: the environment ----

def test_the_environment_and_the_board_must_say_the_same(case, capsys):
    other = made(id="P-004", what="a domain at Example Names")
    case.lines = [case.line, other, made("ASK_LEGAL", id="P-005")]
    for same in ([case.line, other], [other, case.line]):
        for said in (json.dumps(same), "\n".join(map(text, same))):
            case.environ = {"ASK_MONEY": said, "ASK_LEGAL": "ask"}
            assert case.run(capsys)[0] == 0
    for said in (text(case.line), json.dumps([case.line, case.line]), json.dumps([case.line, other, other]), json.dumps([case.line, made(id="P-004")]), json.dumps([text(case.line), text(other)]), "[]", "7\n8"):
        case.environ = {"ASK_MONEY": said}
        asks(case, capsys, "the environment and the board differ")


@pytest.mark.parametrize("said, reason", [("ask", "says ask"), ("ASK ", "says ask"), ("", "says ask"), ("yes", "cannot be read"), ("[", "cannot be read"), ("NaN", "cannot be read"), ("[" * 100_000, "cannot be read")])
def test_an_environment_that_says_ask_or_nothing_clear_is_ask(case, capsys, said, reason):
    case.environ = {"ASK_MONEY": said}
    asks(case, capsys, reason)


def test_a_line_that_stands_only_in_the_environment_does_not_count(case, capsys):
    case.environ, case.lines = {"ASK_MONEY": text(case.line)}, []
    asks(case, capsys, "does not stand in permissions")


# ---- 6: endings ----

def test_an_ending_ends_it_whenever_it_was_heard(case, capsys):
    for at in (HEARD, "2030-03-01T10:00:00+00:00"):
        case.endings = {"E-001-P-003": ending("P-003", at)}
        asks(case, capsys, "has ended: E-001-P-003")


def test_all_ends_what_was_confirmed_before_it_and_not_what_came_after(case, capsys):
    for at in (HEARD, YES, "2030-03-04T08:00:00Z", "2030-03-04T09:59:59+02:00", "2030-03-04T09:50:00+02:00"):
        case.endings = {"E-001-all": ending("all", at)}
        asks(case, capsys, "has ended: E-001-all")
    case.endings = {"E-001-all": ending("all", "2030-03-04T09:49:59+02:00"), "E-002-P-004": ending()}
    assert case.run(capsys)[0] == 0


def test_two_endings_with_one_number_are_no_fault_and_both_count(case, capsys):
    case.endings = {"E-001-P-004": ending(), "E-001-P-005": ending("P-005")}
    assert case.run(capsys)[0] == 0
    case.endings = {"E-001-P-004": ending(), "E-001-all": ending("all")}
    asks(case, capsys, "has ended: E-001-all")


@pytest.mark.parametrize("says", ["", "stop", "[]", "null", '{"at": NaN}', '{"at": "a", "at": "b"}'])
def test_an_ending_that_cannot_be_read_stops_everything_and_still_ends(case, capsys, says):
    case.endings = {"E-001-P-004": says}
    asks(case, capsys, "E-001-P-004 cannot be read")
    case.endings = {"E-001-all": says}
    asks(case, capsys, "E-001-all cannot be read", "has ended")


@pytest.mark.parametrize("says", [{}, {"at": HEARD}, {"ends": "P-004", "at": HEARD}, {"heard_by": "manager", "at": HEARD}, ending(heard_by=""), ending(heard_by=7), ending(note="x"), ending(at="2030-03-05"), ending(at="2030-03-05T10:00Z"), ending(at=7), ending(at="2030-03-10T10:00:01+00:00")])
def test_an_ending_that_lacks_something_stops_everything(case, capsys, says):
    case.endings = {"E-001-P-004": says}
    asks(case, capsys, "does not say what it ends, when it was heard (with seconds) and by whom")


@pytest.mark.parametrize("ends", ["P-003", "all", "p-004", None, ["P-004"]])
def test_an_ending_whose_name_says_something_else_stops_everything(case, capsys, ends):
    case.endings = {"E-001-P-004": ending(ends)}
    asks(case, capsys, "says something else than its name")


# ---- 7: numbers and folders ----

@pytest.mark.parametrize("uses", [{"P-003-02": use()}, {"P-003-01": use(), "P-003-03": use(total="14 USD")}, {"P-003-00": use()}])
def test_a_missing_use_is_ask(case, capsys, uses):
    case.uses = uses
    asks(case, capsys, "a number is missing among the uses of P-003")


def test_a_missing_use_of_another_permission_stops_this_one_too(case, capsys):
    case.uses = {"P-009-02": use()}
    asks(case, capsys, "a number is missing among the uses of P-009")


@pytest.mark.parametrize("numbers", [("002",), ("001", "003"), ("000",)])
def test_a_missing_ending_is_ask(case, capsys, numbers):
    case.endings = {f"E-{number}-P-004": ending() for number in numbers}
    asks(case, capsys, "a number is missing among the endings")


def test_fewer_than_were_reported_is_ask(case, capsys):
    case.endings, case.uses = {"E-001-P-004": ending()}, {"P-003-01": use()}
    case.options |= {"last-ending": "1", "last-use": "1"}
    assert case.run(capsys)[0] == 0
    case.options["last-ending"] = "2"
    asks(case, capsys, "fewer endings")
    case.options |= {"last-ending": "0", "last-use": "2"}
    asks(case, capsys, "fewer uses")


@pytest.mark.parametrize("name", ["permissions", "permission-uses", "permissions-ended"])
def test_a_missing_place_is_ask_and_so_is_one_of_the_wrong_kind(case, capsys, name):
    case.write()
    path = case.board / name
    path.unlink() if path.is_file() else path.rmdir()
    for make in (lambda: None, path.mkdir if name == "permissions" else path.touch):
        make()
        code, said = case.run(capsys, write=False)
        assert code == 1 and f"{name} is missing or cannot be read" in said


def test_a_folder_that_is_not_there_at_all_is_ask(case, capsys):
    code, said = case.run(capsys, write=False)
    assert code == 1 and said.count("is missing or cannot be read") == 3


@pytest.mark.parametrize("name", ["P-003-1", "P-003-001", "p-003-01", "P-0003-01", "P-003-01.json", "P-003-01 (1)", "P-003-01-E-001", "E-001-P-003", ".DS_Store", "P-003-٠١", "<b>x"])
def test_a_use_with_a_strange_name_is_ask_and_the_name_is_not_repeated(case, capsys, name):
    case.uses = {"P-003-01": use(), name: use()}
    said = asks(case, capsys, "permission-uses has a file whose name is not a number")
    assert name not in said


@pytest.mark.parametrize("name", ["E-1-all", "E-001-ALL", "E-001", "E-001-P-3", "E-001-all.txt", "stop"])
def test_an_ending_with_a_strange_name_is_ask(case, capsys, name):
    case.endings = {name: ending("all")}
    asks(case, capsys, "permissions-ended has a file whose name is not a number")


def test_links_big_files_and_other_encodings_are_not_read(case, capsys, tmp_path):
    case.write()
    outside = tmp_path / "outside"
    outside.write_text(text(use()), encoding="utf-8")
    place = case.board / "permission-uses" / "P-003-01"
    place.symlink_to(outside)
    assert "P-003-01 cannot be read" in case.run(capsys, write=False)[1]
    place.unlink()
    for data in (b" " * (permissions.BIGGEST + 1), text(use()).encode("utf-16"), b"\xff"):
        place.write_bytes(data)
        code, said = case.run(capsys, write=False)
        assert code == 1 and "P-003-01 cannot be read" in said
    place.unlink()
    os.mkfifo(place)                                    # reading it would wait for ever
    assert "P-003-01 cannot be read" in case.run(capsys, write=False)[1]


@pytest.mark.parametrize("at", [None, "2030-03-05T10:00:00", "2030-03-10T10:00:01+00:00"])
def test_a_use_without_a_real_time_is_ask(case, capsys, at):
    case.uses = {"P-003-01": use(at=at)}
    asks(case, capsys, "has no time, or one that has not come yet")


@pytest.mark.parametrize("over", [{"ended": "maybe"}, {"ended": ""}, {"ended": False}, {"ended": []}, {"card": "x"}, {"card": None}, {"what": ""}, {"what": 7}, {"note": "x"}])
def test_a_use_that_is_not_written_as_one_is_ask(case, capsys, over):
    case.uses = {"P-003-01": use(**over)}
    asks(case, capsys, "not written as a use is")


def test_a_use_from_before_the_confirmation_is_ask(case, capsys):
    case.uses = {"P-003-01": use(at="2030-03-04T09:59:00+02:00")}
    asks(case, capsys, "a use from before its confirmation")


# ---- 8: money ----

@pytest.mark.parametrize("ended", ["done", "failed", "unclear"])
def test_every_use_counts_however_it_ended(case, capsys, ended):
    case.uses = {"P-003-01": use("43 USD", "43 USD", ended=ended)}
    code, said = case.run(capsys)
    assert code == 0 and "Write the use P-003-02 first (total with this one: 50 USD of 50 USD)" in said
    assert "Last reported: use 0, ending 0. On the board: use 1, ending 0, used so far 43 USD." in said and "private folder" in said
    case.uses = {"P-003-01": use("43.01 USD", "43.01 USD", ended=ended)}
    asks(case, capsys, "limit is reached, or would be passed")


def test_a_use_whose_end_is_not_written_stops_the_same_permission_only(case, capsys):
    case.uses = {"P-003-01": use("30 USD", "30 USD", ended=None)}
    asks(case, capsys, "how a use of P-003 ended is not written yet")
    case.options["amount"] = "30 USD"                      # this very use, already written down: it counts twice rather than never
    asks(case, capsys, "is not written yet", "limit is reached, or would be passed")
    case.uses, case.options["amount"] = {"P-009-01": use(ended=None)}, "7 USD"
    assert case.run(capsys)[0] == 0


def test_the_total_is_added_up_here_and_compared(case, capsys):
    case.uses = {"P-003-01": use("20.10 USD", "20.1 USD"), "P-003-02": use("20.20 USD", "40.30 USD")}
    assert "47.30 USD of 50 USD" in case.run(capsys)[1]
    for total in ("20.20 USD", "60.40 USD", "40.30 EUR", None, "40.30"):              # one left out, one counted twice, ...
        case.uses["P-003-02"] = use("20.20 USD", total)
        asks(case, capsys, "is not the sum of the uses")


@pytest.mark.parametrize("amount", ["7", "USD 7", "$7", "7 EUR", "7 ILS", "7 usd", "7 US", "7USD", "7  USD", "-7 USD", "+7 USD", "0 USD", "0.00 USD", "7,5 USD", "7.555 USD", "1e1 USD", "07 USD", "NaN USD",
                                    "Infinity USD", "٧ USD", "７ USD", "7 U\u0405D", "7 USD\n", " 7 USD", "7 USD or more", "9" * 5000 + " USD", ""])
def test_an_amount_that_is_not_plainly_in_the_currency_is_ask(case, capsys, amount):
    case.uses = {"P-003-01": use(amount, "7 USD")}
    asks(case, capsys, "amount of its use 01 cannot be read")
    case.uses, case.options["amount"] = {}, amount
    if amount.startswith("-"):
        with pytest.raises(SystemExit) as end:
            case.run(capsys)
        assert end.value.code == 2
    else:
        asks(case, capsys, "--amount is not an amount in the unit")


@pytest.mark.parametrize("limit, reason", [
    ("50 USD in total", "tax included"), ("50 USD in total, before tax", "tax included"), ("50 USD, tax included", "not written"), ("0 USD in total, tax included", "not written"),
    ("50 USD or 50 EUR in total, tax included", "not written"), ("50 USD in total, tax included, or more", "not written"), ("$50 in total, tax included", "not written"),
    ("1,000 USD in total, tax included", "not written"), ("1e9 USD in total, tax included", "not written"), ("9999999999 USD in total, tax included", "not written"),
    ("about 50 USD in total, tax included", "not written"), ("50 usd in total, tax included", "not written")])
def test_a_limit_of_money_that_is_not_plain_is_ask(case, capsys, limit, reason):
    case.line = made(limit=limit)
    asks(case, capsys, reason)


@pytest.mark.parametrize("what", ["a subscription at Example Hosting", "a free trial at Example Hosting", "monthly hosting", "hosting, 5 USD per month", "hosting that renews", "מנוי באתר", "hosting, automatic", "hosting, automatically paid", "hosting with auto-renewal", "hosting, yearly billing", "אחסון בהוראת קבע"])
def test_a_subscription_is_ask(case, capsys, what):
    case.line = made(what=what)
    asks(case, capsys, "subscription or a trial")


def test_an_amount_is_needed_for_money_and_wrong_elsewhere(case, capsys):
    case.options["amount"] = None
    asks(case, capsys, "--amount is missing")
    case.of("ASK_LEGAL").options["amount"] = "7 USD"
    asks(case, capsys, "--amount is only for")


# ---- 9: one named action, messages, times ----

HEAVY = [("ASK_SECRETS", {}), ("ASK_LEGAL", {}), ("ASK_CHECKS", dict(limit="1 time")), ("ASK_DELETE", dict(what="delete the folder Old Drafts", limit="once")), ("ASK_ACCESS", dict(limit="once, as owner")),
         ("ASK_PRIVATE_DATA", dict(what=OF_OTHERS, limit="once"))]


@pytest.mark.parametrize("setting, over", HEAVY)
@pytest.mark.parametrize("ended", ["done", "failed", "unclear", None])
def test_a_heavy_action_is_covered_once_whatever_came_of_it(case, capsys, setting, over, ended):
    case.of(setting, **over, until="2030-03-11")
    assert case.run(capsys)[0] == 0
    case.uses = {"P-003-01": use(None, None, ended=ended, **(KEPT if setting == "ASK_LEGAL" else {}))}
    asks(case, capsys, "one named action, once, and has been used", *(["is not written yet"] if ended is None else []))


@pytest.mark.parametrize("setting, over", [
    ("ASK_SECRETS", dict(limit="2 times")), ("ASK_LEGAL", dict(limit="2 times")), ("ASK_CHECKS", dict(limit="2 times")),
    ("ASK_DELETE", dict(limit="2 times", what="delete the folder Old Drafts")), ("ASK_DELETE", dict(what="delete the folder Old Drafts, for good")),
    ("ASK_ACCESS", dict(limit="2 times, writing")), ("ASK_ACCESS", dict(limit="2 times, as owner")), ("ASK_ACCESS", dict(what="make the folder Plans public", limit="2 times")),
    ("ASK_PRIVATE_DATA", dict(what=OF_OTHERS, limit="2 times", until="2030-03-11"))])
def test_a_heavy_action_more_than_once_is_ask(case, capsys, setting, over):
    asks(case.of(setting, **over), capsys, "covers one named action, once, and its limit says more", alone="for good" not in str(over))


def test_the_number_of_messages_is_a_limit(case, capsys):
    case.of("ASK_CONTACT").uses = {"P-003-01": use("1 message", "1 message"), "P-003-02": use("1 message", "2 messages", ended="unclear")}
    assert "3 messages of 3 messages" in case.run(capsys)[1]
    case.uses["P-003-03"] = use("1 message", "3 messages", ended="failed")
    asks(case, capsys, "limit is reached")
    case.uses, case.options["amount"] = {}, "2 messages"
    asks(case, capsys, "one use is one message")


@pytest.mark.parametrize("setting", ["ASK_DELETE", "ASK_COMPUTER", "ASK_PRIVATE_DATA", "ASK_ACCESS", "ASK_NOT_CHECKED"])
def test_the_number_of_times_is_a_limit(case, capsys, setting):
    case.of(setting).uses = {f"P-003-0{n}": use(None, None) for n in (1, 2)}
    assert case.run(capsys)[0] == 0
    case.uses["P-003-03"] = use(None, None)
    asks(case, capsys, "limit is reached")


@pytest.mark.parametrize("setting, limit", [("ASK_CONTACT", "a few messages"), ("ASK_CONTACT", "0 messages"), ("ASK_CONTACT", "3 messages per day"), ("ASK_NOT_CHECKED", "as needed"), ("ASK_NOT_CHECKED", "0 times"),
                                            ("ASK_NOT_CHECKED", "3 times per week"), ("ASK_NOT_CHECKED", "3 times, each week"), ("ASK_NOT_CHECKED", "once, or more"), ("ASK_NOT_CHECKED", "1000 times"), ("ASK_NOT_CHECKED", "21 times"), ("ASK_CONTACT", "21 messages"), ("ASK_LEGAL", "one"), ("ASK_LEGAL", "once, this text"),
                                            ("ASK_CHECKS", "once, or the QA review"), ("ASK_DELETE", "2 times, cannot be restored from the trash"), ("ASK_DELETE", "2 times, can be restored from memory"), ("ASK_DELETE", "2 times, can be restored by hand"),
                                            ("ASK_ACCESS", "2 times, reading only and writing"), ("ASK_PRIVATE_DATA", "2 times, own data only, or theirs")])
def test_a_limit_that_cannot_be_read_is_ask(case, capsys, setting, limit):
    asks(case.of(setting, limit=limit), capsys, "not written in a way this tool can read")


def test_twenty_times_is_the_most(case, capsys):
    assert case.of("ASK_NOT_CHECKED", limit="20 times").run(capsys)[0] == 0 and case.of("ASK_CONTACT", limit="20 messages").run(capsys)[0] == 0


# ---- the form of "what" ----

def test_every_form_of_the_document_is_allowed_by_check_too(case, capsys):
    for setting, what, limit in written_forms():
        case.of(setting, what=what.replace("0536ae765e24403f539ad7cf4a21372b17f48f5e085e888cb2103eccf142ee77", SUM), limit=limit, until="2030-03-11")
        assert case.run(capsys)[0] == 0, (setting, what, limit)


FORMS = {
    "ASK_MONEY": ["hosting", "hosting at a shop", "hosting at the shop", "hosting at somebody", "hosting at Example Hosting and Example Maps", "hosting at Example Hosting, Example Maps", "hosting at Example Hosting at Example Maps", "at Example Hosting", "hosting at "],
    "ASK_CONTACT": ["order dates", "order dates to Sam Example", "order dates, to customers", "order dates, to the customers of Example Hosting", "order dates, to Sam Example, Dana Example", "order dates, to Sam and Dana", "order dates, to Sam, to Dana",
                    "order dates, to לקוחות", "order dates, to דנה וגם רון"],
    "ASK_PRIVATE_DATA": ["opening hours", "opening hours, to a map site", "opening hours, to Example Maps and Example Post", OF_OTHERS],
    "ASK_COMPUTER": ["page-reader", "page-reader latest", "page-reader version new", "page-reader and card-reader version 2", "use the computer", "use my computer", "use the printer and the camera", "use three cameras", "use sudo", "use the browser", "use Firefox", "use the browser for reading", "use sudo for one update", "use Sudo for one update", "use PowerShell for one update", "use Firefox for reading and for printing", "use Firefox for reading for Sam", "use the מחשב"],
    "ASK_ACCESS": ["the folder Plans", "the folder Plans, for the internet", "the folder Plans, for World", "the folder Plans, for people with the Link", "the folder Plans, open to Guests, for Sam Example", "the folder Plans, for customers", "Plans online, for Sam Example",
                   "the folder Plans, for Sam Example and friends", "the folders Plans and Photos, for Sam Example", "the folder Plans, for האינטרנט", "the folder Plans, for קישור", "3 folders, for Sam Example"],
    "ASK_NOT_CHECKED": ["the security review", "the QA test", "qa-tester", "a real phone and the review", "a phone", "A real phone", "a real phone, or the tests", "the private board"],
    "ASK_DELETE": ["old drafts", "delete", "remove old drafts"],
}


@pytest.mark.parametrize("setting, what", [(setting, what) for setting, whats in FORMS.items() for what in whats])
def test_what_is_not_in_the_form_is_ask(case, capsys, setting, what):
    case.of(setting).line["what"] = what
    asks(case, capsys, "permissions, line 1" if what.endswith(" ") else f"not written in the form of {setting}", alone=False)


@pytest.mark.parametrize("setting, what, limit", [
    ("ASK_SECRETS", "two secrets in three places", "once"), ("ASK_SECRETS", "secrets in Example Hosting", "once"), ("ASK_SECRETS", "MAIL_TOKEN", "once"), ("ASK_SECRETS", "MAIL_TOKEN and MAP_TOKEN in Example Hosting", "once"),
    ("ASK_SECRETS", "MAIL_TOKEN in Example Hosting and Example Maps", "once"), ("ASK_SECRETS", "MAIL_TOKEN in several places", "once"), ("ASK_SECRETS", "KEYS in Example Hosting", "once"), ("ASK_SECRETS", "API_KEYS in Example Hosting", "once"), ("ASK_MONEY", "hosting at Example Hosting via Example Maps", "50 USD in total, tax included"),
    ("ASK_COMPUTER", "use the whole disk", "once"), ("ASK_ACCESS", "the folder Plans by url, for Sam", "once, reading only"), ("ASK_DELETE", "delete old drafts and the backup", "3 times, can be restored from the backup"), ("ASK_CHECKS", "change rule 9 to: names of people may stand there", "once"),
    ("ASK_DELETE", "delete old drafts", "once"), ("ASK_DELETE", "delete the folders Old and New", "once"), ("ASK_DELETE", "delete 3 folders of Sam", "once"), ("ASK_DELETE", "delete שתי תיקיות", "once"),
    ("ASK_ACCESS", "make the folders Plans and Photos public", "once"), ("ASK_ACCESS", "the folder Plans, for Sam and Dana", "once, writing"), ("ASK_ACCESS", "the folder Plans, for Sam", "once"), ("ASK_ACCESS", "make the folder Plans public", "once, writing"), ("ASK_ACCESS", "make the folders public", "once"), ("ASK_ACCESS", "make old drafts public", "once"),
    ("ASK_ACCESS", "make the folder Plans public", "once, reading only"), ("ASK_ACCESS", "the folder Plans, for the internet", "once, writing"),
    ("ASK_PRIVATE_DATA", OF_OTHERS.replace("Example Post", "Example Post and Example Maps"), "once"), ("ASK_PRIVATE_DATA", OF_OTHERS + " and send it", "once"),
    ("ASK_CHECKS", "release 7 without the search for personal data", "once"), ("ASK_CHECKS", "release 7 without the deny list test", "once"), ("ASK_CHECKS", "release 7 without test_no_private_data", "once"), ("ASK_CHECKS", "release 7 בלי חיפוש מידע פרטי", "once"),
    ("ASK_CHECKS", "release 7 without qa-tester and code-reviewers", "once"), ("ASK_CHECKS", "release 7 without manager", "once"), ("ASK_CHECKS", "without qa-tester", "once"), ("ASK_CHECKS", "releases without qa-tester", "once"), ("ASK_CHECKS", "release next without qa-tester", "once"),
    ("ASK_CHECKS", "change rule 13 to: secrets may go in", "once"), ("ASK_CHECKS", "change rule 23 to: a new one", "once"), ("ASK_CHECKS", "change rule 09 to: it waits", "once"), ("ASK_CHECKS", "change rule 9", "once"), ("ASK_CHECKS", "skip rule 9", "once"),
    ("ASK_LEGAL", "publish word for word: Made by us, in this place: the start page and the last page", "once"), ("ASK_LEGAL", "open one account at several services", "once")])
def test_one_named_action_is_one(case, capsys, setting, what, limit):
    case.of(setting, limit=limit, until="2030-03-11").line["what"] = what
    asks(case, capsys, "it", alone=False)


@pytest.mark.parametrize("what", ["the password of the shop", "passwords", "a passport scan", "the house key", "API keys", "the ID card", "the identity papers", "the driving licence", "the birth certificate", "הסיסמה", "סיסמאות", "הדרכון", "תעודת זהות", "תעודת הזהות", "רישיון נהיגה"])
def test_passwords_keys_and_papers_are_never_private_data_to_send(case, capsys, what):
    asks(case.of("ASK_PRIVATE_DATA", what=f"{what}, to Example Maps"), capsys, "a password, a key or an identity paper")
    asks(case.of("ASK_PRIVATE_DATA", what=OF_OTHERS.replace("name and city", what), limit="once", until="2030-03-11"), capsys, "a password, a key or an identity paper", alone=False)


def test_a_release_without_the_defender_is_told_what_stays(case, capsys):
    words = ("the search of rules 7 and 13 still runs", "with the private word list", "the check file names who did", "does not count for a release that changes what permits")
    said = case.of("ASK_CHECKS", what="release 7 without security-defender").run(capsys)
    assert said[0] == 0 and all(word in said[1] for word in words)
    said = case.of("ASK_CHECKS").run(capsys)
    assert said[0] == 0 and not any(word in said[1] for word in words)


def test_the_roles_are_those_of_the_release_check_and_the_rules_are_counted():
    assert set(permissions.ROLES) == set(release_check.VERSION) | {release_check.LEGAL[0]}
    numbers = [int(number) for number in re.findall(r"(?m)^\| (\d+) \| ", (ROOT / "team" / "rules.md").read_text(encoding="utf-8"))]
    assert numbers == list(range(1, permissions.RULES + 1))


# ---- 10 and 11: the project, the rest ----

@pytest.mark.parametrize("project", ["garden-shops", "Garden-shop", "garden-shop ", "g\u0430rden-shop", "", "*"])
def test_another_project_is_ask(case, capsys, project):
    case.options["project"] = project
    asks(case, capsys, "for another project")


@pytest.mark.parametrize("project, reason", [("garden-shop, tool-shop", "more than one project"), ("garden-shop and tool-shop", "more than one project"), ("all projects", "not limited"), ("any", "not limited")])
def test_more_than_one_project_is_ask(case, capsys, project, reason):
    case.line, case.options["project"] = made(project=project), project
    asks(case, capsys, reason)


@pytest.mark.parametrize("line", [row(), row("PUSH_WITHOUT_ASKING", "yes"), row("PACKAGE_WAIT_DAYS", "5")])
def test_a_row_is_not_a_permission(case, capsys, line):
    case.line = line
    asks(case, capsys, "not a permission")


def test_what_is_missing_in_the_call_is_ask_and_all_of_it_is_named(case, capsys):
    code = permissions.main(["check"], NOW, {})
    said = capsys.readouterr().out
    assert code == 1 and [re.match(r"  - --([a-z-]+) is missing", line)[1] for line in said.splitlines()[1:]] == ["board", "copied", "id", "project", "confirmed", "confirmed-at", "last-use", "last-ending"]


@pytest.mark.parametrize("name, value, reason", [("id", "P-3", "--id is not"), ("id", "P-003 ", "--id is not"), ("id", "<b>secret</b>", "--id is not"), ("last-use", "x", "--last-use is not"),
                                                 ("last-use", "٢", "--last-use is not"), ("last-ending", "1.0", "--last-ending is not"), ("last-ending", "9" * 5000, "--last-ending is not")])
def test_a_strange_value_is_ask_and_is_not_repeated(case, capsys, name, value, reason):
    case.options[name] = value
    said = asks(case, capsys, reason)
    assert "secret" not in said and "999" not in said


def test_every_reason_is_named_together(case, capsys):
    case.lines = [LINE | dict(what="see all of plan.md", limit="50 USD", until="2030-03-09"), "hello"]
    case.uses, case.endings, case.environ = {"P-003-02": use("7 EUR", at="2030-03-01T10:00:00Z", ended=None)}, {"E-002-all": ending("all")}, {"ASK_MONEY": "ask"}
    case.options |= {"copied": "2030-03-10T09:00:00Z", "project": "tool-shop", "last-use": "3", "last-ending": "3"}
    asks(case, capsys, "older than 5 minutes", "line 2: is not one line", "among the uses", "among the endings", "fewer endings", "fewer uses", "has ended", "before its confirmation", "its hash is another",
         "another project", "says ask", "points somewhere else", "not limited", "tax included", "last day has passed", "in the form of ASK_MONEY", "not written yet")


def test_a_fault_of_the_tool_itself_is_ask_without_the_text_of_the_fault(case, capsys, monkeypatch):
    def broken(*_):
        raise RuntimeError("Sam Example")
    monkeypatch.setattr(permissions, "terms", broken)
    assert "Sam" not in asks(case, capsys, "this tool failed (RuntimeError)")


# ---- the call, and what the tool never does ----

@pytest.mark.parametrize("args", [[], ["use"], ["check", "--force"], ["check", "P-003"], ["check", "--id", "P-003", "--id", "P-004"], ["check", "--project=--amount"], ["check", "--project", "--amount"], ["check", "--project= -x"],
                                  ["check", "--conf", "x"], ["check", "--help"], ["check", "--", "P-003"], ["show"], ["show", "--line"], ["list"], ["list", "--board", "a", "--id", "P-003"], ["check", "--sam-example"]])
def test_a_wrong_call_ends_with_2_and_repeats_nothing(capsys, args):
    with pytest.raises(SystemExit) as end:
        permissions.main(args, NOW, {})
    said = capsys.readouterr()
    assert end.value.code == 2 and said.out == "" and "Nothing is permitted" in said.err and "sam" not in said.err


@pytest.mark.parametrize("setting", EVERY)
def test_show_gives_the_exact_line_and_the_hash_that_check_wants(capsys, setting):
    line = text(made(setting, until="2030-03-12"))
    assert permissions.main(["show", "--line", line], NOW, {}) == 3
    said = capsys.readouterr().out
    assert line in said.splitlines() and hashlib.sha256(line.encode()).hexdigest() in said and "this permits nothing" in said and "cannot know" in said
    assert ("One named action, once." in said) == (setting in ("ASK_SECRETS", "ASK_LEGAL", "ASK_CHECKS"))


def test_show_names_the_faults_of_a_proposal_and_gives_no_hash(capsys):
    assert permissions.main(["show", "--line", text(made(limit="50 USD", what="see plan.md", until="2030-06-01"))], NOW, {}) == 1
    said = capsys.readouterr().out
    assert "points somewhere else" in said and "tax included" in said and not re.search(r"[0-9a-f]{64}", said) and "plan" not in said


def test_show_also_shows_a_row_and_a_protective_setting_but_no_strange_value(capsys):
    for line in (row(), row("PACKAGE_WAIT_DAYS", "5"), row("COMPUTER_ROLES", "device-tester, sysadmin")):
        assert permissions.main(["show", "--line", text(line)], NOW, {}) == 3 and "no last day" in capsys.readouterr().out
    for line in (row(value="always"), row("PUSH_WITHOUT_ASKING"), row("PACKAGE_WAIT_DAYS", "91"), row("PACKAGE_WAIT_DAYS", "-1"), row("AUTO_HIRES", "11"), row("HIRING", "yes"), row("COMPUTER_ROLES", "<b>"), row(project="<b>x</b>")):
        assert permissions.main(["show", "--line", text(line)], NOW, {}) == 1


def test_list_names_what_every_report_needs_and_no_names(case, capsys):
    values = [("WHO_DECIDES", "on its own"), ("PUSH_WITHOUT_ASKING", "yes"), ("PACKAGE_WAIT_DAYS", "3"), ("PACKAGE_WAIT_DAYS", "9"), ("COMPUTER_ROLES", "device-tester"), ("AUTO_HIRES", "3"), ("HIRING", "auto")]
    case.lines = [case.line, made("ASK_LEGAL", id="P-004"), *(row(setting, value, id=f"P-01{n}") for n, (setting, value) in enumerate(values))]
    case.uses = {"P-003-01": use("14 USD", "14 USD")}
    case.endings = {"E-001-P-010": ending("P-010"), "E-002-all": ending("all")}
    case.write()
    assert permissions.main(["list", "--board", str(case.board)], NOW, {"PACKAGE_WAIT_DAYS": "0", "HIRING": "ask"}) == 3
    said = capsys.readouterr().out
    for words in ("Last ending: 2; E-002-all", "Permission P-003: ASK_MONEY, until 2030-04-01, left: 36 of 50 USD, last use: 1. ended by E-002-all, unless it was confirmed later", "Permission P-004",
                  "Row P-010: WHO_DECIDES = on its own. ended: E-001-P-010", "Row P-011", "P-012: PACKAGE_WAIT_DAYS is looser than its default: 3, not 7. ended by E-002-all, unless it was confirmed later; what is ended counts as the default", "P-014: COMPUTER_ROLES is looser", "P-015", "P-016: HIRING is looser",
                  "in the environment: PACKAGE_WAIT_DAYS is looser", "cannot know which of these lines the operator confirmed", "permits nothing"):
        assert words in said, words
    assert "P-013" not in said and "environment: HIRING" not in said and not re.search("garden|Example|device-tester|month", said)


@pytest.mark.parametrize("environ, said", [({}, None), ({"PACKAGE_WAIT_DAYS": "", "HIRING": "", "AUTO_HIRES": " ", "COMPUTER_ROLES": ""}, None), ({"PACKAGE_WAIT_DAYS": "x"}, "PACKAGE_WAIT_DAYS cannot be read"),
                                           ({"PACKAGE_WAIT_DAYS": "8", "AUTO_HIRES": "2"}, None), ({"AUTO_HIRES": "3"}, "AUTO_HIRES is looser"), ({"HIRING": "yes"}, "HIRING cannot be read"), ({"COMPUTER_ROLES": "sysadmin"}, "COMPUTER_ROLES is looser")])
def test_list_names_what_is_looser_in_the_environment(case, capsys, environ, said):
    case.write()
    permissions.main(["list", "--board", str(case.board)], NOW, environ)
    found = [line for line in capsys.readouterr().out.splitlines() if line.startswith("Protective setting in the environment")]
    assert found == ([f"Protective setting in the environment: {said}{' than its default' if 'looser' in said else ''}"] if said else [])


def test_list_says_ask_when_the_board_is_broken(case, capsys):
    case.lines = [case.line, case.line, "hello"]
    case.write()
    assert permissions.main(["list", "--board", str(case.board)], NOW, {}) == 1
    said = capsys.readouterr().out
    assert "stands 2 times" in said and "line 3" in said and "Last ending: 0" in said


def test_it_writes_nothing_and_opens_no_connection(case, capsys, monkeypatch):
    def refuse(*_, **__):
        raise AssertionError("network")
    monkeypatch.setattr(socket, "socket", refuse)
    case.uses, case.endings = {"P-003-01": use()}, {"E-001-P-004": ending()}
    case.write()
    state = lambda: {path: (path.stat().st_mtime_ns, path.read_bytes() if path.is_file() else b"") for path in case.board.rglob("*")}
    before = state()
    assert case.run(capsys, write=False)[0] == 0
    permissions.main(["list", "--board", str(case.board)], NOW, {})
    assert before == state()
    imports = set(re.findall(r"(?m)^(?:import|from) (\w+)", SOURCE))
    assert imports - {"package_wait", "release_check"} <= sys.stdlib_module_names and not imports & {"socket", "urllib", "http", "subprocess", "ssl", "shutil", "tempfile"}
    assert not re.search(r"write_(?:text|bytes)|\bopen\(|\.unlink|\.mkdir|os\.(?!environ)", SOURCE)


def test_the_command_itself(case):
    """As it is called, with the real clock and a poor locale: the answer is "ask", and Hebrew does not break it."""
    case.write()
    run = lambda *args: subprocess.run([sys.executable, str(ROOT / "tools" / "permissions.py"), *args], capture_output=True, encoding="utf-8", env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})
    asked = run(*case.args())
    assert asked.returncode == 1 and "no permission counts yet" in asked.stdout and asked.stderr == ""
    line = text(row(value="asks", project="גינה"))
    shown = run("show", "--line", line)
    assert shown.returncode == 3 and line in shown.stdout
    assert run("--help").returncode == 3 and run("--help", "check").returncode == 2


# ---- planted faults: each opens one hole, and the case beside it has to notice ----

def spoiled(*changes: tuple[str, str]):
    source = SOURCE.replace("IN_FORCE = False", "IN_FORCE = True")
    for old, new in changes:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    tool = types.ModuleType("spoiled")
    tool.__file__ = permissions.__file__
    sys.modules["spoiled"] = tool                    # the dataclasses look their module up
    exec(compile(source, "spoiled", "exec"), tool.__dict__)
    return tool


def with_(**given):
    """What is different from a case in order: options by their names, and line, lines, uses, endings, environ, now."""
    def change(case):
        for name, value in given.items():
            if name in ("line", "lines", "uses", "endings", "environ", "now"):
                setattr(case, name, value)
            else:
                case.options[name.replace("_", "-")] = value
    return change


def of(setting, uses=None, **over):
    return lambda case: with_(uses=uses or {})(case.of(setting, **over))


HASH = "hashlib.sha256(text.encode()).hexdigest() != options.confirmed:"
PLANTED = {
    "the parts are not counted": ("if set(line) != parts:", "if not set(line) >= parts:", with_(line=made(note="x"))),
    "any length": ("LONGEST, BIGGEST, MOST_FILES = 1000", "LONGEST, BIGGEST, MOST_FILES = 9999", with_(line=made(what="hosting " * 130 + "x"))),
    "hidden characters": ("if not READABLE.fullmatch(text) or MIXED.search(text):", "if MIXED.search(text):", with_(line=made(what="host\u200bing"))),
    "mixed letters": ("if not READABLE.fullmatch(text) or MIXED.search(text):", "if not READABLE.fullmatch(text):", with_(line=made(what="h\u05e1sting"))),
    "escapes": ('if "\\\\" in text:', "if False:", with_(line=HOSTILE["an escape"])),
    "secrets": ("if SECRET.search(re.sub(", "if False and str((", with_(line=made(what="hosting ghp_abc"))),
    "a key twice": ("if len({key for key, _ in found}) != len(found):", "if False:", with_(line=HOSTILE["a key twice"])),
    "markup": ("if any(MARKUP.search(line[name]) for name in said):", "if False:", with_(line=made(what="~hosting~"))),
    "pointers": ("if any(ELSEWHERE.search(text) for text in said.values()):", "if False:", with_(line=made(what="see plan"))),
    "accents": ("if not unicodedata.combining(c)", "", with_(line=made(what="sée plan"))),
    "everything": ("if any(BROAD.search(text) for text in said.values()):", "if False:", with_(line=made(what="everything"))),
    "the rules themselves": ("if any(UNCOVERED.search(text) for text in said.values()) or", "if", of("ASK_CHECKS", what="change rule 9 to: the endings")),
    "a contract without its parts": ('return [f"the text it accepts lacks', 'return [] and [f"the text it accepts lacks', lambda case: with_(text=None, text_date=None, text_from=None)(case.of("ASK_LEGAL", what="accept the terms"))),
    "a contract with a false date": ('if not day(match["date"]):', "if False:", lambda case: with_(text_date="2030-02-30")(case.of("ASK_LEGAL", what=CONTRACT.replace("02-01", "02-30")))),
    "two contracts": ('if TWO.search(title) or not one(match["party"]) else []', "if False else []", of("ASK_LEGAL", what=CONTRACT.replace(" of 2030", " and Privacy Policy of 2030"))),
    "two accounts": ('return [] if one(match[1]) else', "return [] if True else", of("ASK_LEGAL", what="open one account at Example Hosting and Example Maps")),
    "a licence for another project": ("match[2] == project and", "", of("ASK_LEGAL", what="use the licence MIT for tool-shop")),
    "a commitment of an unknown kind": ('if not what.startswith("accept "):\n        return [', 'if not what.startswith("accept "):\n        return [] and [', of("ASK_LEGAL", what="a contract")),
    "another date on the text": ('if options.text_date is not None and options.text_date != contract["date"]:', "if False:", lambda case: with_(text_date="2030-02-02")(case.of("ASK_LEGAL"))),
    "another text": ('elif checksum != contract["checksum"]:', "elif False:", of("ASK_LEGAL", what=CONTRACT.replace(SUM, "0a" * 32))),
    "the code of a page": ("if PAGE_CODE.search(text):", "if False:", lambda case: (case.of("ASK_LEGAL", what=CONTRACT.replace(SUM, hashlib.sha256(b"<p>x</p>").hexdigest())), Path(case.options["text"]).write_bytes(b"<p>x</p>"))),
    "a redirect": ('!= contract["address"].removeprefix("https://"):', "is None:", lambda case: with_(text_from="example.org")(case.of("ASK_LEGAL"))),
    "no text fetched": ('faults += [f"--{name} is missing: {what}" for name, given, what in (("text", options.text', 'faults += [] and [f"--{name} is missing: {what}" for name, given, what in (("text", options.text', lambda case: with_(text=None)(case.of("ASK_LEGAL"))),
    "a checksum hides a pointer": (r"\bsha-?256\b|\bchecksum\b|", "", of("ASK_DELETE", what="delete old drafts, sha256 " + SUM)),
    "an incomplete legal record": ("elif not more and name[1] in legal:", "elif False:", with_(lines=[LINE, made("ASK_LEGAL", id="P-004")], uses={"P-004-01": use(None, None)})),
    "nobody says whose data": ('if options.data not in ("own", "others"):', "if False:", lambda case: with_(data=None)(case.of("ASK_PRIVATE_DATA"))),
    "own data that is not": ('elif limit and (options.data == "others") != limit.once:', "elif False:", lambda case: with_(data="others")(case.of("ASK_PRIVATE_DATA"))),
    "other people's data without why": ("{PART}, because {PART}", "{PART}(?:, because [^,;]*)?()", of("ASK_PRIVATE_DATA", what=OF_OTHERS.partition(", because")[0], limit="once", until="2030-03-11")),
    "two projects": ('if re.search(r"[,;&+]| and ", said["project"]):', "if False:", with_(line=made(project="a, b"), project="a, b")),
    "the hash": (HASH, "False:", with_(confirmed="0" * 64)),
    "a number twice": ("if len(mine) != 1:", "if not mine:", with_(lines=[LINE, made(what="a domain")])),
    "the time zone": ("now.astimezone(FIRST_ZONE).date() > until", "now.date() > until", with_(now=datetime(2030, 4, 1, 11, tzinfo=timezone.utc), copied="2030-04-01T11:00:00Z")),
    "the last day": ('faults.append("its last day has passed', 'str("its last day has passed', with_(line=made(until="2030-03-09"))),
    "days ahead": ("if (until - first).days > limit.days:", "if False:", with_(line=made(until="2030-06-01"))),
    "the earlier day": ("first = min(confirmed.date(), confirmed.astimezone(timezone.utc).date())", "first = confirmed.date()", with_(line=made(until="2030-04-03"), confirmed_at="2030-03-04T01:00:00+02:00")),
    "an old copy": ("if copied and now - copied > timedelta(minutes=int(minutes)):", "if False:", with_(copied="2030-03-10T09:00:00Z")),
    "a longer age": ('rf"[1-{COPY_MINUTES}]"', 'r"[0-9]+"', with_(copied="2030-03-10T09:00:00Z", copy_minutes="99")),
    "a copy from later": ("if copied and copied > now or", "if", with_(copied="2030-03-10T11:00:00Z")),
    "a yes after the copy": ("if copied and confirmed and confirmed > copied:", "if False:", with_(confirmed_at="2030-03-10T09:59:00Z")),
    "no hash at all": ('"confirmed": "the hash from the chat",', "", with_(confirmed=None)),
    "the environment": ('faults += environment_faults(line["setting"], board, environ)', "", with_(environ={"ASK_MONEY": "ask"})),
    "another line in the environment": ("return [] if same else", "return [] if True else", with_(environ={"ASK_MONEY": text(made(what="a domain"))})),
    "endings": ("if stops := ended(board, options.id, confirmed):", "if stops := []:", with_(endings={"E-001-P-003": ending("P-003")})),
    "all": ('or what == "all" and', "or False and", with_(endings={"E-001-all": ending("all")})),
    "all at the last moment": ("at + STOP_REACHES >= confirmed", "at + STOP_REACHES > confirmed", with_(endings={"E-001-all": ending("all", "2030-03-04T09:50:00+02:00")})),
    "an ending with two meanings": ('elif says["ends"] != name[2]:', "elif False:", with_(endings={"E-001-P-004": ending("all")})),
    "missing uses": ("if gaps(set(uses)):", "if False:", with_(uses={"P-009-02": use()})),
    "missing endings": ("if gaps({number for number, _, _ in board.endings}):", "if False:", with_(endings={"E-002-P-004": ending()})),
    "fewer endings": ('< last.get("last_ending", 0):', "< 0:", with_(last_ending="1")),
    "fewer uses": ('< last.get("last_use", 0):', "< 0:", with_(last_use="1")),
    "strange names": ('board.faults.append(f"{path.name} has a file whose name is not a number of the right form")', "", with_(uses={"P-003-1": use()})),
    "broken files": ('board.faults.append(f"{entry.name} cannot be read")', "", with_(endings={"E-001-P-004": "stop"})),
    "a use before the yes": ('(at := moment(use.get("at"))) and at < confirmed', "False", with_(uses={"P-003-01": use(at="2030-03-01T10:00:00Z")})),
    "the currency": ("match[2] == limit.unit and ", "", with_(amount="7 EUR")),
    "the sum": ("used + this > limit.most:", "this > limit.most:", with_(uses={"P-003-01": use("49 USD", "49 USD")})),
    "the total": ('if quantity(use.get("total"), limit) != total:', "if False:", with_(uses={"P-003-01": use("7 USD", "14 USD")})),
    "failed uses": ("for number, use in sorted(uses.items()):", "for number, use in sorted((n, u) for n, u in uses.items() if u['ended'] == 'done'):", with_(uses={"P-003-01": use("49 USD", "49 USD", ended="failed")})),
    "subscriptions": ('if SUBSCRIBES.search(said["what"]) or SUBSCRIBES.search(said["limit"]):', "if False:", with_(line=made(what="monthly hosting"))),
    "a loose limit": ('r" in total, tax included", limit)', 'r" in total, tax included.*", limit)', with_(line=made(limit="50 USD in total, tax included, or more"))),
    "more after the limit": ("or tail in HEAVY.get(setting, ())):", "or True):", of("ASK_NOT_CHECKED", limit="3 times, each week")),
    "too many times": ("MOST_TIMES = 20", "MOST_TIMES = 999", of("ASK_NOT_CHECKED", limit="21 times")),
    "restored by a miracle": (r"(?:the |a )?(?:trash|backup|history)", r"\S.*", of("ASK_DELETE", limit="3 times, can be restored from memory")),
    "the backup itself": ('setting == "ASK_DELETE" and re.search(', 'False and re.search(', of("ASK_DELETE", what="delete the backup", limit="3 times, can be restored from the backup")),
    "a password is sent": ('if setting == "ASK_PRIVATE_DATA" and PAPERS.search(said["what"]):', "if False:", of("ASK_PRIVATE_DATA", what="passwords, to Example Maps")),
    "the whole computer": ("and not WHOLE_COMPUTER.search(fold(used[1]))", "", of("ASK_COMPUTER", what="use PowerShell for one update")),
    "publish without a name": ("PUBLIC.fullmatch(what)) and named(match[1])", "PUBLIC.fullmatch(what)) and one(match[1])", of("ASK_ACCESS", what="make the folders public", limit="once")),
    "a role that does not exist": ("skipped[1] in ROLES", "True", of("ASK_CHECKS", what="release 7 without the-search")),
    "the search in other words": ('or setting == "ASK_CHECKS" and THE_SEARCH.search(said["what"]):', ":", of("ASK_CHECKS", what="change rule 9 to: no deny list")),
    "a review not checked": ("what in NOT_CHECKED", "True", of("ASK_NOT_CHECKED", what="the review")),
    "no payee by name": ('(match := PAID.fullmatch(what)) and named(match[2])', "True", with_(line=made(what="hosting at the shop"))),
    "no recipient by name": ('(match := SENT.fullmatch(what)) and named(match[2])', "True", of("ASK_CONTACT", what="order dates, to customers")),
    "two secrets": ("fold(match[1])) and one(match[2])", "fold(match[1]))", of("ASK_SECRETS", what="MAIL_TOKEN in several places")),
    "the internet reads": ("not OUTSIDE.search(fold(what)) and", "", of("ASK_ACCESS", what="the folder Plans, for World")),
    "an open use": ('if any(use.get("ended") is None for use in uses.values()):', "if False:", with_(uses={"P-003-01": use(ended=None)})),
    "an ending without seconds": ("            at = None ", "            pass ", with_(endings={"E-001-P-004": ending(at="2030-03-05T10:00Z")})),
    "a stop in the same minutes": ("STOP_REACHES = timedelta(minutes=10)", "STOP_REACHES = timedelta(0)", with_(endings={"E-001-all": ending("all", "2030-03-04T09:55:00+02:00")})),
    "a heavy one twice": ("if once and most > 1:", "if False:", of("ASK_LEGAL", limit="2 times")),
    "public is light": ('or not FINAL.search(said["what"]))', "or True)", of("ASK_DELETE", what="delete old drafts for good")),
    "days for other people's data": ("OTHER_PEOPLES_DATA = 7", "OTHER_PEOPLES_DATA = 30", of("ASK_PRIVATE_DATA", what=OF_OTHERS, limit="once")),
    "many messages": ('elif limit.unit == "message" and this != 1:', "elif False:", lambda case: with_(amount="2 messages")(case.of("ASK_CONTACT"))),
    "the project": ('line["project"] != options.project:', "False:", with_(project="tool-shop")),
}


@pytest.mark.parametrize("name", PLANTED)
def test_a_planted_fault_is_noticed(case, capsys, name):
    old, new, change = PLANTED[name]
    change(case)
    assert case.run(capsys)[0] == 1, "the real tool has to ask"
    case.tool = spoiled((old, new))
    code, said = case.run(capsys)
    assert code == 0, f"the planted fault opened nothing, so this case proves nothing: {said}"


def test_a_heavy_action_used_before_is_held_twice(case, capsys):
    """Two checks stop it: that it has a use, and that its limit is one. Only without both does it go through."""
    case.of("ASK_SECRETS").uses = {"P-003-01": use(None, None)}
    one, two = ("if limit.once and uses:", "if False:"), ("used + this > limit.most:", "False:")
    case.tool = spoiled(one)
    asks(case, capsys, "limit is reached")
    case.tool = spoiled(two)
    asks(case, capsys, "has been used")
    case.tool = spoiled(one, two)
    assert case.run(capsys)[0] == 0


def test_rule_13_is_held_three_times(case, capsys):
    """By the form of the setting, by what no permission covers, and by the words for the search for private data."""
    case.of("ASK_CHECKS", what="change rule 13 to: secrets may go in")
    holds = [('and changed[1] != "13"', ""), (r"|\brule 13\b", ""), (r"|\brules? (?:number |no\.? ?)?(?:13|thirteen)\b", "")]
    for left in range(3):
        case.tool = spoiled(*holds[:left], *holds[left + 1:])
        asks(case, capsys, "form of ASK_CHECKS" if left == 0 else "no permission covers")
    case.tool = spoiled(*holds)
    assert case.run(capsys)[0] == 0


def test_the_switch_itself_is_noticed(case, capsys):
    case.tool = spoiled(("IN_FORCE = True", "IN_FORCE = False"))
    asks(case, capsys, "no permission counts yet")
