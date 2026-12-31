"""What stands before the board: a real board without a token is closed, the secret of the operator's own proxy, whose
address a request is counted under, and how long a browser may keep the static files. (Security review, 2026-12-29.)"""
import asyncio
import logging
import re
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote

import pytest

from app import security, strings
from app.config import Settings, load_settings
from tests.conftest import FakeDrive, live_settings, said
from tests.test_app import make_client

ADDRESSES = ("/", "/office", "/api/board", "/lang?to=en", "/static/board.css", "/nothing", "/?token=x")
SECRET = "s" * 40
FRONT = {"X-Proxy-Secret": SECRET}


CLOSED = ("/", "/office", "/api/board", "/?token=x", "/nothing", "/lang/", "/lang/x", "/static", "/static/../api/board")


def asked(client, path):
    """The answer to a path exactly as it was sent, not tidied up by the test's own client first (which made "/" of some)."""
    raw, _, query = path.partition("?")
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET", "scheme": "http", "path": unquote(raw), "raw_path": raw.encode(), "root_path": "",
             "query_string": query.encode(), "headers": [(b"host", b"testserver")], "client": ("testclient", 50000), "server": ("testserver", 80)}
    got = {"body": b""}

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        if message["type"] == "http.response.start":
            got.update(status=message["status"], headers={k.decode(): v.decode() for k, v in message["headers"]})
        else:
            got["body"] += message.get("body", b"")
    asyncio.run(client.app(scope, receive, send))
    return SimpleNamespace(status_code=got["status"], headers=got["headers"], text=got["body"].decode())


@pytest.mark.parametrize("path", CLOSED)
def test_a_real_board_without_a_token_is_closed(path):
    drive = FakeDrive()
    client = make_client(live_settings(open_board=False), drive)
    answer = client.get(path)
    assert answer.status_code == 503 and "T-00" not in answer.text and answer.headers["cache-control"] == "no-store"
    assert "VIEW_TOKEN" not in answer.text and "OPEN_BOARD" not in answer.text       # what is missing is said in the log only
    assert client.post(path).status_code == 405 and client.get("/healthz").status_code == 200
    assert drive.calls == []                                                          # and the source is never read


def test_the_page_of_a_closed_board_has_its_looks_its_menu_and_its_language_and_nothing_else_opens():
    """Its stylesheet and the menu's script were refused too: a bare page, with no accessibility menu (accessibility review, E3)."""
    drive = FakeDrive()
    client = make_client(live_settings(open_board=False), drive)
    page = client.get("/")
    files = re.findall(r'(?:src|href)="(/static/[^"]+)"', page.text)
    assert len(files) >= 4 and 'id="a11y-open"' in page.text and [client.get(name).status_code for name in files] == [200] * len(files)
    assert client.get(files[0]).headers["cache-control"] == "public, max-age=31536000, immutable"
    client = make_client(live_settings(open_board=False, default_lang="en"), drive)
    assert 'lang="en"' in client.get("/").text
    chosen = client.get("/lang?to=he", follow_redirects=False)
    assert chosen.status_code == 303 and chosen.headers["location"] == "/"
    hebrew = client.get("/", headers={"cookie": chosen.headers["set-cookie"].split(";")[0]})
    assert hebrew.status_code == 503 and 'lang="he"' in hebrew.text
    assert client.get("/lang?to=he&next=//evil.example", follow_redirects=False).headers["location"] == "/"
    assert client.post("/lang?to=he").status_code == client.post(files[0]).status_code == 405
    assert client.get("/static/%2e%2e/main.py").status_code == 404
    for path in ("//lang", "/lang/", "/static"):
        assert asked(client, path).status_code == 503, path
    assert asked(client, "/static/../api/board").status_code in (404, 503)
    assert drive.calls == []


def test_a_closed_board_keeps_the_limits_and_the_proxys_secret():
    client = make_client(live_settings(open_board=False, rate_per_minute=10), FakeDrive())
    assert [client.get("/lang?to=he", follow_redirects=False).status_code for _ in range(11)] == [303] * 10 + [429]
    assert client.get("/").status_code == 429
    behind = make_client(live_settings(open_board=False, proxy_secret=SECRET), FakeDrive())
    assert [behind.get(path).status_code for path in ("/", "/lang?to=en", "/static/board.css")] == [403] * 3
    assert behind.get("/", headers=FRONT).status_code == 503 and behind.get("/static/board.css", headers=FRONT).status_code == 200


