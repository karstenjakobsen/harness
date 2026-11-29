"""Slice 24 cold acceptance through CLI setup and the shipped stdio process."""

import sqlite3
from contextlib import closing

import pytest
from launch_support import owner_command
from test_list_goals import workspace_client

from harness_api import DATABASE_PATH, OPERATOR_WRITE_TOOLS, GoalAPI
from harness_mcp.startup import operator_mcp_arguments


@pytest.fixture
def anyio_backend():
    return "asyncio"


def assert_no_grants(workspace):
    with closing(sqlite3.connect(workspace / DATABASE_PATH)) as db:
        for table in (
            "goal_definition_grants",
            "goal_assignments",
            "work_delegation_grants",
            "attempt_launch_grants",
            "work_attempt_grants",
        ):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)


@pytest.mark.anyio
async def test_register_once_write_reconnect_revoke_without_grants(tmp_path):
    operator = owner_command(tmp_path, "register", "planner")
    owner_goal = owner_command(tmp_path, "goal", "create", "--title", "Owner goal")
    args = operator_mcp_arguments(workspace=tmp_path, operator_name="planner")[3:]
    api = GoalAPI(tmp_path / DATABASE_PATH)
    async with workspace_client(tmp_path, *args) as first:
        run = api.get_run(1)
        assert run["operator_id"] == operator["id"] and run["outcome"] == "unfinished"
        tools = {t.name for t in (await first.list_tools()).tools}
        assert set(OPERATOR_WRITE_TOOLS) <= tools
        root_args = {"title": "Library membership", "retry_key": "root"}
        root_result = await first.call_tool("create_goal", root_args)
        assert not root_result.isError
        root = root_result.structuredContent
        child_args = {
            "parent_goal_id": root["goal_id"],
            "expected_parent_revision": root["revision"],
            "retry_key": "child",
            "title": "Join library",
            "success_criteria": "Active membership confirmed by owner",
        }
        child_result = await first.call_tool("create_subgoal", child_args)
        assert not child_result.isError
        child = child_result.structuredContent
        assert child["status"] == "draft"
        assert api.get_goal(child["goal_id"])["parent_goal_id"] == root["goal_id"]
        revised = await first.call_tool(
            "revise_goal",
            {
                "goal_id": owner_goal["id"],
                "expected_revision": owner_goal["revision"],
                "title": "Revised owner goal",
            },
        )
        assert not revised.isError and revised.structuredContent["revision"] == 2
        calls = api.get_run(1)["calls"]
        assert [c["committed_revision"] for c in calls] == [
            {"goal_id": root["goal_id"], "revision": 1},
            {"goal_id": child["goal_id"], "revision": 1},
            {"goal_id": owner_goal["id"], "revision": 2},
        ]
        assert api.get_run(1)["definition_grant"] is None
        assert_no_grants(tmp_path)
        print(
            f"Cold first connection: operator={operator['id']}, run=1; root={root['goal_id']}, draft child={child['goal_id']}, owner revision=2; 3 committed calls, 0 grants"
        )
        async with workspace_client(tmp_path, *args) as second:
            assert api.get_run(2)["operator_id"] == operator["id"]
            tree = await second.call_tool("get_goal_tree", {"goal_id": root["goal_id"]})
            assert not tree.isError
            assert {g["id"] for g in tree.structuredContent["goals"]} == {
                root["goal_id"],
                child["goal_id"],
            }
        assert api.get_run(2)["outcome"] == "succeeded"
        assert api.get_run(1)["outcome"] == "unfinished"
        print(
            "Cold reconnect: same operator, distinct run=2, saved tree retrieved; clean disconnect finished only run 2"
        )
        before = api.list_goals()
        owner_command(tmp_path, "unregister", operator["id"])
        assert not set(OPERATOR_WRITE_TOOLS) & {
            t.name for t in (await first.list_tools()).tools
        }
        for retry_args in (root_args, {**root_args, "retry_key": "new"}):
            denied = await first.call_tool("create_goal", retry_args)
            assert denied.isError
        replacement = owner_command(tmp_path, "register", "planner")
        assert replacement["id"] != operator["id"]
        denied = await first.call_tool("create_subgoal", child_args)
        assert denied.isError
        assert api.list_goals() == before
        old = api.get_run(1)
        assert old["operator_id"] == operator["id"]
        assert [c["outcome"] for c in old["calls"][-3:]] == ["denied"] * 3
        assert old["calls"][:3] == calls
        assert_no_grants(tmp_path)
        print(
            "Cold revocation: discovery withdrawn; valid retry, new write and old session after same-name registration denied and audited; prior state intact"
        )
    assert api.get_run(1)["outcome"] == "succeeded"
    # Re-registering the name permits a fresh connection only.
    async with workspace_client(tmp_path, *args) as fresh:
        assert api.get_run(3)["operator_id"] == replacement["id"]
        assert set(OPERATOR_WRITE_TOOLS) <= {
            t.name for t in (await fresh.list_tools()).tools
        }
    print(
        "Cold new registration: fresh run=3 bound to replacement ID; old run retained original ID"
    )


