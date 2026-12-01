"""The goal graph projects saved records and audited calls without changing them."""

import sqlite3
from contextlib import closing
from itertools import pairwise

import pytest
from fastapi.testclient import TestClient

from harness_api import (
    GRAPH_DEPTH_LIMIT,
    GoalAPI,
    GoalNotFoundError,
    GoalValidationError,
    WorkAPI,
    WorkAuthorizationError,
    read_skill_catalog,
)
from harness_api.app import create_app

pytest_plugins = ("test_work", "test_nomad", "test_launch")


def nodes(graph, kind=None):
    return {
        node["id"]: node
        for node in graph["nodes"]
        if kind is None or node["type"] == kind
    }


def edges(graph):
    return {(edge["from"], edge["to"], edge["type"]) for edge in graph["edges"]}


def snapshot(path):
    with closing(sqlite3.connect(path)) as db:
        return {
            table: db.execute(f"SELECT * FROM {table}").fetchall()
            for table in (
                "goals",
                "goal_revisions",
                "goal_events",
                "work_items",
                "work_attempts",
                "work_artifacts",
                "run_call_work_reads",
            )
        }


def deliver(work, item, scratch, name, content=b"Hello, world!\n"):
    scratch.mkdir()
    work.create_attempt(name, item["id"])
    work.set_scratch(name, scratch)
    work.grant_attempt(name, f"credential-{name}")
    (scratch / "hello.sh").write_bytes(content)
    return work.submit_work_result(name, f"credential-{name}", "hello.sh")


def audited(goals, run, tool, read, finish, **targets):
    call = goals.start_tool_call(run["id"], tool, **targets)
    result = read(call)
    goals.finish_tool_call(call, "returned", **finish(result))
    return call, result


def goal_reference(goal_id, revision, *, observation_ids=(), decision=None):
    return {
        "goal_id": goal_id,
        "revision": revision,
        "status": None,
        "observation_ids": list(observation_ids),
        "decision": decision,
    }


def test_root_only_graph_is_deterministic_and_reopens(workspace):
    path, goals, work, *_ = workspace
    goal = goals.create_goal("Alone", duration="one_time")
    graph = work.get_goal_graph(goal["id"])
    assert graph["goal_id"] == goal["id"] and graph["current_revision"] == 1
    assert graph["status"] == "draft" and graph["depth_limit"] == GRAPH_DEPTH_LIMIT
    assert set(nodes(graph)) == {f"goal:{goal['id']}", f"revision:{goal['id']}:1"}
    assert edges(graph) == {
        (f"goal:{goal['id']}", f"revision:{goal['id']}:1", "has_revision")
    }
    root = nodes(graph)[f"goal:{goal['id']}"]["data"]
    assert root["depth"] == 0 and root["children_truncated"] is False
    assert work.get_goal_graph(goal["id"]) == graph
    assert WorkAPI(path).get_goal_graph(goal["id"]) == graph


def test_descendants_stop_at_depth_three_and_omit_deleted_children(workspace):
    _, goals, work, item, *_ = workspace
    root = goals.create_goal("Root")
    chain = [root]
    for depth in range(1, 5):
        chain.append(
            goals.create_goal(f"Depth {depth}", parent_goal_id=chain[-1]["id"])
        )
    deleted = goals.create_goal("Deleted", parent_goal_id=root["id"])
    work.create_work_item(deleted["id"], 1, item["operator_id"], "Never shown.")
    goals.delete_goal(deleted["id"])

    graph = work.get_goal_graph(root["id"])
    found = nodes(graph, "goal")
    assert set(found) == {f"goal:{goal['id']}" for goal in chain[:4]}
    for depth, goal in enumerate(chain[:4]):
        data = found[f"goal:{goal['id']}"]["data"]
        assert data["depth"] == depth
        assert data["children_truncated"] is (depth == GRAPH_DEPTH_LIMIT)
    assert not nodes(graph, "work_item")
    assert {
        (source, target) for source, target, kind in edges(graph) if kind == "child_of"
    } == {
        (f"goal:{child['id']}", f"goal:{parent['id']}")
        for parent, child in pairwise(chain[:4])
    }
    # A descendant can be read as its own root.
    assert f"goal:{chain[4]['id']}" in nodes(work.get_goal_graph(chain[3]["id"]))


