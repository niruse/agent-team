"""Which language a request is answered in, and the small cookie that remembers a visitor's choice.

In order: the visitor's own choice (the cookie, set by GET /lang and by nothing else), then `?lang=`
in the address, then DEFAULT_LANG. The browser's own language is not looked at: the service would
otherwise open in a language nobody here chose, and the same link would look different to two people.
With FEATURE_LANG_SWITCH off only DEFAULT_LANG is spoken, whatever the cookie or the address says.
"""
from __future__ import annotations

from urllib.parse import parse_qs, urlencode

from fastapi import Request
from fastapi.responses import RedirectResponse

from . import strings
from .config import Settings

COOKIE = "board-lang"              # holds "en" or "he" and nothing else
COOKIE_MAX_AGE = 365 * 24 * 3600
PARAM = "lang"
PATH = "/lang"


def known(value: str | None) -> str | None:
    return value if value in strings.STRINGS else None


def in_address(request: Request) -> str | None:
    """The language named by `?lang=`; None when it is missing, repeated or unknown."""
    try:
        offered = parse_qs(request.url.query, max_num_fields=20).get(PARAM, [])
    except ValueError:             # a query string that cannot be parsed names no language
        return None
    return known(offered[0]) if len(offered) == 1 else None


def of_page(request: Request, settings: Settings) -> str:
    if not settings.feature_lang_switch:
        return settings.default_lang
    return known(request.cookies.get(COOKIE)) or in_address(request) or settings.default_lang


def of_data(request: Request, settings: Settings) -> str:
    """For /api/board: the page that asks says which language it is in, and its data follows it."""
    if not settings.feature_lang_switch:
        return settings.default_lang
    return in_address(request) or of_page(request, settings)


def carried(request: Request, settings: Settings) -> str:
    """What a link to another page here must carry so that the page opens in the same language:
    `?lang=..` when only the address says it, nothing when the cookie or the default does."""
    if not settings.feature_lang_switch or known(request.cookies.get(COOKIE)):
        return ""
    lang = in_address(request)
    return f"?{PARAM}={lang}" if lang else ""


def options(lang: str, settings: Settings, page: str) -> list[dict]:
    """The switch: every language by its own name, and the address that chooses it."""
    if not settings.feature_lang_switch:
        return []
    return [{"code": code, "name": strings.NAMES[code], "current": code == lang,
             "href": f"{PATH}?{urlencode({'to': code, 'next': page})}"} for code in strings.STRINGS]


def remember(request: Request, lang: str, page: str) -> RedirectResponse:
    """Back to one of this service's own pages, with the choice in the cookie. Both arguments are
    already checked against fixed lists: nothing taken from the request reaches the address."""
    response = RedirectResponse(page, status_code=303)
    https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "") == "https"
    response.set_cookie(COOKIE, lang, max_age=COOKIE_MAX_AGE, path="/", secure=https, httponly=True, samesite="lax")
    return response
