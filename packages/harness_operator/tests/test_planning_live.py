"""Slice 23 live acceptance: one planning session, then one fresh advisory read."""

import json
import re
import sqlite3
import subprocess
import sysconfig
from contextlib import closing
from pathlib import Path

import pytest

from harness_api import DATABASE_PATH, GoalAPI, WorkAPI

REQUEST = (
    "I want a small Python hello-world script. Create and save a goal for it, "
    "include how we'll know it works: running `python3 hello.py` prints "
    "`Hello, world!` and exits with code 0. Tell me its ID."
)


def operator_cli(workspace):
    operator = Path(sysconfig.get_path("scripts")) / "operator"

    def invoke(*args):
        result = subprocess.run(
            [operator, *map(str, args)],
            cwd=workspace,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout

    return invoke


def tool_results(trace, tool):
    results = []
    for line in trace.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        item = event.get("item", {})
        if (
            event.get("type") == "item.completed"
            and item.get("type") == "mcp_tool_call"
            and item.get("server") == "harness_mcp"
            and item.get("tool") == tool
            and item.get("status") == "completed"
            and not item.get("error")
        ):
            result = item.get("result") or {}
            if result.get("isError") or result.get("is_error"):
                continue
            record = result.get("structuredContent") or result.get("structured_content")
            if record is None:
                record = json.loads(result["content"][0]["text"])
            results.append((item.get("arguments", {}), record))
    return results


def assert_hello_world_definition(goal):
    text = " ".join(
        str(goal[field] or "") for field in ("desired_outcome", "success_criteria")
    ).casefold()
    assert "hello.py" in text, goal
    assert "hello, world!" in text, goal
    assert re.search(r"\b(?:exit|exits|exited)\b.*\b0\b|code\s*0|status\s*0", text), (
        goal
    )


@pytest.mark.live
def test_named_ask_saves_a_worker_brief_without_preparing_an_attempt(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    run = operator_cli(workspace)
    planner = json.loads(run("register", "planner"))
    goal = json.loads(
        run(
            "call",
            "--operator",
            "planner",
            "create_goal",
            "--json",
            json.dumps({"title": "Write a Danish cities report", "retry_key": "goal"}),
        )
    )
    trace = tmp_path / "delegate.jsonl"
    reply = run(
        "ask",
        "--operator",
        "planner",
        "--trace-file",
        trace,
        f"For goal {goal['goal_id']}, delegate a brief for a worker to write report.txt "
        "listing Copenhagen and Aarhus, one per line. Use empty workspace input. "
        "Save the assignment and tell me its ID.",
    )
    work = WorkAPI(workspace / DATABASE_PATH)
    [item] = work.list_work_items(goal["goal_id"])
    assert item["operator_id"] == planner["id"] and item["goal_revision"] == 1
    assert (
        item["delegation_grant_id"] is item["source_path"] is item["base_sha"] is None
    )
    assert "report.txt" in item["brief"] and "Aarhus" in item["brief"]
    assert [result for _, result in tool_results(trace, "delegate_work")] == [item]
    assert re.search(rf"\b{item['id']}\b", reply), reply
    assert work.list_attempts(item["id"]) == []
    api = GoalAPI(workspace / DATABASE_PATH)
    assert api.get_goal(goal["goal_id"])["status"] == "draft"
    call = next(
        c
        for c in api.get_run(item["committing_call"]["run_id"])["calls"]
        if c["sequence"] == item["committing_call"]["sequence"]
    )
    assert (
        call["outcome"] == "returned" and call["committed_work_item_id"] == item["id"]
    )
    print(
        f"Live named delegation: item={item['id']}, call={item['committing_call']}; zero attempts.\n{reply}"
    )


@pytest.mark.live
def test_one_planning_conversation_saves_a_tree_a_fresh_session_retrieves(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    run = operator_cli(workspace)
    operator = json.loads(run("register", "planner"))
    api = GoalAPI(workspace / DATABASE_PATH)
    assert api.list_goals() == []

    plan_trace = tmp_path / "plan.jsonl"
    reply = run(
        "ask",
        "--operator",
        "planner",
        "--trace-file",
        plan_trace,
        REQUEST,
    )

    (plan_run,) = [api.get_run(1)]
    assert plan_run["definition_grant"] is None
    assert plan_run["operator_id"] == operator["id"]
    assert plan_run["outcome"] == "succeeded"
    commits = [c for c in plan_run["calls"] if c["committed_revision"]]
    roots = [c for c in commits if c["tool"] == "create_goal"]
    children = [c for c in commits if c["tool"] == "create_subgoal"]
    assert len(roots) == 1, plan_run["calls"]
    assert len(commits) == len(roots) + len(children)
    root_id = roots[0]["committed_revision"]["goal_id"]
    root = api.get_goal(root_id)
    assert root["parent_goal_id"] is None and root["revision"] == 1
    assert_hello_world_definition(root)
    assert [r for _, r in tool_results(plan_trace, "create_goal")] == [
        {"goal_id": root_id, "revision": 1, "status": root["status"]}
    ]
    tree = {g["id"]: g for g in api.get_goal_tree(root_id)["goals"]}
    assert tree.keys() == {root_id} | {
        c["committed_revision"]["goal_id"] for c in children
    }
    for call in children:
        child = tree[call["committed_revision"]["goal_id"]]
        assert child["status"] == "draft" and child["revision"] == 1
        assert child["parent_goal_id"] in tree
        assert (call["target_goal_id"], call["target_revision"]) == (
            child["parent_goal_id"],
            tree[child["parent_goal_id"]]["revision"],
        )
    assert {g["id"] for g in api.list_goals()} == tree.keys()
    assert re.search(rf"\b{root_id}\b", reply), reply

    advisory_trace = tmp_path / "advisory.jsonl"
    answer = run(
        "ask",
        "--trace-file",
        advisory_trace,
        f"Show me the saved plan for goal ID {root_id}, including any subgoals.",
    )
    fresh = api.get_run(2)
    assert fresh["mode"] == "advisory" and fresh["definition_grant"] is None
    assert not any(c["committed_revision"] for c in fresh["calls"])
    reads = [
        record
        for args, record in tool_results(advisory_trace, "get_goal_tree")
        if args.get("goal_id") == root_id
    ]
    assert reads, "The advisory session did not read the tree with get_goal_tree."
    read = {g["id"]: g for g in reads[-1]["goals"]}
    assert {i: (g["parent_goal_id"], g["revision"]) for i, g in read.items()} == {
        i: (g["parent_goal_id"], g["revision"]) for i, g in tree.items()
    }
    assert re.search(rf"\b{root_id}\b", answer), answer

    with closing(sqlite3.connect(workspace / DATABASE_PATH)) as db:
        for table in ("work_items", "work_attempts", "attempt_launches"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)
        assert db.execute(
            "SELECT count(*) FROM goal_events WHERE kind = 'completion'"
        ).fetchone() == (0,)
        assert db.execute("SELECT count(*) FROM operator_runs").fetchone() == (2,)

    print(f"\nPlanning reply\n{reply.strip()}\n\nAdvisory reply\n{answer.strip()}")
    print(
        f"Named operator {operator['id']}, run 1 → "
        f"root {root_id}, {len(children)} draft child(ren); run 2 advisory read."
    )
    for goal_id, goal in tree.items():
        print(
            f"  goal {goal_id} parent={goal['parent_goal_id']} rev={goal['revision']} "
            f"{goal['status']}: {goal['title']} | {goal['success_criteria']}"
        )
