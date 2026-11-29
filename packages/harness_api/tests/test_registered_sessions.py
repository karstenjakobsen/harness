"""Standing local authority is bound to a registration, never its reusable name."""

import sqlite3
from contextlib import closing

import pytest

from harness_api import (
    OPERATOR_WRITE_TOOLS,
    GoalAPI,
    GoalConflictError,
    GoalNotFoundError,
    GoalStorageError,
    GoalValidationError,
    OperatorAPI,
    UserAPI,
)


@pytest.fixture
def registered(tmp_path):
    path = tmp_path / "workspace.db"
    api = GoalAPI(path)
    operators = OperatorAPI(path)
    operator = operators.register_operator("planner")
    run = api.start_run(operator_name="planner")
    return path, api, operators, operator, run["id"]


def create(api, run, key="root", title="Library"):
    return api.create_delegated_goal(
        title,
        call=api.start_tool_call(run, "create_goal"),
        retry_key=key,
    )


def test_named_start_resolves_only_one_active_owner_registration(registered):
    path, api, operators, operator, run = registered
    assert api.get_run(run)["operator_id"] == operator["id"]
    assert api.get_run_write_tools(run) == OPERATOR_WRITE_TOOLS
    for name in ("missing", " ", ""):
        with pytest.raises(GoalValidationError):
            api.start_run(operator_name=name)
    other = UserAPI(path).create_user("other")
    operators.register_operator("elsewhere", other["id"])
    operators.register_operator("planner", other["id"])
    assert api.start_run(operator_name="planner")["operator_id"] == operator["id"]
    with pytest.raises(GoalValidationError):
        api.start_run(operator_name="elsewhere")
    operators.register_operator("planner")
    with pytest.raises(GoalValidationError, match="exactly one"):
        api.start_run(operator_name="planner")
    grant = api.grant_definition("create_goal", operator["id"])
    with pytest.raises(GoalValidationError):
        api.start_run(operator_name="planner", definition_grant_id=grant["id"])
    api.finish_run(run, "succeeded")
    assert api.get_run_write_tools(run) == ()
    with pytest.raises(GoalConflictError):
        create(api, run)


def test_creation_retries_follow_registration_across_runs_and_reopen(registered):
    path, api, operators, operator, run = registered
    first = create(api, run)
    second_run = GoalAPI(path).start_run(operator_name="planner")["id"]
    assert create(GoalAPI(path), second_run) == first
    assert api.get_run(second_run)["calls"][0]["retrieved_revision"] == {
        "goal_id": first["goal_id"],
        "revision": 1,
    }
    with pytest.raises(GoalConflictError, match="different goal"):
        create(api, second_run, title="Different")
    # Scoped keys and other registrations retain independent namespaces.
    grant = api.grant_definition("create_goal", operator["id"])
    scoped = api.start_run(definition_grant_id=grant["id"])["id"]
    assert create(api, scoped)["goal_id"] != first["goal_id"]
    operators.register_operator("other")
    other = api.start_run(operator_name="other")["id"]
    assert create(api, other)["goal_id"] != first["goal_id"]
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT count(*) FROM goal_definition_grants").fetchone() == (
            1,
        )
        assert db.execute("SELECT count(*) FROM goal_creation_retries").fetchone() == (
            3,
        )
    operators.unregister_operator(operator["id"])
    replacement = operators.register_operator("planner")
    assert replacement["id"] != operator["id"]
    before = api.list_goals()
    for old_run in (run, second_run):
        assert api.get_run_write_tools(old_run) == ()
        for key in ("root", "new"):
            with pytest.raises(GoalValidationError, match="inactive"):
                create(api, old_run, key)
    assert api.list_goals() == before
    fresh = api.start_run(operator_name="planner")["id"]
    assert create(api, fresh)["goal_id"] not in [g["id"] for g in before]


def test_registered_definitions_validate_call_target_revision_and_parent(registered):
    path, api, operators, operator, run = registered
    parent = api.create_goal("Owner parent")
    child_call = api.start_tool_call(
        run, "create_subgoal", target_goal_id=parent["id"], target_revision=1
    )
    request = {
        "call": child_call,
        "retry_key": "child",
        "success_criteria": "Membership",
    }
    with pytest.raises(GoalValidationError, match="does not match"):
        api.create_delegated_subgoal(parent["id"], 2, "Child", **request)
    child = api.create_delegated_subgoal(parent["id"], 1, "Child", **request)
    assert api.get_goal(child["goal_id"])["parent_goal_id"] == parent["id"]
    assert child["status"] == "draft"
    call = api.start_tool_call(
        run, "revise_goal", target_goal_id=parent["id"], target_revision=1
    )
    result = api.revise_delegated_goal(parent["id"], 1, title="Revised", call=call)
    assert result["revision"] == 2
    with pytest.raises(GoalConflictError, match="Stale"):
        api.create_delegated_subgoal(
            parent["id"],
            1,
            "Child",
            **{
                **request,
                "call": api.start_tool_call(
                    run,
                    "create_subgoal",
                    target_goal_id=parent["id"],
                    target_revision=1,
                ),
            },
        )
    foreign_owner = UserAPI(path).create_user("foreign")["id"]
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute(
            "UPDATE goals SET owner_user_id = ? WHERE id = ?",
            (foreign_owner, parent["id"]),
        )
    foreign_call = api.start_tool_call(
        run, "revise_goal", target_goal_id=parent["id"], target_revision=2
    )
    with pytest.raises(GoalNotFoundError):
        api.revise_delegated_goal(parent["id"], 2, title="Foreign", call=foreign_call)
    operators.unregister_operator(operator["id"])
    with pytest.raises(GoalValidationError, match="inactive"):
        api.revise_delegated_goal(
            child["goal_id"],
            1,
            title="Denied",
            call=api.start_tool_call(
                run, "revise_goal", target_goal_id=child["goal_id"], target_revision=1
            ),
        )
    assert api.get_goal(child["goal_id"])["revision"] == 1


def test_registered_creation_rolls_back_goal_retry_and_audit_link(registered):
    path, api, _, _, run = registered
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute(
            "CREATE TRIGGER fail_link BEFORE INSERT ON run_call_revisions BEGIN SELECT RAISE(ABORT, 'forced'); END"
        )
        with pytest.raises(GoalStorageError):
            create(api, run)
        assert api.list_goals() == []
        assert db.execute("SELECT count(*) FROM goal_creation_retries").fetchone() == (
            0,
        )
        assert api.get_run(run)["calls"][0]["committed_revision"] is None
        db.execute("DROP TRIGGER fail_link")
    assert create(api, run)["revision"] == 1
