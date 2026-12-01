"""Public-model authority, provenance, retries and revision-specific citations."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pytest

from harness_api import GoalAPI, GoalValidationError, OperatorAPI

pytest_plugins = ("test_work",)


@pytest.fixture
def reviewable(workspace):
    path, goals, work, item, _, _ = workspace
    goal = goals.create_goal(
        "Review the data", status="active", duration="one_time", target_distinct_dates=1
    )
    item = work.create_work_item(goal["id"], 1, item["operator_id"], "Deliver a file.")
    return path, goals, work, item


def deliver(work, item, scratch, name, content):
    scratch.mkdir()
    work.create_attempt(name, item["id"])
    work.set_scratch(name, scratch)
    work.grant_attempt(name, f"credential-{name}")
    (scratch / "result.txt").write_bytes(content)
    return work.submit_work_result(name, f"credential-{name}", "result.txt")


def content_call(goals, work, run, artifact_id, *, finished=True):
    call = goals.start_tool_call(
        run["id"], "read_work_artifact", target_artifact_id=artifact_id
    )
    content = work.read_work_artifact(artifact_id, call=call)
    if finished:
        goals.finish_tool_call(call, "returned", returned_work_read=content)
    return call


def review_call(goals, run, goal_id, revision, artifact_id):
    return goals.start_tool_call(
        run["id"],
        "record_artifact_review",
        target_goal_id=goal_id,
        target_revision=revision,
        target_artifact_id=artifact_id,
    )


def test_review_rejects_unqualified_reads_and_preserves_existing_evidence(
    reviewable, tmp_path
):
    path, goals, work, item = reviewable
    goal_id = item["goal_id"]
    artifact = deliver(work, item, tmp_path / "utf8", "utf8", b"incomplete")
    binary = deliver(work, item, tmp_path / "binary", "binary", b"\xff")
    named = goals.start_run(operator_name="Builder")
    advisory = goals.start_run()
    OperatorAPI(path).register_operator("Other")
    other = goals.start_run(operator_name="Other")
    metadata = goals.start_tool_call(
        named["id"], "get_goal_work", target_goal_id=goal_id
    )
    found = work.get_goal_work(goal_id, call=metadata)
    goals.finish_tool_call(metadata, "returned", returned_work_read=found)
    content_call(goals, work, other, artifact["id"])
    content_call(goals, work, advisory, artifact["id"])
    unfinished = content_call(goals, work, named, artifact["id"], finished=False)
    with pytest.raises(GoalValidationError, match="result type"):
        goals.finish_tool_call(unfinished, "returned", returned_goals=[])
    failed = content_call(goals, work, named, artifact["id"], finished=False)
    goals.finish_tool_call(failed, "failed")
    content_call(goals, work, named, binary["id"])
    before = goals.get_goal_progress(goal_id)
    for artifact_id in (artifact["id"], binary["id"]):
        with pytest.raises(GoalValidationError, match="Read the saved artifact"):
            goals.record_artifact_review(
                goal_id,
                1,
                artifact_id,
                "It falls short.",
                call=review_call(goals, named, goal_id, 1, artifact_id),
            )
    read = content_call(goals, work, named, artifact["id"])
    with pytest.raises(GoalValidationError, match="active named"):
        goals.record_artifact_review(
            goal_id,
            1,
            artifact["id"],
            "It falls short.",
            call=review_call(goals, advisory, goal_id, 1, artifact["id"]),
        )
    wrong = goals.create_goal("Wrong goal", duration="one_time")
    for target, revision, message in (
        (wrong["id"], 1, "belong"),
        (goal_id, 2, "Stale"),
    ):
        with pytest.raises(GoalValidationError, match=message):
            goals.record_artifact_review(
                target,
                revision,
                artifact["id"],
                "It falls short.",
                call=review_call(goals, named, target, revision, artifact["id"]),
            )
    assert goals.get_goal_progress(goal_id) == before

    call = review_call(goals, named, goal_id, 1, artifact["id"])
    review = goals.record_artifact_review(
        goal_id, 1, artifact["id"], "It falls short.", call=call
    )
    assert review["source"] == "artifact_review" and review["submitted_by"] is None
    assert review["artifact_review"] == {
        "artifact_id": artifact["id"],
        "sha256": artifact["sha256"],
        "attempt_id": artifact["attempt_id"],
        "worker_grant_id": artifact["grant_id"],
        "reviewer_operator_id": item["operator_id"],
        "content_read": read,
    }
    progress = GoalAPI(path).get_goal_progress(goal_id)
    assert progress["status"] == "active" and progress["count"] == 0
    assert progress["evidence"] == [review]
    assert (
        goals.get_run(named["id"])["calls"][-1]["committed_observation_id"]
        == review["evidence_id"]
    )

    goals.update_goal(goal_id, title="New requirements")
    with pytest.raises(GoalValidationError, match="completion revision"):
        goals.complete_goal(
            goal_id, 2, confirmation="Reviewed.", evidence_ids=[review["evidence_id"]]
        )
    assert goals.get_goal(goal_id)["completion"] is None
    assert goals.get_goal_progress(goal_id)["evidence"] == [review]
    with pytest.raises(GoalValidationError, match="Stale"):
        goals.record_artifact_review(
            goal_id,
            1,
            artifact["id"],
            "It falls short.",
            call=review_call(goals, named, goal_id, 1, artifact["id"]),
        )


def test_review_uses_returned_content_from_an_overlapping_run(reviewable, tmp_path):
    _, goals, work, item = reviewable
    goal_id = item["goal_id"]
    artifact = deliver(work, item, tmp_path / "delivery", "delivered", b"readable")
    artifact_id = artifact["id"]
    review_run = goals.start_run(operator_name="Builder")
    read_run = goals.start_run(operator_name="Builder")
    read = content_call(goals, work, read_run, artifact_id)
    goals.finish_run(read_run["id"], "succeeded")

    review = goals.record_artifact_review(
        goal_id,
        1,
        artifact_id,
        "Reviewed.",
        call=review_call(goals, review_run, goal_id, 1, artifact_id),
    )
    assert review["artifact_review"]["content_read"] == read


@pytest.mark.parametrize("final_status", ["completed", "revoked"])
def test_concurrent_review_retry_and_terminal_status(
    reviewable, tmp_path, final_status
):
    path, goals, work, item = reviewable
    goal_id = item["goal_id"]
    artifact = deliver(work, item, tmp_path / "delivery", "delivered", b"readable")
    artifact_id = artifact["id"]
    read_run = goals.start_run(operator_name="Builder")
    read = content_call(goals, work, read_run, artifact_id)
    goals.finish_run(read_run["id"], "succeeded")
    runs = [goals.start_run(operator_name="Builder") for _ in range(2)]
    calls = [review_call(goals, run, goal_id, 1, artifact_id) for run in runs]

    ready = Barrier(2, timeout=5)

    def invoke(call, assessment="Reviewed."):
        if call in calls:
            ready.wait()
        return GoalAPI(path).record_artifact_review(
            goal_id, 1, artifact_id, assessment, call=call
        )

    with ThreadPoolExecutor(2) as pool:
        first, second = list(pool.map(invoke, calls))
    assert first == second and first["artifact_review"]["content_read"] == read
    evidence_id = first["evidence_id"]
    original = [goals.get_run(run["id"])["calls"][0] for run in runs]
    assert [c["committed_observation_id"] for c in original].count(evidence_id) == 1
    assert [c["retrieved_observation_id"] for c in original].count(evidence_id) == 1

    if final_status == "completed":
        goals.complete_goal(
            goal_id, 1, confirmation="Reviewed.", evidence_ids=[evidence_id]
        )
    else:
        # Revocation is a stored status with no public goal transition.
        with closing(sqlite3.connect(path, autocommit=True)) as db:
            db.execute("UPDATE goals SET status = 'revoked' WHERE id = ?", (goal_id,))
    retry = goals.start_run(operator_name="Builder")
    assert invoke(review_call(goals, retry, goal_id, 1, artifact_id)) == first
    with pytest.raises(GoalValidationError, match="new artifact review"):
        invoke(
            review_call(goals, retry, goal_id, 1, artifact_id), "Changed assessment."
        )
    assert [goals.get_run(run["id"])["calls"][0] for run in runs] == original
    assert (
        sum(
            r["source"] == "artifact_review"
            for r in goals.get_goal_progress(goal_id)["evidence"]
        )
        == 1
    )

    operators = OperatorAPI(path)
    operators.unregister_operator(item["operator_id"])
    operators.register_operator("Builder")
    with pytest.raises(GoalValidationError, match="active named"):
        invoke(review_call(goals, retry, goal_id, 1, artifact_id))
    replacement = goals.start_run(operator_name="Builder")
    with pytest.raises(GoalValidationError, match="Read the saved artifact"):
        invoke(review_call(goals, replacement, goal_id, 1, artifact_id))
