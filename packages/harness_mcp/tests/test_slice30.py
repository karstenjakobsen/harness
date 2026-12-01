"""Goal-only delivery review through the shipped stdio server and durable MCP audit."""

import asyncio
import copy
import json
import shutil
import sqlite3
from contextlib import closing

import pytest
from launch_support import call_named, stdio_session
from test_nomad_live import wait_for
from test_nomad_worker_live import api
from test_worker_review import BRIEF, CITIES

from harness_api import DATABASE_PATH, GoalAPI, OperatorAPI, WorkAPI, WorkStorageError
from harness_mcp.startup import operator_mcp_arguments

pytest_plugins = ("test_nomad", "test_nomad_worker_live")
INCOMPLETE = CITIES.removesuffix("Esbjerg\n")


@pytest.fixture
def workspace(tmp_path):
    owner = tmp_path / "owner"
    owner.mkdir()
    operator = OperatorAPI(owner / DATABASE_PATH).register_operator("Builder")
    goals = GoalAPI(owner / DATABASE_PATH)
    goal = goals.create_goal(
        "Deliver the five-city list",
        status="active",
        duration="one_time",
        success_criteria=BRIEF,
    )
    work = WorkAPI(owner / DATABASE_PATH)
    item = work.create_work_item(goal["id"], 1, operator["id"], BRIEF)
    return owner, goals, work, item


def deliver(work, item, scratch, name, content):
    scratch.mkdir()
    work.create_attempt(name, item["id"])
    work.set_scratch(name, scratch)
    work.grant_attempt(name, f"credential-{name}")
    (scratch / "cities.txt").write_text(content, encoding="utf-8")
    return work.submit_work_result(name, f"credential-{name}", "cities.txt")


def call(owner, tool, **arguments):
    return call_named(owner, tool, arguments)


@pytest.mark.parametrize("same_run", [True, False], ids=["same-run", "separate-calls"])
def test_delivery_and_lost_review_reply(workspace, tmp_path, same_run):
    owner, goals, work, item = workspace
    goal_id = item["goal_id"]
    scratch = tmp_path / "scratch"
    artifact = deliver(work, item, scratch, "delivered", CITIES)
    arguments = {
        "goal_id": goal_id,
        "expected_revision": 1,
        "artifact_id": artifact["id"],
        "assessment": "The five required cities appear in order.",
    }
    discovery = call(owner, "get_goal_work", goal_id=goal_id)
    attempt = discovery["items"][0]["attempts"][0]
    assert attempt["id"] == "delivered" and attempt["artifact"] == artifact

    if same_run:

        async def read_then_review():
            args = operator_mcp_arguments(workspace=owner, operator_name="Builder")
            async with stdio_session(args) as session:
                assert "record_artifact_review" in {
                    tool.name for tool in (await session.list_tools()).tools
                }
                read = await session.call_tool(
                    "read_work_artifact", {"artifact_id": artifact["id"]}
                )
                assert read.structuredContent["text"] == CITIES
                reply = await session.call_tool("record_artifact_review", arguments)
                assert not reply.isError
                # Recover through history as a client that lost the write response.

        asyncio.run(read_then_review())
    else:
        assert (
            call(owner, "read_work_artifact", artifact_id=artifact["id"])["text"]
            == CITIES
        )
        call(owner, "record_artifact_review", **arguments)

    timeline = call(owner, "get_goal_activity", goal_id=goal_id)["timeline"]
    observations = [
        event["observation"] for event in timeline if event["kind"] == "observation"
    ]
    (review,) = observations
    origin = next(
        event for event in timeline if event.get("tool") == "record_artifact_review"
    )
    assert (
        review["artifact_review"]["content_read"]["run_id"] == origin["run_id"]
    ) is same_run
    evidence_id = review["evidence_id"]
    original = call(owner, "get_run", run_id=origin["run_id"])["calls"][
        origin["sequence"] - 1
    ]
    assert original["committed_observation_id"] == evidence_id
    assert goals.get_goal(goal_id)["status"] == "active"

    decision = call(
        owner,
        "complete_goal",
        goal_id=goal_id,
        expected_revision=1,
        evidence_ids=[evidence_id],
        rationale="The file satisfies all five requirements.",
    )
    assert decision["evidence_ids"] == [evidence_id] and decision["rationale"]
    assert call(owner, "record_artifact_review", **arguments) == review
    history = call(owner, "get_goal_activity", goal_id=goal_id)["timeline"]
    assert [
        entry["observation"] for entry in history if entry["kind"] == "observation"
    ] == [review]
    assert [entry["decision"] for entry in history if entry["kind"] == "decision"] == [
        decision
    ]
    retries = [
        entry
        for entry in history
        if entry.get("tool") == "record_artifact_review" and entry != origin
    ]
    (retry,) = retries
    saved = call(owner, "get_run", run_id=retry["run_id"])["calls"][
        retry["sequence"] - 1
    ]
    assert saved["retrieved_observation_id"] == evidence_id
    assert saved["committed_observation_id"] is None
    assert (
        call(owner, "get_run", run_id=origin["run_id"])["calls"][origin["sequence"] - 1]
        == original
    )

    shutil.rmtree(scratch)
    work.mark_scratch_cleaned(attempt["id"])
    assert (
        call(owner, "read_work_artifact", artifact_id=artifact["id"])["text"] == CITIES
    )
    assert (
        call(owner, "get_goal_tree", goal_id=goal_id)["goals"][0]["completion"]
        == decision
    )
    print(json.dumps({"same_run": same_run, "review": review, "decision": decision}))


