"""Acceptance-only owner setup and shipped stdio consumer; never imported by production."""

import asyncio
import os
import sys
from contextlib import asynccontextmanager
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from harness_api import DATABASE_PATH, GoalAPI, OperatorAPI, WorkAPI
from harness_mcp.startup import operator_mcp_arguments


def prepare_owner(workspace, attempt_id, scratch):
    workspace.mkdir(exist_ok=True)
    operator = OperatorAPI(workspace / DATABASE_PATH).register_operator("Builder")
    goal = GoalAPI(workspace / DATABASE_PATH).create_goal("Produce a file for review")
    work = WorkAPI(workspace / DATABASE_PATH)
    item = work.create_work_item(
        goal["id"],
        goal["revision"],
        operator["id"],
        "Write a file and leave it for review.",
    )
    work.create_attempt(attempt_id, item["id"])
    work.set_scratch(attempt_id, scratch)
    grant = work.grant_launch(attempt_id, operator["id"])
    return work, goal, item, grant


def scoped_launch_session(workspace, grant_id, config):
    goals = GoalAPI(workspace / DATABASE_PATH)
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
        env={"PATH": os.defpath},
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


def call_named(
    workspace, tool, arguments, *, operator="Builder", launch_config=None, succeeds=True
):
    async def invoke():
        args = operator_mcp_arguments(
            workspace=workspace, operator_name=operator, launch_config=launch_config
        )
        async with stdio_session(args) as session:
            result = await session.call_tool(tool, arguments)
            assert result.isError is not succeeds, result
            if succeeds:
                return result.structuredContent
            return " ".join(part.text for part in result.content if part.type == "text")

    return asyncio.run(invoke())
