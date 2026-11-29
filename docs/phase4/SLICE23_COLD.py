"""Slice 23 cold MCP baseline: AI-free, through shipped stdio and the owner CLI."""

import asyncio
import json
import subprocess
import sys
import sysconfig
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from harness_api import DATABASE_PATH, GoalAPI


async def main() -> None:
    with TemporaryDirectory(prefix="slice23-cold-") as directory:
        root = Path(directory)

        def owner(*args):
            p = subprocess.run(
                [
                    str(Path(sysconfig.get_path("scripts")) / "operator"),
                    *map(str, args),
                ],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            return json.loads(p.stdout)

        operator = owner("register", "planner")
        grant = owner("goal", "grant-create", operator["id"])
        api = GoalAPI(root / DATABASE_PATH)
        run = api.start_run(definition_grant_id=grant["id"])["id"]
        params = StdioServerParameters(
            command=sys.executable,
            args=[
                "-P",
                "-m",
                "harness_mcp.server",
                "--run-id",
                str(run),
                "--definition-grant",
                str(grant["id"]),
            ],
            cwd=root,
        )
        async with (
            stdio_client(params) as (reader, writer),
            ClientSession(reader, writer, timedelta(seconds=10)) as session,
        ):
            await session.initialize()
            tools = (await session.list_tools()).tools
            writes = sorted(t.name for t in tools if not t.annotations.readOnlyHint)
            print("Write tools under create_goal grant:", json.dumps(writes))
            created = await session.call_tool(
                "create_goal",
                {
                    "title": "Hello-world script",
                    "retry_key": "root",
                    "success_criteria": "python3 hello.py prints Hello, world! and exits 0",
                },
            )
            print("create_goal:", json.dumps(created.structuredContent))
            root_id = created.structuredContent["goal_id"]
            child = await session.call_tool(
                "create_subgoal",
                {
                    "parent_goal_id": root_id,
                    "expected_parent_revision": 1,
                    "retry_key": "child",
                    "title": "Write hello.py",
                    "success_criteria": "The file exists",
                },
            )
            print("create_subgoal isError:", child.isError, "-", child.content[0].text)
        for call in api.get_run(run)["calls"]:
            print(
                "call",
                call["sequence"],
                call["tool"],
                call["outcome"],
                "committed",
                call["committed_revision"],
            )
        print("Goals saved:", [g["id"] for g in api.list_goals()])


asyncio.run(main())
