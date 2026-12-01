# Slice 32 — Close two audit gaps found reviewing Goal 1

Goal 1 ("File permission watchdog with health and metrics endpoints") was
delegated, attempted three times, reviewed and completed on 2026-12-01. Its
goal graph does not show which skills the worker received or why recorded
calls were denied. This slice saves both facts so a later reader can
reconstruct them from the audit alone.

Inputs, captured after completion at the revision in the dump header:

- [Goal 1 graph](SLICE32_GOAL1_GRAPH.json): the full `get_goal_graph(1)` result
  after completion (status `completed`, 80 nodes, 202 edges).
- [Workspace DB dump](SLICE32_DB_DUMP.sql): `.harness/goals.sqlite3` as SQL.
  `work_attempt_grants.credential_hash` is redacted. Artifact bytes are exact,
  and restoring with `sqlite3 fresh.sqlite3 < SLICE32_DB_DUMP.sql` reproduces
  all three artifact SHA-256 values.

Timeline (UTC), for orientation:

| Time | Record | Fact |
|---|---|---|
| 09:21:00 | `run:1` | Operator session starts. Catalog imported at `775a7f1`, without `ponytail`. |
| 09:24:02 | `call:1:7` | `delegate_work` denied. No reason saved. `call:1:8` succeeds. |
| 09:25:23 | `worker_call:harness-84d1…:4` | Second `submit_work_result` denied (one path per attempt). |
| 09:43:32 | git `025838c` | `ponytail` r1 committed. |
| 09:44:57 | `worker_call:harness-af1b…:3` | `read_skill("ponytail", 1)` denied. The skill is not in the DB yet. |
| 09:46:29 | `run:2` | New session imports `025838c`, which adds `ponytail` (snapshot 6). |
| 09:51:21 | `worker_call:harness-94ad…:4` | `read_skill` returns. The graph does not say which skill. |
| 10:07–10:08 | `evidence:1-3`, `decision:4` | Reviews recorded and the goal completed, citing evidence 3. |

## Changes

- [x] **G1. Link worker skill reads to the skills they returned.**
  `worker_calls.arguments` holds `{"id": "ponytail", "revision": 1}`, but no
  `returned_skill` edge leaves a `worker_call` node. Save the skill IDs and
  revisions returned by worker `list_skills` and `read_skill` calls, following
  the operator `run_call_skills` pattern (record what was returned, not what
  was asked). Use them for the existing `returned_skill` graph edges.
- [x] **G2. Record reason codes for the denials reproduced in Goal 1.**
  `worker_calls.error` stores only the exception class, and `run_calls` has
  no error column. Save a fixed, non-payload reason code for the reproduced
  paths: `skill_not_in_catalog` (`worker_call:harness-af1b…:3`) and
  `path_already_submitted` (`worker_call:harness-84d1…:4`). Project it into
  `get_run`, `list_worker_calls` and the graph. Rows the audit never captured
  a reason for, including `call:1:7`, stay unknown. Add a code only when a
  real case needs one. Keep the rule that supplied payloads are never stored
  (`record_worker_failure`).

## Cut from this slice

- **G3, G5:** the docs already explain how to pick up a newly committed skill
  and why an abrupt disconnect can leave a run `unfinished`. Behavior
  unchanged.
- **G4, G6:** keep explicit `inspect_attempt_execution` and the current
  credential retry contract. Revisit both together when Harness needs to
  capture exits without an operator inspecting the attempt.
- **G7:** `artifact_review.reviewer_operator_id` already records the
  reviewer. A top-level submitter field would duplicate it for a consumer we
  have not identified.

## Considered, no code change

- **Catalog noise:** `list_skills` links to unrelated skills (`chess-rules`,
  `go-testing`). That is the Slice 31 contract (record what was returned).
  Filtering belongs in the UI.
- **No responsible operator:** goal 1 has `operator: null`. Delegation,
  launch and completion ran on standing registration
  (`completion_grant_id: null`), which is allowed.
- **Goal and brief drift:** revise the goal before delegating a stricter
  brief. Add this to `docs/operator.md` only if the guide does not already
  say so.
- **Completion without execution:** decision 4 cites only a code review, and
  its rationale says so. Completion is the operator's judgment.

## Verification and acceptance

- [x] One deterministic MCP test on a temporary SQLite workspace, written to
  fail first. Through the shipped MCP server, it drives a worker `read_skill`
  that returns a skill and the two reproduced denials, then checks the saved
  audit and the graph:
  - the worker call has a `returned_skill` edge to `skill:<id>:<rev>`;
  - each denial carries its reason code in `get_run`, `list_worker_calls`
    and the graph;
  - a denial saved without a reason reads as unknown.
- [x] Run `make check` and `make test`. Report live Nomad and local-agent
  checks separately.
- [x] After implementation, create and run `SLICE32_EVIDENCE.sh` and capture
  its output in `SLICE32_EVIDENCE.md`.

## Handoff

Implemented. [Evidence](SLICE32_EVIDENCE.md).

- Schema: `worker_calls.reason` (CHECK-limited to the two codes, denied rows
  only) and `worker_call_skills`, mirroring `run_call_skills`. This is an
  incompatible change: start in a fresh workspace directory. The live Goal 1
  workspace predates it, so its rows have no reasons or worker skill links.
- `WorkerCallSummary` (`list_worker_calls`, its saved `get_run` work read and
  graph `worker_call` nodes) gains `reason` and `returned_skills`. `reason:
  null` means unknown. `returned_skills` is a list only for returned
  `list_skills`/`read_skill` calls, as for operator calls.
- `WorkAuthorizationError` and `WorkConflictError` take an optional
  `reason=`; only the two reproduced raise sites set one.
- Operator `run_calls` still has no reason field, so `call:1:7` stays unknown.
- Verified: `make test` and the focused MCP test pass. `make check` fails only
  on the existing SIM115 finding in `workers/worker_runtime.py`. Not run: live
  Nomad and local-agent checks.

Findings come from goal 1 in the live workspace, read through MCP
(`get_goal_work`, `list_worker_calls`, `inspect_attempt_execution`,
`get_goal_graph`) and read-only `sqlite3` queries. Nobody executed the
artifact code: the reviewing session was blocked from running it.