def test_review_write_is_hidden_and_denied_without_named_registration(workspace):
    owner, goals, _, item = workspace
    goal_id = item["goal_id"]
    grant = goals.grant_definition("revise_goal", item["operator_id"], goal_id=goal_id)
    with closing(sqlite3.connect(goals.database_path, autocommit=True)) as db:
        db.execute(
            "INSERT INTO goal_assignments (goal_id, operator_id) VALUES (?, ?)",
            (goal_id, item["operator_id"]),
        )

    async def verify():
        for scope in ({}, {"definition_grant_id": grant["id"]}):
            run = goals.start_run(**scope)
            args = operator_mcp_arguments(workspace=owner, run_id=run["id"], **scope)
            async with stdio_session(args) as session:
                tools = {tool.name for tool in (await session.list_tools()).tools}
                assert (
                    "list_worker_calls" in tools
                    and "record_artifact_review" not in tools
                )
                result = await session.call_tool(
                    "record_artifact_review",
                    {
                        "goal_id": goal_id,
                        "expected_revision": 1,
                        "artifact_id": 1,
                        "assessment": "An unauthorized review.",
                    },
                )
                assert result.isError
            assert goals.get_run(run["id"])["calls"][0]["outcome"] == "denied"

    asyncio.run(verify())
    assert goals.get_goal_progress(goal_id)["evidence"] == []


def test_rejected_worker_call_read_is_only_audited_on_the_attempt_goal(workspace):
    owner, goals, work, item = workspace
    attempt = work.create_attempt("audit-target", item["id"])
    unrelated = goals.create_goal("Unrelated goal")

    async def verify():
        run = goals.start_run()
        args = operator_mcp_arguments(workspace=owner, run_id=run["id"])
        async with stdio_session(args) as session:
            result = await session.call_tool(
                "list_worker_calls",
                {"attempt_id": attempt["id"], "goal_id": unrelated["id"]},
            )
            assert result.isError

    asyncio.run(verify())
    related = goals.get_goal_activity(item["goal_id"])["timeline"]
    (denied,) = [entry for entry in related if entry["kind"] == "call"]
    assert denied["tool"] == "list_worker_calls" and denied["outcome"] == "denied"
    assert all(
        entry["kind"] != "call"
        for entry in goals.get_goal_activity(unrelated["id"])["timeline"]
    )


