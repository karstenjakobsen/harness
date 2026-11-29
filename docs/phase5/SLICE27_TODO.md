# Slice 27 — Prepare and launch a saved work item

Implement [SLICE27.md](SLICE27.md). After delegation, a named operator can
choose a saved work item and worker settings, prepare it, and launch the returned
attempt without asking the owner for an attempt ID or per-attempt configuration.
Preparation and launch remain separate decisions; neither changes goal status.

## Preparation and authority

- [ ] Define one owner-configured runtime at trusted session startup: explicit
  Nomad destination, pinned worker image, task identity, worker MCP endpoint,
  provider credential source, and authorized roots for scratch, private runtime
  files and any repository input. Define how host volumes are registered and
  made available to the selected Nomad client. Configuration must work across
  separate `operator call` processes and must not contain secret bytes in tool
  arguments or responses. Reject missing or unusable configuration before launch;
  never fall back to another workspace or destination.
- [ ] Add a public `WorkAPI` preparation operation and one thin `prepare_attempt`
  MCP tool. Accept the work item ID, explicit worker/model/effort selection and
  retry key; return the durable attempt ID and preparation result. Derive the
  operator from trusted run context, not arguments. Reuse existing validation,
  attempt, scratch, credential, execution binding and launch machinery instead
  of creating a parallel launch path. Keep the CLI generic through `call`.
- [ ] In the model, check the recorded call, active owner-scoped registration,
  owner-visible work item, open goal and its current revision before writes,
  including retries. Assignment alone is insufficient. Keep scoped sessions
  denied unless an exact preparation grant is explicitly supported; do not treat
  a delegation, launch or worker grant as preparation authority. Recheck the
  exact authority on every retry, including after unregister and re-register.
- [ ] Scope retry identity to the stable registration across runs. Identical
  requests recover the same attempt and prepared inputs; changed settings under
  the same key conflict. A deliberate new attempt uses a new key. Enforce this
  under concurrent calls and retain the original committing call and attribution
  after lost replies. Validate revision and authority on replay.
- [ ] Prepare a disjoint scratch directory, attempt-bound worker credential,
  private runtime directory, scheduler binding and launch inputs from the saved
  item and trusted runtime. For repository input, authorize the requested source
  before access and prepare an isolated checkout at the saved SHA; never modify
  the original checkout. Ensure volumes and provider delivery are ready for the
  selected runtime. Persist enough non-secret state for a fresh process to launch
  the same attempt through `launch_attempt(attempt_id)` without a hand-written
  per-attempt launch file.
- [ ] Define recovery for failures between database writes and filesystem or
  volume operations: retry resumes the same preparation without rotating a
  working credential or creating another attempt; conflicts and partial failures
  leave no launchable incomplete preparation. Protect private files and never
  expose credentials in responses, logs or audit records. Clean up only resources
  owned by the failed preparation. Preserve existing launch admission, replay,
  worker credential and artifact semantics.
- [ ] Add the tool to named discovery, recorded-call audit and `ask` approval.
  Advisory sessions must neither discover nor invoke it successfully. Guidance
  should let the operator decide whether and when to prepare and launch; it must
  not mandate a transition or claim that a launch completes the goal.

## Verification and acceptance

- [ ] Test the public model with temporary workspaces and controlled runtime
  dependencies: valid preparation, cross-process replay, changed-input conflict,
  concurrent retries, lost reply, partial failure and recovery, transaction
  rollback, credential privacy, disjoint scratch and explicit destination.
  Test first use and reopening saved data if the schema changes.
- [ ] Test valid standing authority, wrong owner/target, stale revision, closed
  goal, assignment without authority, withdrawn registration and re-registration.
  Cover any supported scoped grant, out-of-scope target, withdrawal and regrant;
  old sessions remain denied. Denied writes and failures preserve existing history.
  Check both MCP discovery and direct invocation from an advisory session.
- [ ] Through installed `operator call` in separate processes, register an
  operator, create a draft goal and delegate one work item. With runtime configured
  once, discover and invoke `prepare_attempt`, replay it, then invoke the existing
  `launch_attempt` with the returned ID. Use the existing scheduler fixture to
  assert one work item, one attempt, one scheduler submission, stable destination
  and recorded launch outcome. Verify the goal stays draft and no owner supplies
  an attempt ID or per-attempt launch configuration.
- [ ] Exercise the same open-ended request before and after the necessary evidence
  or preparation is available in a signed-in operator session. Inspect the trace
  and saved state for discretion and the prepare-to-launch handoff. Run
  `make check`, `make test` and signed-in `make test-live`; report live results
  and any unavailable prerequisite separately.

## Documentation and evidence

- [ ] Update `docs/worker-handoff.md` with runtime setup, preparation, recovery
  and launch; update `docs/operator.md` for the named operator workflow and
  `CATALOG.md` for the tool contract. Update `TERMINOLOGY.md` if preparation adds
  or changes domain terms. Document any fresh-workspace requirement if the
  unversioned schema changes.
- [ ] After implementation, create and run `SLICE27_EVIDENCE.sh` and capture
  `SLICE27_EVIDENCE.md` in this directory. Record the candidate revision,
  commands, results, cold assertions and separate live results. Preserve existing
  evidence scripts and captures. Add a handoff here with verified behavior and
  remaining limits.

Cold acceptance uses the scheduler fixture and must not disturb a developer
cluster. If real Nomad acceptance is added, follow the disposable-checkout and
preflight rules in [local Nomad](../local-nomad.md), including no teardown after
failed preflight.
