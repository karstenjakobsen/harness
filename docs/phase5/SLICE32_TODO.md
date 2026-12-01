# Slice 32 — Close the audit gaps found reviewing Goal 1

Goal 1 ("File permission watchdog with health and metrics endpoints") was
delegated, attempted three times, reviewed and completed on 2026-12-01. Reading
its goal graph showed facts that the database holds but the graph drops, facts
that are never saved, and authority that outlives its use. This slice fixes
those gaps so a later reader can reconstruct what happened from the saved
records alone.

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

Deferred: artifact 3's own defects (a timing-sensitive self-test, and a
`chmod` `OSError` that silently ends the watcher). They belong to a new goal,
not to Harness.

## Findings to fix

- [ ] **G1. Worker skill reads are not linked to the skill they returned.**
  `worker_calls.arguments` holds `{"id": "ponytail", "revision": 1}`, but the
  worker call projection drops arguments and results, and no `returned_skill`
  edge leaves a `worker_call` node. The only edge to `skill:ponytail:1` is the
  operator's own read, `call:2:4`. Add `returned_skill` edges from worker
  `list_skills` and `read_skill` calls, using the same rule as operator calls
  (record what was returned, not what was asked). Check whether the worker
  call audit needs to save returned skill references the way
  `run_call_skills` does for operators.
- [ ] **G2. Denials carry no reason.** `worker_calls.error` stores only the
  exception class (`WorkAuthorizationError`), and `run_calls` has no error
  column. The graph shows `outcome: denied` with no cause in three places:
  `call:1:7`, `worker_call:harness-84d1…:4` and `worker_call:harness-af1b…:3`.
  Save a fixed, non-payload reason code per denial, such as
  `skill_not_in_catalog` or `path_already_submitted`, and project it into
  `get_run`, `list_worker_calls` and the graph. Keep the existing rule that
  supplied payloads are never stored (`record_worker_failure`).
- [ ] **G3. The skill catalog is stale for the rest of a session.**
  `api.skills.import_catalog(read_skill_catalog())` runs only at named
  operator session start
  ([server.py:792](../../packages/harness_mcp/src/harness_mcp/server.py#L792)).
  A skill committed mid-session can't be read by workers until a new operator
  session starts. The worker then gets the same denial as for an
  out-of-scope skill
  ([work.py `read_skill`](../../packages/harness_api/src/harness_api/models/work.py)).
  Pick the smallest fix: re-import on `list_skills`/`read_skill`, or import
  at `prepare_attempt`, or report the catalog commit in `list_skills` and
  make G2's reason distinguish "not imported" from "not permitted".
- [ ] **G4. A finished attempt has no execution record unless an operator
  inspects it in time.** Attempt `harness-84d1…` has no `execution` node, so
  its exit code is lost after scheduler cleanup. Attempt `harness-af1b…` has
  one only because it was inspected. Save one observation when the worker
  submits, or when the operator next reads the goal's work, without making
  the graph contact Nomad. Keep "no observation means no implied exit".
- [ ] **G5. Run 1 never finished.** `finish_run` runs only on the MCP
  server's own exit path
  ([server.py:813-819](../../packages/harness_mcp/src/harness_mcp/server.py#L813)).
  Run 1's session ended without reaching it, probably because the client
  killed the process (not verified). Decide how an abandoned run is closed:
  a signal handler, a stale-run sweep at the next session start, or showing
  `unfinished` as "abandoned" once its process is gone. Run 2 is the session
  that made these findings, so it is expected to be `unfinished`.
- [ ] **G6. Worker grants stay active after their attempt finishes.**
  `work_attempt_grants` rows 1–3 have `revoked_at IS NULL` although all three
  attempts submitted and exited 0. First confirm whether this is intended,
  since idempotent `submit_work_result` retries need the credential. If it is
  not, revoke the grant when the attempt reaches a terminal execution state
  and test that a revoked credential is denied for every worker tool.
- [ ] **G7. Operator-submitted evidence has no top-level submitter.**
  `evidence:1-3` have `submitted_by`, `observed_by` and `requested_by` all
  `null`. The reviewer appears only in `artifact_review.reviewer_operator_id`,
  because `submitted_by` comes from `actor_user_id`
  ([evidence.py](../../packages/harness_api/src/harness_api/models/evidence.py)).
  AGENTS.md says to derive the submitter from caller context. Decide whether
  the evidence record should expose the operator as the submitter or mark the
  user-level field explicitly as "operator-submitted", and keep the HTTP and
  MCP shapes aligned.

## Considered, no code change

- **Catalog noise:** `list_skills` links to unrelated skills (`chess-rules`,
  `go-testing`). That is the Slice 31 contract (record what was returned).
  Filtering belongs in the UI.
- **No responsible operator:** goal 1 has `operator: null`. Delegation,
  launch and completion ran on standing registration
  (`completion_grant_id: null`), which is allowed. The graph cannot show who
  was responsible. Revisit only if a use case needs completion to require an
  assignment.
- **Goal and brief drift:** brief 2 added `--bind`,
  `last_observed_bad_mode` and the rule that metrics are reported before the
  file is corrected. Goal revision 1 has none of these. Operator guidance
  should be to revise the goal before delegating a stricter brief. Add this
  to `docs/operator.md` only if the guide does not already say so.
- **Completion without execution:** decision 4 cites only a code review,
  and its rationale says so. Completion is the operator's judgment, so no
  domain rule changes.

## Verification and acceptance

- [ ] For each fix, first write a model test on a temporary SQLite workspace
  that fails on the reported behavior, then make the smallest change that
  passes. Use the restored dump only as a reference fixture, not as a test
  dependency.
- [ ] G1/G2: graph tests show a worker `read_skill` linked to its returned
  `skill:<id>:<rev>`, and each denial carrying its reason code in `get_run`,
  `list_worker_calls` and the graph.
- [ ] G3: a test where a skill is committed after session start shows that a
  worker can read it, or that the denial reason names the stale catalog.
- [ ] G6: authority tests cover a valid credential, a credential after its
  terminal state, and a retry of the same `submit_work_result`.
- [ ] Replay Goal 1 (as in Slice 31) and assert that the gaps above are
  closed in the new graph.
- [ ] Run `make check` and `make test`. Report live Nomad and local-agent
  checks separately.
- [ ] After implementation, create and run `SLICE32_EVIDENCE.sh` and capture
  its output in `SLICE32_EVIDENCE.md`.

## Handoff

Not started. Findings come from goal 1 in the live workspace, read through MCP
(`get_goal_work`, `list_worker_calls`, `inspect_attempt_execution`,
`get_goal_graph`) and read-only `sqlite3` queries. Nobody executed the
artifact code: the reviewing session was blocked from running it.
