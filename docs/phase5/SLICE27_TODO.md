# Slice 27 — Prepare and launch a saved work item

Implement [SLICE27.md](SLICE27.md). After delegation, a named operator can
choose a saved work item and worker settings, prepare it, and launch the returned
attempt without asking the owner for an attempt ID or per-attempt configuration.
Preparation and launch remain separate decisions; neither changes goal status.

## Preparation and authority

- [x] Define one owner-configured runtime at trusted session startup: explicit
  Nomad destination, pinned worker image, task identity, worker MCP endpoint,
  provider credential source, and authorized roots for scratch and private runtime
  files. Configure one pinned image and advertise or validate its supported worker;
  reject a worker/image mismatch. Identify the Nomad client that can see both
  roots and pin both host volumes to it. Configuration must work across
  separate `operator call` processes and must not contain secret bytes in tool
  arguments or responses. Reject missing or unusable configuration before launch;
  never fall back to another workspace or destination.
- [x] Add a public `WorkAPI` preparation operation and one thin `prepare_attempt`
  MCP tool. Accept the work item ID, explicit worker/model/effort selection and
  retry key; return the durable attempt ID and preparation result. Derive the
  operator from trusted run context, not arguments. Reuse existing validation,
  attempt, scratch, credential, execution binding and launch machinery instead
  of creating a parallel launch path. Keep the CLI generic through `call`.
- [x] In the model, check the recorded call, active owner-scoped registration,
  owner-visible work item, open goal and its current revision before writes,
  including retries. `prepare_attempt` requires an active named registration;
  assignment and existing scoped sessions or grants do not authorize it.
  Recheck registration on every retry, including after unregister and re-register.
- [x] Scope retry identity to the stable registration across runs. Identical
  requests recover the same attempt and prepared inputs; changed settings under
  the same key conflict. A deliberate new attempt uses a new key. Enforce this
  under concurrent calls and retain the original committing call and attribution
  after lost replies. Validate revision and authority on replay.
- [x] Support empty workspace input only. Reject a work item requesting repository
  input with a clear unsupported-input error before creating resources. Defer Git
  authorization and checkout preparation to a follow-up.
- [x] Have `WorkAPI` own authorization, attempt identity, retry keys, preparation
  state and audit attribution. Reserve the attempt durably before external work;
  a runtime adapter creates disjoint scratch and private directories, stages the
  attempt credential and provider delivery, and registers or verifies Nomad
  volumes. Keep filesystem and Nomad operations outside SQLite write transactions.
  Give each volume a stable attempt-specific identity. On retry after a lost
  registration reply, look up each volume and verify its node, host path and
  access mode; a mismatch blocks readiness. Mark preparation ready only after
  both volumes and the other operations succeed, rechecking authority and revision
  when recording readiness.
- [x] Persist the scheduler binding and enough non-secret preparation state for
  a fresh process using the same once-configured runtime to call the existing
  `launch_attempt(attempt_id)`. Update its current per-attempt configuration
  lookup as needed: ready must mean no per-attempt file or repeated owner setup is
  required, while preserving existing prepared-launch callers.
- [x] Define recovery for failures between database writes and filesystem or
  volume operations: retry resumes the same preparation without rotating a
  working credential or creating another attempt. Concurrent authorized callers
  must converge on the same directories, credential and volumes. An interrupted
  preparation remains resumable and cannot launch; a failed caller must never
  remove resources another caller has made ready. Protect private files and never
  expose credentials in responses, logs or audit records. A retry with a changed
  destination must report a mismatch rather than move the attempt. Preserve
  launch admission, replay, worker credential and artifact semantics.
- [x] Add the tool to named discovery, recorded-call audit and `ask` approval.
  Advisory sessions must neither discover nor invoke it successfully. Guidance
  should let the operator decide whether and when to prepare and launch; it must
  not mandate a transition or claim that a launch completes the goal.

## Verification and acceptance

