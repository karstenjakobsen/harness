"""Run setup against controlled host commands and real workspace files."""

import json
import os
import subprocess
import sysconfig
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from click.testing import CliRunner
from starlette.testclient import TestClient

from harness_api import (
    ADMIN_USER_ID,
    DATABASE_PATH,
    GoalAPI,
    OperatorAPI,
    UserAPI,
    WorkAPI,
    WorkerRuntime,
)
from harness_mcp.worker import serve_worker_mcp
from harness_operator import cli, local_setup

NODE = "01234567-89ab-cdef-0123-456789abcdef"
INVOCATION = "1" * 32


@pytest.fixture
def host(monkeypatch, request):
    monkeypatch.setenv("KIRO_API_KEY", "kiro-private-fixture")
    monkeypatch.setenv("OPENAI_API_KEY", "codex-private-fixture")
    monkeypatch.setenv("XDG_RUNTIME_DIR", "/run/user/fixture")
    monkeypatch.setenv("DOCKER_HOST", local_setup.DOCKER_SOCKET)
    monkeypatch.delenv("DOCKER_CONTEXT", raising=False)
    monkeypatch.setattr(local_setup.shutil, "which", lambda tool: tool)
    units = {}
    commands = []
    fail = set()

    class Loopback:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def bind(self, *_):
            if "bind" in fail:
                raise OSError("address already in use")

    monkeypatch.setattr(
        local_setup, "socket", type("HostSocket", (), {"socket": Loopback})
    )

    def run(args, *, env, **_):
        assert not set(local_setup.PROVIDERS.values()) & env.keys()
        assert all("private-fixture" not in arg for arg in args)
        commands.append(args)
        name = Path(args[0]).name
        out = ""
        code = 0
        if set(args) & fail or (
            "probe" in fail and args[:2] == ("docker", "run") and args[-1] != "options"
        ):
            code = 1
        elif name == "cluster.sh" and args[1] == "setup":
            out = json.dumps({"node": NODE})
        elif args[:2] == ("docker", "info"):
            out = getattr(request, "param", "Ubuntu")
        elif args[:2] == ("docker", "push"):
            char = "a" if "kiro" in args[-1] else "b"
            out = f"tag: digest: sha256:{char * 64} size: 123"
        elif args[:2] == ("docker", "run") and args[-1] == "options":
            model = "kiro-model" if "kiro" in args[-2] else "codex-model"
            out = json.dumps(
                {
                    "worker": "kiro" if "kiro" in args[-2] else "codex",
                    "source": "worker-cli/fixture",
                    "models": [{"id": model, "efforts": ["low", "medium"]}],
                    "defaults": {"model": model, "effort": "low"},
                }
            )
        elif name == "systemctl" and args[3].endswith(".service"):
            if args[3] in units:
                out = units[args[3]].split("\nExecStart=", 1)[0]
            else:
                out, code = "LoadState=not-found", 1
        elif name == "busctl" and "GetUnit" in args:
            index = list(units).index(args[-1])
            out = json.dumps({"type": "o", "data": [f"/fixture/unit/{index}"]})
        elif name == "busctl" and args[-1] == "ExecStart":
            index = int(args[-3].rsplit("/", 1)[1])
            out = list(units.values())[index].rsplit("\nExecStart=", 1)[1]
        elif name == "systemd-run":
            flags = dict(
                arg.split("=", 1) for arg in args if arg.startswith("--") and "=" in arg
            )
            command = list(args[args.index("-P") - 1 :])
            units[flags["--unit"]] = "\n".join(
                (
                    "LoadState=loaded",
                    "ActiveState=active",
                    f"WorkingDirectory={flags['--working-directory']}",
                    f"Description={flags['--description']}",
                    f"InvocationID={INVOCATION}",
                    "Transient=yes",
                    "ExecStart="
                    + json.dumps(
                        {
                            "type": "a(sasbttttuii)",
                            "data": [
                                [command[0], command, False, 0, 0, 0, 0, 123, 0, 0]
                            ],
                        }
                    ),
                )
            )
        return subprocess.CompletedProcess(
            args, code, out, "private-fixture: diagnostic"
        )

    monkeypatch.setattr(local_setup.subprocess, "run", run)
    return commands, units, fail


def invoke(*args):
    return CliRunner().invoke(cli, ["setup", *map(str, args)])


