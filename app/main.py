"""The web service: GET /healthz, GET / (the page), GET /api/board (JSON). Read-only."""
from __future__ import annotations

import json
import logging
import math
import secrets
from pathlib import Path
from urllib.parse import parse_qs

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import security, strings, view
from .config import Settings, load_settings
from .store import BoardStore

log = logging.getLogger("agent_team.main")
HERE = Path(__file__).parent
NO_STORE = "no-store"
API_PATH = "/api/board"
OFFICE_PATH = "/office"
STATUS_STRINGS = {400: "error_bad_request", 401: "error_unauthorized", 403: "error_forbidden",
                  404: "error_not_found", 405: "error_method", 429: "error_rate_limited"}


def plain(status: int, headers: dict | None = None) -> PlainTextResponse:
    """A plain page that says what happened and nothing else."""
    return PlainTextResponse(strings.t(STATUS_STRINGS.get(status, "error_bad_request")),
                             status_code=status, headers=headers)


def create_app(settings: Settings | None = None, store: BoardStore | None = None) -> FastAPI:
    settings = load_settings() if settings is None else settings
    store = BoardStore(settings) if store is None else store
    templates = Jinja2Templates(directory=str(HERE / "templates"))  # autoescape is on for .html
    page_limit = security.WindowLimiter(settings.rate_per_minute, 60.0)
    static_limit = security.WindowLimiter(security.STATIC_PER_MINUTE, 60.0)
    wrong_tokens = security.WindowLimiter(security.AUTH_TRIES, security.AUTH_WINDOW)

    # No interactive docs and no schema: nothing to explore here but three GET routes.
    # No redirect to add or drop a trailing slash either: such a redirect would be built from the
    # request's Host header.
    app = FastAPI(title="agent-team board", docs_url=None, redoc_url=None, openapi_url=None,
                  redirect_slashes=False)
    app.state.settings, app.state.store = settings, store
    app.mount("/static", StaticFiles(directory=str(HERE / "static")), name="static")
    if settings.view_token and not settings.client_ip_header:
        log.warning("start: VIEW_TOKEN is set but CLIENT_IP_HEADER is not; behind a proxy every visitor "
                    "then shares one address for the rate limit and for the wrong-token count")

    log.info("start: source=%s token_gate=%s agents=%s tasks=%s auto_refresh=%s office=%s cache=%ss hosts=%s",
             settings.board_source, "on" if settings.view_token else "off",
             settings.feature_agents, settings.feature_tasks, settings.feature_auto_refresh, settings.feature_office,
             settings.cache_seconds, len(settings.allowed_hosts) or "any")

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
                return plain(429, {"Retry-After": str(math.ceil(wait))})
            if len(offered) == 1 and security.token_ok(token, offered[0]):
                # Only ever to one of our own two addresses, never to anything taken from the request.
                target = request.url.path if request.url.path in (API_PATH, OFFICE_PATH) else "/"
                response = RedirectResponse(target, status_code=303)
                response.set_cookie(security.COOKIE, security.cookie_value(token), max_age=security.COOKIE_MAX_AGE,
                                    path="/", secure=True, httponly=True, samesite="lax")
                return response
            verdict = wrong_tokens.hit(key)
            if verdict.wait == 0 or verdict.first_refusal:  # one line per try while counted, then one per window
                log.warning("auth: wrong view token from %s", key)
            return plain(403)
        if security.cookie_ok(token, request.cookies.get(security.COOKIE)):
            return None
        return plain(401)

    def check(request: Request, path: str) -> Response | None:
        """Everything that is decided before a route runs. None: go on to the route."""
        if path in security.EXEMPT_PATHS:
            return None
        if request.method not in ("GET", "HEAD"):
            return plain(405, {"Allow": "GET, HEAD"})
        if not security.host_allowed(request.headers.get("host", ""), settings.allowed_hosts):
            log.warning("host: refused a request for an unexpected host")
            return plain(400)
        if len(request.url.query) > security.MAX_QUERY:
            return plain(400)
        peer = request.client.host if request.client else None
        key = security.counting_key(security.visitor_address(request.headers, peer, settings.client_ip_header))
        is_static = path.startswith("/static/")
        verdict = (static_limit if is_static else page_limit).hit(key)
        if verdict.wait:
            if verdict.first_refusal:  # one line per client per window, however many requests follow
                log.warning("rate: %s is over the limit", key)
            return plain(429, {"Retry-After": str(math.ceil(verdict.wait))})
        if is_static:
            return None  # the stylesheet and the script hold nothing private
        try:
            return gate(request, key)
        except ValueError:  # a query string that cannot be parsed
            return plain(400)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        path = request.url.path
        try:
            response = check(request, path) or await call_next(request)
        except Exception:  # nothing of the error reaches the client but an id to look up in the log
            error_id = secrets.token_hex(4)
            log.exception("error %s: %s %s", error_id, request.method, path)
            response = PlainTextResponse(f"{strings.t('error_server')} {error_id}", status_code=500)
        for name, value in security.HEADERS.items():
            response.headers[name] = value
        if not path.startswith("/static/") or response.status_code >= 400:
            response.headers["Cache-Control"] = NO_STORE
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        return plain(exc.status_code if exc.status_code in STATUS_STRINGS else 400)

    @app.api_route("/healthz", methods=["GET", "HEAD"])
    def healthz():
        return JSONResponse({"status": "ok"})

    @app.api_route(API_PATH, methods=["GET", "HEAD"])
    def api_board():
        return JSONResponse(store.snapshot())

    def page_context(board: dict) -> dict:
        return {
            "s": strings.lang_strings(), "lang": strings.DEFAULT_LANG,
            "direction": strings.DIRECTION[strings.DEFAULT_LANG],
            "features": board["features"], "view": view.build(board),
            # For the page script, as data attributes (escaped by the template; nothing inline runs).
            "strings_json": json.dumps(strings.page_strings(), ensure_ascii=False),
            "board_json": json.dumps(board, ensure_ascii=False),
        }

    @app.api_route(OFFICE_PATH, methods=["GET", "HEAD"])
    def office(request: Request):
        """The 3D office. It shows agents, so it is off when either its own flag or the agents flag is."""
        if not (settings.feature_office and settings.feature_agents):
            return plain(404)
        return templates.TemplateResponse(request, "office.html", page_context(store.snapshot()))

    @app.api_route("/", methods=["GET", "HEAD"])
    def page(request: Request):
        return templates.TemplateResponse(request, "board.html", page_context(store.snapshot()))

    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
app = create_app()
