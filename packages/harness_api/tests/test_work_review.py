"""Owner review of exact immutable deliveries, with recorded-read audit only."""

import copy
import json
import shutil
import sqlite3
from contextlib import closing
from dataclasses import replace
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient

from harness_api import (
    MAX_INLINE_ARTIFACT_BYTES,
    GoalValidationError,
    UserAPI,
    WorkAPI,
    WorkAuthorizationError,
    WorkNotFoundError,
)
from harness_api.app import create_app

pytest_plugins = ("test_work", "test_nomad")
CITIES = "København\nAarhus\nOdense\nAalborg\nEsbjerg\n"
BRIEF = "Write cities.txt containing København, Aarhus, Odense, Aalborg, Esbjerg, one per line in that order, with a final newline."


def domain_snapshot(path):
    with closing(sqlite3.connect(path)) as db:
        return {
            table: db.execute(f"SELECT * FROM {table}").fetchall()
            for table in (
                "users",
                "operators",
                "goals",
                "goal_revisions",
                "goal_events",
                "work_items",
                "work_attempts",
                "work_artifacts",
                "work_attempt_grants",
                "work_attempt_executions",
                "attempt_launches",
                "attempt_launch_grants",
            )
        }


@pytest.fixture
def delivered(workspace):
    path, goals, work, item, attempt, scratch = workspace
    (scratch / "cities.txt").write_text(CITIES)
    artifact = work.submit_work_result(attempt["id"], "first-credential", "cities.txt")
    shutil.rmtree(scratch)
    work.mark_scratch_cleaned(attempt["id"])
    work.revoke_attempt_grant(attempt["id"])
    return path, goals, work, item, attempt, artifact


def read_call(goals, tool, **targets):
    run = goals.start_run()
    return goals.start_tool_call(run["id"], tool, **targets)


def test_worker_call_review_hides_attempts_for_a_deleted_goal(workspace):
    _, goals, work, item, direct, _ = workspace
    goal_id = item["goal_id"]
    named = goals.start_run(operator_name="Builder")
    delegation = goals.start_tool_call(
        named["id"],
        "delegate_work",
        target_goal_id=goal_id,
        target_revision=1,
    )
    delegated_item = work.delegate_work(
        goal_id,
        1,
        BRIEF,
        {"source_path": None, "base_sha": None},
        "delegate-brief",
        call=delegation,
    )
    delegated = work.create_attempt("delegated", delegated_item["id"])
    work.grant_attempt(delegated["id"], "delegated-credential")
    work.get_work_brief(delegated["id"], "delegated-credential")
    assert work.review_worker_calls(delegated["id"])["calls"]

    goals.delete_goal(goal_id)
    for attempt in (direct, delegated):
        attempt_id = attempt["id"]
        call = read_call(goals, "list_worker_calls", target_attempt_id=attempt_id)
        with pytest.raises(WorkNotFoundError):
            work.review_worker_calls(attempt_id, call=call)
        assert goals.get_run(call["run_id"])["calls"][0]["work_read"] is None
    assert work.list_worker_calls(delegated["id"])[0]["tool"] == "get_work_brief"