def test_setup_defaults_reruns_and_explicit_changes(host, monkeypatch, tmp_path):
    commands, units, _ = host
    monkeypatch.chdir(tmp_path)
    result = invoke()
    assert result.exit_code == 0, result.output
    assert "Harness worker setup" in result.stderr
    assert "Ready to prepare and launch workers" in result.stdout
    assert "Operator     planner" in result.stdout
    assert "private-fixture" not in result.output and "\x1b" not in result.output

    config = tmp_path / ".harness/worker-runtime.json"
    runtime = WorkerRuntime.read(config)
    assert (runtime.worker, runtime.node_id) == ("kiro", NODE)
    assert runtime.provider_file == str(tmp_path / ".harness/credentials/kiro.key")
    assert Path(runtime.provider_file).read_text() == "kiro-private-fixture"
    assert Path(runtime.provider_file).stat().st_mode & 0o777 == 0o600
    assert Path(runtime.runtime_root).stat().st_mode & 0o777 == 0o700
    assert len([argv for argv in commands if argv[:2] == ("docker", "pull")]) == 2
    probes = [
        argv
        for argv in commands
        if argv[:2] == ("docker", "run") and argv[-1] != "options"
    ]
    assert len(probes) == 2 and all(argv[-1] == INVOCATION for argv in probes)
    assert (
        runtime.plan("test-attempt", "kiro", "placeholder", "low").runtime["image"]
        == runtime.image
    )

    goals = GoalAPI(tmp_path / DATABASE_PATH)
    operators = OperatorAPI(tmp_path / DATABASE_PATH)
    [planner] = operators.list_operators(ADMIN_USER_ID)
    assert planner["name"] == "planner"
    saved = goals.create_goal(title="Keep this goal")
    previous = config.stat()
    assert invoke().exit_code == 0
    assert config.stat().st_ino == previous.st_ino
    assert len(units) == 1 and sum(argv[0] == "systemd-run" for argv in commands) == 1
    assert goals.get_goal(saved["id"])["title"] == "Keep this goal"
    assert operators.list_operators(ADMIN_USER_ID) == [planner]

    conflict = invoke("--worker", "codex")
    assert "worker" in conflict.output and "--replace" in conflict.output
    monkeypatch.setenv("OPENAI_API_KEY", "codex-rotated-fixture")
    result = invoke("--workspace", tmp_path, "--worker", "codex", "--replace")
    assert result.exit_code == 0, result.output
    codex = WorkerRuntime.read(config)
    assert codex.worker == "codex" and codex.image.endswith("b" * 64)
    assert Path(codex.provider_file).read_text() == "codex-rotated-fixture"
    assert "codex-rotated-fixture" not in result.output
    assert Path(runtime.provider_file).read_text() == "kiro-private-fixture"


def test_setup_preserves_an_existing_planner_mission(host, tmp_path):
    operators = OperatorAPI(tmp_path / DATABASE_PATH)
    planner = operators.register_operator("planner", mission="Keep my existing mission")
    assert invoke("--workspace", tmp_path).exit_code == 0
    assert operators.list_operators(ADMIN_USER_ID) == [planner]
    assert (
        GoalAPI(tmp_path / DATABASE_PATH).start_run(operator_name="planner")[
            "operator_id"
        ]
        == planner["id"]
    )


def test_setup_captures_image_options_and_preserves_owner_defaults(host, tmp_path):
    commands, _, _ = host
    assert invoke("--workspace", tmp_path).exit_code == 0
    options_path = tmp_path / ".harness/worker-options.json"
    original = options_path.read_bytes()
    options = WorkAPI(tmp_path / DATABASE_PATH).get_worker_options()["options"]
    assert options.defaults == {"model": "kiro-model", "effort": "low"}
    assert options.image.endswith("a" * 64)
    probes = [
        cmd for cmd in commands if cmd[:2] == ("docker", "run") and cmd[-1] == "options"
    ]
    assert len(probes) == 1 and "--network=none" in probes[0]
    assert (
        "--replace"
        in invoke(
            "--workspace", tmp_path, "--model", "kiro-model", "--effort", "medium"
        ).output
    )
    assert options_path.read_bytes() == original
    result = invoke(
        "--workspace",
        tmp_path,
        "--model",
        "kiro-model",
        "--effort",
        "medium",
        "--replace",
    )
    assert result.exit_code == 0, result.output
    updated = options_path.read_bytes()
    assert (
        WorkAPI(tmp_path / DATABASE_PATH)
        .get_worker_options()["options"]
        .defaults["effort"]
        == "medium"
    )
    assert invoke("--workspace", tmp_path).exit_code == 0
    assert options_path.read_bytes() == updated


def test_setup_keeps_valid_preferences_when_the_worker_image_changes(
    host, tmp_path, monkeypatch
):
    result = invoke(
        "--workspace", tmp_path, "--model", "kiro-model", "--effort", "medium"
    )
    assert result.exit_code == 0, result.output
    work = WorkAPI(tmp_path / DATABASE_PATH)
    before = work.get_worker_options()["options"]
    images = {
        "kiro": "127.0.0.1:14652/harness-kiro-worker@sha256:" + "c" * 64,
        "codex": "127.0.0.1:14652/harness-codex-worker@sha256:" + "b" * 64,
    }
    monkeypatch.setattr(local_setup, "_images", lambda *_: images)
    result = invoke("--workspace", tmp_path, "--replace")
    assert result.exit_code == 0, result.output
    after = work.get_worker_options()["options"]
    assert after.image == images["kiro"] != before.image
    assert after.defaults == before.defaults
    assert invoke("--workspace", tmp_path).exit_code == 0
    assert work.get_worker_options()["options"] == after


