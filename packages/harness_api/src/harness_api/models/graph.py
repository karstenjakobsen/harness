"""Project a goal's saved records and audited calls as one node-and-edge graph."""

import json
import sqlite3
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal, NotRequired, TypedDict

from ..database import ADMIN_USER_ID
from . import GoalStatus
from .activity import CallReference, related_calls, run_calls, run_record, run_row
from .goals import Goal, GoalAPI

GRAPH_DEPTH_LIMIT = 3

type GraphNodeType = Literal[
    "goal",
    "revision",
    "work_item",
    "attempt",
    "launch",
    "execution",
    "artifact",
    "evidence",
    "decision",
    "run",
    "call",
    "operator",
    "grant",
    "skill",
    "worker_call",
]
type GraphEdgeType = Literal[
    "child_of",
    "has_revision",
    "has_evidence",
    "delegated_as",
    "attempted_by",
    "launched_as",
    "observed_as",
    "produced",
    "reviewed_in",
    "cites",
    "completes",
    "contains",
    "next",
    "made",
    "authorized",
    "concerns",
    "committed",
    "read",
    "returned_skill",
    "worker_called",
    "submitted",
]


class GraphNode(TypedDict):
    id: str
    type: GraphNodeType
    label: str
    at: str | None
    data: dict[str, Any]


GraphEdge = TypedDict(
    "GraphEdge",
    {
        "from": str,
        "to": str,
        "type": GraphEdgeType,
        "data": NotRequired[dict[str, Any]],
    },
)


class GoalGraph(TypedDict):
    goal_id: int
    current_revision: int | None
    status: GoalStatus
    depth_limit: int
    nodes: list[GraphNode]
    edges: list[GraphEdge]


def _call_id(call: Mapping[str, Any]) -> str:
    return f"call:{call['run_id']}:{call['sequence']}"


class _Builder:
    def __init__(self) -> None:
        self.nodes: dict[str, GraphNode] = {}
        self.edges: dict[tuple[str, str, str], GraphEdge] = {}

    def node(
        self,
        node_id: str,
        kind: GraphNodeType,
        label: str,
        at: str | None,
        data: Mapping[str, Any],
    ) -> None:
        self.nodes.setdefault(
            node_id,
            GraphNode(id=node_id, type=kind, label=label, at=at, data=dict(data)),
        )

    def edge(
        self,
        source: str,
        target: str,
        kind: GraphEdgeType,
        data: dict[str, Any] | None = None,
    ) -> None:
        edge = GraphEdge({"from": source, "to": target, "type": kind})
        if data is not None:
            edge["data"] = data
        self.edges.setdefault((source, target, kind), edge)

    def result(self) -> tuple[list[GraphNode], list[GraphEdge]]:
        # Call snapshots can reference records outside this goal's subtree.
        edges = [
            edge
            for key, edge in sorted(self.edges.items())
            if key[0] in self.nodes and key[1] in self.nodes
        ]
        nodes = sorted(
            self.nodes.values(), key=lambda node: (node["at"] or "", node["id"])
        )
        return nodes, edges


def _subtree(db: sqlite3.Connection, goal_id: int) -> list[sqlite3.Row]:
    """Visible goals to the depth limit, using get_goal_tree's visibility rule."""
    return db.execute(
        """
        WITH RECURSIVE subtree(id, depth) AS (
            SELECT id, 0 FROM goals
            WHERE id = :id AND owner_user_id = :owner AND deleted_at IS NULL
            UNION ALL
            SELECT child.id, subtree.depth + 1 FROM goals AS child
            JOIN subtree ON child.parent_goal_id = subtree.id
            WHERE child.owner_user_id = :owner AND child.deleted_at IS NULL
                AND subtree.depth < :limit
        )
        SELECT subtree.id, subtree.depth, subtree.depth = :limit AND EXISTS (
            SELECT 1 FROM goals AS child WHERE child.parent_goal_id = subtree.id
                AND child.owner_user_id = :owner AND child.deleted_at IS NULL
        ) AS truncated
        FROM subtree ORDER BY subtree.depth, subtree.id
        """,
        {"id": goal_id, "owner": ADMIN_USER_ID, "limit": GRAPH_DEPTH_LIMIT},
    ).fetchall()


