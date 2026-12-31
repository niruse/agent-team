"""The web service: GET / and /office (the pages), GET /api/board (JSON), GET /lang (the language
choice), GET /healthz. Read-only."""
from __future__ import annotations

import hashlib
import json
import logging
import math
import re
import secrets
from pathlib import Path
from urllib.parse import parse_qs

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import language, search, security, strings, view
from .config import Settings, load_settings
from .store import BoardStore

log = logging.getLogger("agent_team.main")
HERE = Path(__file__).parent
NO_STORE = "no-store"
API_PATH = "/api/board"
OFFICE_PATH = "/office"
PAGES = ("/", OFFICE_PATH)      # the only addresses the service ever redirects to, besides API_PATH
STATUS_STRINGS = {400: "error_bad_request", 401: "error_unauthorized", 403: "error_forbidden",
                  404: "error_not_found", 405: "error_method", 429: "error_rate_limited",
                  503: "error_closed"}


class StaticFilesByRelease(StaticFiles):
    """The static files under an address of their own for every release, `/static/r-<hash>/...`: a browser may keep those
    for good, and after a release it asks for new ones. The hash is of all the files, so a script and what it
    imports are always of one release. Any other address (`/static/...`, or an older release's, asked for by a
    page that is still open) gives today's file, which a browser has to ask about every time."""

    def __init__(self, folder: Path) -> None:
        super().__init__(directory=str(folder))
        digest = hashlib.sha256()
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                digest.update(path.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
        self.prefix = f"/static/r-{digest.hexdigest()[:12]}/"

    def address(self, name: str) -> str:
        return self.prefix + name

    def caching(self, path: str) -> str:
        return "public, max-age=31536000, immutable" if path.startswith(self.prefix) else "no-cache"

    def get_path(self, scope) -> str:
        return re.sub(r"^r-[0-9a-f]{12}/", "", super().get_path(scope))


def create_app(settings: Settings | None = None, store: BoardStore | None = None) -> FastAPI:
    settings = load_settings() if settings is None else settings
    store = BoardStore(settings) if store is None else store
    templates = Jinja2Templates(directory=str(HERE / "templates"))  # autoescape is on for .html
    # {{ text | tongue(lang) }}: the direction of a text that people wrote, and its language when it is not the page's
    templates.env.filters["tongue"] = lambda text, lang: Markup("".join(f' {name}="{value}"' for name, value in strings.said(text, lang).items()))
    page_limit = security.WindowLimiter(settings.rate_per_minute, 60.0)
    static_limit = security.WindowLimiter(security.STATIC_PER_MINUTE, 60.0)
    outside_limit = security.WindowLimiter(settings.rate_per_minute, 60.0)       # what did not come through the operator's proxy
    wrong_tokens = security.WindowLimiter(security.AUTH_TRIES, security.AUTH_WINDOW)
    past_proxy = security.WindowLimiter(1, security.AUTH_WINDOW)       # only for the log: one line in a quarter of an hour
    strange_host = security.WindowLimiter(1, security.AUTH_WINDOW)     # the same
    files = StaticFilesByRelease(HERE / "static")
    templates.env.globals["static"] = files.address
    templates.env.globals["a11y_menu"] = settings.feature_a11y_menu
    templates.env.globals["tall_sheets"] = settings.feature_tall_sheets
    templates.env.globals["clear_view"] = settings.feature_clear_view

    # No interactive docs and no schema: nothing to explore here but three GET routes.
    # No redirect to add or drop a trailing slash either: such a redirect would be built from the
    # request's Host header.
    app = FastAPI(title="agent-team board", docs_url=None, redoc_url=None, openapi_url=None,
                  redirect_slashes=False)
    app.state.settings, app.state.store = settings, store
    app.mount("/static", files, name="static")
    if settings.closed:
        log.error("start: VIEW_TOKEN is missing, so the board is closed: nothing of it is read or shown. "
                  "Set VIEW_TOKEN, or OPEN_BOARD=on if anyone may read it")
    if settings.proxy_secret:       # the proxy itself says whose request it is; CLIENT_IP_HEADER would only name the proxy
        log.info("start: visitors are counted by the header X-Proxy-Client, which the proxy has to send; without it they "
                 "all share one address")
    elif settings.view_token and not settings.client_ip_header:
        log.warning("start: VIEW_TOKEN is set but CLIENT_IP_HEADER is not; behind a proxy every visitor "
                    "then shares one address for the rate limit and for the wrong-token count")

    log.info("start: source=%s token_gate=%s proxy_secret=%s agents=%s tasks=%s auto_refresh=%s office=%s new_look=%s clear_view=%s tall_sheets=%s search=%s cache=%ss hosts=%s",
             settings.board_source, "on" if settings.view_token else "off", "on" if settings.proxy_secret else "off",
             settings.feature_agents, settings.feature_tasks, settings.feature_auto_refresh, settings.feature_office,
             settings.feature_new_look, settings.feature_clear_view, settings.feature_tall_sheets, settings.feature_search,
             settings.cache_seconds, len(settings.allowed_hosts) or "any")

    def refuse(request: Request, status: int, headers: dict | None = None, extra: str = "") -> Response:
        """Says what happened and what to do about it, in the visitor's language: a small page with the
        language switch for a person, a line of text for the API and the static files."""
        lang = language.of_page(request, settings)
        message = strings.t(STATUS_STRINGS.get(status, "error_bad_request") if status != 500 else "error_server", lang) + extra
        path = request.scope["path"]       # as the router reads it: `request.url` leaves out a line break, and "/heal%0Athz" looked like "/healthz"
        if path == API_PATH or path.startswith("/static/") or path in security.EXEMPT_PATHS:
            return PlainTextResponse(message, status_code=status, headers=headers)
        context = {"s": strings.lang_strings(lang), "lang": lang, "direction": strings.DIRECTION[lang], "message": message,
                   "state": message.split(". ")[0].rstrip("."),       # for the tab: what happened, without what to do about it
                   "home": "/" + language.carried(request, settings) if status == 404 and path != "/" else "",
                   "languages": language.options(lang, settings, path if path in PAGES else "/")}
        return templates.TemplateResponse(request, "error.html", context, status_code=status, headers=headers)

    def gate(request: Request, key: str) -> Response | None:
        """The VIEW_TOKEN gate. None: let the request through. Otherwise the response to send."""
        token = settings.view_token
        if not token:
            return None
        offered = parse_qs(request.url.query, max_num_fields=20).get(security.TOKEN_PARAM)
        if offered:
            # A long random token cannot be guessed, so it is always checked: nobody can lock the
            # owner out by sending wrong tokens. A short one is protected by the count of wrong tries.
            strong = len(token) >= security.STRONG_TOKEN
            wait = 0.0 if strong else wrong_tokens.wait(key)
            if wait:
                return refuse(request, 429, {"Retry-After": str(math.ceil(wait))})
            if len(offered) == 1 and security.token_ok(token, offered[0]):
                # Only ever to one of our own two addresses, never to anything taken from the request.
                # A known `?lang=` goes along, so a full link can also say the language.
                target = request.scope["path"] if request.scope["path"] in (API_PATH, OFFICE_PATH) else "/"
                response = RedirectResponse(target + language.carried(request, settings), status_code=303)
                response.set_cookie(security.COOKIE, security.cookie_value(token), max_age=security.COOKIE_MAX_AGE,
                                    path="/", secure=True, httponly=True, samesite="lax")
                return response
            verdict = wrong_tokens.hit(key)
            if verdict.wait == 0 or verdict.first_refusal:  # one line per try while counted, then one per window
                log.warning("auth: wrong view token from %s", key)
            return refuse(request, 403)
        if security.cookie_ok(token, request.cookies.get(security.COOKIE)):
            return None
        return refuse(request, 401)

    def check(request: Request, path: str) -> Response | None:
        """Everything that is decided before a route runs. None: go on to the route."""
        if path in security.EXEMPT_PATHS:
            return None
        through = not settings.proxy_secret or security.through_proxy(settings.proxy_secret, request.headers)
        peer = request.client.host if request.client else None
        # Behind the operator's own proxy every visitor comes from the proxy's one address, so the proxy says whose
        # request it is. It is believed here only because its secret was right.
        said = request.headers.getlist(security.PROXY_CLIENT_HEADER) if settings.proxy_secret and through else []
        key = security.counting_key(said[0] if len(said) == 1 else security.visitor_address(request.headers, peer, settings.client_ip_header))
        # Counted first, so that what is refused below is limited too. What did not come through the proxy has a count of
        # its own: it may have the same address as everybody who did.
        is_static = path.startswith("/static/")
        verdict = (outside_limit if not through else static_limit if is_static else page_limit).hit(key)
        if verdict.wait:
            if verdict.first_refusal:  # one line per client per window, however many requests follow
                log.warning("rate: %s is over the limit", key)
            return refuse(request, 429, {"Retry-After": str(math.ceil(verdict.wait))})
        if not through:
            if past_proxy.hit("").wait == 0:
                log.warning("proxy: refused a request that did not come through the proxy (PROXY_SECRET)")
            return refuse(request, 403)
        if request.method not in ("GET", "HEAD"):
            return refuse(request, 405, {"Allow": "GET, HEAD"})
        if not security.host_allowed(request.headers.get("host", ""), settings.allowed_hosts):
            if strange_host.hit("").wait == 0:
                log.warning("host: refused a request for an unexpected host")
            return refuse(request, 400)
        if len(request.url.query) > security.MAX_QUERY:
            return refuse(request, 400)
        if is_static:
            return None  # the stylesheet and the script hold nothing private
        if path == language.PATH:
            return None  # it only sets the language, also for a visitor who is not signed in
        # Everything else of a closed board: only the files and the language of the page that says so are let through above.
        if settings.closed:
            return refuse(request, 503)
        try:
            return gate(request, key)
        except ValueError:  # a query string that cannot be parsed
            return refuse(request, 400)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        path = request.scope["path"]       # as the router reads it: `request.url` leaves out a line break, and "/heal%0Athz" looked like "/healthz"
        try:
            response = check(request, path) or await call_next(request)
        except Exception:  # nothing of the error reaches the client but an id to look up in the log
            error_id = secrets.token_hex(4)
            log.exception("error %s: %s %r", error_id, request.method, path)
            response = refuse(request, 500, extra=f" {error_id}")
        for name, value in security.HEADERS.items():
            response.headers[name] = value
        if not path.startswith("/static/") or response.status_code >= 400:
            response.headers["Cache-Control"] = NO_STORE
        else:
            response.headers["Cache-Control"] = files.caching(path)
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        return refuse(request, exc.status_code if exc.status_code in STATUS_STRINGS else 400)

    @app.api_route("/healthz", methods=["GET", "HEAD"])
    def healthz():
        return JSONResponse({"status": "ok"})

    @app.api_route(API_PATH, methods=["GET", "HEAD"])
    def api_board(request: Request):
        return JSONResponse(store.snapshot(language.of_data(request, settings)))

    @app.api_route(language.PATH, methods=["GET", "HEAD"])
    def choose_language(request: Request, to: str = "", next: str = "/"):
        """Remembers the visitor's language and goes back to the page they were on. Only the known
        languages and only this service's own pages: anything else is refused or becomes `/`."""
        lang = language.known(to)
        if not settings.feature_lang_switch:
            return refuse(request, 404)
        if lang is None:
            return refuse(request, 400)
        return language.remember(request, lang, next if next in PAGES else "/")

    known_json = json.dumps(search.tables(), ensure_ascii=False, separators=(",", ":"))       # the same for every page and visitor

    def page_context(request: Request, searches: bool = False) -> dict:       # `searches`: the page shows who `?q=` finds
        lang = language.of_page(request, settings)
        board = store.snapshot(lang)
        asked = search.asked(request.query_params.get(search.PARAM)) if searches and board["features"]["search"] else ""
        return {
            "s": strings.lang_strings(lang), "lang": lang, "direction": strings.DIRECTION[lang],
            "languages": language.options(lang, settings, request.url.path), "carried": language.carried(request, settings),
            "features": board["features"], "view": view.build(board, lang, asked),
            "asked": asked, "search_max": search.MAX_LENGTH, "search_json": known_json if board["features"]["search"] else "",
            # For the page script, as data attributes (escaped by the template; nothing inline runs).
            "strings_json": json.dumps(strings.page_strings(lang), ensure_ascii=False),
            "board_json": json.dumps(board, ensure_ascii=False),
        }

    @app.api_route(OFFICE_PATH, methods=["GET", "HEAD"])
    def office(request: Request):
        """The 3D office. It shows agents, so it is off when either its own flag or the agents flag is."""
        if not (settings.feature_office and settings.feature_agents):
            return refuse(request, 404)
        return templates.TemplateResponse(request, "office.html", page_context(request))

    @app.api_route("/", methods=["GET", "HEAD"])
    def page(request: Request):
        return templates.TemplateResponse(request, "board.html", page_context(request, searches=True))

    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
app = create_app()
