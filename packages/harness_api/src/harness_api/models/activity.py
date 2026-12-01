"""Persist tool attempts and the references exposed in their results."""

import json
import sqlite3
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import asdict
from hashlib import sha256
from typing import Any, Literal, NotRequired, TypedDict

from . import GoalStatus

type HarnessTool = Literal[
    "list_goals",
    "get_goal_tree",
    "get_goal_progress",
    "get_goal_activity",
    "get_run",
    "list_skills",
    "read_skill",
    "complete_goal",
    "create_goal",
    "create_subgoal",
    "revise_goal",
    "delegate_work",
    "prepare_attempt",
    "launch_attempt",
    "get_goal_work",
    "inspect_attempt_execution",
    "read_work_artifact",
    "get_worker_options",
    "record_artifact_review",
    "list_worker_calls",
    "get_goal_graph",
]
type DefinitionAction = Literal[
    "create_goal", "create_subgoal", "revise_goal", "plan_goals"
]
# MCP write tools each definition action authorizes. A planning grant covers
# top-level creation and children of goals saved under that same grant.
DEFINITION_ACTION_TOOLS: dict[DefinitionAction, tuple[HarnessTool, ...]] = {
    "create_goal": ("create_goal",),
    "create_subgoal": ("create_subgoal",),
    "revise_goal": ("revise_goal",),
    "plan_goals": ("create_goal", "create_subgoal"),
}
OPERATOR_WRITE_TOOLS: tuple[HarnessTool, ...] = (
    "complete_goal",
    "record_artifact_review",
    "create_goal",
    "create_subgoal",
    "revise_goal",
    "prepare_attempt",
    "launch_attempt",
    "delegate_work",
)
type RunOutcome = Literal["unfinished", "succeeded", "failed"]
type CallOutcome = Literal["unfinished", "returned", "denied", "failed"]
type CallRelationship = Literal[
    "listed",
    "descendant",
    "requested",
    "completion_target",
    "creation_result",
    "revision_target",
]


class CallReference(TypedDict):
    run_id: int
    sequence: int


class SkillReference(TypedDict):
    id: str
    revision: int


class DecisionReference(TypedDict):
    event_id: int
    evidence_ids: list[int]
    statement_evidence_id: int | None


class RevisionReference(TypedDict):
    goal_id: int
    revision: int


class DefinitionGrant(TypedDict):
    id: int
    operator_id: int
    action: DefinitionAction
    goal_id: int | None


class GoalResultReference(TypedDict):
    goal_id: int
    revision: int | None
    status: GoalStatus | None
    observation_ids: list[int]
    decision: DecisionReference | None


class CallReadReference(CallReference):
    outcome: CallOutcome
    committed_event_id: int | None
    retrieved_event_id: int | None
    committed_observation_id: NotRequired[int | None]
    retrieved_observation_id: NotRequired[int | None]
    committed_revision: RevisionReference | None
    retrieved_revision: RevisionReference | None
    committed_work_item_id: NotRequired[int | None]
    retrieved_work_item_id: NotRequired[int | None]
    work_read: NotRequired[dict | None]
    target_artifact_id: NotRequired[int | None]
    resolved_artifact_id: NotRequired[int | None]
    launch: NotRequired[dict | None]
    target_work_item_id: NotRequired[int | None]
    prepared_attempt_id: NotRequired[str | None]
    target_attempt_id: NotRequired[str | None]
    resolved_attempt_id: NotRequired[str | None]
    launch_grant_id: NotRequired[int | None]


class RunReadReference(TypedDict):
    run_id: int
    outcome: RunOutcome
    calls: list[CallReadReference]


class CallActivity(CallReference):
    kind: Literal["call"]
    at: str
    tool: HarnessTool
    outcome: CallOutcome
    relationship: CallRelationship


class RevisionReadReference(TypedDict):
    kind: Literal["revision"]
    revision: int
    committing_call: CallReference | None


class ObservationReadReference(TypedDict):
    kind: Literal["observation"]
    evidence_id: int


class DecisionReadReference(DecisionReference):
    kind: Literal["decision"]
    committing_call: CallReference | None


type ActivityReadEntry = (
    RevisionReadReference
    | ObservationReadReference
    | DecisionReadReference
    | CallActivity
)


class ActivityReadReference(TypedDict):
    goal_id: int
    timeline: list[ActivityReadEntry]


