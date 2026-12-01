# Slice 30 — Close the work-to-completion loop through MCP

Implement the [Slice 30 design](SLICE30.md). A named operator starts with a
goal ID, reviews the worker's saved delivery against the current requirements,
and decides whether to complete the one-time goal. Standing-goal health,
automatic completion, and project branch inputs are deferred.

## Record a citable artifact review

- [x] Add a public goal model operation and thin
  `record_artifact_review(goal_id, expected_revision, artifact_id, assessment)`
  MCP tool. Require a recorded named run with an active owner-scoped
  registration. Resolve the reviewer from that run, and recheck the
  registration, call target, one-time goal, current revision, and artifact's
  goal and submission revision inside the write transaction, including on retry.
  Keep the tool restricted to standing registration authority and use the
  generic `operator call` command.
- [x] Reuse the audit of a returned `read_work_artifact` with
  `content_status=available` for the exact artifact ID and SHA-256. Accept
  a successful earlier read in the same run or from a previous run under the
  same numeric registration. Require the caller's own
  qualifying read. Metadata listings, unavailable content, and unfinished or
  failed reads are insufficient. Keep the existing inline review limit of
  64 KiB (65,536 bytes) of UTF-8. Binary and larger artifacts are out of scope.
- [x] Add an explicit artifact review discriminator to the existing observation
  model. Save the artifact ID, SHA-256, attempt ID, original worker submitter
  attribution, named operator reviewer ID, and qualifying read reference. Save
  a free-form assessment that may explain why the delivery fell short.
  Atomically link the observation to its original recording call and return the
  observation ID. Keep goal status and the owner-confirmed event count in
  `get_goal_progress` unchanged.
- [x] After rechecking registration, goal revision, artifact and qualifying read,
  return the original observation ID for identical inputs under the same
  registration, including concurrent and post-completion retries. Link the retry
  call to the existing observation and preserve the original recording call.
  Apply the goal status check for new assessments after the retry lookup.
  Reject new assessments on completed or revoked goals.
- [x] Use existing `complete_goal` with the reviewed revision, observation ID
  in `evidence_ids`, and the operator's rationale. Preserve the existing
  decision transaction and authority rules. Use the artifact review discriminator
  to bind its citations to the revision assessed. Preserve existing citation
  behavior for other observations. Make the saved decision and its exact citation
  readable through the existing goal and activity reads.

## Read worker calls and saved execution observations

- [x] Expose `list_worker_calls(attempt_id)` through the recorded, owner-visible
  review surface, including advisory sessions. Reuse `WorkAPI.list_worker_calls`
  and the existing work-read audit. Project only each ordered call's tool,
  outcome, start and finish timestamps, and artifact ID when recorded. Use the
  same projection in the result and the audit. Keep a known attempt with an
  empty list distinguishable from an unknown or inaccessible attempt.
- [x] Use `get_goal_activity` and `get_run` to recover the dated
  `inspect_attempt_execution` snapshot for the same attempt after Nomad
  cleanup. Retain the observation time and distinguish a past exit code from
  the current missing or unavailable scheduler record. Reuse the saved
  history and keep retrieval independent of Nomad and scratch.

## Verification and acceptance

- [x] Test the model and MCP boundaries with an isolated workspace. Cover a
  cross-goal artifact, a stale revision, an old review cited against a later
  revision, a metadata-only read, unavailable content and another operator's
  read. Verify direct invocation and discovery from advisory and scoped
  sessions, including an assignment without authority to record reviews.
  Verify unregistration denies writes and retries and re-registration leaves
  old sessions denied. Check that failed writes preserve goal state and prior
  evidence, concurrent identical retries yield one observation, and saved data
  reopens. Verify a review with a free-form assessment that the delivery fell
  short leaves the goal open and contributes zero owner-confirmed events to
  `get_goal_progress`. Cover a new assessment on a completed or revoked goal.
- [x] Register through the installed CLI and exercise the operator steps
  through shipped MCP tools. Use public models for owner-only fixture setup.
  Assert structured results and saved state, including provenance and the
  worker-call distinction between a returned brief, a failed submission and
  an empty history. Assert that arbitrary arguments and raw errors are absent
  from both the result and its audit snapshot. Check fresh database
  initialization if the schema changes.
- [x] **Delivered.** In a fresh named session with only the goal ID, find the
  attempt, read the saved artifact, record a review and verify the goal is
  still open. Complete it explicitly and read back the decision with the
  exact observation ID and rationale. After scratch cleanup, verify the
  citation still resolves and the same artifact bytes are available. Test an
  earlier read within one named run and separate `operator call` invocations
  under the same numeric registration.