def test_discovery_and_exact_content_survive_revision_cleanup_and_revocation(
    delivered, tmp_path
):
    path, goals, work, item, _attempt, first = delivered
    goals.update_goal(item["goal_id"], title="Revised goal")
    newer_item = work.create_work_item(
        item["goal_id"], 2, item["operator_id"], "Write a different file"
    )
    work.create_attempt("newer", newer_item["id"])
    scratch = tmp_path / "newer"
    scratch.mkdir()
    work.set_scratch("newer", scratch)
    work.grant_attempt("newer", "newer-credential")
    (scratch / "cities.txt").write_text("An incomplete delivery\n")
    second = work.submit_work_result("newer", "newer-credential", "cities.txt")
    before = domain_snapshot(path)
    call = read_call(goals, "get_goal_work", target_goal_id=item["goal_id"])
    found = WorkAPI(path).get_goal_work(item["goal_id"], call=call)
    assert found["current_revision"] == 2
    assert [i["id"] for i in found["items"]] == [item["id"], newer_item["id"]]
    assert found["items"][0]["brief"] == item["brief"]
    assert found["items"][0]["goal_revision"] == 1
    assert found["items"][0]["attempts"][0]["artifact"] == first
    assert found["items"][1]["attempts"][0]["artifact"] == second
    assert "scratch_path" not in json.dumps(found) and "credential" not in json.dumps(
        found
    )
    goals.finish_tool_call(call, "returned", returned_work_read=found)
    content_call = read_call(
        goals, "read_work_artifact", target_artifact_id=first["id"]
    )
    content = WorkAPI(path).read_work_artifact(first["id"], call=content_call)
    assert content == {
        "artifact": first,
        "content_status": "available",
        "encoding": "utf-8",
        "text": CITIES,
        "bytes_returned": len(CITIES.encode()),
    }
    goals.finish_tool_call(content_call, "returned", returned_work_read=content)
    audit = goals.get_run(content_call["run_id"])["calls"][0]
    assert audit["target_artifact_id"] == audit["resolved_artifact_id"] == first["id"]
    assert (
        audit["work_read"]["artifact"]["sha256"] == sha256(CITIES.encode()).hexdigest()
    )
    assert "text" not in audit["work_read"]
    assert goals.get_run(call["run_id"])["calls"][0]["work_read"] == found
    assert domain_snapshot(path) == before
    with TestClient(create_app(path)) as http:
        assert http.get(f"/runs/{content_call['run_id']}").json() == goals.get_run(
            content_call["run_id"]
        )
    reader = goals.start_run()
    history_call = goals.start_tool_call(
        reader["id"], "get_run", target_run_id=content_call["run_id"]
    )
    history = goals.get_run(content_call["run_id"], call=history_call)
    goals.finish_tool_call(history_call, "returned", history_result=history)
    assert (
        goals.get_run(reader["id"])["calls"][0]["returned_history"]["calls"][0][
            "work_read"
        ]
        == audit["work_read"]
    )


@pytest.mark.parametrize(
    "content,status",
    [
        (b"\xff", "not_utf8"),
        (b"x" * (64 * 1024 + 1), "too_large"),
        (b"x" * (64 * 1024), "available"),
        (b"", "available"),
    ],
)
def test_content_representation_is_explicit_and_never_truncated(
    workspace, content, status
):
    _, _, work, _, attempt, scratch = workspace
    (scratch / "data").write_bytes(content)
    artifact = work.submit_work_result(attempt["id"], "first-credential", "data")
    result = work.read_work_artifact(artifact["id"])
    assert MAX_INLINE_ARTIFACT_BYTES == 64 * 1024
    assert result["content_status"] == status
    assert result["text"] == (content.decode() if status == "available" else None)
    assert result["bytes_returned"] == (len(content) if status == "available" else 0)
    assert result["artifact"]["size_bytes"] == len(content)
    assert work.read_artifact_bytes(artifact["id"]) == content


def test_no_work_and_no_delivery_are_distinct(workspace):
    _, goals, work, item, attempt, _ = workspace
    empty = goals.create_goal("No work")
    assert work.get_goal_work(empty["id"])["items"] == []
    found = work.get_goal_work(item["goal_id"])
    assert found["items"][0]["attempts"][0]["id"] == attempt["id"]
    assert found["items"][0]["attempts"][0]["artifact"] is None