class GraphReadReference(TypedDict):
    """Which records a graph read exposed, by stable node ID."""

    goal_id: int
    node_ids: list[str]


type HistoryReadReference = (
    ActivityReadReference | RunReadReference | GraphReadReference
)


class RunCall(CallReadReference):
    tool: HarnessTool
    target_goal_id: int | None
    target_revision: int | None
    target_run_id: int | None
    target_skill_id: str | None
    returned_skills: list[SkillReference] | None
    started_at: str
    finished_at: str | None
    returned_goals: list[GoalResultReference] | None
    returned_history: HistoryReadReference | None


class OperatorRun(TypedDict):
    id: int
    owner_user_id: int
    mode: Literal["advisory", "delegated"]
    operator_id: int | None
    completion_grant_id: int | None
    delegation_grant_id: int | None
    launch_grant_id: int | None
    granted_goal_id: int | None
    definition_grant: DefinitionGrant | None
    started_at: str
    finished_at: str | None
    outcome: RunOutcome
    calls: list[RunCall]


# Compatibility name: every run now carries the same nullable grant field.
WorkDelegationRun = OperatorRun


def run_read_reference(run: OperatorRun) -> RunReadReference:
    return RunReadReference(
        run_id=run["id"],
        outcome=run["outcome"],
        calls=[
            CallReadReference(
                run_id=call["run_id"],
                sequence=call["sequence"],
                outcome=call["outcome"],
                committed_event_id=call["committed_event_id"],
                retrieved_event_id=call["retrieved_event_id"],
                committed_revision=call["committed_revision"],
                retrieved_revision=call["retrieved_revision"],
                **work_result_reference(call),
            )
            for call in run["calls"]
        ],
    )


def work_read_reference(result: Mapping[str, Any]) -> dict:
    """Immutable artifact identity proves which bytes were exposed without duplicating them."""
    reference = dict(result)
    if "content_status" in reference:
        # Verify content before discarding it from the audit projection. Metadata
        # alone cannot prove that the transport exposed those immutable bytes.
        if reference["content_status"] == "available":
            text = reference.get("text")
            if not isinstance(text, str) or reference.get("encoding") != "utf-8":
                raise ValueError(
                    "The content representation does not match the artifact."
                )
            content = text.encode("utf-8")
            artifact = reference["artifact"]
            if (
                len(content) != reference["bytes_returned"]
                or len(content) != artifact["size_bytes"]
                or sha256(content).hexdigest() != artifact["sha256"]
            ):
                raise ValueError("The returned content does not match the artifact.")
        elif reference["content_status"] in ("too_large", "not_utf8"):
            if (
                reference.get("text") is not None
                or reference.get("encoding") is not None
                or reference.get("bytes_returned") != 0
            ):
                raise ValueError("Unavailable content must expose no bytes.")
        else:
            raise ValueError("Unknown artifact content representation.")
        reference.pop("text", None)
    return json.loads(json.dumps(reference, default=asdict))


def work_result_reference(call: CallReadReference) -> dict:
    return {
        key: call[key]
        for key in (
            "work_read",
            "committed_observation_id",
            "retrieved_observation_id",
            "target_work_item_id",
            "prepared_attempt_id",
            "target_artifact_id",
            "resolved_artifact_id",
            "committed_work_item_id",
            "retrieved_work_item_id",
            "launch",
            "target_attempt_id",
            "resolved_attempt_id",
            "launch_grant_id",
        )
        if key in call
    }


class RunNotFoundError(LookupError):
    def __init__(self, run_id: int) -> None:
        super().__init__(f"Run {run_id} was not found.")


def run_row(connection: sqlite3.Connection, run_id: int, owner_id: int) -> sqlite3.Row:
    row = connection.execute(
        """
        SELECT run.*, coalesce(run.standing_operator_id, grant.operator_id, definition.operator_id, delegation.operator_id, launch.operator_id) AS operator_id,
               coalesce(grant.goal_id, delegation.goal_id) AS granted_goal_id, definition.action AS definition_action,
               definition.goal_id AS definition_goal_id
        FROM operator_runs AS run
        LEFT JOIN goal_assignments AS grant ON grant.id = run.completion_grant_id
        LEFT JOIN goal_definition_grants AS definition ON definition.id = run.definition_grant_id
        LEFT JOIN work_delegation_grants AS delegation ON delegation.id = run.delegation_grant_id
        LEFT JOIN attempt_launch_grants AS launch ON launch.id = run.launch_grant_id
        WHERE run.id = ? AND run.owner_user_id = ?
        """,
        (run_id, owner_id),
    ).fetchone()
    if row is None:
        raise RunNotFoundError(run_id)
    return row


