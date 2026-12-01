# Slice 31 — Read a goal's linked records as one graph

A named operator or the owner reads one goal and gets everything linked to
it as nodes and edges: revisions, child goals up to depth 3, work items,
attempts, launches, saved execution observations, artifacts, evidence,
decisions, worker calls, and every audited operator call in each run linked
to those goals, including untargeted calls such as `list_skills`,
`read_skill`, `list_goals` and `get_worker_options`. A graph UI can render
the result without joining several reads. The graph is a read projection
over existing records. It adds no domain state, layout, interpretation or
scheduler I/O.

Deferred: the UI, client-side layout, depth as a caller option, live
scheduler refresh, pagination, and graphs across unrelated goals.

## Model operation

- [x] Add `WorkAPI.get_goal_graph(goal_id, *, call=None)`, built by
  `models/graph.py`, and export its result types through `harness_api.__all__`.
  It lives on `WorkAPI` because it needs both work and goal readers, and
  `WorkAPI` already depends on `GoalAPI`. A `GoalAPI` method would create
  an import cycle. Read every included record in one read-only SQLite
  transaction so the nodes and edges come from a single snapshot. Keep it
  callable from a plain Python test without FastAPI, Click or MCP.
- [x] Enforce the same owner visibility as `get_goal_tree` and
  `get_goal_activity` inside the model, for the root and every included
  descendant. Raise `GoalNotFoundError` for an unknown, deleted or
  invisible root. Never include a descendant the caller could not read
  through `get_goal_tree`.
- [x] Walk child goals with a recursive query bounded at depth 3, with the
  root at depth 0. Give each goal node its `depth`. Give a goal at depth 3
  with saved children `children_truncated: true`, so the UI can request
  that goal as a new root. Omit soft-deleted goals.
- [x] Reuse the existing record shapes and readers (`_get_goal`,
  `_goal_history`, `related_calls`, `run_row`, `run_calls`, `_launch_record`)
  instead of new SQL for the same facts. Extract `WorkAPI._goal_work` and
  `_worker_call_summaries` from `get_goal_work` and `review_worker_calls`
  unchanged, so both reads and the graph share them. Read launches directly.
  `get_goal_work` omits a launch that has no preparation, but the graph keeps it.
- [x] Build `execution` nodes only from saved `inspect_attempt_execution`
  observations in `run_call_work_reads`, one node per observation, with
  its `observed_at`, `availability`, state and exit code. Never call
  Nomad. An attempt with no saved observation gets no execution node,
  and the graph must not imply a worker exit.
- [x] A run is linked when `related_calls` returns at least one of its
  calls for an included goal. Include every call in a linked run, using
  the same `run_calls` projection as `get_run`, so each call node's `data`
  equals that call in `get_run`. Link each related call to its goal with a
  `concerns` edge that carries the `relationship` from `related_calls`. A
  call `related_calls` did not return gets no `concerns` edge and no
  invented goal link. A run touching two goals shows its untargeted calls
  in both graphs. Exclude the graph read's own audited call, as
  `get_goal_activity` does.
- [x] Add `skill:<id>:<revision>` nodes for every skill revision returned by
  a `list_skills` or `read_skill` call in a linked run. Add `worker_call`
  nodes for each attempt, using the same projection as `list_worker_calls`
  inside the same snapshot. Keep the worker's calls
  separate from operator calls. They have no run or sequence.

## Result shape

- [x] Return `{goal_id, current_revision, status, depth_limit: 3, nodes,
  edges}`. No `generated_at`, so identical state returns identical output. Give each node `{id, type, label, at, data}`
  and each edge `{from, to, type, data?}`. Node IDs are
  `<type>:<native id>`, such as `goal:1`, `revision:1:2`, `work_item:4`,
  `attempt:<attempt id>`, `artifact:7`, `evidence:3`, `decision:2`,
  `call:<run>:<sequence>`, `skill:<id>:<revision>` and
  `worker_call:<attempt id>:<position>`. They stay stable across revisions
  and reads.
- [x] Use these node types: `goal`, `revision`, `work_item`, `attempt`,
  `launch`, `execution`, `artifact`, `evidence`, `decision`, `run`, `call`,
  `operator`, `grant`, `skill` and `worker_call`. Put the
  existing record in `data` without renaming its fields. Keep the
  `submitted_by`, `observed_by` and `requested_by` attribution separate,
  with explicit nulls for unknown attribution.
- [x] Use these edge types: `child_of`, `has_revision`, `has_evidence`
  (revision to evidence), `concerns` (call to goal), `submitted` (worker
  call to artifact), `delegated_as`
  (revision to work item), `attempted_by`, `launched_as`, `observed_as`,
  `produced`, `reviewed_in` (artifact to evidence, with the qualifying read
  call), `cites` (decision to evidence), `completes` (decision to revision),
  `contains` (run to call), `next` (call to the following sequence in its
  run), `made` (operator to run), `authorized` (grant to run or artifact),
  `committed` and `read` (call to the record it saved or returned),
  `returned_skill` (call to skill), and `worker_called` (attempt to
  each worker call, with `next` between worker calls). Drop edges to records
  outside the graph. A call snapshot can name another goal's records. Use only links the audit
  records. Show order with `next`. Do not infer that one call used
  another's result, such as a preparation using an options read. Tie every
  revision-bound record to the exact revision it recorded, not the current
  one.
- [x] Order nodes by `at`, then `id`, and edges by `from`, `to` and `type`,
  so identical state returns identical output. Return no positions or
  styling.

## Adapters

- [x] Add `get_goal_graph` to `HarnessTool` and to the `run_calls.tool` and
  `returned_history` checks in `schema.sql`. Record the call with
  `target_goal_id` and validate it inside the model with `_review_call`. The
  audit stores `{goal_id, node_ids}` in `returned_history`, not the full graph.