def _add_goal_records(
    graph: _Builder,
    db: sqlite3.Connection,
    goal: Goal,
    depth: int,
    truncated: bool,
) -> None:
    goal_id = goal["id"]
    history = GoalAPI._goal_history(db, goal_id)
    node = f"goal:{goal_id}"
    graph.node(
        node,
        "goal",
        goal["title"] or f"Goal {goal_id}",
        history[0]["created_at"] if history else None,
        {**goal, "depth": depth, "children_truncated": truncated},
    )
    if goal["parent_goal_id"] is not None and depth > 0:
        graph.edge(node, f"goal:{goal['parent_goal_id']}", "child_of")
    for revision in history:
        revision_node = f"revision:{goal_id}:{revision['revision']}"
        definition = {
            key: value
            for key, value in revision.items()
            if key not in ("evidence", "completion")
        }
        graph.node(
            revision_node,
            "revision",
            f"Revision {revision['revision']}",
            revision["created_at"],
            definition,
        )
        graph.edge(node, revision_node, "has_revision")
        for evidence in revision["evidence"]:
            evidence_node = f"evidence:{evidence['evidence_id']}"
            graph.node(
                evidence_node,
                "evidence",
                evidence["source"],
                evidence["recorded_at"],
                evidence,
            )
            graph.edge(revision_node, evidence_node, "has_evidence")
            if (review := evidence.get("artifact_review")) is not None:
                graph.edge(
                    f"artifact:{review['artifact_id']}",
                    evidence_node,
                    "reviewed_in",
                    {"content_read": _call_id(review["content_read"])},
                )
                graph.edge(
                    f"grant:worker:{review['worker_grant_id']}",
                    f"artifact:{review['artifact_id']}",
                    "authorized",
                )
        if (decision := revision["completion"]) is not None:
            decision_node = f"decision:{decision['event_id']}"
            graph.node(
                decision_node,
                "decision",
                "Completion",
                decision["recorded_at"],
                decision,
            )
            graph.edge(decision_node, revision_node, "completes")
            for evidence_id in decision["evidence_ids"]:
                graph.edge(decision_node, f"evidence:{evidence_id}", "cites")


def _add_work_records(
    graph: _Builder,
    goal_work: Mapping[str, Any],
    worker_calls: Callable[[str], Sequence[Mapping[str, Any]]],
) -> None:
    for item in goal_work["items"]:
        item_node = f"work_item:{item['id']}"
        graph.node(
            item_node,
            "work_item",
            f"Work item {item['id']}",
            item["created_at"],
            {key: value for key, value in item.items() if key != "attempts"},
        )
        graph.edge(
            f"revision:{item['goal_id']}:{item['goal_revision']}",
            item_node,
            "delegated_as",
        )
        for attempt in item["attempts"]:
            attempt_node = f"attempt:{attempt['id']}"
            graph.node(
                attempt_node,
                "attempt",
                attempt["id"],
                attempt["created_at"],
                {
                    key: value
                    for key, value in attempt.items()
                    if key not in ("artifact", "launch")
                },
            )
            graph.edge(item_node, attempt_node, "attempted_by")
            if (saved := attempt.get("launch")) is not None:
                launch_node = f"launch:{attempt['id']}"
                graph.node(
                    launch_node,
                    "launch",
                    saved["outcome"],
                    saved["admitted_at"],
                    saved,
                )
                graph.edge(attempt_node, launch_node, "launched_as")
            if (artifact := attempt["artifact"]) is not None:
                artifact_node = f"artifact:{artifact['id']}"
                graph.node(
                    artifact_node,
                    "artifact",
                    artifact["relative_path"],
                    artifact["created_at"],
                    artifact,
                )
                graph.edge(attempt_node, artifact_node, "produced")
                grant_node = f"grant:worker:{artifact['grant_id']}"
                graph.node(
                    grant_node,
                    "grant",
                    f"worker grant {artifact['grant_id']}",
                    None,
                    {"kind": "worker", "id": artifact["grant_id"]},
                )
                graph.edge(grant_node, artifact_node, "authorized")
            previous = None
            for position, call in enumerate(worker_calls(attempt["id"]), start=1):
                call_node = f"worker_call:{attempt['id']}:{position}"
                graph.node(
                    call_node, "worker_call", call["tool"], call["started_at"], call
                )
                graph.edge(attempt_node, call_node, "worker_called")
                if previous is not None:
                    graph.edge(previous, call_node, "next")
                if call["artifact_id"] is not None:
                    graph.edge(
                        call_node, f"artifact:{call['artifact_id']}", "submitted"
                    )
                _link_skills(graph, call_node, call["returned_skills"])
                previous = call_node


