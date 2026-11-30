"""Owner CLI startup selection -> shipped stdio MCP -> public launch operation."""

import asyncio
import json
from dataclasses import asdict, replace

from launch_support import (
    capture_ask_startup,
    invoke_stdio,
    owner_command,
    prepare_owner,
    stdio_session,
)

from harness_api import DATABASE_PATH, GoalAPI, PreparedLaunch, WorkAPI
from harness_mcp.startup import operator_mcp_arguments

pytest_plugins = ("test_nomad",)


def test_shipped_stdio_launch_and_live_authority(
    monkeypatch, tmp_path, cluster, worker_inputs
):
    backend, _, posts, _, state = cluster
    selection, runtime = worker_inputs
    owner = tmp_path / "owner 🌱"
    scratch, private = tmp_path / "scratch", tmp_path / "runtime"
    scratch.mkdir()
    private.mkdir()
    for name in ("credential", "provider-key"):
        (private / name).write_text("never-log-this-secret")
    attempt = "stdio-worker"
    work, goal, item, grant = prepare_owner(owner, attempt, scratch)
    work.grant_attempt(attempt, "never-log-this-secret")
    work.bind_attempt_execution(attempt, backend.address, runtime.job_id)
    preparation = PreparedLaunch(
        backend.address,
        asdict(replace(selection, attempt_id=attempt)),
        asdict(runtime),
        str(scratch),
        str(private),
    )
    config = tmp_path / "launch.json"
    config.write_text(json.dumps({attempt: asdict(preparation)}))
    goals, run, args = capture_ask_startup(monkeypatch, owner, grant["id"], config)
    result = invoke_stdio(args, attempt, authorized=True)
    assert result["launch"]["outcome"] == "confirmed"
    assert result["launch"]["originating_call"] == {"run_id": run["id"], "sequence": 1}
    assert len(posts) == 1
    audit = goals.get_run(run["id"])
    assert audit["operator_id"] == item["operator_id"]
    assert audit["launch_grant_id"] == grant["id"]
    assert audit["calls"][0]["target_attempt_id"] == attempt
    assert audit["calls"][0]["resolved_attempt_id"] == attempt
    assert audit["calls"][0]["launch"] == result
    assert audit["calls"][0]["outcome"] == "returned"
    assert "never-log-this-secret" not in json.dumps(audit)
    activity = goals.get_goal_activity(goal["id"])
    assert any(entry.get("tool") == "launch_attempt" for entry in activity["timeline"])

    async def withdraw_and_regrant():
        async with stdio_session(args) as session:
            assert "launch_attempt" in {
                tool.name for tool in (await session.list_tools()).tools
            }
            work.withdraw_launch_grant(grant["id"])
            assert "launch_attempt" not in {
                tool.name for tool in (await session.list_tools()).tools
            }
            denied = await session.call_tool("launch_attempt", {"attempt_id": attempt})
            assert denied.isError
            new_grant = work.grant_launch(attempt, item["operator_id"])
            assert "launch_attempt" not in {
                tool.name for tool in (await session.list_tools()).tools
            }
            denied = await session.call_tool("launch_attempt", {"attempt_id": attempt})
            assert denied.isError
            return new_grant

    state["reads"].clear()
    replacement = asyncio.run(withdraw_and_regrant())
    assert len(posts) == 1 and not state["reads"] and not state["deletes"]
    assert [call["outcome"] for call in goals.get_run(run["id"])["calls"]] == [
        "returned",
        "denied",
        "denied",
    ]
    replay_run = goals.start_run(launch_grant_id=replacement["id"])
    replay = invoke_stdio(
        operator_mcp_arguments(
            workspace=owner,
            run_id=replay_run["id"],
            launch_grant_id=replacement["id"],
            launch_config=config,
        ),
        attempt,
        authorized=True,
    )
    assert replay["launch"] == result["launch"] and replay["recovered"]
    assert goals.get_run(run["id"])["calls"][0]["launch"] == result
    assert len(posts) == 1
    assert (
        WorkAPI(owner / DATABASE_PATH).get_attempt_launch(attempt) == result["launch"]
    )
    assert goals.get_goal(goal["id"])["status"] == goal["status"]


def test_recorded_advisory_and_standalone_denial_have_zero_scheduler_requests(
    tmp_path, cluster, worker_inputs
):
    backend, _, posts, _, state = cluster
    _, runtime = worker_inputs
    owner, scratch = tmp_path / "owner", tmp_path / "scratch"
    scratch.mkdir()
    work, _, _, _ = prepare_owner(owner, "denied-worker", scratch)
    work.bind_attempt_execution("denied-worker", backend.address, runtime.job_id)
    goals = GoalAPI(owner / DATABASE_PATH)
    advisory = goals.start_run()
    invoke_stdio(
        operator_mcp_arguments(workspace=owner, run_id=advisory["id"]),
        "denied-worker",
        authorized=False,
    )
    saved = goals.get_run(advisory["id"])
    assert saved["mode"] == "advisory"
    assert saved["calls"][0]["outcome"] == "denied"
    assert saved["calls"][0]["target_attempt_id"] == "denied-worker"
    assert saved["calls"][0]["resolved_attempt_id"] == "denied-worker"
    invoke_stdio(
        operator_mcp_arguments(workspace=owner), "denied-worker", authorized=False
    )
    assert goals.get_run(advisory["id"]) == saved
    # Next recorded run is 2: standalone created no synthetic run.
    assert goals.start_run()["id"] == advisory["id"] + 1
    assert not posts and not state["reads"] and not state["deletes"]
    print(
        "shipped stdio: advisory denied in history; standalone rejected without run; scheduler requests=0"
    )