def test_records_stay_on_the_revision_that_saved_them(workspace, tmp_path):
    _, goals, work, item, *_ = workspace
    goal = goals.create_goal("Revised", status="active", duration="one_time")
    first = work.create_work_item(goal["id"], 1, item["operator_id"], "First brief.")
    bare = work.create_attempt("bare", first["id"])
    goals.update_goal(goal["id"], title="Revised again")
    evidence = goals.record_observation(
        goal["id"], confirmation="I saw it.", retry_key="seen"
    )
    graph = work.get_goal_graph(goal["id"])
    assert graph["current_revision"] == 2
    found = edges(graph)
    assert (
        f"revision:{goal['id']}:1",
        f"work_item:{first['id']}",
        "delegated_as",
    ) in found
    assert (
        f"revision:{goal['id']}:2",
        f"evidence:{evidence['evidence_id']}",
        "has_evidence",
    ) in found
    assert nodes(graph)[f"evidence:{evidence['evidence_id']}"]["data"] == evidence
    # No launch, execution, artifact or worker call is implied for a bare attempt.
    assert {
        (source, kind) for source, _, kind in found if source == f"attempt:{bare['id']}"
    } == set()
    assert not nodes(graph, "launch") and not nodes(graph, "execution")
    assert not nodes(graph, "artifact")