- [x] **Lost review reply.** Simulate a lost response after the review commits.
  Recover the observation ID through goal history and complete the goal. Retry
  the identical request and verify it returns the same ID, links the retry call
  to the existing observation, and preserves the original recording call and
  completion decision. Verify there is exactly one review observation.
- [ ] **Exited `0`, no artifact.** Record the terminal execution snapshot
  while Nomad can report it. After Nomad cleanup, start with the goal ID,
  recover the dated exit observation and inspect the worker calls. Verify the
  goal stays open and the audit explains what happened and which delivery
  evidence is missing. The scheduler fixture passed. Real Nomad acceptance
  remains pending while the developer cluster occupies port 14646.
- [x] **Signed-in judgment.** Give the named operator the same open-ended request
  with only the goal ID on both turns. First provide a readable, relevant
  artifact that fails a stated success criterion. Check the MCP trace for the
  content read, the reply for what fell short, and saved state for an open goal.
  Submit the corrected artifact from a second attempt on the same revision.
  Verify the first artifact remains unchanged, check the trace for the second
  artifact's content read and explicit completion call, and verify that the
  decision cites the second artifact's review observation. Check reply facts
  while allowing natural variations in wording.
- [x] Run `make check`, `make test` and signed-in `make test-live`. Report the
  Nomad acceptance separately. Use a disposable checkout, require
  `infra/nomad/cluster.sh assert-down` and free reserved ports before startup,
  and clean up only resources created during the run, including partial
  startup. If preflight fails, report the prerequisite and leave any existing
  cluster running. Follow the [local Nomad guide](../local-nomad.md).

## Documentation and evidence

- [x] Update `CATALOG.md` for the new MCP tools, `docs/operator.md` and
  `docs/worker-handoff.md` for the review, completion and history workflow and
  the 64 KiB UTF-8 limit, and `TERMINOLOGY.md` for the artifact review evidence
  type and attribution. Update `docs/http-api.md` for the observation shape and
  review audit references returned by existing reads. Guide named operators
  through the workflow while leaving the decision to them. If versioned skill
  instructions change, bump the revision and test import from the committed
  tree. Document a fresh workspace if the schema change requires it.
- [x] After implementation, create and run `SLICE30_EVIDENCE.sh` and capture
  its output in `SLICE30_EVIDENCE.md`. Include the tested revision, key tool
  results, saved state, separate offline, signed-in and Nomad outcomes, and
  any blocked checks. Preserve existing evidence scripts and captures. Record
  the shipped behavior, verification and remaining limitations here.

## Handoff

`record_artifact_review` saves a distinct, revision-bound observation and a
reference to the exact content read. The worker's original attempt and submitting
grant stay separate from the named reviewer's identity. The review may describe
a shortfall, never counts as an owner-confirmed date, and leaves goal status
unchanged. An identical retry after completion retrieves the original observation
and records its own audit reference. `complete_goal` saves the separate decision
and requires a cited artifact review to match the revision being completed.

`list_worker_calls` returns the ordered, limited call summaries. Dated execution
observations remain in `get_run` after scheduler cleanup. The signed-in
remediation test leaves the goal open after a relevant but insufficient delivery
and cites the corrected artifact from a second attempt on the same revision.

Use a fresh workspace for the changed SQLite schema. MCP review uses the existing
64 KiB UTF-8 limit. Real Nomad acceptance requires a free reserved port range and a
disposable checkout. The developer cluster retained port 14646, so the preflight
exited before startup or teardown.

`make test` passed all 644 offline tests. `make test-live` passed all 15
selected tests. Changed Python files passed lint and formatting.
Repository-wide `make check` failed on an existing Ruff issue in
`workers/worker_runtime.py`. See the [acceptance capture](SLICE30_EVIDENCE.md).

### Review follow-up

A returned artifact read qualifies across overlapping runs under the same numeric
registration. Reads within a run still precede the review call in that run's
sequence. Worker-call history now follows the exact attempt's goal in the audit
and requires that goal to be visible, including for previously delegated work.

The three regression cases reproduced the reported failures before the changes.
The focused offline run passed all 31 tests. `make test` passed 647 tests.
Changed Python files passed lint and formatting. `make check` still reports the
existing Ruff issue in `workers/worker_runtime.py`.

`make test-live` passed 14 of 15 tests, including the Slice 30 delivery
test. The membership test's wording assertion rejected a reply that correctly
asked for confirmation. That test passed on a focused rerun.