def test_shipped_stdio_returns_conflict_and_records_failed_admission(
    monkeypatch, tmp_path, cluster, worker_inputs
):
    backend, jobs, posts, _, state = cluster
    selection, runtime = worker_inputs
    owner = tmp_path / "owner"
    scratch, private = tmp_path / "scratch", tmp_path / "runtime"
    scratch.mkdir()
    private.mkdir()
    for name in ("credential", "provider-key"):
        (private / name).write_text("dummy-bootstrap")
    attempt = "stdio-conflict"
    work, goal, _, grant = prepare_owner(owner, attempt, scratch)
    work.grant_attempt(attempt, "dummy-bootstrap")
    work.bind_attempt_execution(attempt, backend.address, runtime.job_id)
    preparation = PreparedLaunch(
        backend.address,
        asdict(replace(selection, attempt_id=attempt)),
        asdict(runtime),
        str(scratch),
        str(private),
    )
    config = tmp_path / "launch.json"
    config.write_text(json.dumps({attempt: asdict(preparation)}))
    backend.start_worker(replace(selection, attempt_id="foreign-worker"), runtime)
    foreign_job = json.dumps(jobs, sort_keys=True)
    goals, run, args = capture_ask_startup(monkeypatch, owner, grant["id"], config)

    async def invoke():
        async with stdio_session(args) as session:
            conflict = await session.call_tool(
                "launch_attempt", {"attempt_id": attempt}
            )
            assert conflict.isError, conflict
            assert "different metadata" in " ".join(
                part.text for part in conflict.content if part.type == "text"
            )
            call = goals.get_run(run["id"])["calls"][0]
            assert call["outcome"] == "failed"
            assert call["launch"]["launch"]["originating_call"] == {
                "run_id": run["id"],
                "sequence": 1,
            }
            assert call["launch"]["launch"]["outcome"] == "unknown"
            assert len(posts) == 2
            replay = await session.call_tool("launch_attempt", {"attempt_id": attempt})
            assert not replay.isError
            assert (
                replay.structuredContent["inspection"]["availability"] == "unavailable"
            )
            assert json.dumps(jobs, sort_keys=True) == foreign_job
            jobs.clear()
            missing = await session.call_tool("launch_attempt", {"attempt_id": attempt})
            assert not missing.isError
            assert missing.structuredContent["inspection"]["availability"] == "missing"
            assert missing.structuredContent["launch"] == call["launch"]["launch"]
            assert goals.get_run(run["id"])["calls"][0] == call

    asyncio.run(invoke())
    assert [call["outcome"] for call in goals.get_run(run["id"])["calls"]] == [
        "failed",
        "returned",
        "returned",
    ]
    assert len(posts) == 2 and not state["deletes"]
    assert goals.get_goal(goal["id"])["status"] == goal["status"]


def test_call_launch_uses_named_stdio_and_trusted_startup_configuration(
    tmp_path, cluster, worker_inputs
):
    backend, _, posts, _, _ = cluster
    selection, runtime = worker_inputs
    owner, scratch, private = (
        tmp_path / "owner",
        tmp_path / "scratch",
        tmp_path / "runtime",
    )
    scratch.mkdir()
    private.mkdir()
    for name in ("credential", "provider-key"):
        (private / name).write_text("fixture-private-input")
    attempt = "call-launch"
    work, _, item, _ = prepare_owner(owner, attempt, scratch)
    work.grant_attempt(attempt, "fixture-private-input")
    work.bind_attempt_execution(attempt, backend.address, runtime.job_id)
    preparation = PreparedLaunch(
        backend.address,
        asdict(replace(selection, attempt_id=attempt)),
        asdict(runtime),
        str(scratch),
        str(private),
    )
    config = tmp_path / "launch.json"
    config.write_text(json.dumps({attempt: asdict(preparation)}))
    arguments = (
        "call",
        "--workspace",
        str(owner),
        "--operator",
        "Builder",
        "--launch-config",
        str(config),
        "launch_attempt",
        "--json",
        json.dumps({"attempt_id": attempt}),
    )
    launched = owner_command(tmp_path, *arguments)
    replayed = owner_command(tmp_path, *arguments)
    assert launched["launch"]["outcome"] == "confirmed"
    assert replayed["launch"] == launched["launch"] and replayed["recovered"]
    assert len(posts) == 1
    goals = GoalAPI(owner / DATABASE_PATH)
    for run_id in (1, 2):
        run = goals.get_run(run_id)
        assert (
            run["operator_id"] == item["operator_id"] and run["launch_grant_id"] is None
        )
        assert (
            run["outcome"] == "succeeded" and run["calls"][0]["outcome"] == "returned"
        )
    assert launched["launch"]["grant_id"] is None
    assert not (tmp_path / DATABASE_PATH).exists()
