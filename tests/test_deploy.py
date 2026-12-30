"""What the build and the two services must always look like (review D5 and D6).

Each check fails if someone loosens the thing it guards: an unpinned package, a build that skips
the hashes, a demo service pointed at real data, a start command that would log the token.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
BLUEPRINT = (ROOT / "render.yaml").read_text(encoding="utf-8")
START = "uvicorn app.main:app --host 0.0.0.0 --port $PORT --no-access-log --no-server-header"
BUILD = "pip install --require-hashes -r requirements.lock"
PIN = re.compile(r"^[A-Za-z0-9_.-]+==\d[A-Za-z0-9_.!+-]*$")


def services() -> dict[str, dict]:
    """{service name: {"text": its block, "env": {key: ("value" | "sync", text)}}} without a YAML package."""
    out = {}
    for block in re.split(r"\n  - type: web\n", "\n" + BLUEPRINT)[1:]:
        name = re.search(r"^    name: (\S+)$", block, re.MULTILINE).group(1)
        env = {key: (kind, value.strip().strip('"')) for key, kind, value in
               re.findall(r"- key: (\S+)(?:\s*#[^\n]*)?\n\s+(value|sync): ([^\n#]*)", block)}
        out[name] = {"text": block, "env": env}
    return out


def test_there_are_exactly_the_two_services_on_the_free_plan():
    found = services()
    assert sorted(found) == ["agent-team", "agent-team-demo"]
    for name, service in found.items():
        assert "    plan: free\n" in service["text"], name
        assert "    runtime: python\n" in service["text"] and "    healthCheckPath: /healthz\n" in service["text"]


def test_both_services_start_without_an_access_log_and_build_from_the_hashed_lock():
    for name, service in services().items():
        assert f"    startCommand: {START}\n" in service["text"], name     # --no-access-log: the token is never logged
        assert f"    buildCommand: {BUILD}\n" in service["text"], name


def test_the_demo_service_can_only_be_a_demo():
    env = services()["agent-team-demo"]["env"]
    assert env["BOARD_SOURCE"] == ("value", "demo")
    for secret in ("GOOGLE_SERVICE_ACCOUNT_JSON", "BOARD_FOLDER_ID", "VIEW_TOKEN"):
        assert secret not in env, secret


def test_the_private_service_reads_drive_and_keeps_every_secret_out_of_the_file():
    env = services()["agent-team"]["env"]
    assert env["BOARD_SOURCE"] == ("value", "drive")
    for secret in ("GOOGLE_SERVICE_ACCOUNT_JSON", "BOARD_FOLDER_ID", "VIEW_TOKEN", "ALLOWED_HOSTS"):
        assert env[secret] == ("sync", "false"), secret
    assert env["CLIENT_IP_HEADER"] == ("value", "cf-connecting-ip")     # without it all visitors share one address


def test_no_value_in_the_blueprint_looks_like_a_secret():
    for name, service in services().items():
        for key, (kind, value) in service["env"].items():
            if kind == "value":
                assert len(value) <= 20 and not re.search(r"[A-Za-z0-9_-]{21,}", value), (name, key)


def requirement_lines(name: str) -> list[str]:
    lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith(("#", "-r "))]


def test_every_direct_requirement_is_pinned_to_one_exact_version():
    for name in ("requirements.txt", "requirements-dev.txt"):
        lines = requirement_lines(name)
        assert lines, name
        for line in lines:
            assert PIN.match(line), (name, line)


def locked(name: str) -> dict[str, tuple[str, int]]:
    """{package: (version, number of hashes)} of a lock file."""
    out: dict[str, tuple[str, int]] = {}
    current = None
    for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        pinned = re.match(r"^([A-Za-z0-9_.-]+)==(\S+) \\$", line)
        if pinned:
            current = pinned.group(1).lower().replace("_", "-")
            out[current] = (pinned.group(2), 0)
        else:
            assert current and re.match(r"^    --hash=sha256:[0-9a-f]{64}( \\)?$", line), line
            out[current] = (out[current][0], out[current][1] + 1)
    return out


def test_the_lock_files_pin_every_package_direct_and_indirect_with_hashes():
    runtime, dev = locked("requirements.lock"), locked("requirements-dev.lock")
    assert len(runtime) >= 20 and len(dev) > len(runtime)
    for name, (version, hashes) in {**runtime, **dev}.items():
        assert version and hashes >= 1, name
    for indirect in ("starlette", "pydantic", "pydantic-core", "cryptography", "urllib3", "h11", "anyio", "certifi"):
        assert indirect in runtime, indirect
    assert set(runtime) <= set(dev) and all(dev[name] == pin for name, pin in runtime.items())


def test_the_lock_agrees_with_the_direct_pins():
    for source, lock in (("requirements.txt", "requirements.lock"), ("requirements-dev.txt", "requirements-dev.lock")):
        pins = locked(lock)
        for line in requirement_lines(source):
            name, version = line.split("==")
            assert pins[name.lower().replace("_", "-")][0] == version, line


def test_the_installed_packages_are_exactly_the_locked_ones():
    """What the tests run against is what the lock describes: nothing unpinned is installed."""
    from importlib import metadata
    dev = locked("requirements-dev.lock")
    installed = {d.metadata["Name"].lower().replace("_", "-"): d.version for d in metadata.distributions()}
    installed.pop("pip", None)
    assert {name: version for name, version in installed.items()} == {name: pin[0] for name, pin in dev.items()}


def test_both_services_run_the_python_that_the_tests_run_on():
    """The pinned version was seventeen security and bug fix releases old, and nothing compared it with anything."""
    versions = {service["env"]["PYTHON_VERSION"][1] for service in services().values()}
    assert len(versions) == 1 and f"**{versions.pop()}**" in (ROOT / "docs" / "packages.md").read_text(encoding="utf-8")
    (version,) = {tuple(map(int, service["env"]["PYTHON_VERSION"][1].split("."))) for service in services().values()}
    assert version[:2] == sys.version_info[:2] and version >= (3, 13, 18)
