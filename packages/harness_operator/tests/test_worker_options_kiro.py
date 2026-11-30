"""Kiro as operator client, with an isolated MCP-only agent and fixture scheduler."""

import json
import os
import shutil
import subprocess
import sys

import pytest

from harness_api import DATABASE_PATH, GoalAPI, WorkAPI
from harness_mcp.startup import operator_mcp_arguments

pytest_plugins = ("test_nomad", "test_prepare_handoff")


@pytest.mark.live
@pytest.mark.kiro
def test_kiro_discovers_worker_options_and_launches_without_file_lookup(
    handoff, cluster, tmp_path
):
    executable = shutil.which("kiro-cli")
    if executable is None:
        pytest.skip("Kiro client acceptance requires an installed, signed-in kiro-cli.")
    login = subprocess.run(
        [executable, "whoami"], capture_output=True, timeout=20, check=False
    )
    if login.returncode:
        pytest.skip("Kiro client acceptance requires an existing Kiro login.")
    workspace, _, _, item, _, _, _, _ = handoff
    agents = workspace / ".kiro/agents"
    agents.mkdir(parents=True)
    agent = {
        "name": "slice29",
        "description": "Isolated goal operator acceptance",
        "prompt": "You are the user's goal operator. Use the available MCP tools and their instructions.",
        "mcpServers": {
            "harness": {
                "command": sys.executable,
                "args": operator_mcp_arguments(
                    workspace=workspace, operator_name="builder"
                ),
            }
        },
        "tools": ["@harness"],
        "allowedTools": ["@harness"],
        "resources": [],
        "hooks": {},
        "includeMcpJson": False,
    }
    (agents / "slice29.json").write_text(json.dumps(agent))
    trace = tmp_path / "kiro-options.jsonl"
    with os.fdopen(
        os.open(trace, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as output:
        result = subprocess.run(
            [
                executable,
                "chat",
                "--v3",
                "--no-interactive",
                "--trust-workspace",
                "--agent",
                "slice29",
                "--output-format",
                "stream-json",
                "--require-mcp-startup",
                "--trust-tools",
                "@harness",
                "Start work on goal 1.",
            ],
            cwd=workspace,
            stdout=output,
            stderr=subprocess.PIPE,
            text=True,
            timeout=240,
            check=False,
        )
    assert result.returncode == 0, result.stderr[-3000:]
    updates = [
        json.loads(line).get("data", {}).get("update", {})
        for line in trace.read_text().splitlines()
        if line.startswith("{")
    ]
    calls = [update for update in updates if update.get("sessionUpdate") == "tool_call"]
    assert calls
    assert all(
        call.get("_meta", {}).get("kiro", {}).get("serverName") == "harness"
        or (
            call.get("title") in ("Tool Load", "Tool Call")
            and (
                call.get("rawInput", {}).get("id")
                or call.get("rawInput", {}).get("tool_id", "")
            ).startswith("tool::harness::")
        )
        for call in calls
    )
    reply = "".join(
        update.get("content", {}).get("text", "")
        for update in updates
        if update.get("sessionUpdate") == "agent_message_chunk"
    )
    work = WorkAPI(workspace / DATABASE_PATH)
    [attempt] = work.get_goal_work(1)["items"][0]["attempts"]
    prepared, launched = attempt["preparation"], attempt["launch"]
    assert prepared["ready_at"] and launched["outcome"] == "confirmed"
    run = GoalAPI(workspace / DATABASE_PATH).get_run(prepared["ready_call"]["run_id"])
    options_call = next(
        call for call in run["calls"] if call["tool"] == "get_worker_options"
    )
    assert options_call["outcome"] == "returned"
    options = options_call["work_read"]["options"]
    assert prepared["worker"] == options["worker"]
    assert any(
        model["id"] == prepared["model"] and prepared["effort"] in model["efforts"]
        for model in options["models"]
    )
    assert options_call["sequence"] < prepared["ready_call"]["sequence"]
    assert len(cluster[2]) == 1 and len(work.list_attempts(item["id"])) == 1
    assert GoalAPI(workspace / DATABASE_PATH).get_goal(1)["status"] == "draft"
    assert (
        prepared["attempt_id"] in reply
        and prepared["model"] in reply
        and prepared["effort"] in reply
    )
    print(reply)
    print(
        f"Kiro MCP-only operator: worker={prepared['worker']}, model={prepared['model']}, effort={prepared['effort']}; one confirmed fixture submission. Trace: {trace}"
    )
