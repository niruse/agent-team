"""The HTTP surface: routes, feature flags, token gate, rate limit, headers, errors."""
import re
import time
import logging

from app import security, strings
from app.config import Settings
from app.drive import DriveError
from tests.conftest import DEMO_AGENTS, DEMO_TASKS, he, he_settings, said, Clock, FakeDrive, agent_file, banners, live_settings, make_client, task_file

TOKEN = "correct-horse-battery-staple-0123456789"


# --- health, page, API ----------------------------------------------------------------------

def test_healthz():
    response = make_client().get("/healthz")
    assert response.status_code == 200 and response.json() == {"status": "ok"}


def test_healthz_needs_no_token_and_no_known_host_and_is_not_rate_limited():
    client = make_client(he_settings(view_token=TOKEN, allowed_hosts=("board.example.com",), rate_per_minute=10))
    for _ in range(30):
        assert client.get("/healthz").status_code == 200


def test_page_in_demo_mode_says_so():
    response = make_client().get("/")
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/html")
    html = response.text
    assert '<html lang="he" dir="rtl" data-a11y="on">' in html
    assert banners(html) == ["demo"] and he("app_title") in html
    assert 'class="agents"' in html and 'class="tasks"' in html
    assert "T-103" in html and 'data-overdue="true"' in html
    assert "<style" not in html and "style=" not in html and "onclick" not in html  # nothing inline
    assert html.count("<script") == 4 and re.search(r'<script src="/static/r-[0-9a-f]{12}/board.js" defer></script>', html)


def test_api_board_in_demo_mode():
    data = make_client().get("/api/board").json()
    assert data["mode"] == "demo" and data["stale"] is False
    assert {"generated_at", "mode", "stale", "snapshot_at", "features", "agents", "tasks", "problems"} <= set(data)
    assert set(data["agents"][0]) == {"id", "role", "dept", "state", "task", "doing", "updated", "rank", "tokens", "actions", "returns",
                                      "lessons", "invalid", "faults", "dept_key", "computer"}
    assert set(data["tasks"][0]) == {"id", "title", "status", "owner", "owner_name", "reviewer", "reviewer_name", "estimate_min", "deadline", "expected",
                                     "started", "finished", "actual_min", "doing", "updated", "overdue",
                                     "late_min", "invalid", "faults"}


def test_live_mode_has_no_demo_banner_and_no_drive_ids():
    client = make_client(live_settings(), FakeDrive())
    page, api = client.get("/"), client.get("/api/board")
    assert banners(page.text) == [] and api.json()["mode"] == "live"
    for body in (page.text, api.text):
        assert "drive-file-id" not in body and "board-folder-id" not in body


def test_everything_from_drive_is_escaped_in_the_page():
    evil = '<script>alert("x")</script>'
    drive = FakeDrive(agents=[agent_file(doing=evil, role="<b>r</b>")], tasks=[task_file(name="T-001 " + evil)])
    html = make_client(live_settings(), drive).get("/").text
    assert evil not in html and "<b>r</b>" not in html
    assert "&lt;script&gt;" in html


def test_static_files_are_served():
    client = make_client()
    assert client.get("/static/board.css").status_code == 200
    assert client.get("/static/board.js").status_code == 200
    assert client.get("/static/../config.py").status_code == 404


# --- feature flags --------------------------------------------------------------------------

def test_feature_agents_off():
    client = make_client(he_settings(feature_agents=False))
    html, data = client.get("/").text, client.get("/api/board").json()
    assert 'class="agents"' not in html and 'id="h-agents"' not in html and 'id="agents-list"' not in html
    assert 'class="tasks"' in html and "T-102" in html and 'data-sections="1"' in html
    assert data["agents"] == [] and len(data["tasks"]) == DEMO_TASKS and data["features"]["agents"] is False


