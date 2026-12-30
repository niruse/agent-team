"""What stands before the board: a real board without a token is closed, the secret of the operator's own proxy, whose
address a request is counted under, and how long a browser may keep the static files. (Security review, 2026-12-29.)"""
import logging
import re

import pytest

from app import security
from app.config import Settings, load_settings
from tests.conftest import FakeDrive, live_settings
from tests.test_app import make_client

ADDRESSES = ("/", "/office", "/api/board", "/lang?to=en", "/static/board.css", "/nothing", "/?token=x")
SECRET = "s" * 40
FRONT = {"X-Proxy-Secret": SECRET}


@pytest.mark.parametrize("path", ADDRESSES)
def test_a_real_board_without_a_token_is_closed(path):
    drive = FakeDrive()
    client = make_client(live_settings(open_board=False), drive)
    answer = client.get(path)
    assert answer.status_code == 503 and "T-00" not in answer.text and answer.headers["cache-control"] == "no-store"
    assert client.post(path).status_code == 503 and client.get("/healthz").status_code == 200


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
    assert set(names) == {"board.css", "board.js", "office.css", "office.js", "a11y.css", "a11y.js", "a11y-first.js"} and len({name.split("/")[2] for name in names.values()}) == 1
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


def test_the_address_changes_when_a_file_does(tmp_path):
    from app.main import StaticFilesByRelease
    (tmp_path / "a.js").write_text("one")
    first = StaticFilesByRelease(tmp_path).prefix
    assert StaticFilesByRelease(tmp_path).prefix == first
    (tmp_path / "a.js").write_text("two")
    assert StaticFilesByRelease(tmp_path).prefix != first