def run_record(row: sqlite3.Row, calls: list[RunCall]) -> OperatorRun:
    definition_grant = None
    if row["definition_grant_id"] is not None:
        definition_grant = DefinitionGrant(
            id=row["definition_grant_id"],
            operator_id=row["operator_id"],
            action=row["definition_action"],
            goal_id=row["definition_goal_id"],
        )
    return OperatorRun(
        id=row["id"],
        owner_user_id=row["owner_user_id"],
        mode="advisory" if row["operator_id"] is None else "delegated",
        operator_id=row["operator_id"],
        completion_grant_id=row["completion_grant_id"],
        delegation_grant_id=row["delegation_grant_id"],
        launch_grant_id=row["launch_grant_id"],
        granted_goal_id=row["granted_goal_id"],
        definition_grant=definition_grant,
        started_at=row["started_at"],
        finished_at=row["finished_at"],
        outcome=row["outcome"],
        calls=calls,
    )


def revision_reference(row: sqlite3.Row) -> RevisionReference | None:
    if row["revision_kind"] is None:
        return None
    return RevisionReference(
        goal_id=row["revision_goal_id"], revision=row["saved_revision"]
    )


def run_calls(
    connection: sqlite3.Connection, run_id: int, exclude_sequence: int | None
) -> list[RunCall]:
    skills: dict[int, list[SkillReference]] = defaultdict(list)
    for row in connection.execute(
        """SELECT ref.sequence, skill.skill_key, skill.revision FROM run_call_skills AS ref
           JOIN skill_revisions AS skill ON skill.id = ref.snapshot_id
           WHERE ref.run_id = ? ORDER BY ref.sequence, ref.position""",
        (run_id,),
    ):
        skills[row["sequence"]].append(
            SkillReference(id=row["skill_key"], revision=row["revision"])
        )
    results: dict[int, list[GoalResultReference]] = defaultdict(list)
    for row in connection.execute(
        "SELECT * FROM run_call_goals WHERE run_id = ? ORDER BY sequence, position",
        (run_id,),
    ):
        decision = None
        if row["decision_event_id"] is not None:
            decision = DecisionReference(
                event_id=row["decision_event_id"],
                evidence_ids=json.loads(row["cited_evidence_ids"]),
                statement_evidence_id=row["statement_evidence_id"],
            )
        results[row["sequence"]].append(
            GoalResultReference(
                goal_id=row["goal_id"],
                revision=row["revision"],
                status=row["status"],
                observation_ids=json.loads(row["observation_ids"]),
                decision=decision,
            )
        )
    return [
        RunCall(
            run_id=row["run_id"],
            sequence=row["sequence"],
            tool=row["tool"],
            **(
                {
                    "target_attempt_id": row["target_attempt_id"],
                    "resolved_attempt_id": row["resolved_attempt_key"],
                    "launch_grant_id": row["launch_grant_id"],
                    "launch": json.loads(row["launch_result"])
                    if row["launch_result"]
                    else (
                        {
                            "launch": {
                                "attempt_id": row["target_attempt_id"],
                                "nomad_address": row["launch_address"],
                                "job_id": row["launch_job"],
                                "grant_id": row["origin_grant"],
                                "operator_id": row["launch_operator"],
                                "admitted_at": row["admitted_at"],
                                "finalized_at": row["launch_finalized"],
                                "originating_call": {
                                    "run_id": row["origin_run"],
                                    "sequence": row["origin_sequence"],
                                },
                                "outcome": row["launch_outcome"],
                            },
                            "inspection": None,
                            "recovered": False,
                        }
                        if row["origin_run"] is not None
                        else None
                    ),
                }
                if row["tool"] == "launch_attempt"
                else {}
            ),
            **(
                {
                    "work_read": json.loads(row["work_read_result"])
                    if row["work_read_result"]
                    else None,
                    "target_artifact_id": row["target_artifact_id"],
                    "resolved_artifact_id": row["resolved_artifact_id"],
                    "target_attempt_id": row["target_attempt_id"],
                    "resolved_attempt_id": row["resolved_attempt_key"],
                }
                if row["tool"]
                in (
                    "get_goal_work",
                    "inspect_attempt_execution",
                    "read_work_artifact",
                    "get_worker_options",
                    "list_worker_calls",
                )
                else {}
            ),
            **(
                {
                    "target_artifact_id": row["target_artifact_id"],
                    "resolved_artifact_id": row["resolved_artifact_id"],
                    "committed_observation_id": row["committed_observation_id"],
                    "retrieved_observation_id": row["retrieved_observation_id"],
                }
                if row["tool"] == "record_artifact_review"
                else {}
            ),
            **(
                {
                    "target_work_item_id": row["target_work_item_id"],
                    "prepared_attempt_id": row["prepared_attempt_key"],
                }
                if row["tool"] == "prepare_attempt"
                else {}
            ),
            target_goal_id=row["target_goal_id"],
            target_revision=row["target_revision"],
            target_run_id=row["target_run_id"],
            target_skill_id=row["target_skill_id"],
            returned_skills=skills[row["sequence"]]
            if row["outcome"] == "returned"
            and row["tool"] in ("list_skills", "read_skill")
            else None,
            started_at=row["started_at"],
            finished_at=row["finished_at"],
            outcome=row["outcome"],
            committed_event_id=row["committed_event_id"],
            retrieved_event_id=row["retrieved_event_id"],
            committed_revision=revision_reference(row)
            if row["revision_kind"] == "committed"
            else None,
            retrieved_revision=revision_reference(row)
            if row["revision_kind"] == "retrieved"
            else None,
            **(
                {
                    "committed_work_item_id": row["work_item_id"]
                    if row["work_item_kind"] == "committed"
                    else None,
                    "retrieved_work_item_id": row["work_item_id"]
                    if row["work_item_kind"] == "retrieved"
                    else None,
                }
                if row["tool"] == "delegate_work"
                else {}
            ),
            returned_goals=results[row["sequence"]]
            if row["outcome"] == "returned"
            and row["returned_history"] is None
            and row["tool"]
            not in (
                "list_skills",
                "read_skill",
                "delegate_work",
                "launch_attempt",
                "prepare_attempt",
                "get_goal_work",
                "inspect_attempt_execution",
                "read_work_artifact",
                "get_worker_options",
                "list_worker_calls",
            )
            else None,
            returned_history=json.loads(row["returned_history"])
            if row["returned_history"] is not None
            else None,
        )
        for row in connection.execute(
            """
            SELECT call.*, resolved.attempt_key AS resolved_attempt_key, link.goal_id AS revision_goal_id, link.revision AS saved_revision,
                   link.kind AS revision_kind, work.work_item_id, work.kind AS work_item_kind,
                   run.launch_grant_id, launched.result AS launch_result, prepared.attempt_key AS prepared_attempt_key,
                   original.run_id AS origin_run, original.sequence AS origin_sequence, original.outcome AS launch_outcome,
                   original.grant_id AS origin_grant, original.admitted_at,
                   original.finalized_at AS launch_finalized, coalesce(origin_run.standing_operator_id, origin_grant.operator_id) AS launch_operator,
                   execution.nomad_address AS launch_address, execution.job_key AS launch_job, review.result AS work_read_result
            FROM run_calls AS call LEFT JOIN run_call_revisions AS link USING (run_id, sequence)
            LEFT JOIN run_call_work_items AS work USING (run_id, sequence)
            JOIN operator_runs AS run ON run.id = call.run_id
            LEFT JOIN work_attempts AS resolved ON resolved.id = call.resolved_attempt_id
            LEFT JOIN run_call_preparations AS preparation USING (run_id, sequence)
            LEFT JOIN work_attempts AS prepared ON prepared.id = preparation.attempt_id
            LEFT JOIN run_call_launches AS launched USING (run_id, sequence)
            LEFT JOIN attempt_launches AS original ON original.attempt_id = launched.attempt_id
            LEFT JOIN operator_runs AS origin_run ON origin_run.id = original.run_id
            LEFT JOIN attempt_launch_grants AS origin_grant ON origin_grant.id = original.grant_id
            LEFT JOIN work_attempt_executions AS execution ON execution.attempt_id = original.attempt_id
            LEFT JOIN run_call_work_reads AS review USING (run_id, sequence)
            WHERE call.run_id = ? AND call.sequence IS NOT ? ORDER BY call.sequence
            """,
            (run_id, exclude_sequence),
        )
    ]