def test_feature_tasks_off():
    client = make_client(he_settings(feature_tasks=False))
    html, data = client.get("/").text, client.get("/api/board").json()
    assert 'class="tasks"' not in html and 'id="h-tasks"' not in html and 'id="tasks-list"' not in html
    assert 'class="agents"' in html and 'data-id="manager"' in html and 'data-sections="1"' in html
    assert data["tasks"] == [] and len(data["agents"]) == DEMO_AGENTS and data["features"]["tasks"] is False


def test_feature_auto_refresh_off():
    client = make_client(he_settings(feature_auto_refresh=False))
    html, data = client.get("/").text, client.get("/api/board").json()
    assert 'id="refresh-toggle"' not in html                        # no pause button
    assert '<span id="refresh-state">' + he("refresh_off") + "</span>" in html
    assert 'id="refresh-now"' in html                               # the script shows it; it reloads once
    assert 'class="agents"' in html and 'class="tasks"' in html
    assert data["refresh_seconds"] == 0 and data["features"]["auto_refresh"] is False
    assert len(data["agents"]) == DEMO_AGENTS and len(data["tasks"]) == DEMO_TASKS


def test_all_features_off_still_answers():
    client = make_client(he_settings(feature_agents=False, feature_tasks=False, feature_auto_refresh=False))
    assert client.get("/").status_code == 200 and client.get("/api/board").status_code == 200
    assert client.get("/healthz").status_code == 200


# --- Drive failure --------------------------------------------------------------------------

def test_drive_failure_shows_the_stale_snapshot_not_an_error():
    drive, clock = FakeDrive(), Clock()
    client = make_client(live_settings(), drive, clock)
    assert client.get("/api/board").json()["stale"] is False
    drive.error = DriveError("Drive answered 500", 500)
    clock.tick(30)
    api, page = client.get("/api/board"), client.get("/")
    assert api.status_code == 200 and page.status_code == 200
    data = api.json()
    assert data["stale"] is True and data["snapshot_at"] == "2026-12-29T05:00:00+00:00"
    assert [a["id"] for a in data["agents"]] == ["developer"]
    assert banners(page.text) == ["stale"] and 'data-id="developer"' in page.text
    assert '<time dir="ltr" datetime="2026-12-29T05:00:00+00:00">07:00</time>' in page.text
    assert "Traceback" not in page.text and "DriveError" not in page.text


def test_drive_failure_before_any_snapshot_is_a_page_with_a_message():
    drive = FakeDrive()
    drive.error = DriveError("down")
    page = make_client(live_settings(), drive).get("/")
    assert page.status_code == 200 and banners(page.text) == ["stale"]
    assert he("banner_stale_never").split(":")[1] in page.text.split('data-banner="stale"')[1]


# --- token gate -----------------------------------------------------------------------------

def gated():
    return make_client(he_settings(view_token=TOKEN))


def test_without_a_token_the_page_and_api_answer_401_and_reveal_nothing():
    client = gated()
    for path in ("/", "/api/board"):
        response = client.get(path)
        assert response.status_code == 401
        assert response.headers["content-type"].startswith("text/plain" if path == "/api/board" else "text/html")
        assert said(response) == he("error_unauthorized")
        assert "manager" not in response.text and "set-cookie" not in response.headers


def test_wrong_token_is_403(caplog):
    client = gated()
    with caplog.at_level(logging.WARNING, logger="agent_team.main"):
        response = client.get("/?token=wrong")
    assert response.status_code == 403 and said(response) == he("error_forbidden")
    assert "set-cookie" not in response.headers
    assert "wrong view token" in caplog.text and "token=wrong" not in caplog.text
    assert client.get("/?token=" + TOKEN[:-1]).status_code == 403
    assert client.get("/?token=" + TOKEN + "x").status_code == 403
    assert client.get(f"/?token={TOKEN}&token={TOKEN}").status_code == 403  # sent twice: refused
    assert client.get("/?token=" + "a" * 300).status_code == 403