def verify_exit_history(owner, goals, work, goal_id, attempt_id, cleanup):
    attempt_target = {"attempt_id": attempt_id}
    before = call(owner, "inspect_attempt_execution", **attempt_target)
    assert before["inspection"]["status"]["exit_code"] == 0
    cleanup()
    after = call(owner, "inspect_attempt_execution", **attempt_target)
    assert after["inspection"]["availability"] == "missing"
    assert after["inspection"]["status"] is None

    history = call(owner, "get_goal_activity", goal_id=goal_id)["timeline"]
    snapshots = [
        call(owner, "get_run", run_id=event["run_id"])["calls"][event["sequence"] - 1][
            "work_read"
        ]
        for event in history
        if event.get("tool") == "inspect_attempt_execution"
    ]
    assert before in snapshots and after in snapshots
    assert before["observed_at"] <= after["observed_at"]
    discovered = call(owner, "get_goal_work", goal_id=goal_id)
    assert discovered["items"][0]["attempts"][0]["artifact"] is None
    calls = call(owner, "list_worker_calls", **attempt_target)
    assert goals.get_goal(goal_id)["status"] == "active"
    assert goals.get_goal_progress(goal_id)["evidence"] == []
    assert work.list_artifacts(goal_id) == []
    print(
        json.dumps(
            {"past_exit": before, "after_cleanup": after, "worker_history": calls}
        )
    )
    return calls


def test_exit_without_submission_and_worker_projection(
    workspace, cluster, worker_inputs, tmp_path
):
    owner, goals, work, item = workspace
    backend, jobs, _, allocations, _ = cluster
    selection, runtime = worker_inputs
    attempt = work.create_attempt(selection.attempt_id, item["id"])
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    work.set_scratch(attempt["id"], scratch)
    work.grant_attempt(attempt["id"], "worker-credential")
    work.get_work_brief(attempt["id"], "worker-credential")
    (scratch / "unsaved.txt").write_text("Worker tried to submit this.")
    with closing(sqlite3.connect(work.database_path, autocommit=True)) as db:
        db.execute(
            "CREATE TRIGGER fail_submission BEFORE INSERT ON work_artifacts "
            "BEGIN SELECT RAISE(ABORT, 'fixture storage failure'); END"
        )
    with pytest.raises(WorkStorageError):
        work.submit_work_result(attempt["id"], "worker-credential", "unsaved.txt")
    job = backend.start_worker(selection, runtime)
    work.bind_attempt_execution(attempt["id"], backend.address, job)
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
    calls = verify_exit_history(
        owner, goals, work, item["goal_id"], attempt["id"], jobs.clear
    )
    assert [(entry["tool"], entry["outcome"]) for entry in calls["calls"]] == [
        ("get_work_brief", "returned"),
        ("submit_work_result", "failed"),
    ]
    for entry in calls["calls"]:
        assert entry.keys() == {
            "tool",
            "outcome",
            "started_at",
            "finished_at",
            "artifact_id",
            "reason",
            "returned_skills",
        }
        assert entry["artifact_id"] is None
    history = call(owner, "get_goal_activity", goal_id=item["goal_id"])["timeline"]
    latest = next(
        event for event in history if event.get("tool") == "list_worker_calls"
    )
    assert (
        call(owner, "get_run", run_id=latest["run_id"])["calls"][0]["work_read"]
        == calls
    )
    work.create_attempt("no-calls", item["id"])
    assert call(owner, "list_worker_calls", attempt_id="no-calls") == {
        "attempt_id": "no-calls",
        "calls": [],
    }

    async def advisory():
        scope = goals.start_run()
        args = operator_mcp_arguments(workspace=owner, run_id=scope["id"])
        async with stdio_session(args) as session:
            for attempt_id, expected in ((attempt["id"], calls), ("missing", None)):
                result = await session.call_tool(
                    "list_worker_calls", {"attempt_id": attempt_id}
                )
                assert bool(result.isError) is (expected is None)
                if expected is not None:
                    assert result.structuredContent == expected

    asyncio.run(advisory())


@pytest.mark.nomad
def test_nomad_exit_without_submission_survives_cleanup(workspace, prepared_worker):
    owner, goals, work, item = workspace
    address, backend, selection, runtime, scratch, _, _ = prepared_worker
    attempt_id = selection.attempt_id
    work.create_attempt(attempt_id, item["id"])
    work.set_scratch(attempt_id, scratch)
    job = backend.start_worker(selection, runtime)
    work.bind_attempt_execution(attempt_id, address, job)
    assert wait_for(backend, job, "succeeded").exit_code == 0
    calls = verify_exit_history(
        owner,
        goals,
        work,
        item["goal_id"],
        attempt_id,
        lambda: api(address, f"job/{job}?purge=true", method="DELETE"),
    )
    assert calls == {"attempt_id": attempt_id, "calls": []}