@pytest.mark.parametrize(
    "arguments",
    [
        ["--model", "kiro-model"],
        ["--effort", "low"],
        ["--model", "unknown", "--effort", "low"],
        ["--model", "kiro-model", "--effort", "ultra"],
    ],
)
def test_setup_rejects_invalid_defaults_without_publishing(host, tmp_path, arguments):
    result = invoke("--workspace", tmp_path, *arguments)
    assert result.exit_code == 1
    assert not (tmp_path / ".harness/worker-runtime.json").exists()
    assert not (tmp_path / ".harness/worker-options.json").exists()


def test_setup_creates_planner_for_admin_in_the_selected_workspace(host, tmp_path):
    selected = tmp_path / "selected"
    selected.mkdir()
    database = selected / DATABASE_PATH
    other_owner = UserAPI(database).create_user("other-owner")
    operators = OperatorAPI(database)
    foreign_planner = operators.register_operator("planner", other_owner["id"])
    assert invoke("--workspace", selected).exit_code == 0
    [planner] = operators.list_operators(ADMIN_USER_ID)
    assert planner["name"] == "planner"
    assert planner["id"] != foreign_planner["id"]
    assert operators.get_operator(foreign_planner["id"]) == foreign_planner
    assert not (tmp_path / DATABASE_PATH).exists()


def test_setup_restores_planner_after_database_reset(host, tmp_path):
    assert invoke("--workspace", tmp_path).exit_code == 0
    runtime = (tmp_path / ".harness/worker-runtime.json").read_bytes()
    (tmp_path / DATABASE_PATH).unlink()
    assert invoke("--workspace", tmp_path).exit_code == 0
    [planner] = OperatorAPI(tmp_path / DATABASE_PATH).list_operators(ADMIN_USER_ID)
    assert planner["name"] == "planner"
    assert (tmp_path / ".harness/worker-runtime.json").read_bytes() == runtime
    assert (
        GoalAPI(tmp_path / DATABASE_PATH).start_run(operator_name="planner")[
            "operator_id"
        ]
        == planner["id"]
    )


@pytest.mark.parametrize("host", ["Docker Desktop"], indirect=True)
def test_setup_advertises_the_docker_desktop_host(host, tmp_path):
    commands, units, _ = host
    result = invoke("--workspace", tmp_path)
    assert result.exit_code == 0, result.output
    runtime = WorkerRuntime.read(tmp_path / ".harness/worker-runtime.json")
    base = runtime.mcp_url.removesuffix("/mcp")
    assert base.startswith("http://host.docker.internal:")
    port = base.rsplit(":", 1)[-1]
    service = next(args for args in commands if args[0] == "systemd-run")
    assert f"--allowed-host=host.docker.internal:{port}" in service
    assert "--allowed-host=127.0.0.1:*" in service
    assert all(
        base == argv[-2]
        for argv in commands
        if argv[:2] == ("docker", "run") and argv[-1] != "options"
    )
    assert invoke("--workspace", tmp_path).exit_code == 0
    assert len(units) == 1 and sum(args[0] == "systemd-run" for args in commands) == 1


@pytest.mark.parametrize("conflict", ["executable", "workspace"])
def test_setup_rejects_a_conflicting_service_command(host, tmp_path, conflict):
    commands, units, _ = host
    assert invoke("--workspace", tmp_path).exit_code == 0
    unit, properties = next(iter(units.items()))
    status, exec_start = properties.rsplit("\nExecStart=", 1)
    executable, argv, *metadata = json.loads(exec_start)["data"][0]
    if conflict == "executable":
        executable = argv[0] = "/usr/bin/false"
    else:
        argv.extend(["--workspace", str(tmp_path / "other")])
    units[unit] = (
        status + "\nExecStart=" + json.dumps({"data": [[executable, argv, *metadata]]})
    )
    commands.clear()

    result = invoke("--workspace", tmp_path)
    assert result.exit_code == 1
    assert "unexpected start command" in result.output
    assert all(
        args[:2] != ("docker", "run") or args[-1] == "options" for args in commands
    )
    assert all(args[0] != "systemd-run" for args in commands)
    assert ("systemctl", "--user", "stop", unit) not in commands


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        ("info", "Docker Engine"),
        ("setup", "Local Nomad"),
        ("pull", "cannot pull"),
        ("run", "Could not read"),
        ("probe", "could not verify"),
        ("bind", "free loopback port"),
    ],
)
def test_setup_failure_and_retry(host, tmp_path, failure, message):
    commands, _, fail = host
    fail.add(failure)
    result = invoke("--workspace", tmp_path)
    assert result.exit_code == 1
    assert message in result.output and "private-fixture" not in result.output
    assert "Ready to prepare" not in result.output
    assert not (tmp_path / ".harness/worker-runtime.json").exists()
    assert not (tmp_path / ".harness/credentials/kiro.key").exists()
    if (tmp_path / DATABASE_PATH).exists():
        assert OperatorAPI(tmp_path / DATABASE_PATH).list_operators() == []
    assert not any("down" in command or "stop" in command for command in commands)
    fail.clear()
    assert invoke("--workspace", tmp_path).exit_code == 0