- [x] Test the public model with temporary workspaces and controlled runtime
  dependencies: valid preparation, cross-process replay, changed-input conflict,
  concurrent retries, lost reply, partial failure and recovery, transaction
  rollback, credential privacy, disjoint scratch and explicit destination.
  Simulate Nomad accepting a volume registration while its reply is lost; a second
  `operator call` must finish the same attempt. Exercise concurrent resumption
  with that fixture and verify identical directories, credential and volumes,
  no launch before readiness, and no cleanup of resources made ready by another
  caller. Verify volume node, path and access-mode mismatches and a changed
  destination block readiness. Test unsupported repository input and worker/image
  mismatch before creating resources. Test first use and reopening saved data if
  the schema changes.
- [x] Test valid standing authority, wrong owner/target, stale revision, closed
  goal, assignment without authority, withdrawn registration and re-registration.
  Verify existing scoped sessions are denied, including after grant withdrawal
  and regrant. Old named sessions stay denied after re-registration. Denied writes
  and failures preserve existing history.
  Check both MCP discovery and direct invocation from an advisory session.
- [x] Through installed `operator call` in separate processes, register `planner`
  and another named operator, create a draft goal and delegate one work item.
  Configure the runtime once; have the second operator prepare it, then launch
  and replay the launch from fresh processes.
  In the scheduler fixture count volume registrations separately from job
  submissions: preparation creates zero jobs; launch and replay submit exactly
  one. Verify one work item and one attempt, stable destination, recorded launch
  outcome, and the goal still draft. From the goal ID recover who delegated,
  who prepared, and which call launched the attempt. No owner supplies an attempt
  ID or per-attempt launch configuration.
- [x] In a fixture-backed signed-in operator session, seed the saved work item and
  ask once: “Launch the work we just delegated for goal 1.” Supply no attempt ID,
  tool names or intermediate instructions. Inspect the trace and saved state to
  verify the operator prepares and launches the same attempt and accurately
  reports scheduler acceptance. A later real Nomad run can prove placement
  and delivery.
- [x] Run `make check`, `make test` and signed-in `make test-live`; report live
  results and any unavailable prerequisite separately.

## Documentation and evidence

- [x] Update `docs/worker-handoff.md` with runtime setup, preparation, recovery
  and launch; update `docs/operator.md` for the named operator workflow and
  `CATALOG.md` for the tool contract. Update `TERMINOLOGY.md` if preparation adds
  or changes domain terms. Document any fresh-workspace requirement if the
  unversioned schema changes.
- [x] After implementation, create and run `SLICE27_EVIDENCE.sh` and capture
  `SLICE27_EVIDENCE.md` in this directory. Record the candidate revision,
  commands, results, cold assertions and separate live results. Preserve existing
  evidence scripts and captures. Add a handoff here with verified behavior and
  remaining limits.

Cold acceptance uses the scheduler fixture and must not disturb a developer
cluster. If real Nomad acceptance is added, follow the disposable-checkout and
preflight rules in [local Nomad](../local-nomad.md), including no teardown after
failed preflight.

## Handoff

Named operator sessions can prepare and launch a saved empty-input brief. The
owner configures `.harness/worker-runtime.json` once. `WorkAPI` reserves an
attempt, binds its destination, and records readiness and call attribution. The
runtime stages private files and verifies two volumes on the configured Nomad
client outside SQLite write transactions. Concurrent retries serialize per attempt
and retain previously provisioned resources. A fresh process launches the saved
ready attempt through the existing admission and replay path.

Use a fresh workspace for the changed SQLite schema. Repository input, real
Nomad placement and worker delivery are deferred.

`make check` passed. `make test` passed 570 tests, the focused cold run passed
three tests with warnings treated as errors, and signed-in `make test-live`
passed 11 tests. The [evidence script](SLICE27_EVIDENCE.sh) and
[captured results](SLICE27_EVIDENCE.md) record the cold and signed-in runs.

## Review follow-up — 2026-11-30

A first launch now requires the staged worker credential to match an active
grant for the attempt. The model checks the hash inside the admission
transaction and makes no scheduler request if the grant was revoked or replaced.
An identical preparation replay checks the staged credential before reporting
readiness. The original readiness and launch records stay available for
inspection. The fix requires no schema change.

`make check`, 66 focused checks with warnings treated as errors, all 573
offline tests, and all 11 signed-in tests passed. See the supplemental
[review script](SLICE27_REVIEW_EVIDENCE.sh) and
[captured results](SLICE27_REVIEW_EVIDENCE.md).