def test_the_log_says_at_the_start_whether_there_is_a_proxy_secret_and_when_it_is_the_token(caplog):
    with caplog.at_level(logging.INFO):
        make_client(Settings(proxy_secret=SECRET)); make_client(Settings())
    assert "proxy_secret=on" in caplog.text and "proxy_secret=off" in caplog.text and SECRET not in caplog.text
    same = load_settings({"PROXY_SECRET": SECRET, "VIEW_TOKEN": SECRET})
    assert any("PROXY_SECRET" in note and "VIEW_TOKEN" in note for note in same.notes) and SECRET not in " ".join(same.notes)
    assert not [note for note in load_settings({"PROXY_SECRET": SECRET, "VIEW_TOKEN": "t" * 40}).notes if "VIEW_TOKEN" in note]


@pytest.mark.parametrize("settings", [Settings(), live_settings(open_board=False), live_settings(view_token="t" * 32), Settings(proxy_secret=SECRET), Settings(allowed_hosts=("board.example",))],
                         ids=["open", "closed", "token", "proxy", "host"])
def test_an_address_that_only_looks_like_the_health_check_gets_no_exception(settings):
    """`/heal%0Athz` was read without its line break by the guard, which let it through, and with it by the router."""
    client = make_client(settings, FakeDrive())
    strange, unknown = asked(client, "/heal%0Athz"), asked(client, "/nothing")
    assert strange.status_code == unknown.status_code and strange.headers["content-type"] == unknown.headers["content-type"]
    assert client.get("/healthz").status_code == 200


def test_a_strange_host_is_logged_once_and_not_for_every_request(caplog):
    client = make_client(Settings(allowed_hosts=("board.example",)))
    with caplog.at_level(logging.WARNING):
        assert {client.get("/", headers={"host": "other.example"}).status_code for _ in range(5)} == {400}
    assert len([r for r in caplog.records if "unexpected host" in r.getMessage()]) == 1


def test_two_lines_of_the_address_header_do_not_let_a_visitor_choose_an_address():
    """A proxy that adds a line of its own instead of changing the one it got left the visitor's own line first."""
    from starlette.datastructures import Headers

    def lines(name, *values):
        return Headers(raw=[(name.encode(), value.encode()) for value in values])
    assert security.visitor_address(lines("x-forwarded-for", "9.9.9.9", "1.1.1.1, 203.0.113.2"), "10.0.0.1", "x-forwarded-for") == "203.0.113.2"
    assert security.visitor_address(lines("cf-connecting-ip", "203.0.113.5"), "10.0.0.1", "cf-connecting-ip") == "203.0.113.5"
    unknown = security.visitor_address(lines("cf-connecting-ip", "9.9.9.9", "203.0.113.5"), "10.0.0.1", "cf-connecting-ip")
    assert security.counting_key(unknown) == security.UNKNOWN


@pytest.mark.parametrize("value", ["9.9.9.9, 203.0.113.5", "9.9.9.9,203.0.113.5", "9.9.9.9, not-an-address"])
def test_two_addresses_in_one_line_do_not_let_a_visitor_choose_one_either(value):
    """The penetration tester on 5f3e756: a proxy that adds to the visitor's own line left the visitor's address first."""
    headers = {"cf-connecting-ip": value}
    assert security.counting_key(security.visitor_address(headers, "10.0.0.1", "cf-connecting-ip")) == security.UNKNOWN
    assert security.visitor_address({"cf-connecting-ip": "203.0.113.5"}, "10.0.0.1", "cf-connecting-ip") == "203.0.113.5"
    client = make_client(Settings(rate_per_minute=10, client_ip_header="cf-connecting-ip"))
    assert [client.get("/", headers={"cf-connecting-ip": f"9.9.9.{n}, 203.0.113.5"}).status_code for n in range(11)] == [200] * 10 + [429]