def test_setup_conflicts_and_workspace_service_identity(host, tmp_path, monkeypatch):
    commands, units, _ = host
    first = tmp_path / "first"
    second = tmp_path / "second"
    for path in (first, second):
        path.mkdir()
    config = first / ".harness/worker-runtime.json"
    config.parent.mkdir()
    config.write_text('{"manual": true}')
    assert "--replace" in invoke("--workspace", first).output
    assert config.read_text() == '{"manual": true}'
    assert not any(Path(argv[0]).name == "cluster.sh" for argv in commands)
    assert invoke("--workspace", first, "--replace").exit_code == 0
    original = config.read_bytes()

    monkeypatch.setenv("KIRO_API_KEY", "different-key")
    result = invoke("--workspace", first)
    assert result.exit_code == 1 and "differs from the saved key" in result.output
    assert config.read_bytes() == original
    assert invoke("--workspace", second).exit_code == 0
    assert len(units) == 2
    unit = next(
        name for name, props in units.items() if f"WorkingDirectory={first}" in props
    )
    units[unit] = units[unit].replace(
        f"WorkingDirectory={first}", f"WorkingDirectory={second}"
    )
    result = invoke("--workspace", first, "--replace")
    assert (
        result.exit_code == 1
        and f"Cannot verify the workspace worker service {unit}" in result.output
    )
    assert len(units) == 2 and config.read_bytes() == original


def test_concurrent_setup_converges(host, tmp_path):
    commands, units, _ = host

    def setup():
        return local_setup.setup_workspace(
            tmp_path, "kiro", replace=False, progress=lambda _: None
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.submit(setup), pool.submit(setup)
        assert first.result() == second.result()
    assert len(units) == 1 and sum(argv[0] == "systemd-run" for argv in commands) == 1


def test_installed_setup_help_and_missing_provider(tmp_path):
    executable = Path(sysconfig.get_path("scripts")) / "operator"
    env = dict(os.environ)
    for key in local_setup.PROVIDERS.values():
        env.pop(key, None)
    for args, expected, code in (
        (["--help"], "--worker [kiro|codex]", 0),
        ([], "Set KIRO_API_KEY", 1),
        (["--worker", "codex", "--workspace", str(tmp_path)], "Set OPENAI_API_KEY", 1),
    ):
        result = subprocess.run(
            [executable, "setup", *args],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == code
        assert expected in result.stdout + result.stderr
        assert not (tmp_path / ".harness").exists()


@pytest.mark.parametrize("hostname", ["127.0.0.1", "host.docker.internal"])
def test_managed_worker_probe_preserves_authentication(tmp_path, monkeypatch, hostname):
    database = tmp_path / DATABASE_PATH
    api = WorkAPI(database)
    goal = GoalAPI(database).create_goal("Worker health and authenticated MCP")
    operator = OperatorAPI(database).register_operator("builder")
    work = api.create_work_item(goal["id"], goal["revision"], operator["id"], "Read me")
    api.create_attempt("managed-test", work["id"])
    credential_file = tmp_path / "credential"
    api.issue_attempt_credential("managed-test", credential_file)
    credential = credential_file.read_text()

    def serve(app, **_):
        with TestClient(app, base_url=f"http://{hostname}:8001") as client:
            assert client.get("/health").json() == {"invocation": INVOCATION}
            assert client.get("/mcp").status_code == 401
            response = client.post(
                "/mcp",
                headers={
                    "Authorization": f"Bearer {credential}",
                    "Accept": "application/json, text/event-stream",
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "get_work_brief", "arguments": {}},
                },
            )
            assert (
                response.json()["result"]["structuredContent"]["attempt_id"]
                == "managed-test"
            )

    monkeypatch.setattr("uvicorn.run", serve)
    serve_worker_mcp(
        api,
        invocation_id=INVOCATION,
        allowed_hosts=["127.0.0.1:*", "host.docker.internal:8001"],
    )
