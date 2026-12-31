"""Settings, read once from the environment and validated. No secret has a default.

A bad value never stops the server: it falls back to a safe default and the fallback is logged
(the name of the variable only, never its value).
"""
from __future__ import annotations

import json
import logging
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from . import strings, team

log = logging.getLogger("agent_team.config")

ID_RE = re.compile(r"^[A-Za-z0-9_-]{10,100}$")           # a Drive file or folder id
HOST_RE = re.compile(r"^[a-z0-9.-]{1,253}$")
HEADER_RE = re.compile(r"^[a-z0-9-]{1,64}$")
SOURCE_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
ACCOUNT_KEYS = ("client_email", "private_key", "token_uri")

OPEN_DEFAULT, OPEN_MIN, OPEN_MAX = 60, 10, 480      # minutes after which a run without an end no longer counts as work
CACHE_DEFAULT, CACHE_MIN, CACHE_MAX = 10, 5, 3600
RATE_DEFAULT, RATE_MIN, RATE_MAX = 60, 10, 6000
TOKEN_MAX = 200          # longer than any sane token; also the longest one accepted from a visitor
TOKEN_WEAK = 16
SECRET_WEAK = 32
LOCAL_HOSTS = ("127.0.0.1", "localhost", "[::1]")
TRUE, FALSE = ("1", "true", "yes", "on"), ("0", "false", "no", "off")


@dataclass(frozen=True)
class Settings:
    service_account: dict | None = None
    board_folder_id: str = ""
    board_path: str = field(default="", repr=False)   # the board's folder on this computer, for the source `folder`
    board_source: str = "demo"           # which class in sources.py reads the board
    view_token: str = ""                 # empty: a real board stays closed, unless open_board says otherwise
    open_board: bool = False             # a real board may be read by anyone who has the address
    proxy_secret: str = ""               # set: only requests that come through the operator's own proxy are answered
    cache_seconds: int = CACHE_DEFAULT
    allowed_hosts: tuple[str, ...] = ()  # empty: any host (the source `folder` is never without: LOCAL_HOSTS)
    client_ip_header: str = ""
    rate_per_minute: int = RATE_DEFAULT  # page and API requests one client may make in a minute
    feature_agents: bool = True
    feature_tasks: bool = True
    feature_auto_refresh: bool = True
    feature_office: bool = True          # the 3D office page, /office
    feature_new_look: bool = False       # the office in its new look (docs/office-spec.md, section 16)
    feature_lang_switch: bool = True     # the language switch; off: only default_lang
    feature_a11y_menu: bool = True       # the accessibility menu, on every page
    feature_view_buttons: bool = True    # zooming, moving and turning by buttons in the office
    feature_clear_view: bool = True      # the office with one menu instead of rows of buttons on the picture
    feature_tall_sheets: bool = True     # a sheet on a phone has two heights, and the person stands above the card
    feature_search: bool = True          # the search for people on the list page
    default_lang: str = strings.DEFAULT_LANG
    feature_work_log: bool = True        # who works now is read from the board's folder `runs` (runs.py)
    open_minutes: int = OPEN_DEFAULT
    computer_roles: tuple[str, ...] = ()  # roles that may use somebody's own computer (rule 21)
    parallel_work: bool = False          # the role that coordinates work side by side is switched on
    notes: tuple[str, ...] = field(default=(), compare=False)  # what was wrong in the environment

    @property
    def demo(self) -> bool:
        return self.board_source == "demo"

    @property
    def closed(self) -> bool:
        """A real board without a token, and nobody said that it is meant to be open: a lost setting must not publish it."""
        return not (self.demo or self.view_token or self.open_board)


def _flag(env: Mapping[str, str], name: str, default: bool, notes: list[str]) -> bool:
    raw = env.get(name, "").strip().lower()
    if not raw:
        return default
    if raw in TRUE:
        return True
    if raw in FALSE:
        return False
    notes.append(f"{name} is not a yes/no value; using {'on' if default else 'off'}")
    return default


def _number(env: Mapping[str, str], name: str, default: int, low: int, high: int, notes: list[str]) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        notes.append(f"{name} is not a whole number; using {default}")
        return default
    if value < low or value > high:
        fixed = min(high, max(low, value))
        notes.append(f"{name} is outside {low}..{high}; using {fixed}")
        return fixed
    return value


