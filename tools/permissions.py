#!/usr/bin/env python3
"""May this permission be used now? Answers "allowed" or "ask", with every reason (team/permissions.md).

    python3 tools/permissions.py show --line '<one line of JSON>'
    python3 tools/permissions.py check --board <folder> --copied <time> --id P-003 --project garden-shop --amount "7 USD" \\
        --confirmed <sha256> --confirmed-at <time> --last-use 2 --last-ending 1        (and more for ASK_LEGAL and ASK_PRIVATE_DATA, see below)
    python3 tools/permissions.py list --board <folder>
    python3 tools/permissions.py checksum --text <file>                  the checksum for a line of ASK_LEGAL

check runs right before one use is written down, and once for each use. <folder> is a fresh copy of the file `permissions` and of the
folders `permission-uses` and `permissions-ended`, each file holding its line of JSON under the name it has on the board. --copied is
the time that copy was begun. The hash and the time of the operator's yes come from the manager's own chat, never from the
board. A time has its offset: 2030-03-04T10:15:00+02:00. --last-use and --last-ending are the numbers last reported to
the operator, or 0. --amount belongs to money ("7 USD") and to contact ("1 message") only. --copy-minutes (1 to 5) makes the copy's
greatest age shorter, never longer.

A line has a fixed form for each setting, and everything else is "ask" (team/permissions.md, "How it is written"). <...> is what you fill in:
    setting             "what"                                                          "limit"
    ASK_MONEY           <what> at <one payee>                                           50 USD in total, tax included
    ASK_DELETE          delete <what>                                                   3 times, can be restored from the trash
                        (or "backup", "history"); for good: delete <one thing by name>  once
    ASK_COMPUTER        <one program> version <number>                                  once, or 3 times
                        use <one program by name> for <what for>                        once, or 3 times
    ASK_SECRETS         <the secret's NAME> in <one place>                              once
    ASK_PRIVATE_DATA    <what>, to <one receiver>                                       3 times, own data only
                        of other people: <which fields> of <whose, by name>, to <one receiver>, because <why we may send them>        once
    ASK_ACCESS          <one thing>, for <names>                                        3 times, reading only
                        <one thing>, for <one name>                                     once, writing        or: once, as owner
                        make <one thing by name> public                                 once
    ASK_CONTACT         <what>, to <one recipient>                                      5 messages
    ASK_LEGAL           accept <one text> of 2030-02-01, with <the other party>, at example.com/terms, sha256 <its checksum>            once
                        open one account at <one service>                               once
                        use the licence <its name> for <the project of the line>        once
                        publish word for word: <the text>, in this place: <one place>   once
    ASK_CHECKS          release <version> without <one role id>                         once
                        change rule <number, not 13> to: <the new words>                once
    ASK_NOT_CHECKED     a real phone | a real screen reader | real Windows high contrast | the private board from inside        once, or 3 times
No number of times or messages is higher than 20. A name has a capital letter, a Hebrew letter or an @.
check asks for more in two kinds. A contract, fetched right before: --text <file> --text-date <the date that stands on it>
--text-from <the address it came from in the end>; the checksum is worked out here. Private data: --data own or --data others.
The file with a contract is the PDF itself, as it came, or the visible text of the page, as a reader sees it, in UTF-8. Of a PDF the
checksum is taken as it is; of a text after every run of spaces and line ends became one space. The page's own code is refused: it can
change on every visit while the text stays the same. The command "checksum" and check work it out in the same way.
A use of ASK_LEGAL is recorded with "party", "address", "text_date" and "copy" or "checksum" beside the other fields.

Exit code: 0 only for "allowed", 1 for "ask", 2 for a wrong call, 3 when show, list or checksum showed something, which permits nothing.
It writes nothing, uses no network and gives numbers and reasons, not what stands in the lines; only show repeats its line.
A check before the act, not a lock: nothing stops an agent that does not ask here.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import package_wait  # noqa: E402
import release_check  # noqa: E402  (only its list of checking roles)

# team/permissions.md: no permission counts while this is off. Passing a review does not switch it on; only a change of its own does, and only after the
# operator's yes. That change also takes the sentence away, in all its places.
IN_FORCE = False

DAYS = {"ASK_MONEY": 30, "ASK_DELETE": 30, "ASK_COMPUTER": 7, "ASK_SECRETS": 7, "ASK_PRIVATE_DATA": 30, "ASK_ACCESS": 7,
        "ASK_CONTACT": 30, "ASK_LEGAL": 30, "ASK_CHECKS": 7, "ASK_NOT_CHECKED": 30}
OTHER_PEOPLES_DATA = 7
ROWS = {"WHO_DECIDES": ("asks", "on its own"), "PUSH_WITHOUT_ASKING": ("yes",), "DEPLOY_WITHOUT_ASKING": ("yes",)}
PROTECTS = {"COMPUTER_ROLES": "", package_wait.NAME: str(package_wait.DEFAULT), "HIRING": "ask", "AUTO_HIRES": "2"}      # with their defaults
ONCE = ("ASK_SECRETS", "ASK_LEGAL", "ASK_CHECKS")               # always one named action
LIGHT = {"ASK_DELETE": r"can be restored from (?:the |a )?(?:trash|backup|history)", "ASK_ACCESS": r"reading only", "ASK_PRIVATE_DATA": r"own data only"}       # else one named action
HEAVY = {"ASK_ACCESS": ("writing", "as owner")}                # the only other words that may follow a number of times
MOST_TIMES = 20
NOT_CHECKED = ("a real phone", "a real screen reader", "real Windows high contrast", "the private board from inside")
ROLES, RULES = tuple(release_check.ANSWERS_FOR), 22
# The one line that may name an address, because the text it accepts stands there. No other kind of commitment may.
ADDRESS = r"(?:https://)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}(?:/[A-Za-z0-9._%/-]*)?"
CONTRACT = re.compile(rf"accept (?P<name>[^,]*\w[^,]*) of (?P<date>[0-9-]+), with (?P<party>[^,]*\w[^,]*), at (?P<address>{ADDRESS}), sha256 (?P<checksum>[0-9a-f]{{64}})")
ACCOUNT, LICENCE = re.compile(r"open one account at ([^,]*\w[^,]*)"), re.compile(r"use the licence ([^,]*\w[^,]*) for ([^,]+)")
WORDS = re.compile(r"publish word for word: (.*\w.*), in this place: (.*\w.*)")
PART = r"([^,;]*\w[^,;]*)"
PAID, SENT = (re.compile(rf"((?:(?!{between}).)*\S){between}{PART}") for between in (" at ", ", to "))       # once only: a second one is a second payee
GIVEN = re.compile(rf"{PART}, for (.*\w.*)")
OF_OTHERS = re.compile(rf"of other people: {PART} of {PART}, to {PART}, because {PART}")           # which fields, whose, who receives them, why we may send them
PROGRAM, USED = re.compile(rf"{PART} version v?[0-9]+(?:\.[0-9]+)*"), re.compile(rf"use {PART} for {PART}")
IN_PLACE, DELETED, PUBLIC = re.compile(rf"([A-Za-z][A-Za-z0-9_-]*) in {PART}"), re.compile(r"delete (.*\w.*)"), re.compile(rf"make {PART} public")
SKIPPED, CHANGED = re.compile(r"release v?[0-9]+(?:\.[0-9]+)* without ([a-z-]+)"), re.compile(r"change rule ([1-9][0-9]?) to: (.*\w.*)")
TWO = re.compile(r"[,;&+]|\b(?:and|or|plus|also|with|both|as well as|accept|open|use|publish|delete|send|two|three|four|five|six|seven|eight|nine|ten|several|many|few|multiple|various|couple|pair|dozens?)\b"
                 r"|(?<![\d.])\d+ [a-z]+s\b|\bו?(?:גם|או|שני|שתי|שניים|שתיים|שלוש|שלושה|ארבע|ארבעה|חמש|חמישה|כמה|מספר)\b")
VAGUE = re.compile(r"^(?:an?|some) |\b(?:some\w*|others?|people|customers|buyers|users|clients|friends|group|list|whoever)\b|מישהו|מישהי|אנשים|לקוחות|חברים|קבוצ|רשימ")
OUTSIDE = re.compile(r"\binter.?net\b|\bworld\w*|\bweb\w*|\blinks?\b|\bopen to\b|\burl\b|\bshared by\b|\bonline\b|\banonym\w*|\bguests?\b|\bvisitors?\b|\bpublic\w*|אינטרנט|עולם|קישור|לינק|פתוח|ברשת|ציבור|פומבי|אורח|מבקר")
WHOLE_COMPUTER = re.compile(r"\b(?:computer|pc|laptop|machine|sudo|su|root|admin\w*|terminal|shell|bash|zsh|powershell|cmd|command)\b|מחשב|מסוף|מנהל")
PAPERS = re.compile(r"\bpass(?:word|code|phrase|port)\w*|\bpins?\b|\bkeys?\b|\btokens?\b|\bcredential\w*|\bsecrets?\b|\b(?:id|identity|identification)\b|\bdriv(?:er|ers|er's|ing) licen[cs]e\w*|\bsocial security\b|\bbirth certificate\w*"
                    r"|סיסמ|סיסמה|מפתח|קוד גישה|דרכון|דרכונ|תעוד(?:ת|ות) (?:ה?זהות|לידה)|מספרי? (?:ה?זהות)|ת[.\"׳״']?ז\b|רי?שיו(?:ן|נות) ה?נהיגה")
THE_SEARCH = re.compile(r"\bpersonal names?\b|\bnames? of\b|(?:private|personal|sensitive).{0,3}(?:data|detail|information)|deny.?list|\brules? (?:number |no\.? ?)?(?:13|thirteen)\b|(?:מידע|נתונים|פרטים|פרטיות).{0,3}(?:פרטי|אישי)|פרטיות|רשימת מילים|כלל 13")
USE_PARTS = {"what", "amount", "total", "card", "at", "ended"}
KEPT = {"party", "address", "text_date"}            # what a use of ASK_LEGAL keeps, and "copy" or "checksum"
COPY_MINUTES = 5
LONGEST, BIGGEST, MOST_FILES = 1000, 200_000, 5000
BIGGEST_TEXT = 20_000_000
PAGE_CODE = re.compile(r"(?i)<(?:!doctype|html|head|body|script|style|meta|div|span|p|a|br|h[1-6])\b[^<]*>")
FIRST_ZONE = timezone(timedelta(hours=14))         # where a day ends first: the operator's own zone is not known here

NUMBER = r"(?:[0-9]{3}|[1-9][0-9]{3,5})"
ID = rf"P-{NUMBER}"
USE = re.compile(rf"({ID})-([0-9]{{2}}|[1-9][0-9]{{2,4}})")
ENDING = re.compile(rf"E-({NUMBER})-({ID}|all)")
STOP_REACHES = timedelta(minutes=10)               # a stop and a yes in the same minutes: two clocks do not say which came first, so the stop counts
TIME = re.compile(r"2[0-9]{3}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-][0-9]{2}:[0-9]{2})")
SUM = r"((?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,2})?)"
MONEY, MESSAGES = re.compile(rf"{SUM} ([A-Z]{{3}})"), re.compile(r"([1-9][0-9]{0,2}) (message)s?")
TIMES = re.compile(r"(?:once|1 time|([1-9][0-9]{0,2}) times)(?:, (\S.*))?")

# Letters somebody can tell apart: plain characters, Latin letters with accents, Hebrew. Everything else (text direction,
# control characters, letters of other scripts that look the same) is unreadable, and so is what a chat shows as markup.
READABLE = re.compile(r"[ -~À-ÖØ-öø-İĴ-ķĹ-ľŁ-ňŊ-žא-ת׳״]*")
MARKUP = re.compile(r"[<>`*\[\]|~]|&#?\w+;")
MIXED = re.compile(r"[א-ת][0-9A-Za-zÀ-ž]|[0-9A-Za-zÀ-ž][א-ת]")
MAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
ELSEWHERE = re.compile(
    r"/|\\|\bsha-?256\b|\bchecksum\b|\bwww\b|\blocalhost\b|\b\d{1,3}(?:\.\d{1,3}){3}\b|\w\.[a-z][a-z0-9]{0,9}\b|\b[a-z]-\d+\b|#\s?\d"
    r"|\b(?:see|refer\w*|as (?:in|on|per|described|listed|agreed|discussed|written|before)|according to|above|below|attached|attachment|mentioned|same as"
    r"|(?:described|listed|written|named|defined|agreed) (?:in|on|at|before|earlier)|(?:the|this|that) (?:card|ticket|link)"
    r"|(?:in|on|from|by) (?:the|this|that|a|my|our|its) (?:\w+ )?(?:card|file|page|message|document|chat|meeting|ticket|issue|thread|link|list|note|mail|board))\b"
    r"|\bו?(?:ראה|ראו|ראי|לפי|כאמור|לעיל|להלן|כמפורט|ה?מצור(?:ף|פת|פים)|כמו ב\w*|כפי ש\w*|בהתאם ל\w*|ב(?:קובץ|כרטיס|הודעה|מסמך|קישור))\b")
BROAD = re.compile(r"\b(?:everything|anything|everyone|everybody|anyone|anybody|whatever|whichever|unlimited|any|every|all|whole|entire|etc|ה?כול|ה?כל|כולם|ללא הגבלה)\b")
SUBSCRIBES = re.compile(r"\b(?:subscri\w*|trial|recurring|auto|automatic\w*|billing|billed|standing order|renew\w*|(?:month|week|dai|year|hour)ly|annual\w*|per (?:month|week|day|year)|מנוי\w*|ניסיון|חודשי\w*|שנתי\w*|מתחדש\w*|\w{0,2}אוטומטי\w*|\w{0,2}הוראת קבע|חיוב חוזר)\b")
UNCOVERED = re.compile(r"permission|permit list|\bendings?\b|record of uses|private.data (?:search|scan|check|test)|(?:search|scan|check|test)\w* (?:for|of) private.data|\brule 13\b|הרשא")
FINAL = re.compile(r"\bpublic\w*|\bpublish\w*|\bwrit\w*|\bedit\w*|\bown\w*|\badmin\w*|cannot|can not|can't|\bpermanent\w*|for good|\bforever\b|\bpurg\w*|ציבורי|פומבי|לצמיתות|בעלות|עריכה|כתיבה")
SECRET = re.compile(r"\b(?:gh[pousr]_|github_pat_|sk-|xox|AKIA|eyJ)\w|(?=[\w+=-]*[0-9])(?=[\w+=-]*[A-Za-z])[\w+=-]{20,}|(?i:password|passcode|token|key|secret|סיסמה|קוד)\s*(?:=|:|\bis\b)|(?:[0-9][ -]?){13,}")

CANNOT_KNOW = (
    "that the operator typed the yes for exactly this line, and when: the hash and the time come from whoever called",
    "that the operator asked for the task",
    "that the action is really what the line says, and needs no second permission of another kind",
    "that only one manager session runs, and that the copy is complete and as old as it says",
)
ALSO = {"ASK_CHECKS": "whether the new words of a rule loosen another rule too, above all the search for private data",
        "ASK_MONEY": "that a cap is set at the provider too, and that it is no subscription",
        "ASK_LEGAL": "that the text was fetched right before from where it says and bears that date, and whether it names further terms that the line does not",
        "ASK_PRIVATE_DATA": "whose data it really is: whoever called said so",
        "ASK_CONTACT": "that the operator approved the first message to this recipient, that this one is the same text with changed facts, that it answers nobody, and that somebody who gets advertising agreed to it"}


@dataclass
class Terms:
    """What a limit says."""
    unit: str                      # a currency, "message" or "use"
    most: Decimal
    days: int
    once: bool = False             # one named action


@dataclass
class Board:
    lines: list[tuple[str, dict]] = field(default_factory=list)                 # the exact text and what it says
    uses: dict[str, dict[int, dict]] = field(default_factory=dict)              # permission -> number -> use
    endings: list[tuple[int, str, datetime | None]] = field(default_factory=list)
    faults: list[str] = field(default_factory=list)                             # each of them stops everything


# ---- reading ----

def moment(text: object) -> datetime | None:
    if not isinstance(text, str) or not TIME.fullmatch(text):
        return None
    try:
        found = datetime.fromisoformat(text)
    except ValueError:
        return None
    return found if abs(found.utcoffset()) <= timedelta(hours=14) else None


def day(text: str) -> date | None:
    try:
        return date.fromisoformat(text) if re.fullmatch(r"2[0-9]{3}-[0-9]{2}-[0-9]{2}", text) else None
    except ValueError:
        return None


def strict(text: str) -> object:
    """JSON without its traps: a key that stands twice, NaN and Infinity, a number too long to read, a thousand brackets."""
    def pairs(found: list[tuple[str, object]]) -> dict:
        if len({key for key, _ in found}) != len(found):
            raise ValueError("a key stands twice")
        return dict(found)

    def constant(name: str) -> None:
        raise ValueError(f"{name} is not a value")

    try:
        return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
    except RecursionError:
        raise ValueError("too deep") from None


def fold(text: str) -> str:
    """Small letters without accents, so that a word is found however it is dressed."""
    return "".join(c for c in unicodedata.normalize("NFKD", MAIL.sub("mail", text)) if not unicodedata.combining(c)).lower()


def read_line(text: str) -> tuple[dict | None, list[str]]:
    """One line of `permissions`: its parts, or why it cannot be understood."""
    if len(text) > LONGEST:
        return None, [f"longer than {LONGEST} characters"]
    if not READABLE.fullmatch(text) or MIXED.search(text):
        return None, ["has characters that cannot be read or told apart (text direction, control characters, look-alike letters)"]
    if "\\" in text:
        return None, ["has a backslash: every letter has to stand there as itself"]
    if SECRET.search(re.sub(r", sha256 [0-9a-f]{64}\"", "\"", text)):       # the checksum of a contract is none; anywhere else it is refused as a pointer
        return None, ["has something that looks like the value of a secret"]
    try:
        line = strict(text)
    except ValueError:
        return None, ["is not one line of clean JSON"]
    if not isinstance(line, dict) or not all(isinstance(value, str) for value in line.values()):
        return None, ["is not one JSON object with only texts in it"]
    setting = line.get("setting")
    if setting in DAYS:
        parts = {"id", "setting", "what", "limit", "project", "until"}
    elif setting in ROWS or setting in PROTECTS:
        parts = {"id", "setting", "value", "project"}
    else:
        return None, ["has no known setting"]
    if set(line) != parts:
        return None, ["lacks a part or has one too many"]
    if any(value != value.strip() or not value and name != "value" for name, value in line.items()):
        return None, ["has a part that is empty or begins or ends with a space"]
    if not re.fullmatch(ID, line["id"]) or int(line["id"][2:]) == 0:
        return None, ["has no number of the form P-003"]
    if setting in ROWS and line["value"] not in ROWS[setting] or setting in PROTECTS and looser(setting, line["value"]) is None:
        return None, ["has a value that this setting does not have"]
    return line, []


def looser(setting: str, value: str) -> bool | None:
    """Is a protective setting looser than its default? None: not a value of it."""
    if setting == "HIRING":
        return {"ask": False, "auto": True}.get(value)
    if setting == "COMPUTER_ROLES":
        return bool(value) if re.fullmatch(r"(?:[a-z][a-z0-9-]*(?:, ?[a-z][a-z0-9-]*)*)?", value) else None
    if not re.fullmatch(r"0|[1-9][0-9]?", value):
        return None
    if setting == package_wait.NAME:
        return int(value) < int(PROTECTS[setting]) if int(value) <= package_wait.MOST else None
    return int(value) > int(PROTECTS[setting]) if int(value) <= 10 else None


def file_bytes(path: Path, most: int) -> bytes | None:
    try:
        return None if path.is_symlink() or not path.is_file() or path.stat().st_size > most else path.read_bytes()
    except (OSError, ValueError):
        return None


def text_checksum(path: Path) -> tuple[str | None, str]:
    """(the checksum of a contract's text, or why there is none)."""
    data = file_bytes(path, BIGGEST_TEXT)
    if not data:
        return None, "the fetched text is missing, empty or cannot be read"
    if data.startswith(b"%PDF-"):
        return hashlib.sha256(data).hexdigest(), ""
    try:
        text = " ".join(data.decode("utf-8-sig").split())
    except ValueError:
        return None, "the fetched text is neither a PDF nor a text in UTF-8"
    if PAGE_CODE.search(text):
        return None, "the fetched text is the code of a page, not its visible text"
    return (hashlib.sha256(text.encode()).hexdigest(), "") if text else (None, "the fetched text is missing, empty or cannot be read")


def file_text(path: Path) -> str | None:
    try:
        data = file_bytes(path, BIGGEST)
        return None if data is None else data.decode("utf-8")
    except ValueError:
        return None


def folder(board: Board, path: Path, form: re.Pattern) -> list[tuple[re.Match, dict | None]]:
    """The files of a folder of the board, by name. A name of another form is a fault: it can be a number somebody mistyped."""
    try:
        found = sorted(path.iterdir()) if path.is_dir() and not path.is_symlink() else None
    except OSError:
        found = None
    if found is None or len(found) > MOST_FILES:
        board.faults.append(f"the folder {path.name} is missing or cannot be read")
        return []
    files = []
    for entry in found:
        if not (name := form.fullmatch(entry.name)):
            board.faults.append(f"{path.name} has a file whose name is not a number of the right form")
            continue
        text = file_text(entry)
        try:
            says = strict(text) if text is not None else None
        except ValueError:
            says = None
        if not isinstance(says, dict):
            board.faults.append(f"{entry.name} cannot be read")
            says = None
        files.append((name, says))
    return files


def gaps(numbers: set[int]) -> bool:
    return numbers != set(range(1, len(numbers) + 1))


def legal_record(use: dict) -> bool:
    """Has a use everything that a legal commitment keeps, and nothing that is unknown?"""
    more = set(use) - USE_PARTS
    return (KEPT <= more and bool(more & {"copy", "checksum"}) and more <= KEPT | {"copy", "checksum"}
            and all(isinstance(use[key], str) and use[key].strip() for key in more) and bool(day(use["text_date"]))
            and bool(re.fullmatch(r"[0-9a-f]{64}", use.get("checksum", "0" * 64))))


def read_board(place: Path, now: datetime) -> Board:
    board = Board()
    text = file_text(place / "permissions")
    if text is None:
        board.faults.append("the file permissions is missing or cannot be read")
    for number, line in enumerate(re.split(r"\r?\n", text or ""), 1):
        if line.strip(" "):
            says, faults = read_line(line)
            board.faults += [f"permissions, line {number}: {fault}" for fault in faults]
            if says:
                board.lines.append((line, says))
    known, legal = {line["id"] for _, line in board.lines}, {line["id"] for _, line in board.lines if line["setting"] == "ASK_LEGAL"}
    for name, use in folder(board, place / "permission-uses", USE):
        board.uses.setdefault(name[1], {})[int(name[2])] = use or {}
        if use is None:
            continue
        at, more = moment(use.get("at")), set(use) - USE_PARTS
        if (not USE_PARTS <= set(use) or more and not legal_record(use) or not isinstance(use["what"], str) or not use["what"].strip()
                or not isinstance(use["card"], str) or not re.fullmatch(r"T-[0-9]{1,6}", use["card"])
                or use["ended"] not in (None, "done", "failed", "unclear") or not all(isinstance(use[key], str | None) for key in ("amount", "total"))):
            board.faults.append(f"the use {name[0]} is not written as a use is")
        elif at is None or at > now:
            board.faults.append(f"the use {name[0]} has no time, or one that has not come yet")
        elif not more and name[1] in legal:
            board.faults.append(f"the record of the use {name[0]} is incomplete: a legal commitment keeps the other party, the address, the date of the text, and a copy or its checksum")
        elif more and name[1] in known - legal:
            board.faults.append(f"the use {name[0]} is not written as a use is")
    for permission, uses in board.uses.items():
        if gaps(set(uses)):
            board.faults.append(f"a number is missing among the uses of {permission}")
    for name, says in folder(board, place / "permissions-ended", ENDING):
        at = moment(says.get("at")) if says is not None else None
        if at and not re.search(r"T\d\d:\d\d:\d\d", says["at"]):
            at = None                                  # without seconds nobody can say whether it came before the yes
        board.endings.append((int(name[1]), name[2], at))
        if says is None:
            continue
        if set(says) != {"ends", "heard_by", "at"} or at is None or at > now or not isinstance(says["heard_by"], str) or not says["heard_by"].strip():
            board.faults.append(f"the ending {name[0]} does not say what it ends, when it was heard (with seconds) and by whom, or its time has not come yet")
        elif says["ends"] != name[2]:
            board.faults.append(f"the ending {name[0]} says something else than its name")
    if gaps({number for number, _, _ in board.endings}):
        board.faults.append("a number is missing among the endings")
    return board


# ---- one permission ----

def commitment(what: str, project: str) -> list[str]:
    """Is it one legal commitment, with everything that names it?"""
    if match := WORDS.fullmatch(what):
        return ["it names more than one place"] if TWO.search(fold(match[2])) else []
    if match := LICENCE.fullmatch(what):
        return [] if match[2] == project and one(match[1]) else ["it does not name one licence, for the project of the line"]
    if match := ACCOUNT.fullmatch(what):
        return [] if one(match[1]) else ["it does not name one account at one service"]
    if not what.startswith("accept "):
        return ["it is not one of the commitments this tool can read: accept a text, open one account, use a licence, or publish a text word for word"]
    if match := CONTRACT.fullmatch(what):
        if not day(match["date"]):
            return ["the date of the text is not a date"]
        title = re.sub(r"\b(?:terms|conditions) and (?:terms|conditions)\b|\bterms of use\b", "terms", fold(match["name"]))
        return ["it names more than one text or party"] if TWO.search(title) or not one(match["party"]) else []
    lacks = [name for name, form in (("its name", r"accept (?!of |with |at )\w"), ("its date (\"of 2030-02-01\")", r" of [0-9]{4}-[0-9]{2}-[0-9]{2}\b"), ("the other party (\"with ...\")", r", with [^,]*\w"),
                                     ("its address (\"at example.com/terms\")", rf", at {ADDRESS}(?:,|$)"), ("its checksum (\"sha256 ...\")", r", sha256 [0-9a-f]{64}$")) if not re.search(form, what)]
    return [f"the text it accepts lacks {', '.join(lacks)}" if lacks else "the text, its date, the other party, the address and the checksum do not stand there once each, in that order"]


def one(text: str) -> bool:
    """One thing, not two and not a kind of thing."""
    return not TWO.search(fold(text)) and not VAGUE.search(fold(text))


def named(text: str) -> bool:
    """One person, company or thing by its name."""
    return one(text) and not re.search(r" (?:at|to|for|via|through) ", text) and bool(re.search(r"[A-ZÀ-ÖØ-Þא-ת@]", text))


def form(line: dict, once: bool, tail: str) -> list[str]:
    """Does "what" have the form of its setting? One reason, with the form."""
    setting, what = line["setting"], line["what"]
    if setting == "ASK_LEGAL":
        return commitment(what, line["project"])
    if setting == "ASK_MONEY":
        good, wanted = (match := PAID.fullmatch(what)) and named(match[2]), "<what> at <one payee by name>"
    elif setting == "ASK_CONTACT" or setting == "ASK_PRIVATE_DATA" and not once:
        good, wanted = (match := SENT.fullmatch(what)) and named(match[2]) and not what.startswith("of other people"), "<what>, to <one name>"
    elif setting == "ASK_PRIVATE_DATA":
        good = (match := OF_OTHERS.fullmatch(what)) and re.search(r"[A-ZÀ-ÖØ-Þא-ת]", match[2]) and named(match[3]) and one(match[4])
        wanted = "of other people: <which fields> of <whose, by name>, to <one name>, because <why we may send them>"
    elif setting == "ASK_DELETE":
        good, wanted = (match := DELETED.fullmatch(what)) and (not once or named(match[1])), "delete <one thing by name>" if once else "delete <what>"
    elif setting == "ASK_COMPUTER":
        program, used = PROGRAM.fullmatch(what), USED.fullmatch(what)
        good = named(used[1]) and one(used[2]) and not WHOLE_COMPUTER.search(fold(used[1])) if used else program and one(program[1])
        wanted = "<one program> version <number>, or: use <one program by name> for <what for>"
    elif setting == "ASK_SECRETS":
        good = (match := IN_PLACE.fullmatch(what)) and re.search(r"[A-Z0-9_-]", match[1]) and not re.search(r"^(?:secret|key|token|password|credential)$|(?:secret|key|token|password|credential)s$", fold(match[1])) and one(match[2])
        wanted = "<the secret's NAME> in <one place>"
    elif setting == "ASK_ACCESS" and once and tail not in HEAVY[setting]:
        good, wanted = (match := PUBLIC.fullmatch(what)) and named(match[1]) and not tail, "make <one thing by name> public, with the limit \"once\"; or <one thing>, for <one name>, with \"once, writing\" or \"once, as owner\""
    elif setting == "ASK_ACCESS":
        match = GIVEN.fullmatch(what)
        people = re.split(r", | and | ו(?=[א-ת])", match[2]) if match and not once else [match[2]] if match else []
        good, wanted = match and one(match[1]) and not OUTSIDE.search(fold(what)) and all(named(person) for person in people), f"<one thing>, for <{'one name' if once else 'names'}>, and nobody outside"
    elif setting == "ASK_CHECKS":
        skipped, changed = SKIPPED.fullmatch(what), CHANGED.fullmatch(what)
        good = skipped and skipped[1] in ROLES or changed and int(changed[1]) <= RULES and changed[1] != "13"
        wanted = "release <version> without <one role id>, or: change rule <number, not 13> to: <the new words>"
    else:
        good, wanted = what in NOT_CHECKED, " | ".join(NOT_CHECKED)
    return [] if good else [f"what it covers is not written in the form of {setting}: {wanted}"]


def terms(line: dict) -> tuple[Terms | None, list[str]]:
    """What the limit says, and what is wrong with the meaning of the line."""
    setting, limit, faults = line["setting"], line["limit"], []
    said = {name: fold(line[name]) for name in ("what", "limit", "project")}
    if setting == "ASK_LEGAL":
        if CONTRACT.fullmatch(line["what"]):                    # only the address of the text itself, and only here
            said["what"] = fold(line["what"].rpartition(", at ")[0])
    if any(MARKUP.search(line[name]) for name in said):
        faults.append("it has characters that a chat or a page shows as something else")
    if any(ELSEWHERE.search(text) for text in said.values()):
        faults.append("it points somewhere else for its meaning (an address, a file, a card, or words such as \"see\")")
    if any(BROAD.search(text) for text in said.values()):
        faults.append("it is not limited: it has a word such as \"all\" or \"any\"")
    if any(UNCOVERED.search(text) for text in said.values()) or setting == "ASK_CHECKS" and THE_SEARCH.search(said["what"]):
        faults.append("it touches what no permission covers: the permissions, the permit list, the endings, the record of uses, or the search for private data")
    if setting == "ASK_PRIVATE_DATA" and PAPERS.search(said["what"]):
        faults.append("it names a password, a key or an identity paper, which no permission for private data covers")
    if re.search(r"[,;&+]| and ", said["project"]):
        faults.append("it names more than one project")
    if not day(line["until"]):
        faults.append("its last day is not a date")
    found, tail, unreadable = None, "", f"its limit is not written in a way this tool can read ({setting})"
    if setting == "ASK_MONEY":
        if SUBSCRIBES.search(said["what"]) or SUBSCRIBES.search(said["limit"]):
            faults.append("it sounds like a subscription or a trial, which no permission for money covers")
        if "tax included" not in limit:
            faults.append("its limit does not say \"tax included\"")
        elif (match := re.fullmatch(MONEY.pattern + r" in total, tax included", limit)) and Decimal(match[1]) > 0:
            found = Terms(match[2], Decimal(match[1]), DAYS[setting])
        else:
            faults.append(unreadable)
    elif setting == "ASK_CONTACT":
        if (match := MESSAGES.fullmatch(limit)) and int(match[1]) <= MOST_TIMES:
            found = Terms("message", Decimal(match[1]), DAYS[setting])
        else:
            faults.append(unreadable)
    elif (match := TIMES.fullmatch(limit)) and int(match[1] or 1) <= MOST_TIMES and (
            not (tail := match[2] or "") or setting in LIGHT and re.fullmatch(LIGHT[setting], tail) or tail in HEAVY.get(setting, ())):
        most, light = int(match[1] or 1), setting in LIGHT and re.fullmatch(LIGHT[setting], tail)
        plainly_light = light and (setting == "ASK_PRIVATE_DATA" or not FINAL.search(said["what"])) and not (
            setting == "ASK_DELETE" and re.search(r"\btrash\b|\bbackups?\b|\bhistory\b|גיבוי|היסטורי", said["what"]))        # what it would be restored from is gone then
        once = setting in ONCE or setting in LIGHT and not plainly_light
        if once and most > 1:
            faults.append("it is a kind of permission that covers one named action, once, and its limit says more")
        found = Terms("use", Decimal(most), OTHER_PEOPLES_DATA if once and setting == "ASK_PRIVATE_DATA" else DAYS[setting], once)
    else:
        faults.append(unreadable)
    if found or setting not in LIGHT:                # there the limit says which of its forms is meant
        faults += form(line, setting in ONCE or bool(found and found.once), tail)
    return found, faults


def day_faults(until: date | None, limit: Terms | None, confirmed: datetime | None, now: datetime) -> list[str]:
    faults = []
    if until and now.astimezone(FIRST_ZONE).date() > until:
        faults.append("its last day has passed (a day counts as over when it is over at the first place on earth, UTC+14)")
    if until and limit and confirmed:
        first = min(confirmed.date(), confirmed.astimezone(timezone.utc).date())
        if (until - first).days > limit.days:
            faults.append(f"its last day is more than {limit.days} days after the confirmation")
    return faults


def quantity(text: object, limit: Terms) -> Decimal | None:
    match = isinstance(text, str) and (MESSAGES if limit.unit == "message" else MONEY).fullmatch(text)
    return Decimal(match[1]) if match and match[2] == limit.unit and Decimal(match[1]) > 0 else None


def spent(limit: Terms, uses: dict[int, dict]) -> tuple[Decimal, list[str]]:
    """What the uses took, however they ended: done, failed, unclear or not ended."""
    if limit.unit == "use":
        return Decimal(len(uses)), []
    total, faults = Decimal(0), []
    for number, use in sorted(uses.items()):
        amount = quantity(use.get("amount"), limit)
        if amount is None:
            faults.append(f"the amount of its use {number:02} cannot be read, or is not in the unit of the limit")
            continue
        total += amount
        if quantity(use.get("total"), limit) != total:
            faults.append(f"the total written in its use {number:02} is not the sum of the uses")
    return total, faults


def environment_faults(setting: str, board: Board, environ: Mapping[str, str]) -> list[str]:
    """The environment holds the same lines for this setting as the board, or nothing at all."""
    if (said := environ.get(setting)) is None:
        return []
    if said.strip().lower() in ("", "ask"):
        return [f"the environment says ask for {setting}"]
    try:
        whole = strict(said) if said.lstrip().startswith("[") else [strict(line) for line in said.splitlines() if line.strip()]
    except ValueError:
        return [f"what the environment says for {setting} cannot be read"]
    here = [line for _, line in board.lines if line["setting"] == setting]
    same = len(whole) == len(here) and all(line in whole for line in here) and all(line in here for line in whole)
    return [] if same else [f"the environment and the board differ for {setting}"]


def ended(board: Board, permission: str, confirmed: datetime | None) -> list[str]:
    """The endings that end it. `all` ends what was confirmed before it and up to ten minutes after it; without both times it ends everything."""
    return [f"E-{number:03}-{what}" for number, what, at in board.endings
            if what == permission or what == "all" and (at is None or confirmed is None or at + STOP_REACHES >= confirmed)]


def said_about(line: dict, limit: Terms | None, options: argparse.Namespace) -> list[str]:
    """The text of a contract, fetched again, has to be the one in the line; and whose data it is has to be said."""
    faults, contract = [], CONTRACT.fullmatch(line["what"]) if line["setting"] == "ASK_LEGAL" else None
    if contract:
        faults += [f"--{name} is missing: {what}" for name, given, what in (("text", options.text, "the text, fetched right before"), ("text-date", options.text_date, "the date that stands on it"),
                                                                           ("text-from", options.text_from, "the address it came from")) if given is None]
        if options.text is not None:
            checksum, why = text_checksum(Path(options.text))
            if checksum is None:
                faults.append(why)
            elif checksum != contract["checksum"]:
                faults.append("the fetched text is not the one in the line: its checksum is another")
        if options.text_date is not None and options.text_date != contract["date"]:
            faults.append("the text has another date than the line, or none")
        if options.text_from is not None and options.text_from.removeprefix("https://") != contract["address"].removeprefix("https://"):
            faults.append("the text came from another address than the one in the line")
    elif (options.text, options.text_date, options.text_from) != (None, None, None):
        faults.append("--text, --text-date and --text-from are only for a contract or terms that are accepted")
    if line["setting"] != "ASK_PRIVATE_DATA":
        return faults + (["--data is only for private data"] if options.data is not None else [])
    if options.data not in ("own", "others"):
        faults.append("--data is missing or is neither own nor others: whose data it is")
    elif limit and (options.data == "others") != limit.once:
        faults.append("the line and --data do not say the same about whose data it is")
    return faults


# ---- the commands ----

def check(options: argparse.Namespace, now: datetime, environ: Mapping[str, str]) -> tuple[list[str], list[str]]:
    """(every reason to ask, what to say when there is none)."""
    faults = [] if IN_FORCE else ["no permission counts yet: IN_FORCE is off, and only a change of its own switches it on, after the operator's yes (team/permissions.md)"]
    needed = {"board": "the folder with the copy", "copied": "the time of the copy", "id": "the number", "project": "the project", "confirmed": "the hash from the chat",
              "confirmed_at": "the time of the yes", "last_use": "the last use reported", "last_ending": "the last ending reported"}
    faults += [f"--{name.replace('_', '-')} is missing: {what}" for name, what in needed.items() if getattr(options, name) is None]

    minutes = options.copy_minutes if options.copy_minutes is not None else str(COPY_MINUTES)
    if not re.fullmatch(rf"[1-{COPY_MINUTES}]", minutes):
        faults.append(f"--copy-minutes is 1 to {COPY_MINUTES}")
        minutes = "1"
    copied, confirmed = moment(options.copied), moment(options.confirmed_at)
    if options.copied is not None and copied is None:
        faults.append("--copied is not a time with its offset")
    if options.confirmed_at is not None and confirmed is None:
        faults.append("--confirmed-at is not a time with its offset")
    if copied and copied > now or confirmed and confirmed > now:
        faults.append("the copy or the confirmation has a time that has not come yet")
    if copied and now - copied > timedelta(minutes=int(minutes)):
        faults.append(f"the copy of the board is older than {minutes} minutes")
    if copied and confirmed and confirmed > copied:
        faults.append("the board was copied before the confirmation")
    last = {}
    for name in ("last_use", "last_ending"):
        given = getattr(options, name)
        if given is not None and not re.fullmatch(r"0|[1-9][0-9]{0,5}", given):
            faults.append(f"--{name.replace('_', '-')} is not a number")
        else:
            last[name] = int(given or 0)

    if options.board is None:
        return faults, []
    board = read_board(Path(options.board), now)
    faults += board.faults
    if max((number for number, _, _ in board.endings), default=0) < last.get("last_ending", 0):
        faults.append("there are fewer endings than were last reported")
    if options.id is None:
        return faults, []
    if not re.fullmatch(ID, options.id):
        return [*faults, "--id is not a number of the form P-003"], []
    uses = board.uses.get(options.id, {})
    if max(uses, default=0) < last.get("last_use", 0):
        faults.append(f"there are fewer uses of {options.id} than were last reported")
    if any(use.get("ended") is None for use in uses.values()):
        faults.append(f"how a use of {options.id} ended is not written yet")
    if stops := ended(board, options.id, confirmed):
        faults.append(f"{options.id} has ended: {', '.join(stops)}")
    if confirmed and any((at := moment(use.get("at"))) and at < confirmed for use in uses.values()):
        faults.append(f"{options.id} has a use from before its confirmation")
    mine = [(text, line) for text, line in board.lines if line["id"] == options.id]
    if len(mine) != 1:
        return [*faults, f"{options.id} stands {len(mine)} times in permissions" if mine else f"{options.id} does not stand in permissions, or its line cannot be read"], []

    text, line = mine[0]
    if options.confirmed is not None and hashlib.sha256(text.encode()).hexdigest() != options.confirmed:
        faults.append("the line is not the one that was confirmed: its hash is another")
    if options.project is not None and line["project"] != options.project:
        faults.append("the line is for another project")
    if line["setting"] not in DAYS:
        return [*faults, f"{options.id} is a row of the permit list or a protective setting, not a permission: this tool gives no answer about using it"], []
    faults += environment_faults(line["setting"], board, environ)
    limit, wrong = terms(line)
    faults += wrong + day_faults(day(line["until"]), limit, confirmed, now) + said_about(line, limit, options)
    if limit is None:
        return faults, []

    used, wrong = spent(limit, uses)
    faults += wrong
    this = Decimal(1)
    if limit.unit == "use":
        if options.amount is not None:
            faults.append("--amount is only for money and for contact")
    elif options.amount is None:
        faults.append("--amount is missing: how much this one use takes")
    elif (this := quantity(options.amount, limit)) is None:
        faults.append(f"--amount is not an amount in the unit of the limit, such as \"{'1 message' if limit.unit == 'message' else '7 ' + limit.unit}\"")
    elif limit.unit == "message" and this != 1:
        faults.append("one use is one message")
    if limit.once and uses:
        faults.append("it covers one named action, once, and has been used")
    elif this is not None and used + this > limit.most:
        faults.append("its limit is reached, or would be passed with this use (unclear and failed uses count)")

    unit = {"use": "", "message": " messages"}.get(limit.unit, f" {limit.unit}")
    say = [f"Write the use {options.id}-{max(uses, default=0) + 1:02} first (total with this one: {used + (this or 0)}{unit} of {limit.most}{unit}). Then act once, and write how it ended."]
    if line["setting"] == "ASK_LEGAL":
        say.append("Not enough alone: a legal commitment also needs the operator's direct yes, typed right before, after the summary with the heavy points first. The use keeps the other party, the address, the date of the text, and a copy or its checksum.")
    if line["setting"] == "ASK_CHECKS" and line["what"].endswith(" without security-defender"):
        say.append("Without the security defender: the search of rules 7 and 13 still runs. Another role that did not write the change does it, with the private word list, and the check file names who did. "
                   "It does not count for a release that changes what permits or what stops a release (GATE in tools/release_check.py): that release waits for the security defender.")
    say.append(f"It relied on these numbers. Last reported: use {options.last_use}, ending {options.last_ending}. On the board: use {max(uses, default=0)}, ending {max((number for number, _, _ in board.endings), default=0)}, "
               f"used so far {used}{unit}. Keep the new ones in a private folder outside the board, and compare them before the next use.")
    say.append("This tool cannot know:")
    say += [f"  - {what}" for what in (*CANNOT_KNOW, *([ALSO[line["setting"]]] if line["setting"] in ALSO else []))]
    return faults, say


def show(text: str, now: datetime) -> tuple[list[str], list[str]]:
    """A proposed line in plain words. A faulty one is not repeated and gets no hash, so nobody can confirm it."""
    line, faults = read_line(text)
    if line is None:
        return [f"the line {fault}" for fault in faults], []
    words = {"id": "Number", "setting": "Setting", "what": "What", "value": "Value", "limit": "Limit", "project": "Project", "until": "Last day"}
    kind = "A row or a protective setting: it has no last day, and stands until \"stop\"."
    if line["setting"] in DAYS:
        limit, faults = terms(line)
        faults += day_faults(day(line["until"]), limit, now, now)
        if faults:
            return faults, []
        kind = "One named action, once." if limit.once else f"At most {limit.most} {limit.unit}{'s' if limit.unit in ('use', 'message') and limit.most > 1 else ''}, all uses together."
        kind += " The last day ends when it ends at UTC+14."
    elif any(MARKUP.search(value) for value in line.values()):
        return ["it has characters that a chat or a page shows as something else"], []
    return [], ["The exact line:", text, "In plain words:", *(f"  {word}: {line[name]}" for name, word in words.items() if name in line), f"  {kind}",
                f"sha256: {hashlib.sha256(text.encode()).hexdigest()}",
                f"A proposal; this permits nothing. It needs the operator's typed yes with the number {line['id']} in their own chat, and this tool cannot know whether that was given."]


def overview(place: Path, now: datetime, environ: Mapping[str, str]) -> tuple[list[str], list[str]]:
    """What every report to the operator has to name."""
    board = read_board(place, now)
    say = [f"Last ending: {max((number for number, _, _ in board.endings), default=0)}" + "".join(f"; E-{number:03}-{what}" for number, what, _ in sorted(board.endings, key=lambda one: one[:2])[-1:])]
    faults, ids = list(board.faults), [line["id"] for _, line in board.lines]
    faults += [f"{name} stands {ids.count(name)} times in permissions" for name in sorted(set(ids)) if ids.count(name) > 1]
    for _, line in board.lines:
        name, setting = line["id"], line["setting"]
        stops = [stop for stop in ended(board, name, None)]
        state = f"ended: {', '.join(stops)}" if any(stop.endswith(name) for stop in stops) else f"ended by {', '.join(stops)}, unless it was confirmed later" if stops else "stands"
        if setting in ROWS:
            say.append(f"Row {name}: {setting} = {line['value']}. {state}")
        elif setting in PROTECTS:
            if looser(setting, line["value"]):
                say.append(f"Protective setting {name}: {setting} is looser than its default{'' if setting == 'COMPUTER_ROLES' else ': ' + line['value'] + ', not ' + PROTECTS[setting]}. {state}{'; what is ended counts as the default' if stops else ''}")
        else:
            limit, wrong = terms(line)
            uses = board.uses.get(name, {})
            used, more = spent(limit, uses) if limit else (Decimal(0), [])
            wrong += more + day_faults(day(line["until"]), limit, None, now) + environment_faults(setting, board, environ)
            left = f"left: {max(limit.most - used, Decimal(0))} of {limit.most} {limit.unit}" if limit and not more else "left: cannot be told"
            say.append(f"Permission {name}: {setting}, until {line['until'] if day(line['until']) else 'no date'}, {left}, last use: {max(uses, default=0)}. {state}" + "".join(f"; ask: {fault}" for fault in wrong))
    for setting in PROTECTS:
        if setting == package_wait.NAME:                # read by its own tool, in one place
            try:
                loose = package_wait.days(environ) < package_wait.DEFAULT
            except package_wait.Invalid:
                loose = None
        else:
            loose = looser(setting, environ.get(setting, "").strip() or PROTECTS[setting])
        if loose is not False:
            say.append(f"Protective setting in the environment: {setting} {'cannot be read' if loose is None else 'is looser than its default'}")
    if not IN_FORCE:
        say.append("No permission counts yet: IN_FORCE is off, and only a change of its own switches it on, after the operator's yes.")
    say.append("This tool cannot know which of these lines the operator confirmed, nor what the file `settings` says. This list permits nothing.")
    return faults, say


class Parser(argparse.ArgumentParser):
    """Its own words for a wrong call: argparse repeats what was typed, and that can be a name or a secret."""

    def error(self, message: str) -> None:
        print("A wrong call: an option is unknown, stands there twice, has no value, or its value looks like an option. Nothing is permitted.",
              "The command is check, show, list or checksum; how they are called: python3 tools/permissions.py --help", sep="\n", file=sys.stderr)
        sys.exit(2)


class Single(argparse.Action):
    def __call__(self, parser, namespace, value, option_string=None):
        if getattr(namespace, self.dest) is not None or value.lstrip().startswith("-"):
            parser.error("")
        setattr(namespace, self.dest, value)


def main(args: list[str], now: datetime, environ: Mapping[str, str]) -> int:
    if args in (["-h"], ["--help"]):            # only alone, as in tools/toolbox.py; and even then not 0
        print(__doc__)
        return 3
    parser = Parser(add_help=False, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for command, names in {"check": ("board", "copied", "id", "project", "amount", "confirmed", "confirmed-at", "last-use", "last-ending", "copy-minutes", "text", "text-date", "text-from", "data"),
                           "show": ("line",), "list": ("board",), "checksum": ("text",)}.items():
        one = commands.add_parser(command, add_help=False, allow_abbrev=False)
        for name in names:
            one.add_argument(f"--{name}", action=Single, required=command != "check")
    options = parser.parse_args(args)
    try:
        if options.command == "check":
            faults, say = check(options, now, environ)
        elif options.command == "show":
            faults, say = show(options.line, now)
        elif options.command == "checksum":
            checksum, why = text_checksum(Path(options.text))
            faults, say = [why] if checksum is None else [], [f"sha256 {checksum}", "This permits nothing. It is the checksum of the visible text, or of the PDF itself."]
        else:
            faults, say = overview(Path(options.board), now, environ)
    except Exception as error:                  # whatever it was: the answer is "ask", and the message can hold a private text
        faults, say = [f"this tool failed ({type(error).__name__})"], []
    if faults:
        print("ask, because:", *(f"  - {fault}" for fault in dict.fromkeys(faults)), sep="\n")
        if options.command == "list":
            print(*say, sep="\n")
        return 1
    if options.command != "check":
        print(*say, sep="\n")
        return 3
    print(f"allowed: one use of {options.id}, as far as this tool can see.", *say, sep="\n")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main(sys.argv[1:], datetime.now(timezone.utc), os.environ))
