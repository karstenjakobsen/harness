"""MCP exposes the model's goal graph to recorded sessions and audits each read."""

import sys
from contextlib import asynccontextmanager
from datetime import timedelta

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from harness_api import DATABASE_PATH, GoalAPI, OperatorAPI, WorkAPI


@pytest.fixture
def anyio_backend():
    return "asyncio"


@asynccontextmanager
async def workspace_client(path, *args):
    server = StdioServerParameters(
        command=sys.executable, args=["-P", "-m", "harness_mcp.server", *args], cwd=path
    )
    async with (
        stdio_client(server) as (reader, writer),
        ClientSession(reader, writer, timedelta(seconds=10)) as session,
    ):
        await session.initialize()
        yield session


@pytest.mark.anyio
async def test_recorded_sessions_read_the_model_graph_and_save_node_ids(tmp_path):
    api = GoalAPI(tmp_path / DATABASE_PATH)
    work = WorkAPI(tmp_path / DATABASE_PATH)
    operator = OperatorAPI(tmp_path / DATABASE_PATH).register_operator("Builder")
    root = api.create_goal("Root", status="active", duration="one_time")
    child = api.create_goal(
        "Child", parent_goal_id=root["id"], status="active", duration="one_time"
    )
    work.create_work_item(child["id"], 1, operator["id"], "Write a file.")

    async with workspace_client(tmp_path) as unrecorded:
        listed = {tool.name for tool in (await unrecorded.list_tools()).tools}
        assert "get_goal_graph" not in listed
        assert (
            await unrecorded.call_tool("get_goal_graph", {"goal_id": root["id"]})
        ).isError

    grant = api.grant_completion(child["id"], operator["id"])
    for args in ((), ("--completion-grant", str(grant["id"]))):
        expected = work.get_goal_graph(root["id"])
        run = api.start_run(grant["id"] if args else None)
        async with workspace_client(tmp_path, *args, "--run-id", str(run["id"])) as s:
            tools = {tool.name: tool for tool in (await s.list_tools()).tools}
            tool = tools["get_goal_graph"]
            assert tool.annotations.readOnlyHint
            assert set(tool.inputSchema["properties"]) == {"goal_id"}
            assert tool.inputSchema["additionalProperties"] is False
            result = await s.call_tool("get_goal_graph", {"goal_id": root["id"]})
            assert not result.isError
            # The session's own call is excluded, so the result equals the prior state.
            assert result.structuredContent == expected
            assert (await s.call_tool("get_goal_graph", {"goal_id": 9999})).isError
            extra = await s.call_tool(
                "get_goal_graph", {"goal_id": root["id"], "depth": 5}
            )
            assert extra.isError
        returned, missing, *_ = api.get_run(run["id"])["calls"]
        assert (
            returned["tool"] == "get_goal_graph" and returned["outcome"] == "returned"
        )
        assert returned["target_goal_id"] == root["id"]
        assert returned["returned_history"] == {
            "goal_id": root["id"],
            "node_ids": [node["id"] for node in expected["nodes"]],
        }
        assert missing["outcome"] == "denied" and missing["returned_history"] is None
    later = work.get_goal_graph(root["id"])
    assert f"call:{run['id']}:1" in {node["id"] for node in later["nodes"]}
    assert f"grant:completion:{grant['id']}" in {node["id"] for node in later["nodes"]}
