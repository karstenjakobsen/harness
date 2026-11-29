"""Installed CLI acceptance with no model executable or scheduler available."""

import asyncio
import json
import os
import shutil
import sqlite3
import subprocess
import sysconfig
from contextlib import closing
from pathlib import Path

import pytest
from launch_support import stdio_session

from harness_api import DATABASE_PATH, GoalAPI, OperatorAPI, RunNotFoundError
from harness_mcp.startup import operator_mcp_arguments


@pytest.fixture
def cold_cli(tmp_path):
    workspace = tmp_path / "selected workspace 🌱"
    workspace.mkdir()
    binaries = tmp_path / "bin"
    binaries.mkdir()
    (binaries / "git").symlink_to(shutil.which("git"))
    environment = {
        **os.environ,
        "PATH": str(binaries),
        "CODEX_HOME": str(tmp_path / "no-login"),
        "HARNESS_NOMAD_ADDR": "http://127.0.0.1:1",
    }
    executable = str(Path(sysconfig.get_path("scripts")) / "operator")

    def invoke(*args, success=True):
        result = subprocess.run(
            [executable, *args],
            cwd=tmp_path,
            env=environment,
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
        assert (result.returncode == 0) == success, result.stderr
        if success:
            return json.loads(result.stdout)
        assert not result.stdout
        assert result.stderr and "Traceback" not in result.stderr
        return result

    return workspace, invoke, executable, environment


def test_fresh_cli_inventory_registration_and_mcp_round_trip(cold_cli, tmp_path):
    workspace, invoke, executable, environment = cold_cli
    help_result = subprocess.run(
        [executable, "--help"],
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
    commands = [
        line.split()[0]
        for line in help_result.stdout.split("Commands:")[1].splitlines()
        if line.strip()
    ]
    assert set(commands) == {"register", "ask", "call"} and len(commands) == 3
    options = ["--workspace", str(workspace)]
    operator = invoke("register", "planner", *options)
    assert invoke("register", "planner", *options) == operator
    assert operator["owner_user_id"] == 1
    assert OperatorAPI(workspace / DATABASE_PATH).list_operators() == [operator]
    invoke("register", success=False)
    for retired in ("user", "get", "list", "unregister", "goal", "run", "work", "api"):
        invoke(retired, success=False)
    selection = [*options, "--operator", "planner"]
    discovered = invoke("call", *selection, "--list")

    async def discover():
        async with stdio_session(
            operator_mcp_arguments(workspace=workspace, operator_name="planner"),
            env=environment,
        ) as session:
            return (await session.list_tools()).model_dump(
                mode="json", by_alias=True, exclude_none=True
            )

    assert discovered == asyncio.run(discover())
    assert all("name" in tool and "inputSchema" in tool for tool in discovered["tools"])
    arguments = json.dumps(
        {"title": "A small Python hello-world script", "retry_key": "hello"}
    )
    saved = invoke("call", *selection, "create_goal", "--json", arguments)
    assert saved == {"goal_id": saved["goal_id"], "revision": 1, "status": "draft"}
    tree = invoke(
        "call",
        *selection,
        "get_goal_tree",
        "--json",
        json.dumps({"goal_id": saved["goal_id"]}),
    )
    assert tree["goals"][0]["id"] == saved["goal_id"]
    assert invoke("call", *selection, "create_goal", "--json", arguments) == saved
    goals = GoalAPI(workspace / DATABASE_PATH)
    activity = goals.get_goal_activity(saved["goal_id"])
    revision = next(
        entry for entry in activity["timeline"] if entry["kind"] == "revision"
    )
    commit = revision["committing_call"]
    run = goals.get_run(commit["run_id"])
    assert run["operator_id"] == operator["id"] and run["outcome"] == "succeeded"
    call = next(c for c in run["calls"] if c["sequence"] == commit["sequence"])
    assert call["tool"] == "create_goal" and call["outcome"] == "returned"
    assert call["committed_revision"] == {"goal_id": saved["goal_id"], "revision": 1}
    assert (
        invoke("call", *selection, "list_goals")["goals"][0]["id"] == saved["goal_id"]
    )
    assert len(goals.list_goals()) == 1
    with closing(sqlite3.connect(workspace / DATABASE_PATH)) as db:
        assert db.execute(
            "SELECT count(*) FROM operator_runs WHERE outcome != 'succeeded'"
        ).fetchone() == (0,)
        for table in ("work_items", "work_attempts", "attempt_launches"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)
    assert not (tmp_path / DATABASE_PATH).exists()
    print(
        f"Cold installed CLI: exactly register/ask/call; repeat registration ID={operator['id']}; discovery parity; goal={saved['goal_id']} created, read and replayed across processes; committing run={commit['run_id']}; zero AI sessions/jobs."
    )


@pytest.mark.parametrize(
    "arguments",
    [
        ["create_goal", "--json", "{"],
        ["create_goal", "--json", "[]"],
        ["create_goal", "--json", "null"],
        ["unknown_tool"],
        ["create_goal"],
        ["create_goal", "--json", '{"title":"x","retry_key":"x","unexpected":true}'],
        ["--list", "create_goal"],
        ["--list", "--json", "{}"],
        [],
    ],
)
def test_call_errors_are_nonzero_and_create_no_goals(cold_cli, arguments):
    workspace, invoke, _, _ = cold_cli
    invoke("register", "planner", "--workspace", str(workspace))
    result = invoke(
        "call",
        "--workspace",
        str(workspace),
        "--operator",
        "planner",
        *arguments,
        success=False,
    )
    assert result.stderr
    assert GoalAPI(workspace / DATABASE_PATH).list_goals() == []


def test_call_rejects_missing_inactive_identity_and_startup_failure(cold_cli):
    workspace, invoke, _, _ = cold_cli
    operator = invoke("register", "planner", "--workspace", str(workspace))
    for name in ("missing", "planner"):
        if name == "planner":
            OperatorAPI(workspace / DATABASE_PATH).unregister_operator(operator["id"])
        invoke(
            "call",
            "--workspace",
            str(workspace),
            "--operator",
            name,
            "--list",
            success=False,
        )
    with pytest.raises(RunNotFoundError):
        GoalAPI(workspace / DATABASE_PATH).get_run(1)
    # Isolate invalid configuration from identity failure: this name is active.
    invoke("register", "launch-planner", "--workspace", str(workspace))
    config = workspace / "invalid.json"
    config.write_text("{")
    failure = invoke(
        "call",
        "--workspace",
        str(workspace),
        "--operator",
        "launch-planner",
        "--launch-config",
        str(config),
        "--list",
        success=False,
    )
    assert "configuration" in failure.stderr.lower()
    api = GoalAPI(workspace / DATABASE_PATH)
    assert api.list_goals() == []
    with pytest.raises(RunNotFoundError):
        api.get_run(1)


def test_default_workspace_and_retired_owner_and_grant_options(cold_cli, tmp_path):
    _, invoke, _, _ = cold_cli
    operator = invoke("register", "planner")
    assert OperatorAPI(tmp_path / DATABASE_PATH).list_operators() == [operator]
    assert invoke("call", "--operator", "planner", "list_goals") == {"goals": []}
    invoke("register", "other", "--user", "1", success=False)
    for flag in ("--completion-grant", "--definition-grant", "--launch-grant"):
        invoke("ask", flag, "1", "Review", success=False)


def test_tool_failure_is_audited_under_the_named_registration(cold_cli):
    workspace, invoke, _, _ = cold_cli
    operator = invoke("register", "planner", "--workspace", str(workspace))
    result = invoke(
        "call",
        "--operator",
        "planner",
        "--workspace",
        str(workspace),
        "create_goal",
        "--json",
        '{"title":"Denied extra field","retry_key":"denied","unexpected":true}',
        success=False,
    )
    assert "Unexpected create_goal fields: unexpected" in result.stderr
    api = GoalAPI(workspace / DATABASE_PATH)
    run = api.get_run(1)
    assert run["operator_id"] == operator["id"] and run["outcome"] == "succeeded"
    (call,) = run["calls"]
    assert call["tool"] == "create_goal" and call["outcome"] == "denied"
    assert call["committed_revision"] is None and api.list_goals() == []
