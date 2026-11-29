"""Exercise public owner setup and the standalone worker HTTP endpoint."""

import asyncio
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time

import httpx
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from harness_api import DATABASE_PATH, GoalAPI, OperatorAPI, WorkAPI, read_skill_catalog


@pytest.fixture
def owner(tmp_path):
    workspace = tmp_path / "owner"
    workspace.mkdir()
    binaries = tmp_path / "bin"
    binaries.mkdir()
    # Skill import uses Git. Execution tools and scheduler clients are unavailable.
    (binaries / "git").symlink_to(shutil.which("git"))
    environment = {
        **os.environ,
        "PATH": str(binaries),
        "CODEX_HOME": str(tmp_path / "no-login"),
        "DOCKER_HOST": "unix:///unavailable/docker.sock",
        "HARNESS_NOMAD_ADDR": "http://127.0.0.1:1",
    }
    goals = GoalAPI(workspace / DATABASE_PATH)
    goals.skills.import_catalog(read_skill_catalog())
    operator = OperatorAPI(workspace / DATABASE_PATH).register_operator("Builder")
    goal = goals.create_goal("Prepare a real file")
    work = WorkAPI(workspace / DATABASE_PATH)
    item = work.create_work_item(
        goal["id"],
        goal["revision"],
        operator["id"],
        "Write a real result.txt.",
        skills=[{"id": "worker-handoff", "revision": 1}],
    )
    return workspace, environment, work, goals, goal, item


def test_model_handoff_over_real_http_survives_cleanup_and_revocation(owner, tmp_path):
    workspace, environment, work, goals, goal, item = owner
    attempt_id = "manual-mcp"
    work.create_attempt(attempt_id, item["id"])
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    credential_file = tmp_path / "credential"

    work.set_scratch(attempt_id, scratch)
    grant = work.issue_attempt_credential(attempt_id, credential_file)
    credential = credential_file.read_text()
    assert credential_file.stat().st_mode & 0o777 == 0o600
    assert grant["attempt_id"] == attempt_id
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    endpoint = f"http://127.0.0.1:{port}/mcp"
    log = tmp_path / "server.log"
    with log.open("w") as stream:
        server = subprocess.Popen(
            [
                sys.executable,
                "-P",
                "-m",
                "harness_mcp.worker",
                "--workspace",
                str(workspace),
                "--port",
                str(port),
            ],
            cwd=tmp_path,
            env=environment,
            stdout=stream,
            stderr=stream,
        )
        try:
            deadline = time.monotonic() + 15
            with httpx.Client(timeout=0.5, trust_env=False) as probe:
                while True:
                    assert server.poll() is None, log.read_text()
                    try:
                        if probe.get(endpoint).status_code == 401:
                            break
                    except httpx.TransportError:
                        pass
                    assert time.monotonic() < deadline, log.read_text()
                    time.sleep(0.05)

            content = "København\nAarhus\nOdense\nAalborg\nEsbjerg\n".encode()

            async def handoff():
                async with (
                    httpx.AsyncClient(
                        headers={"Authorization": f"Bearer {credential}"},
                        trust_env=False,
                    ) as http,
                    streamable_http_client(endpoint, http_client=http) as (
                        reader,
                        writer,
                        _,
                    ),
                    ClientSession(reader, writer) as session,
                ):
                    await session.initialize()
                    assert {
                        tool.name for tool in (await session.list_tools()).tools
                    } == {
                        "get_work_brief",
                        "list_skills",
                        "read_skill",
                        "submit_work_result",
                    }
                    brief = await session.call_tool("get_work_brief", {})
                    assert not brief.isError
                    assert brief.structuredContent["attempt_id"] == attempt_id
                    assert brief.structuredContent["work_item"] == item
                    assert (
                        brief.structuredContent["goal"]["revision"] == goal["revision"]
                    )
                    assert not (await session.call_tool("list_skills", {})).isError
                    assert not (
                        await session.call_tool(
                            "read_skill", {"id": "worker-handoff", "revision": 1}
                        )
                    ).isError
                    (scratch / "result.txt").write_bytes(content)
                    saved = await session.call_tool(
                        "submit_work_result", {"relative_path": "result.txt"}
                    )
                    assert not saved.isError
                    artifact = saved.structuredContent
                    shutil.rmtree(scratch)
                    retry = await session.call_tool(
                        "submit_work_result", {"relative_path": "result.txt"}
                    )
                    assert retry.structuredContent == artifact
                    output = tmp_path / "recovered.txt"
                    output.write_bytes(work.read_artifact_bytes(artifact["id"]))
                    assert output.read_bytes() == content
                    work.revoke_attempt_grant(attempt_id)
                    # A fresh grant never restores authority to the old credential.
                    work.issue_attempt_credential(attempt_id, tmp_path / "replacement")
                    denied = await http.post(
                        endpoint,
                        headers={"Accept": "application/json, text/event-stream"},
                        json={
                            "jsonrpc": "2.0",
                            "id": 99,
                            "method": "tools/call",
                            "params": {"name": "get_work_brief", "arguments": {}},
                        },
                    )
                    assert denied.status_code == 401
                    work.revoke_attempt_grant(attempt_id)
                return artifact

            artifact = asyncio.run(handoff())
            record = work.get_attempt_details(attempt_id)
            assert record["artifact"] == artifact
            assert artifact["operator_id"] == item["operator_id"]
            assert artifact["grant_id"] == grant["id"]
            assert artifact["goal_revision"] == goal["revision"]
            assert all(
                record["attempt"][field] is None
                for field in ("container_id", "launched_at", "exit_code", "exited_at")
            )
            assert [call["tool"] for call in record["calls"]] == [
                "tools/list",
                "get_work_brief",
                "list_skills",
                "read_skill",
                "submit_work_result",
                "submit_work_result",
                "authenticate_worker",
            ]
            assert record["calls"][-1]["outcome"] == "denied"
            assert credential not in json.dumps(record)
            after = goals.get_goal(goal["id"])
            assert (
                after["status"] == goal["status"]
                and after["revision"] == goal["revision"]
            )
            recovered = tmp_path / "after-revoke.txt"
            recovered.write_bytes(work.read_artifact_bytes(artifact["id"]))
            assert recovered.read_bytes() == content
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
                pytest.fail("Worker MCP failed to stop within ten seconds")
    assert server.returncode in (0, -signal.SIGTERM), log.read_text()
    assert "Application shutdown complete" in log.read_text()
    assert credential not in log.read_text()
    assert not (tmp_path / ".harness").exists()