@pytest.mark.parametrize("ask, refused", [
    (lambda client: client.post("/"), 405), (lambda client: client.get("/", headers={"host": "other.example"}), 400), (lambda client: client.get("/?x=" + "y" * 600), 400),
])
def test_what_is_refused_early_is_limited_too(ask, refused):
    client = make_client(Settings(rate_per_minute=10, allowed_hosts=("testserver",)))
    answers = [ask(client) for _ in range(11)]
    assert [answer.status_code for answer in answers] == [refused] * 10 + [429] and int(answers[-1].headers["retry-after"]) >= 1
    assert client.get("/").status_code == 429 and client.get("/healthz").status_code == 200


def test_requests_past_the_proxy_are_limited_and_use_up_nobody_elses_count():
    client = make_client(Settings(proxy_secret=SECRET, rate_per_minute=10))
    assert [client.get("/", headers={"X-Proxy-Client": f"203.0.113.{n}"}).status_code for n in range(12)] == [403] * 10 + [429] * 2
    assert [client.get("/", headers=FRONT).status_code for _ in range(11)] == [200] * 10 + [429]          # the same address, without a word from the proxy


def test_the_start_names_the_header_that_visitors_are_counted_by(caplog):
    """With a proxy of one's own the advice to set CLIENT_IP_HEADER was the wrong one."""
    with caplog.at_level(logging.INFO):
        make_client(live_settings(view_token="t" * 32, proxy_secret=SECRET), FakeDrive())
    assert "X-Proxy-Client" in caplog.text and "CLIENT_IP_HEADER" not in caplog.text
    caplog.clear()
    with caplog.at_level(logging.INFO):
        make_client(live_settings(view_token="t" * 32), FakeDrive())
    assert "CLIENT_IP_HEADER" in caplog.text and "X-Proxy-Client" not in caplog.text


@pytest.mark.parametrize("lang", ["en", "he"])
def test_the_title_of_a_page_that_says_no_says_what_happened(lang):
    """On a tab, 401, 403, 404 and 503 were all "Team board" (accessibility review, E4)."""
    guarded = make_client(live_settings(view_token="t" * 32, default_lang=lang), FakeDrive())
    pages = {401: guarded.get("/"), 403: guarded.get("/?token=" + "x" * 32), 404: make_client(Settings(default_lang=lang)).get("/nothing"),
             503: make_client(live_settings(open_board=False, default_lang=lang), FakeDrive()).get("/")}
    titles = {status: re.search("<title>(.*?)</title>", page.text).group(1) for status, page in pages.items()}
    assert [page.status_code for page in pages.values()] == list(pages) and len(set(titles.values())) == 4
    for status, key in ((401, "error_unauthorized"), (403, "error_forbidden"), (404, "error_not_found"), (503, "error_closed")):
        said, _, name = titles[status].partition(" · ")
        assert strings.t(key, lang).startswith(said) and len(said) > 5 and name == strings.t("app_title", lang)
    assert "link" not in strings.t("error_unauthorized", lang) and "link" not in strings.t("banner_auth", "en") and "קישור" not in strings.t("banner_auth", "he")


@pytest.mark.parametrize("lang", ["en", "he"])
def test_a_page_that_says_no_says_what_to_do_next(lang):
    """403 and 404 only said what happened (accessibility review). From a page that is not there one press leads to the list."""
    guarded = make_client(live_settings(view_token="t" * 32, default_lang=lang), FakeDrive()).get("/?token=" + "x" * 32)
    missing = make_client(Settings(default_lang=lang)).get("/nothing")
    for page, status in ((guarded, 403), (missing, 404)):
        first, _, rest = said(page).partition(". ")
        assert page.status_code == status and len(first) > 5 and len(rest) > 20
    main = re.search("<main.*?</main>", missing.text, flags=re.S)[0]
    assert 'href="/"' in main and strings.t("nav_list", lang) in main and strings.t("nav_list", lang).lower() in said(missing).lower()
    assert "<a " not in re.search("<main.*?</main>", guarded.text, flags=re.S)[0]
    here = make_client(Settings(default_lang="en")).get("/nothing?lang=he").text
    assert 'href="/?lang=he"' in re.search("<main.*?</main>", here, flags=re.S)[0]                      # the language goes along