def test_delivered_goal_links_records_and_every_call_in_its_runs(workspace, tmp_path):
    path, goals, work, item, *_ = workspace
    goals.skills.import_catalog(read_skill_catalog())
    goal = goals.create_goal(
        "Hello world bash CLI script", status="active", duration="one_time"
    )
    other = goals.create_goal("Unrelated", status="active", duration="one_time")
    work_item = work.create_work_item(
        goal["id"], 1, item["operator_id"], "Write hello.sh."
    )
    run = goals.start_run(operator_name="Builder")
    unrelated_run = goals.start_run(operator_name="Builder")
    audited(
        goals,
        unrelated_run,
        "get_goal_work",
        lambda call: work.get_goal_work(other["id"], call=call),
        lambda result: {"returned_work_read": result},
        target_goal_id=other["id"],
    )

    skills = goals.skills.list_skills()
    audited(
        goals,
        run,
        "list_skills",
        lambda _call: skills,
        lambda result: {
            "returned_skills": [
                {"id": skill["id"], "revision": skill["revision"]} for skill in result
            ]
        },
    )
    planning = next(skill for skill in skills if skill["id"] == "goal-planning")
    audited(
        goals,
        run,
        "read_skill",
        lambda _call: goals.skills.read_skill("goal-planning", planning["revision"]),
        lambda result: {
            "returned_skills": [{"id": result["id"], "revision": result["revision"]}]
        },
        target_skill_id="goal-planning",
        target_revision=planning["revision"],
    )
    audited(
        goals,
        run,
        "list_goals",
        lambda _call: goals.list_goals(),
        lambda result: {
            "returned_goals": [
                {**goal_reference(g["id"], g["revision"]), "status": g["status"]}
                for g in result
            ]
        },
    )
    audited(
        goals,
        run,
        "get_worker_options",
        lambda call: work.get_worker_options(call=call),
        lambda result: {"returned_work_read": result},
    )
    audited(
        goals,
        run,
        "get_goal_work",
        lambda call: work.get_goal_work(goal["id"], call=call),
        lambda result: {"returned_work_read": result},
        target_goal_id=goal["id"],
    )
    artifact = deliver(work, work_item, tmp_path / "hello", "hello-attempt")
    read, _ = audited(
        goals,
        run,
        "read_work_artifact",
        lambda call: work.read_work_artifact(artifact["id"], call=call),
        lambda result: {"returned_work_read": result},
        target_artifact_id=artifact["id"],
    )
    failed_read = goals.start_tool_call(
        run["id"], "read_work_artifact", target_artifact_id=artifact["id"]
    )
    goals.finish_tool_call(failed_read, "failed")
    review_call, review = audited(
        goals,
        run,
        "record_artifact_review",
        lambda call: goals.record_artifact_review(
            goal["id"], 1, artifact["id"], "Prints the greeting.", call=call
        ),
        lambda result: {
            "returned_goals": [
                goal_reference(goal["id"], 1, observation_ids=[result["evidence_id"]])
            ]
        },
        target_goal_id=goal["id"],
        target_revision=1,
        target_artifact_id=artifact["id"],
    )
    _, decision = audited(
        goals,
        run,
        "complete_goal",
        lambda call: goals.complete_goal(
            goal["id"],
            1,
            rationale="Reviewed artifact.",
            evidence_ids=[review["evidence_id"]],
            call=call,
        ),
        lambda result: {
            "returned_goals": [
                goal_reference(
                    goal["id"],
                    1,
                    decision={
                        "event_id": result["event_id"],
                        "evidence_ids": result["evidence_ids"],
                        "statement_evidence_id": None,
                    },
                )
            ]
        },
        target_goal_id=goal["id"],
        target_revision=1,
    )
    inspection, _ = audited(
        goals,
        run,
        "inspect_attempt_execution",
        lambda call: work.review_attempt_execution(artifact["attempt_id"], call=call),
        lambda result: {"returned_work_read": dict(result)},
        target_attempt_id=artifact["attempt_id"],
    )
    audited(
        goals,
        run,
        "get_goal_work",
        lambda call: work.get_goal_work(other["id"], call=call),
        lambda result: {"returned_work_read": result},
        target_goal_id=other["id"],
    )

    before = snapshot(path)
    graph = work.get_goal_graph(goal["id"])
    assert snapshot(path) == before
    found = nodes(graph)
    link = edges(graph)
    assert all(edge["from"] in found and edge["to"] in found for edge in graph["edges"])

    # Every call in the linked run appears once, exactly as get_run shows it.
    run_history = goals.get_run(run["id"])
    assert {
        node_id: node["data"] for node_id, node in nodes(graph, "call").items()
    } == {f"call:{run['id']}:{c['sequence']}": c for c in run_history["calls"]}
    assert f"run:{unrelated_run['id']}" not in found
    assert f"goal:{other['id']}" not in found
    concerns = {
        int(source.split(":")[2]): edge.get("data", {}).get("relationship")
        for edge in graph["edges"]
        if edge["type"] == "concerns"
        for source in [edge["from"]]
    }
    tools = {c["sequence"]: c["tool"] for c in run_history["calls"]}
    assert {tools[sequence] for sequence in concerns} == {
        "list_goals",
        "get_goal_work",
        "read_work_artifact",
        "record_artifact_review",
        "complete_goal",
        "inspect_attempt_execution",
    }
    assert concerns[3] == "listed"
    # The run's untargeted calls and its read of another goal share the run only.
    assert sorted(tools[sequence] for sequence in set(tools) - set(concerns)) == [
        "get_goal_work",
        "get_worker_options",
        "list_skills",
        "read_skill",
    ]
    assert set(nodes(graph, "skill")) == {
        f"skill:{skill['id']}:{skill['revision']}" for skill in skills
    }
    assert (
        f"call:{run['id']}:2",
        f"skill:goal-planning:{planning['revision']}",
        "returned_skill",
    ) in link

    attempt_node = f"attempt:{artifact['attempt_id']}"
    artifact_node = f"artifact:{artifact['id']}"
    evidence_node = f"evidence:{review['evidence_id']}"
    decision_node = f"decision:{decision['event_id']}"
    revision_node = f"revision:{goal['id']}:1"
    executions = nodes(graph, "execution")
    assert len(executions) == 1
    (execution_node,) = executions
    assert executions[execution_node]["data"]["inspection"]["availability"] == (
        inspection_availability := "unbound"
    )
    assert executions[execution_node]["label"] == inspection_availability
    for expected in (
        (f"goal:{goal['id']}", revision_node, "has_revision"),
        (revision_node, f"work_item:{work_item['id']}", "delegated_as"),
        (f"work_item:{work_item['id']}", attempt_node, "attempted_by"),
        (attempt_node, artifact_node, "produced"),
        (artifact_node, evidence_node, "reviewed_in"),
        (decision_node, evidence_node, "cites"),
        (decision_node, revision_node, "completes"),
        (attempt_node, execution_node, "observed_as"),
        (
            f"call:{inspection['run_id']}:{inspection['sequence']}",
            execution_node,
            "committed",
        ),
        (f"call:{read['run_id']}:{read['sequence']}", artifact_node, "read"),
        (f"call:{run['id']}:3", revision_node, "read"),
        (f"call:{run['id']}:5", f"work_item:{work_item['id']}", "read"),
        (f"grant:worker:{artifact['grant_id']}", artifact_node, "authorized"),
        (f"operator:{item['operator_id']}", f"run:{run['id']}", "made"),
        (f"run:{run['id']}", f"call:{run['id']}:1", "contains"),
        (f"call:{run['id']}:1", f"call:{run['id']}:2", "next"),
    ):
        assert expected in link, expected
    for call in (failed_read, review_call):
        assert (
            f"call:{call['run_id']}:{call['sequence']}",
            artifact_node,
            "read",
        ) not in link
    reviewed = next(
        edge
        for edge in graph["edges"]
        if (edge["from"], edge["to"], edge["type"])
        == (artifact_node, evidence_node, "reviewed_in")
    )
    assert reviewed["data"] == {
        "content_read": f"call:{read['run_id']}:{read['sequence']}"
    }

    worker_calls = work.review_worker_calls(artifact["attempt_id"])["calls"]
    assert [
        node["data"]
        for node in sorted(
            nodes(graph, "worker_call").values(),
            key=lambda node: int(node["id"].rsplit(":", 1)[1]),
        )
    ] == worker_calls
    submitted = [source for source, target, kind in link if kind == "submitted"]
    assert len(submitted) == 1 and (submitted[0], artifact_node, "submitted") in link
    assert work.get_goal_graph(goal["id"]) == graph


