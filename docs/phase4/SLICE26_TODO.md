# Slice 26 — Delegate work on a saved goal revision through MCP

Implement [SLICE26.md](SLICE26.md). A named operator decides whether work is
needed and saves an immutable brief against the current revision of an open
goal. A fresh process can recover that brief and its committing call from the
goal ID, even when no worker ever runs.

```python
delegate_work(goal_id, expected_revision, brief, workspace_input, retry_key) -> WorkItem
```

The operator chooses the scope and deliverable. Optional skill hints belong in
the brief. Harness records the assignment and provenance; delegation creates
zero attempts and leaves the goal unchanged.

## Scope and existing code

- Reuse `WorkAPI.delegate_work` and its validation, immutable item, retry and
  committing-call tables in `models/work.py` and `schema.sql`. Extend authority
  rather than adding a parallel creation operation.
- Extend `WorkItem`/`WorkReviewItem` and `get_goal_work` only where needed for
  recovery. Reuse the existing run history and work-read audit projection in
  `models/activity.py` and `models/goals.py`.
- Add one thin handler and audit mapping in `harness_mcp/server.py`. Use the
  shared `OPERATOR_WRITE_TOOLS` for discovery and `ask` approval. Existing
  public `WorkItem` and `WorkspaceInput` exports suffice; keep imports through
  `harness_api`.
- Extend the existing model delegation/review tests, named stdio tests,
  installed CLI `test_call.py` acceptance and focused `ask` launcher coverage.
  Reuse temporary SQLite workspaces and existing MCP client fixtures.
- Preserve owner-created work items, exact scoped-grant sessions, worker skill
  discovery, worker credentials, saved artifacts and existing launch behavior.
  No Click adapter, new CLI command, HTTP mutation endpoint or dependency.

## Authorize and save in the public model

- [x] Allow `WorkAPI.delegate_work` from a recorded named session bound to an
  active owner-scoped numeric registration. Derive the delegating operator from
  the run, never tool arguments. Retain the exact active grant and goal checks
  for scoped delegation sessions; assignment alone supplies no authority.
- [x] Inside the write transaction, validate the open owner run and unfinished
  call, tool name, goal target and expected revision, then recheck registration
  or the exact scoped grant. Require an owner-visible, non-deleted goal at its
  current revision with status `draft`, `active` or `paused`, including on retry.
  A newer revision or closed goal rejects replay without changing saved work.
- [x] Retain the existing brief, retry-key and `WorkspaceInput` validation.
  Require both workspace fields: null/null for empty input, or an absolute
  `source_path` and full Git `base_sha`. Normalize paths lexically; perform no
  repository reads, symlink resolution, checkout or access authorization.
- [x] Scope named-session retry keys to the stable operator ID across runs.
  Preserve the separate exact-grant namespace for scoped sessions. Identical
  normalized inputs return the original item; changed goal, revision, brief or
  workspace input under that key conflicts. A new intended brief uses a new
  key and item. Keep uniqueness enforced under concurrent calls.
- [x] Save the immutable item, retry identity and original committing-call link
  atomically. Standing authority retains `delegation_grant_id=null`; scoped
  writes retain their exact grant ID. Owner-created items keep their existing
  provenance shape. A call saves at most one result; replay uses a new call and
  records retrieval while preserving the original commit, even after a lost
  reply. Do not duplicate the brief in the delegation call's history.
- [x] Edit the unversioned schema directly for nullable grant attribution and
  standing retry identity. Preserve constraints and immutable history. Test
  first initialization and reopening populated databases made with the new
  schema; require a fresh workspace after this incompatible schema change.

## Expose one MCP tool and recover it by goal

- [x] Expose `delegate_work` with exactly the five proposal arguments and a
  structured `WorkItem` response. The server supplies trusted `call` context;
  the handler passes through to the public model. Reject malformed inputs and
  unexpected fields, including nested workspace fields, without domain writes.
- [x] Include delegation in the shared write-tool inventory so named discovery
  and `ask` approvals agree. Preserve scoped delegation discovery for attached
  grant-bound runs without adding startup flags. Hide and reject delegation
  from advisory and unrecorded sessions; callable model checks remain decisive.