def test_right_token_sets_a_cookie_and_redirects_to_the_clean_url():
    client = gated()
    response = client.get("/?token=" + TOKEN)
    assert response.status_code == 303 and response.headers["location"] == "/"
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(security.COOKIE + "=")
    lowered = cookie.lower()
    assert "httponly" in lowered and "secure" in lowered and "samesite=lax" in lowered and "path=/" in lowered
    assert TOKEN not in cookie  # the cookie holds a keyed hash, not the token
    # the cookie is now in the client: the page and the API open
    assert client.get("/").status_code == 200
    assert client.get("/api/board").status_code == 200


def test_token_on_the_api_redirects_to_the_clean_api_url():
    response = gated().get("/api/board?token=" + TOKEN)
    assert response.status_code == 303 and response.headers["location"] == "/api/board"


def test_a_forged_cookie_is_refused():
    client = gated()
    client.cookies.set(security.COOKIE, "0" * 64)
    assert client.get("/").status_code == 401
    client.cookies.set(security.COOKIE, TOKEN)
    assert client.get("/").status_code == 401


WEAK = "short-token"


def test_a_weak_token_is_protected_by_a_lockout_that_lasts_the_whole_window():
    client = make_client(he_settings(view_token=WEAK))
    for _ in range(security.AUTH_TRIES):
        assert client.get("/?token=wrong").status_code == 403
    locked = client.get("/?token=wrong")
    assert locked.status_code == 429
    assert security.AUTH_WINDOW - 5 <= int(locked.headers["retry-after"]) <= security.AUTH_WINDOW  # about 15 minutes
    assert client.get("/?token=" + WEAK).status_code == 429   # even the right one, until the window ends


def test_wrong_tokens_cannot_lock_the_owner_out_of_a_strong_token():
    """D11: behind a proxy everyone can share one address; a strong token is always checked."""
    assert len(TOKEN) >= security.STRONG_TOKEN
    client = gated()
    for _ in range(security.AUTH_TRIES * 3):
        assert client.get("/?token=wrong").status_code == 403
    assert client.get("/?token=" + TOKEN).status_code == 303


def test_missing_client_header_with_a_token_is_warned_about_at_start(caplog):
    with caplog.at_level(logging.WARNING, logger="agent_team.main"):
        make_client(he_settings(view_token=TOKEN))
    assert "CLIENT_IP_HEADER is not" in caplog.text
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="agent_team.main"):
        make_client(he_settings(view_token=TOKEN, client_ip_header="cf-connecting-ip"))
    assert "CLIENT_IP_HEADER" not in caplog.text


def test_without_view_token_the_page_is_open():
    assert make_client().get("/").status_code == 200


def test_token_comparison_is_strict():
    assert security.token_ok(TOKEN, TOKEN)
    assert not security.token_ok(TOKEN, "") and not security.token_ok(TOKEN, None)
    assert not security.token_ok(TOKEN, TOKEN.upper())
    assert security.token_ok("סוד-בעברית-ארוך-מספיק", "סוד-בעברית-ארוך-מספיק")  # non-ASCII does not crash
    assert security.cookie_ok(TOKEN, security.cookie_value(TOKEN))
    assert not security.cookie_ok(TOKEN, security.cookie_value(TOKEN + "x"))


def test_token_and_cookie_are_compared_in_constant_time(monkeypatch):
    """D6: this fails if the comparison is replaced by `==`."""
    import hmac
    import inspect
    calls = []
    real = hmac.compare_digest

    def spy(a, b):
        calls.append((a, b))
        return real(a, b)

    monkeypatch.setattr(security.hmac, "compare_digest", spy)
    assert security.token_ok(TOKEN, TOKEN) and not security.token_ok(TOKEN, "x" * len(TOKEN))
    assert len(calls) == 2
    assert security.cookie_ok(TOKEN, security.cookie_value(TOKEN))
    assert len(calls) == 3
    for function in (security.same, security.token_ok, security.cookie_ok):
        assert "==" not in inspect.getsource(function).replace("len(offered) == 64", "")


