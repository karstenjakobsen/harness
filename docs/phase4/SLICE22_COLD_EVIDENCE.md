# Slice 22 cold MCP baseline

Base: `6b32e0e`, before production changes. Command: `uv run --locked --all-packages python /tmp/slice22_cold.py`; exit **0**. Zero AI sessions. Owner CLI seeded the assignment; public worker submission saved the bytes. Scratch was deleted and the credential revoked before starting a fresh recorded stdio process with goal ID only.

```text
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Tools: ["get_goal_activity", "get_goal_progress", "get_goal_tree", "get_run", "list_goals", "list_skills", "read_skill"]
Goal-only structured results: {"get_goal_tree": {"root_id": 1, "goals": [{"id": 1, "status": "active", "title": "Review city delivery", "revision": 1, "operator": null, "desired_outcome": null, "duration": null, "duration_days": null, "assessment_type": null, "success_criteria": null, "measurement_plan": null, "target_distinct_dates": null, "window_start": null, "parent_goal_id": null, "completion": null}]}, "get_goal_activity": {"goal_id": 1, "timeline": [{"kind": "revision", "at": "2026-11-29 09:05:03.955741", "definition": {"desired_outcome": null, "duration": null, "duration_days": null, "assessment_type": null, "success_criteria": null, "measurement_plan": null, "target_distinct_dates": null, "window_start": null, "created_at": "2026-11-29 09:05:03.955741", "revision": 1, "title": "Review city delivery"}, "committing_call": null}, {"run_id": 1, "sequence": 1, "kind": "call", "at": "2026-11-29 09:05:07.880161", "tool": "get_goal_tree", "outcome": "returned", "relationship": "requested"}]}, "get_goal_progress": {"rule": null, "result": "unavailable", "count": null, "target": null, "window_start": null, "window_end": null, "days": [], "evidence": [], "goal_id": 1, "revision": 1, "status": "active"}}
COLD GAP: goal reads expose no work-item/attempt/artifact discovery, no execution read and no saved-content read.
Seeded saved artifact remains available through Python after scratch cleanup and credential revocation; reviewer received goal ID only. AI sessions=0.

```

Reproduction source at the recorded base:

```python
import asyncio, json, shutil, sys, sysconfig, subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from harness_api import DATABASE_PATH, GoalAPI, WorkAPI
from harness_mcp.startup import operator_mcp_arguments

with TemporaryDirectory(prefix="slice22-cold-") as directory:
    root = Path(directory)

    def owner(*args):
        p = subprocess.run(
            [str(Path(sysconfig.get_path("scripts")) / "operator"), *map(str, args)],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(p.stdout)

    operator = owner("register", "Builder")
    goal = owner("goal", "create", "--title", "Review city delivery")
    item = owner(
        "work",
        "create",
        "--goal-id",
        goal["id"],
        "--revision",
        1,
        "--operator-id",
        operator["id"],
        "--brief",
        "Write cities.txt with København, Aarhus, Odense, Aalborg, Esbjerg, one per line in that order, with a final newline.",
    )
    attempt = owner("work", "prepare", item["id"], "--attempt-id", "cold-cities")
    work = WorkAPI(root / DATABASE_PATH)
    scratch = root / "scratch"
    scratch.mkdir()
    work.set_scratch(attempt["id"], scratch)
    work.grant_attempt(attempt["id"], "cold-credential")
    (scratch / "cities.txt").write_text("København\nAarhus\nOdense\nAalborg\nEsbjerg\n")
    artifact = work.submit_work_result(attempt["id"], "cold-credential", "cities.txt")
    shutil.rmtree(scratch)
    work.mark_scratch_cleaned(attempt["id"])
    work.revoke_attempt_grant(attempt["id"])
    goals = GoalAPI(root / DATABASE_PATH)
    run = goals.start_run()

    async def probe():
        params = StdioServerParameters(
            command=sys.executable,
            args=operator_mcp_arguments(workspace=root, run_id=run["id"]),
        )
        async with (
            stdio_client(params) as (reader, writer),
            ClientSession(reader, writer) as session,
        ):
            await session.initialize()
            tools = sorted(t.name for t in (await session.list_tools()).tools)
            print("Tools:", json.dumps(tools))
            results = {}
            for name in ("get_goal_tree", "get_goal_activity", "get_goal_progress"):
                result = await session.call_tool(name, {"goal_id": goal["id"]})
                assert not result.isError
                results[name] = result.structuredContent
            print(
                "Goal-only structured results:", json.dumps(results, ensure_ascii=False)
            )
            assert not any(
                name in tools
                for name in (
                    "get_goal_work",
                    "inspect_attempt_execution",
                    "read_work_artifact",
                )
            )
            assert "cities.txt" not in json.dumps(results)
            print(
                "COLD GAP: goal reads expose no work-item/attempt/artifact discovery, no execution read and no saved-content read."
            )

    asyncio.run(probe())
    assert work.read_artifact_bytes(artifact["id"]).decode().startswith("København")
    print(
        "Seeded saved artifact remains available through Python after scratch cleanup and credential revocation; reviewer received goal ID only. AI sessions=0."
    )
```
