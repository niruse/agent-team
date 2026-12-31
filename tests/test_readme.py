"""Rule 10: the README is updated in the same change. These checks fail when it falls behind."""
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_every_environment_variable_read_in_config_is_in_the_readme():
    config = (ROOT / "app" / "config.py").read_text(encoding="utf-8")
    names = set(re.findall(r'"([A-Z][A-Z0-9_]{3,})"', config))
    assert {"GOOGLE_SERVICE_ACCOUNT_JSON", "BOARD_FOLDER_ID", "BOARD_SOURCE", "VIEW_TOKEN", "CACHE_SECONDS",
            "ALLOWED_HOSTS", "CLIENT_IP_HEADER", "RATE_LIMIT_PER_MINUTE", "FEATURE_AGENTS", "FEATURE_TASKS",
            "FEATURE_AUTO_REFRESH"} <= names
    for name in names:
        assert f"`{name}`" in README, name


def test_every_environment_variable_in_render_yaml_is_in_the_readme():
    blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
    for name in set(re.findall(r"- key: ([A-Z0-9_]+)", blueprint)):
        assert f"`{name}`" in README, name


def test_every_route_is_in_the_readme():
    main = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    found = re.findall(r'@app\.api_route\(("[^"]+"|API_PATH|OFFICE_PATH|language\.PATH), methods=\["GET", "HEAD"\]\)', main)
    routes = [{"API_PATH": "/api/board", "OFFICE_PATH": "/office", "language.PATH": "/lang"}.get(path, path.strip('"')) for path in found]
    assert sorted(routes) == ["/", "/api/board", "/healthz", "/lang", "/office"]
    for route in routes:
        assert f"`GET {route}`" in README, route


def test_readme_covers_run_test_deploy_rollback_and_the_rules():
    for heading in ("## Run locally", "## Run the tests", "## Deploy", "## Roll back", "## Add a board source",
                    "## Host it somewhere else", "## Rules for contributors"):
        assert heading in README, heading
    rules = README.split("## Rules for contributors")[1]
    assert "Rule 10" in rules and "Rule 13" in rules


def test_secrets_in_render_yaml_are_never_values():
    blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
    for name in ("GOOGLE_SERVICE_ACCOUNT_JSON", "BOARD_FOLDER_ID", "VIEW_TOKEN", "ALLOWED_HOSTS"):
        for block in re.findall(rf"- key: {name}\n\s+(\w+): (.*)", blueprint):
            assert block == ("sync", "false"), name
    assert blueprint.count("plan: free") == blueprint.count("- type: web") == 2


def test_nothing_render_specific_in_the_app():
    for path in (ROOT / "app").rglob("*"):
        if path.suffix in (".py", ".html", ".js", ".css") and "vendor" not in path.parts:
            assert "render.com" not in path.read_text(encoding="utf-8").lower(), path.name
            assert "onrender" not in path.read_text(encoding="utf-8").lower(), path.name


def test_defaults_in_the_readme_are_the_real_defaults():
    """Review D6: a wrong default in the README must fail a test."""
    from app import config, security
    rows = dict(re.findall(r"^\| `([A-Z0-9_]+)` \| ([^|]+) \|", README, flags=re.MULTILINE))
    assert rows["CACHE_SECONDS"].strip() == f"`{config.CACHE_DEFAULT}`"
    assert rows["RATE_LIMIT_PER_MINUTE"].strip() == f"`{config.RATE_DEFAULT}`"
    for flag in ("FEATURE_AGENTS", "FEATURE_TASKS", "FEATURE_AUTO_REFRESH", "FEATURE_OFFICE", "FEATURE_LANG_SWITCH", "FEATURE_A11Y_MENU", "FEATURE_VIEW_BUTTONS", "FEATURE_TALL_SHEETS", "FEATURE_CLEAR_VIEW", "FEATURE_SEARCH"):
        assert rows[flag].strip() == "`on`" and getattr(config.Settings(), flag.lower()) is True
    assert rows["FEATURE_NEW_LOOK"].strip() == "`off`" and config.Settings().feature_new_look is False
    assert rows["DEFAULT_LANG"].strip() == f"`{config.Settings().default_lang}`" == "`en`"
    assert f"Minimum {config.CACHE_MIN}, maximum {config.CACHE_MAX}" in README
    assert f"({config.RATE_MIN} to {config.RATE_MAX})" in README and f"Static files: {security.STATIC_PER_MINUTE}" in README
    assert f"{security.STRONG_TOKEN} characters or more" in README
    assert "ten wrong tries" in README and security.AUTH_TRIES == 10
    assert "until 15 minutes have passed" in README and security.AUTH_WINDOW == 15 * 60
    assert f"{security.MAX_CLIENTS:,} clients" in README
    assert "(HttpOnly, Secure, SameSite=Lax, 30 days)" in README and security.COOKIE_MAX_AGE == 30 * 24 * 3600


def test_documented_commands_match_the_blueprint():
    blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "pip install --require-hashes -r requirements.lock" in README and "pip install -r requirements" not in README
    assert "pip install -r requirements" not in blueprint
    assert "--no-access-log --no-server-header" in README


def team_links() -> list[str]:
    section = README.split("## The team\n")[1].split("\n## ")[0]
    return re.findall(r"\]\(([^)\s]+)\)", section)


def test_the_team_section_links_every_role_file():
    """A role that joins the team cannot be forgotten in the README."""
    roles = {f"team/roles/{path.name}" for path in (ROOT / "team" / "roles").glob("*.md")}
    linked = [link for link in team_links() if link.startswith("team/roles/")]
    assert roles and set(linked) == roles
    assert len(linked) == len(roles), "a role is listed twice"


def test_the_table_in_the_teams_own_readme_holds_every_role_and_no_count():
    """A head count written as a number was out of date with the next role."""
    section = (ROOT / "team" / "README.md").read_text(encoding="utf-8").split("## Roles\n")[1].split("\n## ")[0]
    rows = "\n".join(line for line in section.splitlines() if line.startswith("|"))
    assert sorted(re.findall(r"`([a-z-]+)`", rows)) == sorted(path.stem for path in (ROOT / "team" / "roles").glob("*.md"))
    assert not re.search(r"\b\d+ roles\b", section)


def test_every_link_in_the_team_section_leads_somewhere():
    def anchors(path) -> set[str]:
        heads = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), flags=re.MULTILINE)
        return {re.sub(r"[^\w\- ]", "", head.lower()).replace(" ", "-") for head in heads}

    assert team_links()
    for link in team_links():
        name, _, anchor = link.partition("#")
        assert (ROOT / name).is_file(), link
        assert not anchor or anchor in anchors(ROOT / name), link