- [x] Add a thin read-only MCP tool `get_goal_graph(goal_id)`
  next to `get_goal_activity`. Register it only for recorded sessions,
  pass `server.audited_invocation().call`, and return the model result
  unchanged.
- [x] Add `GET /goals/{goal_id}/graph` with a response view
  in `views/goals.py` and a controller that calls the model and maps
  `GoalNotFoundError` to 404 and validation errors to 422. The app now holds
  a `WorkAPI` for this read. Keep the HTTP
  and MCP schemas aligned on field meanings, defaults and validation.
- [x] Do not add a Click command. `operator call get_goal_graph` reaches
  the tool through MCP discovery.

## Verification and acceptance

- [x] Model tests on a temporary SQLite workspace cover:
  - a root-only goal;
  - a four-level tree, where the depth-3 node reports `children_truncated`
    and depth 4 is absent;
  - a deleted child, omitted with its records;
  - two revisions, with work and evidence tied to the revision that recorded
    them;
  - an attempt with no launch, no execution observation, or no artifact,
    each showing no implied node;
  - two saved execution observations for one attempt;
  - a launch without preparation, its committing call and a later
    observation;
  - an unknown or invisible root;
  - identical output from two reads of the same state;
  - the graph reopened from a saved database.
- [x] Run coverage: every call in a linked run appears exactly once with
  `data` equal to `get_run`. Untargeted calls have no `concerns` edge. A
  `list_goals` call that returned the goal is `listed`. A run with no call
  linked to an included goal is absent. A run shared with an unrelated goal
  contributes no nodes from that other goal. Skill nodes
  match `returned_skills`. Worker calls match `list_worker_calls`,
  including an attempt with an empty history.
- [x] Test the MCP adapter for discovery and direct invocation from a
  recorded advisory session and a scoped session, the absence of the tool in
  unrecorded sessions, the audited call target, and a structured result
  equal to the model result. Test the HTTP adapter for 200, 404, 422 and
  parity with the MCP field meanings.
- [x] Check that failed reads write no audit rows beyond the failed call
  record and change no goal, work or evidence state.
- [x] **Goal 1 replay.** In a fresh workspace, register through the CLI.
  In one named stdio session, run the planning calls: `list_skills`,
  `read_skill`, `list_goals`, `create_goal`, `get_goal_work`,
  `get_worker_options` and `delegate_work`. The worker fixture submits the
  file and the scheduler fixture records exit 0. Then inspect, read, review,
  complete and call `get_goal_graph` through `operator call`. Assert the chain
  `goal → revision → work_item → attempt → execution` and
  `attempt → artifact → evidence → decision → revision`. The `call` nodes
  must match every `get_run` sequence, including `list_skills`,
  `read_skill goal-planning`, `list_goals` and `get_worker_options`, and the
  worker's `submit_work_result` must link to the artifact. The replay
  uses the scheduler fixture without `prepare_attempt` and `launch_attempt`,
  so the model launch test covers the launch node.
- [x] Run `make check` and `make test`. This slice changes no live
  operator behavior, so `make test-live` is optional. Report it if run.

## Documentation and evidence

- [x] Update `CATALOG.md` for the MCP tool, `docs/http-api.md` for the
  endpoint and result shape, `docs/operator.md` for when to use the graph
  instead of activity, and `TERMINOLOGY.md` for "goal graph", node and edge.
  The schema check changes, so start in a fresh workspace directory.
- [x] After implementation, create and run `SLICE31_EVIDENCE.sh` and capture its
  output in `SLICE31_EVIDENCE.md`. Include the tested revision, the goal 1
  replay graph, and any blocked checks. Record the shipped behavior,
  verification and remaining limitations here.

## Handoff

`get_goal_graph(goal_id)` is a recorded, read-only MCP tool. `GET /goals/{goal_id}/graph`
returns the same model result. Both call `WorkAPI.get_goal_graph`, which reads
one SQLite snapshot. It returns the goal and its visible descendants to depth 3,
as typed nodes and edges with stable `<type>:<id>` IDs. Each node's `data` is the
existing record. Call nodes equal their `get_run` entries. Every call in a linked
run appears, including untargeted skill, goal-list and worker-option reads. Only
`concerns` edges tie a call to a goal. Execution nodes come from saved
observations, and the graph never contacts Nomad. An MCP read saves
`{goal_id, node_ids}` and excludes its own call.

Use a fresh workspace for the changed `run_calls` checks. The initial `make test` passed all
658 offline tests, including 11 Slice 31 tests. `make check` still fails only on
the existing Ruff finding in `workers/worker_runtime.py`. Changed Python files
pass lint and format. `make test-live` and Nomad acceptance did not run, because
the slice changes no live operator or scheduler behavior.
[Acceptance capture](SLICE31_EVIDENCE.md)

The follow-up review linked returned goal and work records to their audited
calls and kept artifact targets separate from returned artifact metadata. A
saved execution observation uses the launch reference in its own snapshot.
The graph reads the root and each attempt's launch once through the same
read-only connection. The 11 focused tests passed, including the Goal 1
replay and the cases for a failed artifact read and a pre-launch observation.
The full offline suite passed all 658 tests. Ruff lint and format passed for
the changed Python files. `make check` still reports the existing worker
runtime finding. Automatic approval review blocked the signed-in suite
because it would send test data to an external service.

Limitations:

- Depth is fixed at 3.
- The graph has no pagination. Large histories return in one response.
- Local CLI commands that do not go through MCP, such as `setup` and
  `register`, are not runs and do not appear.