def test_launch_and_its_observation_hang_off_the_attempt(ready_launch):
    _, goals, work, item, attempt_id, _, _, run = ready_launch
    reader = goals.start_run()
    early_call, _ = audited(
        goals,
        reader,
        "inspect_attempt_execution",
        lambda call: work.review_attempt_execution(attempt_id, call=call),
        lambda result: {"returned_work_read": dict(result)},
        target_attempt_id=attempt_id,
    )
    launch_call, result = audited(
        goals,
        run,
        "launch_attempt",
        lambda call: work.launch_attempt(attempt_id, call=call),
        lambda result: {"returned_launch": result},
        target_attempt_id=attempt_id,
    )
    inspect_call, _ = audited(
        goals,
        reader,
        "inspect_attempt_execution",
        lambda call: work.review_attempt_execution(attempt_id, call=call),
        lambda result: {"returned_work_read": dict(result)},
        target_attempt_id=attempt_id,
    )
    graph = work.get_goal_graph(item["goal_id"])
    launch_node = f"launch:{attempt_id}"
    execution_node = f"execution:{inspect_call['run_id']}:{inspect_call['sequence']}"
    assert nodes(graph)[launch_node]["data"] == result["launch"]
    found = edges(graph)
    for expected in (
        (f"attempt:{attempt_id}", launch_node, "launched_as"),
        (
            f"call:{launch_call['run_id']}:{launch_call['sequence']}",
            launch_node,
            "committed",
        ),
        (launch_node, execution_node, "observed_as"),
        (
            f"attempt:{attempt_id}",
            f"execution:{early_call['run_id']}:{early_call['sequence']}",
            "observed_as",
        ),
    ):
        assert expected in found, expected


def test_two_saved_execution_observations_are_separate_nodes(workspace):
    _, goals, work, item, attempt, _ = workspace
    run = goals.start_run()
    calls = [
        audited(
            goals,
            run,
            "inspect_attempt_execution",
            lambda call: work.review_attempt_execution(attempt["id"], call=call),
            lambda result: {"returned_work_read": dict(result)},
            target_attempt_id=attempt["id"],
        )[0]
        for _ in range(2)
    ]
    graph = work.get_goal_graph(item["goal_id"])
    assert set(nodes(graph, "execution")) == {
        f"execution:{call['run_id']}:{call['sequence']}" for call in calls
    }
    for call in calls:
        assert (
            f"attempt:{attempt['id']}",
            f"execution:{call['run_id']}:{call['sequence']}",
            "observed_as",
        ) in edges(graph)


def test_graph_read_is_audited_by_node_id_and_excludes_itself(workspace):
    path, goals, work, item, *_ = workspace
    goal_id = item["goal_id"]
    run = goals.start_run()
    call = goals.start_tool_call(run["id"], "get_goal_graph", target_goal_id=goal_id)
    graph = work.get_goal_graph(goal_id, call=call)
    own = f"call:{call['run_id']}:{call['sequence']}"
    assert own not in nodes(graph)
    goals.finish_tool_call(call, "returned", history_result=graph)
    assert goals.get_run(run["id"])["calls"][-1]["returned_history"] == {
        "goal_id": goal_id,
        "node_ids": [node["id"] for node in graph["nodes"]],
    }
    later = work.get_goal_graph(goal_id)
    assert (own, f"goal:{goal_id}", "concerns") in edges(later)
    assert next(
        edge
        for edge in later["edges"]
        if edge["from"] == own and edge["type"] == "concerns"
    )["data"] == {"relationship": "requested"}

    other = goals.create_goal("Other")
    wrong = goals.start_tool_call(
        run["id"], "get_goal_graph", target_goal_id=other["id"]
    )
    before = snapshot(path)
    with pytest.raises(WorkAuthorizationError):
        work.get_goal_graph(goal_id, call=wrong)
    with pytest.raises(GoalValidationError, match="requested target"):
        goals.finish_tool_call(wrong, "returned", history_result=graph)
    goals.finish_tool_call(wrong, "failed")
    assert snapshot(path) == before


def test_unknown_deleted_and_invalid_roots_are_rejected(workspace):
    _, goals, work, *_ = workspace
    gone = goals.create_goal("Gone")
    goals.delete_goal(gone["id"])
    for goal_id in (gone["id"], 9999):
        with pytest.raises(GoalNotFoundError):
            work.get_goal_graph(goal_id)
    with pytest.raises(GoalValidationError):
        work.get_goal_graph(0)


def test_http_graph_matches_the_model(workspace):
    path, _, work, item, *_ = workspace
    with TestClient(create_app(path)) as client:
        response = client.get(f"/goals/{item['goal_id']}/graph")
        assert response.status_code == 200
        assert response.json() == work.get_goal_graph(item["goal_id"])
        assert client.get("/goals/9999/graph").status_code == 404
        assert client.get("/goals/0/graph").status_code == 422
    assert GoalAPI(path).get_goal(item["goal_id"])["revision"] == 1