def _account(env: Mapping[str, str], notes: list[str]) -> dict | None:
    raw = env.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except ValueError:  # never echo the value itself
        notes.append("GOOGLE_SERVICE_ACCOUNT_JSON is not valid JSON; starting in demo mode")
        return None
    if not isinstance(data, dict) or not all(isinstance(data.get(k), str) and data.get(k) for k in ACCOUNT_KEYS):
        notes.append("GOOGLE_SERVICE_ACCOUNT_JSON is not a service account key; starting in demo mode")
        return None
    return data


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if env is None else env
    notes: list[str] = []

    account = _account(env, notes)
    folder = env.get("BOARD_FOLDER_ID", "").strip()
    if folder and not ID_RE.match(folder):
        notes.append("BOARD_FOLDER_ID does not look like a Drive folder id; starting in demo mode")
        folder = ""
    if account and not folder:
        notes.append("BOARD_FOLDER_ID is missing; starting in demo mode")

    # BOARD_SOURCE: unset means Drive when its key and folder are both there, demo otherwise.
    source = env.get("BOARD_SOURCE", "").strip().lower()
    drive_ready = bool(account and folder)
    if source and not SOURCE_RE.match(source):
        notes.append("BOARD_SOURCE is not a source name; using demo data")
        source = "demo"
    elif not source:
        source = "drive" if drive_ready else "demo"
    elif source == "drive" and not drive_ready:
        notes.append("BOARD_SOURCE is drive but the key or the folder id is missing; using demo data")
        source = "demo"
    path = env.get("BOARD_PATH", "").strip()
    if source == "folder":
        account, folder = None, ""  # a key that was left in the environment is not kept
        if not path or not path.isprintable():
            notes.append("BOARD_SOURCE is folder but BOARD_PATH is missing or is not a path; using demo data")
            source = "demo"
    elif path:
        notes.append("BOARD_PATH is set but BOARD_SOURCE is not folder; BOARD_PATH is not used")
    if source == "demo":
        account, folder = None, ""  # a demo deployment holds no key at all, even if one was set

    token = env.get("VIEW_TOKEN", "").strip()
    if len(token) > TOKEN_MAX:
        # A token nobody can present: the page stays closed, which is the safe side.
        notes.append(f"VIEW_TOKEN is longer than {TOKEN_MAX} characters; nobody will be able to sign in")
    elif token and len(token) < TOKEN_WEAK:
        notes.append(f"VIEW_TOKEN is shorter than {TOKEN_WEAK} characters; it is used, but it is weak")

    proxy_secret = env.get("PROXY_SECRET", "").strip()
    if len(proxy_secret) > TOKEN_MAX or not proxy_secret.isascii():
        notes.append(f"PROXY_SECRET is longer than {TOKEN_MAX} characters or has other than plain ones; every request will be refused")
    elif proxy_secret and len(proxy_secret) < SECRET_WEAK:
        notes.append(f"PROXY_SECRET is shorter than {SECRET_WEAK} characters; it is used, but it is weak")

    if proxy_secret and proxy_secret == token:
        notes.append("PROXY_SECRET is the same as VIEW_TOKEN: whoever has the link then also passes for the proxy; give each its own")

    hosts: list[str] = []
    for host in env.get("ALLOWED_HOSTS", "").split(","):
        host = host.strip().lower()
        if not host:
            continue
        if HOST_RE.match(host):
            hosts.append(host)
        else:
            notes.append("ALLOWED_HOSTS has an entry that is not a host name; it is ignored")

    if source == "folder" and not hosts:
        # A board on somebody's own computer: a web page elsewhere can point its own name at 127.0.0.1 and read it through
        # the visitor's browser. Its requests carry that name, so only the names of this computer are answered.
        hosts = list(LOCAL_HOSTS)

    header = env.get("CLIENT_IP_HEADER", "").strip().lower()
    if header and not HEADER_RE.match(header):
        notes.append("CLIENT_IP_HEADER is not a header name; clients are counted by their peer address")
        header = ""

    lang = env.get("DEFAULT_LANG", "").strip().lower()
    if lang and lang not in strings.STRINGS:
        notes.append(f"DEFAULT_LANG is not one of {', '.join(strings.STRINGS)}; using {strings.DEFAULT_LANG}")
        lang = ""

    roles = list(dict.fromkeys(role for entry in env.get("COMPUTER_ROLES", "").split(",") if (role := entry.strip().lower())))
    strange = [role for role in roles if role not in team.COMPUTER]
    if strange:       # an error, not a note: the operator meant to switch something on, and it stays off
        log.error("config: COMPUTER_ROLES has %d name(s) that are not roles that need a computer; ignored. The names it knows: %s",
                  len(strange), ", ".join(team.COMPUTER))

    settings = Settings(
        service_account=account,
        board_folder_id=folder,
        board_path=path if source == "folder" else "",
        board_source=source,
        view_token=token,
        open_board=_flag(env, "OPEN_BOARD", False, notes),
        proxy_secret=proxy_secret,
        cache_seconds=_number(env, "CACHE_SECONDS", CACHE_DEFAULT, CACHE_MIN, CACHE_MAX, notes),
        allowed_hosts=tuple(hosts),
        client_ip_header=header,
        rate_per_minute=_number(env, "RATE_LIMIT_PER_MINUTE", RATE_DEFAULT, RATE_MIN, RATE_MAX, notes),
        feature_agents=_flag(env, "FEATURE_AGENTS", True, notes),
        feature_tasks=_flag(env, "FEATURE_TASKS", True, notes),
        feature_auto_refresh=_flag(env, "FEATURE_AUTO_REFRESH", True, notes),
        feature_office=_flag(env, "FEATURE_OFFICE", True, notes),
        feature_new_look=_flag(env, "FEATURE_NEW_LOOK", False, notes),
        feature_lang_switch=_flag(env, "FEATURE_LANG_SWITCH", True, notes),
        feature_a11y_menu=_flag(env, "FEATURE_A11Y_MENU", True, notes),
        feature_view_buttons=_flag(env, "FEATURE_VIEW_BUTTONS", True, notes),
        feature_clear_view=_flag(env, "FEATURE_CLEAR_VIEW", True, notes),
        feature_tall_sheets=_flag(env, "FEATURE_TALL_SHEETS", True, notes),
        feature_search=_flag(env, "FEATURE_SEARCH", True, notes),
        default_lang=lang or strings.DEFAULT_LANG,
        feature_work_log=_flag(env, "FEATURE_WORK_LOG", True, notes),
        open_minutes=_number(env, "WORK_LOG_OPEN_MINUTES", OPEN_DEFAULT, OPEN_MIN, OPEN_MAX, notes),
        computer_roles=tuple(role for role in roles if role not in strange),
        parallel_work=_flag(env, "PARALLEL_WORK", False, notes),
        notes=tuple(notes),
    )
    for note in notes:
        log.warning("config: %s", note)
    return settings