def _add_executions(graph: _Builder, db: sqlite3.Connection, goal_id: int) -> None:
    """Saved observations only; the graph never contacts the scheduler."""
    for row in db.execute(
        """
        SELECT review.run_id, review.sequence, review.result
        FROM run_call_work_reads AS review
        JOIN run_calls AS call USING (run_id, sequence)
        JOIN operator_runs AS run ON run.id = call.run_id AND run.owner_user_id = ?
        WHERE review.goal_id = ? AND call.tool = 'inspect_attempt_execution'
        ORDER BY review.run_id, review.sequence
        """,
        (ADMIN_USER_ID, goal_id),
    ):
        observation = json.loads(row["result"])
        inspection = observation["inspection"]
        status = inspection["status"]
        node = f"execution:{row['run_id']}:{row['sequence']}"
        graph.node(
            node,
            "execution",
            status["state"] if status else inspection["availability"],
            observation["observed_at"],
            {
                "attempt_id": observation["attempt_id"],
                "observed_at": observation["observed_at"],
                "inspection": inspection,
                "call": CallReference(run_id=row["run_id"], sequence=row["sequence"]),
            },
        )
        attempt_id = observation["attempt_id"]
        source = (
            f"launch:{attempt_id}" if observation["launch"] else f"attempt:{attempt_id}"
        )
        graph.edge(source, node, "observed_as")
        graph.edge(_call_id(row), node, "committed")


def _add_call_links(graph: _Builder, call: Mapping[str, Any]) -> None:
    """Link a call only to records its own audit snapshot names."""
    node = _call_id(call)
    for kind in ("committed", "retrieved"):
        edge: Literal["committed", "read"] = (
            "committed" if kind == "committed" else "read"
        )
        if (revision := call.get(f"{kind}_revision")) is not None:
            graph.edge(
                node, f"revision:{revision['goal_id']}:{revision['revision']}", edge
            )
        if (event := call.get(f"{kind}_event_id")) is not None:
            graph.edge(node, f"decision:{event}", edge)
        if (observation := call.get(f"{kind}_observation_id")) is not None:
            graph.edge(node, f"evidence:{observation}", edge)
        if (item := call.get(f"{kind}_work_item_id")) is not None:
            graph.edge(node, f"work_item:{item}", edge)
    if (attempt := call.get("prepared_attempt_id")) is not None:
        graph.edge(node, f"attempt:{attempt}", "committed")
    if call["tool"] in ("list_goals", "get_goal_tree", "get_goal_progress"):
        for goal in call["returned_goals"] or []:
            graph.edge(node, f"goal:{goal['goal_id']}", "read")
            if goal["revision"] is not None:
                graph.edge(
                    node, f"revision:{goal['goal_id']}:{goal['revision']}", "read"
                )
            for evidence_id in goal["observation_ids"]:
                graph.edge(node, f"evidence:{evidence_id}", "read")
            if (decision := goal["decision"]) is not None:
                graph.edge(node, f"decision:{decision['event_id']}", "read")
    if call["outcome"] == "returned" and (work := call.get("work_read")) is not None:
        if call["tool"] == "get_goal_work":
            for item in work["items"]:
                graph.edge(node, f"work_item:{item['id']}", "read")
                for attempt in item["attempts"]:
                    graph.edge(node, f"attempt:{attempt['id']}", "read")
                    if attempt.get("launch") is not None:
                        graph.edge(node, f"launch:{attempt['id']}", "read")
                    if (artifact := attempt["artifact"]) is not None:
                        graph.edge(node, f"artifact:{artifact['id']}", "read")
        elif call["tool"] == "read_work_artifact":
            graph.edge(node, f"artifact:{work['artifact']['id']}", "read")
        elif call["tool"] in ("inspect_attempt_execution", "list_worker_calls"):
            graph.edge(node, f"attempt:{work['attempt_id']}", "read")
    if (launch := (call.get("launch") or {}).get("launch")) is not None:
        originated = launch["originating_call"] == {
            "run_id": call["run_id"],
            "sequence": call["sequence"],
        }
        graph.edge(
            node,
            f"launch:{launch['attempt_id']}",
            "committed" if originated else "read",
        )
    _link_skills(graph, node, call["returned_skills"])