@pytest.mark.anyio
async def test_advisory_discovery_and_direct_writes_remain_denied(tmp_path):
    owner_command(tmp_path, "register", "planner")
    api = GoalAPI(tmp_path / DATABASE_PATH)
    # Workspace access alone retains its original three-read surface.
    async with workspace_client(tmp_path, "--workspace", str(tmp_path)) as plain:
        assert {t.name for t in (await plain.list_tools()).tools} == {
            "list_goals",
            "get_goal_tree",
            "get_goal_progress",
        }
        denied = await plain.call_tool(
            "create_goal", {"title": "Denied", "retry_key": "plain"}
        )
        assert denied.isError
    run = api.start_run()
    async with workspace_client(
        tmp_path, "--workspace", str(tmp_path), "--run-id", str(run["id"])
    ) as advisory:
        assert not set(OPERATOR_WRITE_TOOLS) & {
            t.name for t in (await advisory.list_tools()).tools
        }
        denied = await advisory.call_tool(
            "create_goal", {"title": "Denied", "retry_key": "advisory"}
        )
        assert denied.isError
        assert api.get_run(run["id"])["calls"][0]["outcome"] == "denied"
    assert api.get_run(run["id"])["outcome"] == "unfinished"
    assert api.list_goals() == []
    print(
        "Cold advisory: workspace-only and recorded advisory discovery/direct invocation denied; attached run lifecycle remains with caller"
    )


@pytest.mark.parametrize(
    "selector", ["missing", "duplicate", "inactive", "mixed-grant", "mixed-run"]
)
def test_named_stdio_rejects_invalid_identity_before_creating_run(tmp_path, selector):
    import subprocess
    import sys

    from harness_api import OperatorAPI, RunNotFoundError

    operator = owner_command(tmp_path, "register", "planner")
    extra = []
    name = "planner"
    if selector == "missing":
        name = "missing"
    elif selector == "duplicate":
        owner_command(tmp_path, "register", "planner")
    elif selector == "inactive":
        OperatorAPI(tmp_path / DATABASE_PATH).unregister_operator(operator["id"])
    elif selector == "mixed-grant":
        extra = ["--definition-grant", "1"]
    elif selector == "mixed-run":
        extra = ["--run-id", "1"]
    result = subprocess.run(
        [
            sys.executable,
            "-P",
            "-m",
            "harness_mcp.server",
            "--workspace",
            str(tmp_path),
            "--operator",
            name,
            *extra,
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert result.returncode == 1 and "harness_mcp:" in result.stderr
    assert "Traceback" not in result.stderr
    with pytest.raises(RunNotFoundError):
        GoalAPI(tmp_path / DATABASE_PATH).get_run(1)


@pytest.mark.anyio
async def test_named_completion_returns_operator_attribution_without_a_grant(tmp_path):
    operator = owner_command(tmp_path, "register", "reviewer")
    goal = owner_command(tmp_path, "goal", "create", "--title", "Join library")
    report = owner_command(
        tmp_path,
        "goal",
        "observe",
        goal["id"],
        "--confirmation",
        "My library membership is active",
        "--retry-key",
        "membership",
    )
    args = operator_mcp_arguments(workspace=tmp_path, operator_name="reviewer")[3:]
    api = GoalAPI(tmp_path / DATABASE_PATH)
    async with workspace_client(tmp_path, *args) as session:
        result = await session.call_tool(
            "complete_goal",
            {
                "goal_id": goal["id"],
                "expected_revision": 1,
                "evidence_ids": [report["evidence_id"]],
                "rationale": "The owner confirms active membership.",
            },
        )
        assert not result.isError
        decision = result.structuredContent
        assert decision["recorded_by_operator_id"] == operator["id"]
        assert decision["completion_grant_id"] is None
        assert decision["evidence_ids"] == [report["evidence_id"]]
        assert api.get_goal(goal["id"])["completion"] == decision
        assert api.get_goal_history(goal["id"])[0]["evidence"] == [report]
        assert api.get_run(1)["calls"][0]["committed_event_id"] == decision["event_id"]
        assert_no_grants(tmp_path)