# --- rate limit -----------------------------------------------------------------------------

def test_rate_limit_per_client():
    client = make_client(he_settings(rate_per_minute=10, client_ip_header="cf-connecting-ip"))
    one, two = {"cf-connecting-ip": "203.0.113.5"}, {"cf-connecting-ip": "203.0.113.6"}
    for _ in range(10):
        assert client.get("/api/board", headers=one).status_code == 200
    limited = client.get("/api/board", headers=one)
    assert limited.status_code == 429 and said(limited) == he("error_rate_limited")
    assert int(limited.headers["retry-after"]) >= 1
    assert client.get("/", headers=one).status_code == 429          # the page shares the allowance
    assert client.get("/api/board", headers=two).status_code == 200  # another client is not affected
    assert client.get("/healthz", headers=one).status_code == 200


def test_limiter_window_opens_with_the_first_hit_and_closes_after_its_length():
    limiter = security.WindowLimiter(2, 60.0)
    assert limiter.hit("a", now=0).wait == 0 and limiter.hit("a", now=10).wait == 0
    refused = limiter.hit("a", now=20)
    assert refused.wait == 40 and refused.first_refusal is True
    assert limiter.hit("a", now=30).first_refusal is False      # only the first refusal is worth a log line
    assert limiter.wait("a", now=30) == 30 and limiter.wait("nobody", now=30) == 0
    assert limiter.hit("b", now=30).wait == 0                    # another client is not affected
    assert limiter.hit("a", now=60).wait == 0                    # a new window


def test_limiter_is_bounded_and_does_not_forgive_a_throttled_client_when_full():
    """D12: a full table must not push out a client that is being held back."""
    limiter = security.WindowLimiter(2, 60.0, max_clients=100)
    limiter.hit("held", now=0), limiter.hit("held", now=0)
    assert limiter.hit("held", now=1).wait > 0
    for i in range(5000):
        limiter.hit(f"client-{i}", now=2)
    assert len(limiter) <= 100
    assert limiter.hit("held", now=3).wait > 0                   # still held back
    assert limiter.hit("client-4999", now=3).wait > 0            # latecomers share one counter, which is used up
    limiter.hit("later", now=200)
    assert len(limiter) == 1                                     # expired windows are dropped


def test_dropping_a_full_table_takes_as_long_for_each_window_as_a_small_one():
    """The performance test of 2f8303d: when 20,000 windows ended together, dropping them held the server for 0.1 to 0.2 s."""
    def seconds(count: int) -> float:
        best = 9.0
        for _ in range(3):
            limiter = security.WindowLimiter(2, 60.0, max_clients=count + 2)
            for n in range(count):
                limiter.hit(f"client-{n}", now=1.0)
            start = time.thread_time()
            limiter.hit("another", now=100.0)
            best = min(best, time.thread_time() - start)
            assert len(limiter) == 1
        return best
    assert seconds(20000) / seconds(2500) < 24            # eight times as many: eight times as long; it was about sixty


def test_a_flood_writes_one_log_line_per_client_per_window(caplog):
    """D13."""
    client = make_client(he_settings(rate_per_minute=10))
    with caplog.at_level(logging.WARNING, logger="agent_team.main"):
        for _ in range(60):
            client.get("/api/board")
    assert caplog.text.count("over the limit") == 1


def test_visitor_address_and_counting_key():
    headers = {"cf-connecting-ip": "203.0.113.5", "x-forwarded-for": "1.1.1.1, 203.0.113.9"}
    assert security.visitor_address(headers, "10.0.0.1", "cf-connecting-ip") == "203.0.113.5"
    assert security.visitor_address(headers, "10.0.0.1", "x-forwarded-for") == "203.0.113.9"
    assert security.visitor_address({}, "10.0.0.1", "cf-connecting-ip") == "10.0.0.1"
    assert security.visitor_address(headers, "10.0.0.1", "") == "10.0.0.1"   # no trusted header: never read
    assert security.visitor_address({}, None, "") == ""
    assert security.counting_key("203.0.113.5") == "203.0.113.5"
    assert security.counting_key("2001:db8:1:2:aaaa::1") == security.counting_key("2001:db8:1:2:bbbb::2") == "2001:db8:1:2::/64"
    assert security.counting_key("2001:db8:1:3::1") != security.counting_key("2001:db8:1:2::1")
    assert security.counting_key("::ffff:203.0.113.5") == "203.0.113.5"
    assert security.counting_key("[2001:db8::1]") == "2001:db8::/64"
    assert security.counting_key("not an address") == security.counting_key("<script>") == security.counting_key("")