def _link_skills(
    graph: _Builder, node: str, skills: Sequence[Mapping[str, Any]] | None
) -> None:
    for skill in skills or []:
        skill_node = f"skill:{skill['id']}:{skill['revision']}"
        graph.node(
            skill_node, "skill", f"{skill['id']} r{skill['revision']}", None, skill
        )
        graph.edge(node, skill_node, "returned_skill")


def _add_runs(
    graph: _Builder,
    db: sqlite3.Connection,
    concerns: Mapping[tuple[int, int], Mapping[int, str]],
    exclude_call: CallReference | None,
) -> None:
    for run_id in sorted({run for run, _ in concerns}):
        row = run_row(db, run_id, ADMIN_USER_ID)
        exclude = (
            exclude_call["sequence"]
            if exclude_call is not None and exclude_call["run_id"] == run_id
            else None
        )
        record = {
            key: value for key, value in run_record(row, []).items() if key != "calls"
        }
        run_node = f"run:{run_id}"
        graph.node(run_node, "run", f"Run {run_id}", record["started_at"], record)
        if (operator_id := record["operator_id"]) is not None:
            operator = db.execute(
                "SELECT name FROM operators WHERE id = ? AND owner_user_id = ?",
                (operator_id, ADMIN_USER_ID),
            ).fetchone()
            name = operator["name"] if operator else None
            operator_node = f"operator:{operator_id}"
            graph.node(
                operator_node,
                "operator",
                name or f"Operator {operator_id}",
                None,
                {"id": operator_id, "name": name},
            )
            graph.edge(operator_node, run_node, "made")
        definition = record["definition_grant"]
        grants = {
            "completion": record["completion_grant_id"],
            "delegation": record["delegation_grant_id"],
            "launch": record["launch_grant_id"],
            "definition": definition["id"] if definition else None,
        }
        for kind, grant_id in grants.items():
            if grant_id is None:
                continue
            grant_node = f"grant:{kind}:{grant_id}"
            graph.node(
                grant_node,
                "grant",
                f"{kind} grant {grant_id}",
                None,
                {"kind": kind, "id": grant_id},
            )
            graph.edge(grant_node, run_node, "authorized")
        previous = None
        for call in run_calls(db, run_id, exclude):
            node = _call_id(call)
            graph.node(node, "call", call["tool"], call["started_at"], call)
            graph.edge(run_node, node, "contains")
            if previous is not None:
                graph.edge(previous, node, "next")
            previous = node
            # Calls without a goal link stay unlinked rather than gaining one.
            for goal_id, relationship in concerns.get(
                (call["run_id"], call["sequence"]), {}
            ).items():
                graph.edge(
                    node, f"goal:{goal_id}", "concerns", {"relationship": relationship}
                )
            _add_call_links(graph, call)


def goal_graph(
    db: sqlite3.Connection,
    goal_id: int,
    *,
    goal_work: Callable[[int], Mapping[str, Any]],
    worker_calls: Callable[[str], Sequence[Mapping[str, Any]]],
    exclude_call: CallReference | None,
) -> GoalGraph:
    """Build the graph inside the caller's read transaction."""
    root = GoalAPI._get_goal(db, goal_id)
    graph = _Builder()
    concerns: dict[tuple[int, int], dict[int, str]] = {}
    for row in _subtree(db, goal_id):
        goal = root if row["depth"] == 0 else GoalAPI._get_goal(db, row["id"])
        _add_goal_records(graph, db, goal, row["depth"], bool(row["truncated"]))
        _add_work_records(graph, goal_work(row["id"]), worker_calls)
        _add_executions(graph, db, row["id"])
        calls, _, _ = related_calls(db, row["id"], ADMIN_USER_ID, exclude_call)
        for call in calls:
            concerns.setdefault((call["run_id"], call["sequence"]), {})[row["id"]] = (
                call["relationship"]
            )
    _add_runs(graph, db, concerns, exclude_call)
    nodes, edges = graph.result()
    return GoalGraph(
        goal_id=goal_id,
        current_revision=root["revision"],
        status=root["status"],
        depth_limit=GRAPH_DEPTH_LIMIT,
        nodes=nodes,
        edges=edges,
    )