@pytest.mark.parametrize(
    "denial",
    [
        "foreign",
        "missing",
        "wrong-action",
        "wrong-target",
        "finished-run",
        "foreign-run",
    ],
)
def test_denied_review_exposes_nothing_and_contacts_no_scheduler(
    delivered, cluster, denial
):
    path, goals, work, item, attempt, artifact = delivered
    attempt = work.create_attempt("execution-target", item["id"])
    work.bind_attempt_execution(attempt["id"], cluster[0].address, "bound-job")
    call = read_call(
        goals, "inspect_attempt_execution", target_attempt_id=attempt["id"]
    )
    if denial == "foreign":
        user = UserAPI(path).create_user("foreign")
        with closing(sqlite3.connect(path, autocommit=True)) as db:
            db.execute(
                "UPDATE goals SET owner_user_id=? WHERE id=?",
                (user["id"], item["goal_id"]),
            )
    elif denial == "missing":
        attempt = dict(attempt, id="missing")
    elif denial == "wrong-action":
        call = read_call(goals, "list_goals")
    elif denial == "wrong-target":
        attempt = dict(attempt, id="other")
    elif denial == "finished-run":
        goals.finish_run(call["run_id"], "succeeded")
    elif denial == "foreign-run":
        user = UserAPI(path).create_user("foreign")
        with closing(sqlite3.connect(path, autocommit=True)) as db:
            db.execute(
                "UPDATE operator_runs SET owner_user_id=? WHERE id=?",
                (user["id"], call["run_id"]),
            )
    before = domain_snapshot(path)
    with pytest.raises(
        (WorkNotFoundError, WorkAuthorizationError, GoalValidationError)
    ):
        work.review_attempt_execution(attempt["id"], call=call)
    if denial == "foreign":
        with pytest.raises(WorkNotFoundError):
            work.read_work_artifact(artifact["id"])
        with pytest.raises(WorkNotFoundError):
            work.get_goal_work(item["goal_id"])
    assert not cluster[2] and not cluster[4]["reads"] and not cluster[4]["deletes"]
    assert domain_snapshot(path) == before


def test_observation_is_audited_without_overwriting_history_or_delivery(
    workspace, cluster, worker_inputs
):
    path, goals, work, _item, attempt, scratch = workspace
    backend, jobs, posts, allocations, state = cluster
    selection, runtime = worker_inputs
    handle = backend.start_worker(replace(selection, attempt_id=attempt["id"]), runtime)
    work.bind_attempt_execution(attempt["id"], backend.address, handle)
    (scratch / "cities.txt").write_text(CITIES)
    artifact = work.submit_work_result(attempt["id"], "first-credential", "cities.txt")
    shutil.rmtree(scratch)
    work.mark_scratch_cleaned(attempt["id"])
    work.revoke_attempt_grant(attempt["id"])
    allocations.append(
        {
            "ID": "original",
            "JobID": handle,
            "Job": copy.deepcopy(jobs[handle]),
            "CreateIndex": 1,
            "ClientStatus": "complete",
            "DesiredStatus": "run",
            "TaskStates": {
                "workload": {"Events": [{"Type": "Terminated", "ExitCode": 0}]}
            },
        }
    )
    before = domain_snapshot(path)
    call = read_call(
        goals, "inspect_attempt_execution", target_attempt_id=attempt["id"]
    )
    found = work.review_attempt_execution(attempt["id"], call=call)
    assert found["inspection"]["status"].exit_code == 0
    assert found["launch"] is None
    goals.finish_tool_call(call, "returned", returned_work_read=dict(found))
    history = goals.get_run(call["run_id"])
    for kind in ("mismatch", "missing", "unavailable"):
        if kind == "mismatch":
            allocations[0]["Job"]["Meta"]["harness_worker_attempt_id"] = "another"
        elif kind == "missing":
            jobs.clear()
        else:
            state["get_status"] = 503
        result = work.review_attempt_execution(attempt["id"])
        assert result["inspection"]["availability"] == (
            "missing" if kind == "missing" else "unavailable"
        )
        assert result["inspection"]["status"] is None
        assert work.read_work_artifact(artifact["id"])["text"] == CITIES
    assert goals.get_run(call["run_id"]) == history
    assert domain_snapshot(path) == before
    assert len(posts) == 1 and not state["deletes"]