- [x] Map `expected_revision` into the recorded target revision and finish
  successful calls with `returned_work_item_id`, using the existing
  committed/retrieved history fields. Preserve denied/failed audit outcomes and
  a committed item whose response delivery remains unfinished.
- [x] Extend `get_goal_work`'s existing item projection with saved `source_path`,
  `base_sha` and delegation provenance, including `committing_call`. Preserve
  existing fields, ordering and attempt/artifact metadata. Return delegated
  items with `attempts=[]` before execution; owner-created items need no
  fabricated committing call. Save the same extended result in its read audit.
- [x] Let a fresh recorded reader follow the committing reference through
  `get_run` to the exact operator, call and work item. Recovery is read-only
  apart from audit history, independent of scheduler/runtime configuration.
  A later goal revision must not rewrite the saved brief or submission revision.
- [x] Update named operator guidance only as needed to describe discretion,
  revision selection and delegation retry keys. Keep preparation and launch
  separate; prompts must not mandate delegation or interpret a goal as complete.

## Verification and cold acceptance

- [x] Extend public model tests for standing creation, cross-run replay,
  conflicting inputs, concurrent identical calls, one result per call, lost
  reply recovery and transaction rollback. Confirm an authorized retry after
  rollback can still commit. Preserve the existing scoped-grant regressions.
- [x] Have `planner` and `builder` delegate against the same goal with the same
  retry key and inputs. Assert distinct work items and committing calls, each
  attributed to its operator with a null delegation grant. Replaying as
  `planner` retrieves only `planner`'s item.
- [x] After a delegation commits but its reply remains unfinished, edit the
  goal. Assert the stale write retry is denied, while `get_goal_work` still
  returns the original brief, submission revision and committing call. The
  original call retains its committed item link and unfinished outcome.
- [x] Cover active registration, owner/target/revision mismatch, advisory or
  assignment-only authority, stale revisions, closed/deleted goals and finished
  runs/calls. On an open named connection, unregister the operator, then check
  discovery and direct invocation, including replay. Register the same name
  again and verify that the old session stays denied.
- [x] Cover valid scoped delegation, out-of-scope target, withdrawn grant and
  regrant: the old session remains denied, while a fresh session can use the
  replacement grant. Check discovery and direct invocation through MCP. For
  each recorded delegation denial, assert the denied call is recorded, creates
  no work item, and has no committed or retrieved item link. Include malformed
  workspace inputs and verify no repository access or scheduler requests.
- [x] In an empty temporary workspace outside the process working directory,
  invoke the installed CLI in separate processes: register `planner`, discover
  tools, create a goal through `call`, and delegate against its returned ID and
  revision with null/null workspace input. Assert the structured result's exact
  brief, operator, revision, input, null grant and committing call. Verify no
  scoped grants were issued and the caller's directory gained no database.
- [x] Register `reviewer` and start a fresh process with that registered name
  and the selected workspace as session inputs; the goal ID is the only lookup
  input. Through `call`, use `get_goal_work` to recover the exact item and
  committing reference, then `get_run` on that reference. Verify `planner`
  wrote the brief and `reviewer` read it, including both reader calls' audit
  records and the original committing sequence. Replay delegation as `planner`
  through `call` and verify the same item, a retrieved reference in a new run,
  one work item, zero attempts, zero scheduler calls and the goal still open.
- [x] Exercise advisory discovery and direct delegation denial through the
  shipped stdio server, including a recorded advisory run. Use focused adapter
  checks for schema, errors, result mapping and `ask` startup/approval. Cold
  acceptance starts zero AI sessions and requires no worker or Nomad cluster.
- [x] Run `make check` and `make test`. Separately run signed-in `make test-live`
  because the tool changes live operator behavior; report any unavailable
  prerequisite explicitly. Do not require a real worker, Nomad or Kiro UI run
  to establish this slice's cold acceptance.

## Documentation and evidence

- [x] Document the MCP delegation workflow, argument/result contract, recovery
  and remaining preparation boundary in `docs/worker-handoff.md`. Update
  `docs/operator.md` for named-session use and `CATALOG.md` for the new callable
  tool example. Correct `TERMINOLOGY.md`'s grant-only delegation and retry rules,
  nullable attribution and Python-only wording. Update `docs/http-api.md` only
  where its run-history contract needs clarification. No root navigation or
  engineering rule change is required.
