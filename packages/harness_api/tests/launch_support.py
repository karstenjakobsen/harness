"""Acceptance-only owner setup and shipped stdio consumer; never imported by production."""

import asyncio
import json
import os
import subprocess
import sys
import sysconfig
import tomllib
from contextlib import asynccontextmanager
from datetime import timedelta
from itertools import pairwise
from pathlib import Path

from click.testing import CliRunner
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from harness_api import DATABASE_PATH, GoalAPI, WorkAPI
from harness_mcp.startup import operator_mcp_arguments
from harness_operator import cli


def owner_command(workspace, *args):
    result = subprocess.run(
        [str(Path(sysconfig.get_path("scripts")) / "operator"), *map(str, args)],
        cwd=workspace,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def prepare_owner(workspace, attempt_id, scratch):
    workspace.mkdir(exist_ok=True)
    operator = owner_command(workspace, "register", "Builder")
    goal = owner_command(
        workspace, "goal", "create", "--title", "Produce a file for review"
    )
    item = owner_command(
        workspace,
        "work",
        "create",
        "--goal-id",
        goal["id"],
        "--revision",
        goal["revision"],
        "--operator-id",
        operator["id"],
        "--brief",
        "Write a file and leave it for review.",
    )
    owner_command(workspace, "work", "prepare", item["id"], "--attempt-id", attempt_id)
    work = WorkAPI(workspace / DATABASE_PATH)
    work.set_scratch(attempt_id, scratch)
    grant = owner_command(
        workspace, "work", "grant-launch", attempt_id, "--operator-id", operator["id"]
    )
    return work, goal, item, grant


def capture_ask_startup(monkeypatch, workspace, grant_id, config):
    """Capture Codex's configured stdio args without starting an AI session."""
    captured = {}

    def capture(command, **options):
        assert command[0] == "codex"
        parsed = tomllib.loads(
            "\n".join(value for flag, value in pairwise(command) if flag == "-c")
        )
        captured.update(parsed["mcp_servers"]["harness_mcp"])
        return subprocess.CompletedProcess(command, 0)

    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "run", capture)
        result = CliRunner().invoke(
            cli,
            [
                "ask",
                "--workspace",
                str(workspace),
                "--launch-grant",
                str(grant_id),
                "--launch-config",
                str(config),
                "Launch when ready.",
            ],
        )
        assert result.exit_code == 0, result.output + repr(result.exception)
    goals = GoalAPI(workspace / DATABASE_PATH)
    # ask has finished the captured session; acceptance starts a fresh recorded
    # run with exactly the same grant and shared startup construction.
    prior = goals.get_run(1)
    assert prior["launch_grant_id"] == grant_id
    expected = operator_mcp_arguments(
        workspace=workspace, run_id=1, launch_grant_id=grant_id, launch_config=config
    )
    assert captured["args"] == expected
    run = goals.start_run(launch_grant_id=grant_id)
    args = operator_mcp_arguments(
        workspace=workspace,
        run_id=run["id"],
        launch_grant_id=grant_id,
        launch_config=config,
    )
    return goals, run, args


@asynccontextmanager
async def stdio_session(args):
    params = StdioServerParameters(
        command=sys.executable,
        args=args,
        env={**os.environ, "PATH": "", "CODEX_HOME": "/nonexistent/launch-no-ai"},
    )
    async with (
        stdio_client(params) as (reader, writer),
        ClientSession(reader, writer, timedelta(seconds=20)) as session,
    ):
        await session.initialize()
        yield session


def invoke_stdio(args, attempt_id, *, authorized):
    async def invoke():
        async with stdio_session(args) as session:
            tools = {tool.name: tool for tool in (await session.list_tools()).tools}
            assert ("launch_attempt" in tools) is authorized
            if authorized:
                schema = tools["launch_attempt"].inputSchema
                assert set(schema["properties"]) == {"attempt_id"}
                assert schema["additionalProperties"] is False
            result = await session.call_tool(
                "launch_attempt", {"attempt_id": attempt_id}
            )
            assert result.isError is not authorized, result
            return result.structuredContent

    return asyncio.run(invoke())