def test_saved_review_reference_cannot_be_reclassified_as_denied(delivered):
    _, goals, work, item, _, _ = delivered
    call = read_call(goals, "get_goal_work", target_goal_id=item["goal_id"])
    result = work.get_goal_work(item["goal_id"], call=call)
    with pytest.raises(GoalValidationError, match="saved result"):
        goals.finish_tool_call(call, "denied")
    goals.finish_tool_call(call, "returned", returned_work_read=dict(result))


@pytest.mark.parametrize(
    "payload,forged_text",
    [
        (CITIES.encode(), CITIES.replace("Aarhus", "Aalbog")),
        (CITIES.encode(), None),
        (b"\xff", "Unreported content"),
        (b"x" * (MAX_INLINE_ARTIFACT_BYTES + 1), "Unreported content"),
    ],
)
def test_content_audit_rejects_a_different_or_unreported_payload(
    workspace, payload, forged_text
):
    _, goals, work, _, attempt, scratch = workspace
    (scratch / "saved").write_bytes(payload)
    artifact = work.submit_work_result(attempt["id"], "first-credential", "saved")
    call = read_call(goals, "read_work_artifact", target_artifact_id=artifact["id"])
    actual = work.read_work_artifact(artifact["id"], call=call)
    history = goals.get_run(call["run_id"])
    with pytest.raises(GoalValidationError, match="saved work read"):
        goals.finish_tool_call(
            call, "returned", returned_work_read=actual | {"text": forged_text}
        )
    assert goals.get_run(call["run_id"]) == history
    goals.finish_tool_call(call, "returned", returned_work_read=dict(actual))
    saved = goals.get_run(call["run_id"])["calls"][0]
    assert saved["outcome"] == "returned" and "text" not in saved["work_read"]


def test_execution_observation_is_dated_after_the_scheduler_read(
    workspace, cluster, monkeypatch
):
    _, _, work, _, attempt, _ = workspace
    backend, _, _, _, state = cluster
    work.bind_attempt_execution(attempt["id"], backend.address, "missing-job")
    clock = {"now": "2000-01-01 00:00:00.000000"}
    monkeypatch.setattr("harness_api.models.work.utc_timestamp", lambda: clock["now"])

    def observed():
        clock["now"] = "2000-01-01 00:00:01.000000"

    state["on_read"] = observed
    result = work.review_attempt_execution(attempt["id"])
    assert result["inspection"]["availability"] == "missing"
    assert result["observed_at"] == clock["now"]


def test_unrecorded_owner_reviews_do_not_reserve_a_writer(delivered):
    path, _, work, item, attempt, artifact = delivered
    before = domain_snapshot(path)
    with closing(sqlite3.connect(path, autocommit=True)) as writer:
        writer.execute("BEGIN IMMEDIATE")
        try:
            assert work.get_goal_work(item["goal_id"])["items"][0]["id"] == item["id"]
            assert work.read_work_artifact(artifact["id"])["text"] == CITIES
            assert (
                work.review_attempt_execution(attempt["id"])["inspection"][
                    "availability"
                ]
                == "unbound"
            )
        finally:
            writer.execute("ROLLBACK")
    assert domain_snapshot(path) == before


def test_noncontent_read_cannot_hide_an_extra_text_payload(delivered):
    _, goals, work, item, _, _ = delivered
    call = read_call(goals, "get_goal_work", target_goal_id=item["goal_id"])
    actual = work.get_goal_work(item["goal_id"], call=call)
    with pytest.raises(GoalValidationError, match="saved work read"):
        goals.finish_tool_call(
            call, "returned", returned_work_read=actual | {"text": "Unreported content"}
        )
    goals.finish_tool_call(call, "returned", returned_work_read=dict(actual))
