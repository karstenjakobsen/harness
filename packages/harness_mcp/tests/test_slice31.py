"""Goal 1 replay: the shipped stdio server returns one graph of everything linked to a goal."""

import asyncio
import copy
import json

from launch_support import call_named, stdio_session

from harness_api import DATABASE_PATH, GoalAPI, OperatorAPI, WorkAPI, read_skill_catalog
from harness_mcp.startup import operator_mcp_arguments

pytest_plugins = ("test_nomad", "test_nomad_worker_live")
BRIEF = (
    "Create hello.sh with a bash shebang that prints exactly 'Hello, world!' "
    "and exits 0."
)
SCRIPT = "#!/usr/bin/env bash\necho 'Hello, world!'\n"


def call(owner, tool, **arguments):
    return call_named(owner, tool, arguments)


def test_goal_one_replay_graph(tmp_path, cluster, worker_inputs):
    owner = tmp_path / "owner"
    owner.mkdir()
    operator = OperatorAPI(owner / DATABASE_PATH).register_operator("Builder")
    goals = GoalAPI(owner / DATABASE_PATH)
    goals.skills.import_catalog(read_skill_catalog())
    work = WorkAPI(owner / DATABASE_PATH)

    async def plan_and_delegate():
        args = operator_mcp_arguments(workspace=owner, operator_name="Builder")
        async with stdio_session(args) as session:

            async def tool(name, **arguments):
                result = await session.call_tool(name, arguments)
                assert not result.isError, result
                return result.structuredContent

            skills = (await tool("list_skills"))["skills"]
            planning = next(s for s in skills if s["id"] == "goal-planning")
            await tool("read_skill", id="goal-planning", revision=planning["revision"])
            await tool("list_goals")
            goal = await tool(
                "create_goal",
                title="Hello world bash CLI script",
                retry_key="hello-root",
                duration="one_time",
                assessment_type="objective",
                success_criteria=BRIEF,
            )
            await tool("get_goal_work", goal_id=goal["goal_id"])
            await tool("get_worker_options")
            item = await tool(
                "delegate_work",
                goal_id=goal["goal_id"],
                expected_revision=1,
                brief=BRIEF,
                workspace_input={"source_path": None, "base_sha": None},
                retry_key="hello-delegate",
            )
            return goal["goal_id"], item, skills, planning

    goal_id, item, skills, planning = asyncio.run(plan_and_delegate())
    session_run = goals.get_goal_activity(goal_id)["timeline"][0]["run_id"]
    call(owner, "list_skills")  # A separate run with no goal link stays out.
    lone = session_run + 1
    assert [c["tool"] for c in goals.get_run(lone)["calls"]] == ["list_skills"]

    OperatorAPI(owner / DATABASE_PATH).register_operator("Reviewer")
    review_work = call_named(
        owner, "get_goal_work", {"goal_id": goal_id}, operator="Reviewer"
    )
    [saved] = review_work["items"]
    assert saved["id"] == item["id"] and saved["brief"] == BRIEF
    assert saved["committing_call"] == item["committing_call"]
    assert saved["attempts"] == []
    history = call_named(owner, "get_run", {"run_id": session_run}, operator="Reviewer")
    assert history["operator_id"] == operator["id"]

    # Owner fixture: the worker reads its brief, submits, and the scheduler exits 0.
    backend, jobs, _, allocations, _ = cluster
    selection, runtime = worker_inputs
    attempt_id = selection.attempt_id
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    work.create_attempt(attempt_id, item["id"])
    work.set_scratch(attempt_id, scratch)
    work.grant_attempt(attempt_id, "worker-credential")
    work.get_work_brief(attempt_id, "worker-credential")
    (scratch / "hello.sh").write_text(SCRIPT)
    artifact = work.submit_work_result(attempt_id, "worker-credential", "hello.sh")
    job = backend.start_worker(selection, runtime)
    work.bind_attempt_execution(attempt_id, backend.address, job)
    allocations.append(
        {
            "ID": "original",
            "JobID": job,
            "Job": copy.deepcopy(jobs[job]),
            "CreateIndex": 1,
            "ClientStatus": "complete",
            "DesiredStatus": "run",
            "TaskStates": {
                "workload": {"Events": [{"Type": "Terminated", "ExitCode": 0}]}
            },
        }
    )

    observed = call(owner, "inspect_attempt_execution", attempt_id=attempt_id)
    assert observed["inspection"]["status"]["exit_code"] == 0
    assert call(owner, "read_work_artifact", artifact_id=artifact["id"])["text"] == (
        SCRIPT
    )
    review = call(
        owner,
        "record_artifact_review",
        goal_id=goal_id,
        expected_revision=1,
        artifact_id=artifact["id"],
        assessment="Shebang present; prints Hello, world!.",
    )
    decision = call(
        owner,
        "complete_goal",
        goal_id=goal_id,
        expected_revision=1,
        evidence_ids=[review["evidence_id"]],
        rationale="Reviewed artifact 1.",
    )
    jobs.clear()  # Scheduler cleanup must not change the saved observation.

    graph = call(owner, "get_goal_graph", goal_id=goal_id)
    found = {node["id"]: node for node in graph["nodes"]}
    links = {(e["from"], e["to"], e["type"]) for e in graph["edges"]}
    assert all(e["from"] in found and e["to"] in found for e in graph["edges"])
    assert graph["status"] == "completed" and graph["current_revision"] == 1

    # Every call in the planning session, including untargeted ones, as get_run shows it.
    planned = goals.get_run(session_run)["calls"]
    assert [c["tool"] for c in planned] == [
        "list_skills",
        "read_skill",
        "list_goals",
        "create_goal",
        "get_goal_work",
        "get_worker_options",
        "delegate_work",
    ]
    for planned_call in planned:
        node = found[f"call:{session_run}:{planned_call['sequence']}"]
        assert node["data"] == planned_call
    assert f"run:{lone}" not in found
    assert all(
        node["data"]["tool"] != "list_skills" or node["data"]["run_id"] == session_run
        for node in found.values()
        if node["type"] == "call"
    )
    assert {n for n in found if n.startswith("skill:")} == {
        f"skill:{s['id']}:{s['revision']}" for s in skills
    }
    assert (
        f"call:{session_run}:2",
        f"skill:goal-planning:{planning['revision']}",
        "returned_skill",
    ) in links

    revision = f"revision:{goal_id}:1"
    attempt = f"attempt:{attempt_id}"
    artifact_node = f"artifact:{artifact['id']}"
    evidence = f"evidence:{review['evidence_id']}"
    decision_node = f"decision:{decision['event_id']}"
    (execution,) = [n for n in found if n.startswith("execution:")]
    assert found[execution]["data"]["inspection"]["status"]["exit_code"] == 0
    for expected in (
        (f"goal:{goal_id}", revision, "has_revision"),
        (f"call:{session_run}:4", revision, "committed"),
        (revision, f"work_item:{item['id']}", "delegated_as"),
        (f"call:{session_run}:7", f"work_item:{item['id']}", "committed"),
        (f"work_item:{item['id']}", attempt, "attempted_by"),
        (attempt, execution, "observed_as"),
        (attempt, artifact_node, "produced"),
        (artifact_node, evidence, "reviewed_in"),
        (decision_node, evidence, "cites"),
        (decision_node, revision, "completes"),
        (f"operator:{operator['id']}", f"run:{session_run}", "made"),
    ):
        assert expected in links, expected
    worker = sorted(
        (n for n in found.values() if n["type"] == "worker_call"),
        key=lambda n: int(n["id"].rsplit(":", 1)[1]),
    )
    assert [n["data"]["tool"] for n in worker] == [
        "get_work_brief",
        "submit_work_result",
    ]
    assert (worker[1]["id"], artifact_node, "submitted") in links

    graph_call = next(
        entry
        for entry in goals.get_goal_activity(goal_id)["timeline"]
        if entry.get("tool") == "get_goal_graph"
    )
    saved = goals.get_run(graph_call["run_id"])["calls"][0]["returned_history"]
    assert saved == {"goal_id": goal_id, "node_ids": [n["id"] for n in graph["nodes"]]}
    print(
        json.dumps(
            {
                "nodes": [n["id"] for n in graph["nodes"]],
                "edges": [
                    f"{e['from']} -{e['type']}-> {e['to']}" for e in graph["edges"]
                ],
            },
            indent=1,
        )
    )
