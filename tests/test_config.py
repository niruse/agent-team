import json
import logging

from app.config import load_settings
from tests.conftest import ACCOUNT, FOLDER_ID


def test_defaults_are_demo_mode_with_every_feature_on():
    s = load_settings({})
    assert s.demo and s.view_token == "" and s.cache_seconds == 10
    assert s.feature_agents and s.feature_tasks and s.feature_auto_refresh
    assert s.allowed_hosts == () and s.notes == ()


def test_good_values_are_read():
    s = load_settings({
        "GOOGLE_SERVICE_ACCOUNT_JSON": json.dumps(ACCOUNT), "BOARD_FOLDER_ID": FOLDER_ID,
        "VIEW_TOKEN": "a" * 32, "CACHE_SECONDS": "30", "ALLOWED_HOSTS": "Board.Example.com, x.example.net",
        "CLIENT_IP_HEADER": "CF-Connecting-IP", "FEATURE_AGENTS": "off", "FEATURE_TASKS": "0",
        "FEATURE_AUTO_REFRESH": "No",
    })
    assert not s.demo and s.board_folder_id == FOLDER_ID and s.cache_seconds == 30
    assert s.allowed_hosts == ("board.example.com", "x.example.net")
    assert s.client_ip_header == "cf-connecting-ip"
    assert (s.feature_agents, s.feature_tasks, s.feature_auto_refresh) == (False, False, False)
    assert s.notes == ()


def test_bad_values_fall_back_and_are_logged(caplog):
    with caplog.at_level(logging.WARNING, logger="agent_team.config"):
        s = load_settings({
            "GOOGLE_SERVICE_ACCOUNT_JSON": "{not json", "BOARD_FOLDER_ID": "../etc/passwd",
            "CACHE_SECONDS": "abc", "ALLOWED_HOSTS": "good.example.com,bad host!", "CLIENT_IP_HEADER": "x y",
            "FEATURE_AGENTS": "maybe", "RATE_LIMIT_PER_MINUTE": "-5",
        })
    assert s.demo and s.board_folder_id == "" and s.cache_seconds == 10
    assert s.allowed_hosts == ("good.example.com",) and s.client_ip_header == ""
    assert s.feature_agents is True and s.rate_per_minute == 10
    assert len(s.notes) == 7 and len(caplog.records) == 7
    assert "{not json" not in caplog.text and "passwd" not in caplog.text  # values are never echoed


def test_cache_seconds_has_a_minimum_of_five():
    assert load_settings({"CACHE_SECONDS": "1"}).cache_seconds == 5
    assert load_settings({"CACHE_SECONDS": "5"}).cache_seconds == 5


def test_service_account_must_look_like_a_key():
    s = load_settings({"GOOGLE_SERVICE_ACCOUNT_JSON": '["a list"]', "BOARD_FOLDER_ID": FOLDER_ID})
    assert s.demo and s.service_account is None


def test_key_without_folder_is_demo_mode():
    s = load_settings({"GOOGLE_SERVICE_ACCOUNT_JSON": json.dumps(ACCOUNT)})
    assert s.demo and any("BOARD_FOLDER_ID" in n for n in s.notes)


def test_weak_token_is_kept_but_noted():
    s = load_settings({"VIEW_TOKEN": "short"})
    assert s.view_token == "short" and any("weak" in n for n in s.notes)