def related_calls(
    connection: sqlite3.Connection,
    goal_id: int,
    owner_id: int,
    exclude_call: CallReference | None,
) -> tuple[list[CallActivity], dict[int, CallReference], dict[int, CallReference]]:
    rows = connection.execute(
        """
        WITH related(run_id, sequence) AS (
            SELECT run_id, sequence FROM run_calls WHERE resolved_goal_id = :goal_id
            UNION
            SELECT call.run_id, call.sequence FROM run_calls AS call
            JOIN work_items AS item ON item.id = call.target_work_item_id
            WHERE item.goal_id = :goal_id AND item.owner_user_id = :owner
            UNION
            SELECT run_id, sequence FROM run_call_work_reads WHERE goal_id = :goal_id
            UNION
            SELECT call.run_id, call.sequence FROM run_calls AS call
            JOIN work_artifacts AS artifact ON artifact.id = call.resolved_artifact_id
            JOIN work_items AS item ON item.id = artifact.work_item_id WHERE item.goal_id = :goal_id
            UNION
            SELECT call.run_id, call.sequence FROM run_calls AS call
            JOIN work_attempts AS attempt ON attempt.id = call.resolved_attempt_id
            JOIN work_items AS item ON item.id = attempt.work_item_id WHERE item.goal_id = :goal_id
            UNION
            SELECT run_id, sequence FROM run_call_goals WHERE goal_id = :goal_id
            UNION
            SELECT run_id, sequence FROM run_call_revisions WHERE goal_id = :goal_id
        )
        SELECT call.*, link.kind AS revision_kind, link.revision AS saved_revision
        FROM related JOIN run_calls AS call USING (run_id, sequence)
        JOIN operator_runs AS run ON run.id = call.run_id AND run.owner_user_id = :owner
        LEFT JOIN run_call_revisions AS link
            ON link.run_id = call.run_id AND link.sequence = call.sequence AND link.goal_id = :goal_id
        """,
        {"goal_id": goal_id, "owner": owner_id},
    )
    calls = []
    decision_commits = {}
    revision_commits = {}
    for row in rows:
        key = CallReference(run_id=row["run_id"], sequence=row["sequence"])
        if key == exclude_call:
            continue
        tool = row["tool"]
        if tool == "complete_goal":
            relationship = "completion_target"
        elif tool == "create_goal" or (
            tool == "create_subgoal" and row["target_goal_id"] != goal_id
        ):
            relationship = "creation_result"
        elif tool == "revise_goal":
            relationship = "revision_target"
        elif tool == "list_goals":
            relationship = "listed"
        elif (
            tool
            in (
                "launch_attempt",
                "inspect_attempt_execution",
                "read_work_artifact",
                "list_worker_calls",
            )
            or row["target_goal_id"] == goal_id
        ):
            relationship = "requested"
        else:
            relationship = "descendant"
        calls.append(
            CallActivity(
                **key,
                kind="call",
                at=row["started_at"],
                tool=tool,
                outcome=row["outcome"],
                relationship=relationship,
            )
        )
        if row["committed_event_id"] is not None:
            decision_commits[row["committed_event_id"]] = key
        if row["revision_kind"] == "committed":
            revision_commits[row["saved_revision"]] = key
    return calls, decision_commits, revision_commits


def save_result_references(
    connection: sqlite3.Connection,
    call: CallReference,
    goals: list[GoalResultReference],
) -> None:
    for position, goal in enumerate(goals):
        decision = goal["decision"]
        connection.execute(
            """
            INSERT INTO run_call_goals (
                run_id, sequence, position, goal_id, revision, status, observation_ids,
                decision_event_id, cited_evidence_ids, statement_evidence_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                call["run_id"],
                call["sequence"],
                position,
                goal["goal_id"],
                goal["revision"],
                goal["status"],
                json.dumps(goal["observation_ids"]),
                decision["event_id"] if decision else None,
                json.dumps(decision["evidence_ids"]) if decision else None,
                decision["statement_evidence_id"] if decision else None,
            ),
        )
