# Slice 31 — Read a goal's linked records as one graph

A named operator or the owner reads one goal and gets everything linked to
it as nodes and edges: revisions, child goals up to depth 3, work items,
attempts, launches, saved execution observations, artifacts, evidence,
decisions, and optionally the operator calls that saved them. A graph UI
can render the result without joining several reads. The graph is a read
projection over existing records. It adds no domain state, layout,
interpretation or scheduler I/O.

Deferred: the UI, client-side layout, depth as a caller option, live
scheduler refresh, pagination, and graphs across unrelated goals.

## Model operation

- [ ] Add `GoalAPI.get_goal_graph(goal_id, *, include_calls=False, call=None)`
  in a new `models/graph.py`, exported through `harness_api.__all__` with
  its result types. Read every included record in one read-only SQLite
  transaction so the nodes and edges come from a single snapshot. Keep it
  callable from a plain Python test without FastAPI, Click or MCP.
- [ ] Enforce the same owner visibility as `get_goal_tree` and
  `get_goal_activity` inside the model, for the root and every included
  descendant. Raise `GoalNotFoundError` for an unknown, deleted or
  invisible root. Never include a descendant the caller could not read
  through `get_goal_tree`.
- [ ] Walk child goals with a recursive query bounded at depth 3, with the
  root at depth 0. Give each goal node its `depth`. Give a goal at depth 3
  with saved children `children_truncated: true`, so the UI can request
  that goal as a new root. Omit soft-deleted goals.
- [ ] Reuse the existing record shapes and readers (`_goal`,
  `_goal_history`, `goal_evidence`, the `WorkAPI` item, attempt,
  preparation, launch and artifact readers, and `related_calls`) instead
  of new SQL for the same facts. Move a reader to a shared helper only
  when both models need it, and keep its validation unchanged.
- [ ] Build `execution` nodes only from saved `inspect_attempt_execution`
  observations in `run_call_work_reads`, one node per observation, with
  its `observed_at`, `availability`, state and exit code. Never call
  Nomad. An attempt with no saved observation gets no execution node,
  and the graph must not imply a worker exit.

## Result shape

- [ ] Return `{goal_id, current_revision, status, depth_limit: 3,
  generated_at, nodes, edges}`. Give each node `{id, type, label, at, data}`
  and each edge `{from, to, type, data?}`. Node IDs are
  `<type>:<native id>`, such as `goal:1`, `revision:1:2`, `work_item:4`,
  `attempt:<attempt id>`, `artifact:7`, `evidence:3`, `decision:2` and
  `call:<run>:<sequence>`. They stay stable across revisions and reads.
- [ ] Use these node types: `goal`, `revision`, `work_item`, `attempt`,
  `launch`, `execution`, `artifact`, `evidence`, `decision`, and, when
  `include_calls=true`, `call`, `run`, `operator` and `grant`. Put the
  existing record in `data` without renaming its fields. Keep the
  `submitted_by`, `observed_by` and `requested_by` attribution separate,
  with explicit nulls for unknown attribution.
- [ ] Use these edge types: `child_of`, `has_revision`, `delegated_as`
  (revision to work item), `attempted_by`, `launched_as`, `observed_as`,
  `produced`, `reviewed_in` (artifact to evidence, with the qualifying read
  call), `cites` (decision to evidence), `completes` (decision to revision),
  and, with calls, `committed`, `read`, `made` and `authorized`. Tie every
  revision-bound record to the exact revision it recorded, not the current
  one.
- [ ] Order nodes by `at`, then `id`, and edges by `from`, `to` and `type`,
  so identical state returns identical output. Return no positions or
  styling.

## Adapters

- [ ] Add `get_goal_graph` to `HarnessTool` and the `run_calls.tool` check in
  `schema.sql`. Record the call with `target_goal_id` and validate it inside
  the model, as `_validate_history_call` does for `get_goal_activity`. The
  audit stores the call target and returned node IDs, not the full graph.
- [ ] Add a thin read-only MCP tool `get_goal_graph(goal_id, include_calls=false)`
  next to `get_goal_activity`. Register it only for recorded sessions,
  pass `server.audited_invocation().call`, and return the model result
  unchanged.
- [ ] Add `GET /goals/{goal_id}/graph?include_calls=` with a response view
  in `views/goals.py` and a controller that calls the model and maps
  `GoalNotFoundError` to 404 and validation errors to 422. Keep the HTTP
  and MCP schemas aligned on field meanings, defaults and validation.
- [ ] Do not add a Click command. `operator call get_goal_graph` reaches
  the tool through MCP discovery.

## Verification and acceptance

- [ ] Model tests on a temporary SQLite workspace cover:
  - a root-only goal;
  - a four-level tree, where the depth-3 node reports `children_truncated`
    and depth 4 is absent;
  - a deleted child, omitted with its records;
  - two revisions, with work and evidence tied to the revision that recorded
    them;
  - an attempt with no launch, no execution observation, or no artifact,
    each showing no implied node;
  - two saved execution observations for one attempt;
  - an unknown or invisible root;
  - identical output from two reads of the same state;
  - the graph reopened from a saved database.
- [ ] Check `include_calls=false` and `include_calls=true` against the
  same fixture. Calls must only add nodes and edges.
- [ ] Test the MCP adapter for discovery and direct invocation from a
  recorded advisory session and a scoped session, the absence of the tool in
  unrecorded sessions, the audited call target, and a structured result
  equal to the model result. Test the HTTP adapter for 200, 404, 422 and
  parity with the MCP field meanings.
- [ ] Check that failed reads write no audit rows beyond the failed call
  record and change no goal, work or evidence state.
- [ ] **Goal 1 replay.** In a fresh workspace, reproduce the Slice 30 delivered
  flow through registration and `operator call`: create, delegate, prepare,
  launch with the scheduler fixture, submit, review, complete and inspect.
  Then call `get_goal_graph` with `include_calls=true`. Assert the chain
  `goal → revision → work_item → attempt → launch → execution` and
  `attempt → artifact → evidence → decision → revision`. The `call`
  nodes must match the `get_run` sequences.
- [ ] Run `make check` and `make test`. This slice changes no live
  operator behavior, so `make test-live` is optional. Report it if run.

## Documentation and evidence

- [ ] Update `CATALOG.md` for the MCP tool, `docs/http-api.md` for the
  endpoint and result shape, `docs/operator.md` for when to use the graph
  instead of activity, and `TERMINOLOGY.md` for "goal graph", node and edge.
  The schema check changes, so start in a fresh workspace directory.
- [ ] After implementation, create and run `SLICE31_EVIDENCE.sh` and capture its
  output in `SLICE31_EVIDENCE.md`. Include the tested revision, the goal 1
  replay graph, and any blocked checks. Record the shipped behavior,
  verification and remaining limitations here.

## Handoff

_Pending implementation._