- [x] After implementation, create and run `SLICE26_EVIDENCE.sh` and capture
  `SLICE26_EVIDENCE.md` beside this file. Record the tested revision/candidate,
  commands, exit statuses, cold assertions and separate live results. Preserve
  every existing evidence script and capture unchanged. Record the handoff here
  with verified behavior, fresh-workspace requirement and remaining limits.

Attempt preparation, model/effort selection, credentials, scratch, repository
access, automatic dispatch, worker retries and Nomad remain outside this slice.


## Handoff — 2026-11-29

Named operator sessions can now save immutable work briefs with `delegate_work`
through MCP, including `call` and signed-in `ask`. `WorkAPI.delegate_work` owns
registration/grant, call, target, revision and lifecycle checks inside its write
transaction. The shared write inventory supplies discovery and launcher approval.
The MCP adapter preserves the exact nested workspace-input contract and records
returned, denied or failed calls through the existing audit path.

Standing retry keys belong to the numeric registration across runs, with separate
namespaces for other registrations and exact scoped grants. Partial unique
indexes enforce that distinction even when grant IDs are null. Work, retry and
committing-call records save atomically. Replays retrieve the original item and
preserve its committing reference, including after interrupted reply delivery.

`get_goal_work` now returns saved workspace input and delegation provenance.
Cold acceptance proved that `reviewer` can recover `planner`'s brief and follow
its committing call from only the goal lookup. A stale write retry after a goal
edit is denied while the original brief, revision and unfinished committing call
remain readable. Denied calls have no committed or retrieved item links.

Verification:

- `make check`: passed.
- `make test`: **567 passed, 20 deselected**.
- Focused model, review, stdio, installed CLI and launcher checks with warnings
  as errors: **119 passed**. Includes independent operator/scoped retry keys,
  concurrent requests, rollback, lost replies, revocation/regrant, malformed
  inputs, saved attribution, fresh-workspace initialization and populated reopen.
- Signed-in `make test-live`: **10 passed**, including actual MCP delegation
  with a committing call and zero attempts; results are separate from cold
  acceptance.
- Evidence script and `git diff --check`: passed. Candidate hashes and the full
  cold output are in [SLICE26_EVIDENCE.md](SLICE26_EVIDENCE.md), produced by
  [SLICE26_EVIDENCE.sh](SLICE26_EVIDENCE.sh).

Use a fresh workspace after this incompatible unversioned schema change; no
migration or rewriting of older databases was added. Attempt preparation,
repository access authorization and execution remain trusted runtime work.
No real worker/Nomad or Kiro UI acceptance was run, and no developer cluster
resources were created or changed. Existing evidence remains unchanged.


## Review follow-up — 2026-11-29

Fixed FastMCP accepting a JSON string where the published `workspace_input`
schema requires an object. The existing MCP boundary checks the raw value before
FastMCP can decode it. Extended malformed-input and installed-CLI acceptance:
the encoded string is denied, creates no work item or item audit links, and the
same retry key remains available for a corrected object that commits fresh work.
Both regressions failed before the fix and passed afterward.

Removed the catalog's stale claim that delegation has no MCP tool, documented
that saving a brief is supported while attempt preparation requires a trusted
caller, and added the scoped delegation grant to the MCP inventory.

Verification: `make check` passed; `make test` passed with **567 passed,
20 deselected**; both focused regressions passed with warnings as errors.
The signed-in full run passed nine checks and failed one existing attribution
check because its reply omitted revision 1 despite correct saved records. That
exact check passed on an unchanged rerun, so all ten applicable checks passed
across those runs. No matcher or prompt was changed. Real worker/Nomad and Kiro
UI checks were not run.

The supplemental [review script](SLICE26_REVIEW_EVIDENCE.sh) and
[review capture](SLICE26_REVIEW_EVIDENCE.md) record candidate hashes, complete
cold output, the initial live failure and the unchanged passing rerun. Original
evidence remains unchanged. This fix adds no schema change.