# --- headers, hosts, errors -----------------------------------------------------------------

def test_security_headers_on_every_kind_of_answer():
    client = make_client(he_settings(view_token=TOKEN))
    answers = [client.get("/healthz"), client.get("/"), client.get("/api/board"), client.get("/nope"),
               client.get("/static/board.css"), client.post("/"), client.get("/?token=" + TOKEN)]
    assert [a.status_code for a in answers] == [200, 401, 401, 401, 200, 405, 303]
    for answer in answers:
        for name, value in security.HEADERS.items():
            assert answer.headers[name] == value, (answer.url, name)
    csp = answers[0].headers["content-security-policy"]
    assert "default-src 'none'" in csp and "script-src 'self'" in csp and "style-src 'self'" in csp
    assert "unsafe-inline" not in csp and "unsafe-eval" not in csp and "*" not in csp
    assert "frame-ancestors 'none'" in csp and "base-uri 'none'" in csp
    assert answers[0].headers["x-robots-tag"].startswith("noindex")
    assert answers[1].headers["cache-control"] == "no-store"
    assert answers[0].headers["x-content-type-options"] == "nosniff"


def test_allowed_hosts():
    client = make_client(he_settings(allowed_hosts=("board.example.com",)))
    assert client.get("/", headers={"host": "board.example.com"}).status_code == 200
    assert client.get("/", headers={"host": "board.example.com:443"}).status_code == 200
    refused = client.get("/", headers={"host": "evil.example.org"})
    assert refused.status_code == 400 and said(refused) == he("error_bad_request")
    assert make_client().get("/", headers={"host": "anything.example"}).status_code == 200  # no list: any host


def test_unknown_paths_and_methods_are_plain():
    client = make_client()
    missing = client.get("/admin")
    assert missing.status_code == 404 and said(missing) == he("error_not_found")
    for method in ("post", "put", "delete", "patch"):
        answer = getattr(client, method)("/api/board")
        assert answer.status_code == 405 and said(answer) == he("error_method")
    assert client.get("/docs").status_code == 404 and client.get("/openapi.json").status_code == 404


def test_an_overlong_query_string_is_refused():
    assert make_client().get("/?x=" + "a" * 600).status_code == 400


def test_a_crash_gives_an_error_id_and_no_stack_trace(caplog):
    class Broken:
        def snapshot(self, lang=None):
            raise RuntimeError("secret detail in the traceback")

    from starlette.testclient import TestClient
    from app.main import create_app
    client = TestClient(create_app(he_settings(), Broken()), base_url="https://testserver")
    with caplog.at_level(logging.ERROR, logger="agent_team.main"):
        response = client.get("/api/board")
    assert response.status_code == 500 and response.text.startswith(he("error_server"))
    assert "secret detail" not in response.text and "Traceback" not in response.text
    error_id = response.text.split()[-1]
    assert f"error {error_id}" in caplog.text and "secret detail" in caplog.text  # traceable in the log
    assert response.headers["x-content-type-options"] == "nosniff"


def test_the_start_line_of_the_log_says_which_look_is_on(caplog):
    with caplog.at_level(logging.INFO, logger="agent_team.main"):
        make_client(Settings(feature_new_look=True, feature_tall_sheets=False))
    assert "new_look=True clear_view=True tall_sheets=False" in caplog.text