def test_the_log_says_why_the_board_is_closed(caplog):
    with caplog.at_level(logging.ERROR):
        make_client(live_settings(open_board=False), FakeDrive())
    assert "VIEW_TOKEN is missing" in caplog.text and "OPEN_BOARD" in caplog.text


def test_when_a_board_is_open_or_closed():
    assert Settings().closed is False                                              # the demo
    assert Settings(board_source="another").closed is True                        # any source that is not the demo
    assert live_settings(open_board=False, view_token="t" * 32).closed is False    # the token guards it
    assert load_settings({"OPEN_BOARD": "on"}).open_board is True and load_settings({}).open_board is False
    assert load_settings({"OPEN_BOARD": "perhaps"}).open_board is False           # a bad value never opens anything
    assert make_client(live_settings(open_board=False, view_token="t" * 32), FakeDrive()).get("/").status_code == 401


@pytest.mark.parametrize("path", ADDRESSES)
@pytest.mark.parametrize("headers", [{}, {"X-Proxy-Secret": ""}, {"X-Proxy-Secret": SECRET[:-1]}, {"X-Proxy-Secret": SECRET + "s"}, {"X-Proxy-Secret": "x" * 5000},
                                     [("X-Proxy-Secret", SECRET), ("X-Proxy-Secret", SECRET)], [("X-Proxy-Secret", "x"), ("X-Proxy-Secret", SECRET)], {"X-Proxy-Client": "203.0.113.9"}])
def test_past_the_proxy_everything_is_refused(path, headers):
    client = make_client(Settings(proxy_secret=SECRET))
    answer = client.get(path, headers=headers)
    assert answer.status_code == 403 and "set-cookie" not in answer.headers and SECRET not in answer.text
    assert client.get("/healthz").status_code == 200


def test_through_the_proxy_it_works_and_the_token_still_counts():
    client = make_client(Settings(proxy_secret=SECRET))
    assert client.get("/", headers=FRONT).status_code == client.get("/api/board", headers=FRONT).status_code == client.get("/static/board.css", headers=FRONT).status_code == 200
    guarded = make_client(live_settings(proxy_secret=SECRET, view_token="t" * 32), FakeDrive())
    assert guarded.get("/", headers=FRONT).status_code == 401 and guarded.get("/?token=" + "t" * 32, headers=FRONT).status_code == 303
    assert guarded.get("/?token=" + "t" * 32).status_code == 403                   # the right token alone does not open the direct address


def test_the_secret_is_compared_in_constant_time_and_never_logged(caplog, monkeypatch):
    compared = []
    real = security.hmac.compare_digest
    monkeypatch.setattr(security.hmac, "compare_digest", lambda a, b: compared.append(1) or real(a, b))
    with caplog.at_level(logging.INFO):
        client = make_client(Settings(proxy_secret=SECRET))
        for _ in range(5):
            assert client.get("/", headers={"X-Proxy-Secret": "a-wrong-one"}).status_code == 403
    assert len(compared) == 5 and SECRET not in caplog.text and "a-wrong-one" not in caplog.text
    assert caplog.text.count("did not come through the proxy") == 1               # one line, however many tries


def test_bad_secrets_in_the_environment_are_named_and_keep_the_door_shut(caplog):
    long = load_settings({"PROXY_SECRET": "x" * 300})
    assert long.proxy_secret and make_client(long).get("/", headers={"X-Proxy-Secret": "x" * 300}).status_code == 403
    assert any("PROXY_SECRET" in note for note in long.notes)
    assert any("weak" in note for note in load_settings({"PROXY_SECRET": "short"}).notes) and not load_settings({"PROXY_SECRET": SECRET}).notes


def test_visitors_are_counted_by_the_proxys_word_only_beside_the_right_secret():
    client = make_client(Settings(proxy_secret=SECRET, rate_per_minute=10))
    for visitor in ("203.0.113.1", "203.0.113.2"):
        answers = [client.get("/healthz").status_code] + [client.get("/", headers={**FRONT, "X-Proxy-Client": visitor}).status_code for _ in range(11)]
        assert answers == [200] * 11 + [429], visitor                             # each has a count of their own
    direct = make_client(Settings(rate_per_minute=10))                             # no secret is set: the header means nothing
    assert [direct.get("/", headers={"X-Proxy-Client": f"203.0.113.{n}"}).status_code for n in range(11)] == [200] * 10 + [429]


def test_static_files_have_an_address_for_every_release():
    client = make_client()
    names = {re.sub("^/static/r-[0-9a-f]{12}/", "", name): name for path in ("/", "/office", "/nothing") for name in re.findall(r'(?:src|href)="(/static/[^"]+)"', client.get(path).text)}
    assert set(names) == {"board.css", "board.js", "search.js", "office.css", "office.js", "a11y.css", "a11y.js", "a11y-first.js", "sheets.css", "sheets.js", "clear-view.css", "clear-view.js", "cursor.png", "vendor/three.module.min.js"} and len({name.split("/")[2] for name in names.values()}) == 1
    for short, name in names.items():
        fresh, plain, older = client.get(name), client.get("/static/" + short), client.get("/static/r-0123456789ab/" + short)
        assert fresh.headers["cache-control"] == "public, max-age=31536000, immutable"
        assert plain.headers["cache-control"] == older.headers["cache-control"] == "no-cache"
        assert fresh.content == plain.content == older.content and fresh.status_code == 200
    beside = names["office.js"].replace("office.js", "vendor/three.module.min.js")       # what a script imports is of the same release
    assert client.get(beside).headers["cache-control"].endswith("immutable")
    for bad in ("/static/r-0123456789ab/", "/static/r-0123456789ab/../../config.py", "/static/r-0123456789ab/%2e%2e/%2e%2e/config.py", "/static/r-0123456789ab/nothing.js"):
        answer = client.get(bad)
        assert answer.status_code == 404 and answer.headers["cache-control"] == "no-store", bad


@pytest.mark.parametrize("look", [False, True], ids=["today", "new"])
def test_what_the_office_script_asks_for_is_asked_for_with_the_page(look):
    page, script = make_client(Settings(feature_new_look=look)).get("/office").text, (Path(security.__file__).parent / "static" / "office.js").read_text(encoding="utf-8")
    base = re.search(r'src="(/static/r-[0-9a-f]{12}/)office.js"', page)[1]
    early = re.findall(r'<link rel="modulepreload" href="([^"]+)"', page)
    asked = [base + name for name in re.findall(r'import\("\./([^"]+)"\)', script)]
    assert set(early) == (set(asked) if look else {base + "vendor/three.module.min.js"}) and len(early) == len(set(early))       # another address would be a second download
    assert page.count('fetchpriority="low"') == 1 and 'three.module.min.js" fetchpriority="low"' in page       # (as urgent as the rest it kept the first words back on a slow network)


def test_the_address_changes_when_a_file_does(tmp_path):
    from app.main import StaticFilesByRelease
    (tmp_path / "a.js").write_text("one")
    first = StaticFilesByRelease(tmp_path).prefix
    assert StaticFilesByRelease(tmp_path).prefix == first
    (tmp_path / "a.js").write_text("two")
    assert StaticFilesByRelease(tmp_path).prefix != first


@pytest.mark.parametrize("menu", [True, False], ids=["with the menu", "without it"])
def test_every_page_with_the_menu_fetches_the_large_cursors_picture_whatever_is_chosen(menu):
    """Otherwise the request for it would show who chose it (accessibility review, M9); the browsers' side is in test_a11y_browser.py."""
    client = make_client(live_settings(feature_a11y_menu=menu), FakeDrive())
    for path in ("/", "/office", "/nothing"):
        page = client.get(path).text
        pictures, style = re.findall(r'<img src="([^"]+)" alt="" hidden>', page), re.search(r'href="([^"]+/)a11y\.css"', page)[1]
        assert pictures == ([style + "cursor.png"] if menu else []), path                  # the address the stylesheet asks for
        assert [client.get(one).headers["cache-control"] for one in pictures] == ["public, max-age=31536000, immutable"] * len(pictures)
