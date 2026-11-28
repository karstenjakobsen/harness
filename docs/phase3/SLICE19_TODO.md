# Slice 19 — Submit a rendered worker job through NomadBackend

Implement [SLICE19.md](SLICE19.md): a trusted Python caller supplies a worker
attempt and its already-prepared runtime binding, starts the rendered job, then
uses the existing `inspect()` and `stop()` operations with the returned handle.
Prove the connection on real Nomad with a deterministic fixture worker and
**zero AI sessions**.

**The trusted caller assigns one cluster and job ID per attempt and reuses both
after a timeout or lost reply.** The adapter's retry guarantee is scoped to that
selected cluster and retained job ID. The same attempt ID with a different job
ID can start another worker. Document this boundary; persisting that binding
belongs to a future launch operation, not a new registry in this stateless adapter.

Production changes and test fixtures belong in `packages/harness_api`, with
current documentation updated alongside them. Keep `WorkloadSpec`, the generic
`ExecutionBackend` protocol and `NomadBackend.start(run_id, spec)` contracts
intact. No CLI, HTTP or MCP launch entry point, credential provisioning, volume
catalog, scheduling, database changes or automatic execution retry is introduced.
The caller prepares resources and establishes authority outside this adapter.

[Renderer](../../packages/harness_api/src/harness_api/nomad_worker.py) ·
[Backend](../../packages/harness_api/src/harness_api/nomad.py) ·
[Existing backend tests](../../packages/harness_api/tests/test_nomad.py) ·
[Local cluster guide](../local-nomad.md)

## Confirm the boundary and identity contract

- [x] Update the active phase pointer in `AGENTS.md` for Slice 19. Reconcile the committed merge markers in `SLICE18_TODO.md` before implementation, preserving the distinction between completed offline checks and pending real Nomad acceptance. Do not change any historical evidence script or captured Markdown to resolve checklist state.
- [x] Add one public operation on the existing exported backend: `NomadBackend.start_worker(attempt: NomadWorkerAttempt, runtime_binding: NomadWorkerRuntimeBinding) -> str`. Use the existing public input types and renderer; expose no raw arbitrary-job submission operation or second worker renderer. Keep Nomad-specific behavior on this concrete adapter rather than adding worker parameters to the generic execution protocol.
- [x] Use `runtime_binding.job_id` unchanged as the submitted job ID/name and returned handle. Registration recovery, `inspect(handle)`, `stop(handle)` and allocation queries must all address that ID. The current `_job_path` accepts only legacy hashed handles: adapt validation/path encoding coherently for worker IDs while preserving generic handles. Validate unsupported IDs before posting a job, and prevent URL path/query injection; do not hash, prefix or silently replace the binding's ID or require a database mapping to recover it.
- [x] Document that this is trusted runtime submission, not domain launch authorization. It creates no work item, database attempt, credential grant, artifact or goal transition. Provider and worker MCP credentials remain distinct prepared resources. Neither operation inputs nor job metadata accept secret values; credential identity and file contents are outside the rendered job's retry identity.

## Connect construction to the existing scheduler guarantees

- [x] Call `render_nomad_worker_job` from `start_worker`, retain its worker task configuration and add only scheduler bookkeeping and the existing original-allocation prestart guard. Preserve task user, environment, bootstrap/argument boundaries, host networking, mounts, volume references, provider templates and permissions, resources, disconnect policy and disabled restarts/rescheduling. Keep the worker task named `workload` so its outcome remains inspectable; the guard must run before it. The pure renderer and its packaged template remain usable unchanged without a cluster.
- [x] Extract the smallest shared internal create-only registration/recovery routine needed by `start()` and `start_worker()`. Preserve `EnforceIndex=True`, `JobModifyIndex=0`, conflict behavior, retained-job behavior and uncertain-registration errors. Do not pass the worker job through `WorkloadSpec`, rebuild it from image/argv, or apply generic literal-argument escaping again to its rendered bootstrap and templates.
- [x] Define a deterministic fingerprint of the complete effective worker job contract, including attempt identity/selection, pinned image, job identity, task user, environment, bootstrap, volumes/mounts, credential-delivery references/templates, lifecycle settings and guard configuration/version. Use stable JSON serialization; exclude the fingerprint's own field and server-generated response fields. Keep secret bytes out. Add enough operation/version bookkeeping to reject incompatible or pre-guard retained jobs. Preserve the existing generic start fingerprint and metadata so this refactor does not invalidate retained generic workloads.
- [x] On an identical retry or an interrupted registration reply, recover the retained job through the exact binding ID and expected fingerprint/bookkeeping. Changed effective inputs under that ID raise `WorkloadConflictError` without modifying the retained job or launching a replacement. If registration cannot be confirmed, raise `StartOutcomeUnknown` and require the caller to retry the original inputs and ID at the selected backend address; never fall back to another cluster. Do not allocate a new identity, silently overwrite another job, restart a retained stopped/finished workload or add a background reconciliation loop. Document the existing retention limit: this slice adds no durable execution ledger and promises no retry recovery or exactly-once execution after job purge/garbage collection.
- [x] Reuse `inspect()` and `stop()` for worker handles. Read exit information only from the original allocation's `workload` task, not the guard or a successor. Preserve pending/running/failed/stopped/unknown semantics, missing exit codes, client-loss uncertainty, original-allocation attribution and `replacement_allocation_ids`. Before any stop/delete request, use the already-fetched job response to require recognized Harness bookkeeping consistent with that job ID; a syntactically valid ID is not evidence of ownership. Reject foreign or unrecognized jobs with `WorkloadConflictError` and no delete request. Recognize both supported worker bookkeeping and existing generic bookkeeping, preserving the ability to stop older Harness jobs supported by the current contract. Stopping remains explicit and repeatable; retain scheduler records for inspection as the existing contract does.

## Focused offline verification

- [x] Exercise `start_worker` through the existing small HTTP test-server pattern. Compare the submitted job with the public renderer's result plus exactly the documented scheduler metadata and guard; assert the renderer inputs/result are not mutated. Check preserved environment, mounts, provider template contents and create-only envelope directly. Reuse existing renderer tests for rendering validation rather than duplicating their full acceptance suite.
- [x] Extend the lost-response test seam to accept registration and close the connection before replying. Verify recovery reads the original job by the binding ID, returns that handle and leaves one retained job. Cover an unavailable recovery read with `StartOutcomeUnknown` and a subsequent identical retry; keep request rejection distinct from an uncertain commit.
- [x] Parameterize worker retry conflicts for changed attempt/model/effort, image, user, MCP endpoint, workspace/runtime volume and credential delivery. File versus Nomad Variable delivery and a changed variable path must conflict when the job changes. Different owner credentials resolved to the same prepared file reference may correctly yield an identical job; do not invent credential IDs in metadata. Check incompatible/missing bookkeeping and assert denied retries leave the saved job intact.
- [x] Add one offline ownership regression: a foreign active job exists under a valid caller-supplied ID; `start_worker()` conflicts, and a subsequent `stop(handle)` also refuses it. Assert the foreign job stays running and unchanged and the server receives zero delete requests. Keep this focused on the existing read-before-stop seam; add no ownership database or new public stop parameters.
- [x] Check worker handles through `inspect` and repeated `stop`, including pending placement, a worker exit distinct from the guard's exit, worker failure, explicit stop of a running job, lost allocation and successor detection even when the original has been collected. Reuse the existing status tests where practical. Keep every generic `start(run_id, spec)` regression passing, including literal argv handling and refusal to adopt older unguarded jobs.

## Fresh real-Nomad acceptance with no model session

- [x] Author a small test-only image and entrypoint under the API tests, with a pinned base image and a recorded digest for the built fixture image. Implement `harness-worker run --attempt-id ID`: report that ID, write an exact marker under `/workspace`, verify `/runtime` is read-only and exit 0. Provide a controllable long-running fixture case for stop acceptance. These are fresh Slice 19 fixtures, not restored Phase 2 runners, receipts, evidence work specs or a new general execution framework.
- [ ] In test setup, prepare fresh disjoint workspace/runtime directories and uniquely named host volumes for the selected Nomad node; supply explicit UID:GID, endpoint, image digest and job ID through `NomadWorkerRuntimeBinding`. Stage only dummy file contents needed by the existing bootstrap, including a dummy worker MCP token and provider key or login file. The fixture must neither call a provider nor require a live worker MCP server. Runtime preparation/volume registration stays in test setup, outside `start_worker`; introduce no production provisioning layer or secret lookup.
- [ ] Submit through the public `start_worker`, then poll `inspect` with a bounded timeout. Verify the reported attempt ID, exact marker bytes, original allocation ID and worker exit code 0. Prove the runtime mount is read-only rather than merely inaccessible: make its host directory otherwise writable to the task UID and verify a read-only mount/error or equivalent mount evidence, with no runtime file mutation. Capture the submitted/retained job and task outcomes without copying credential contents into evidence. This proves renderer/backend execution and mounts, not an AI or authenticated MCP handoff.
- [ ] Run two concurrent identical starts against real Nomad and verify both return the binding ID, one job and one allocation, with no replacement links or restart. Retry after completion and verify the same retained identity without another execution. Reuse that job for focused changed-model, changed-volume and changed-credential-delivery conflict checks; assert its allocation and marker remain unchanged. Keep lost-reply injection offline rather than building a live fault proxy.
- [ ] Use a separate fresh long-running fixture job to verify explicit stop and the observed stopped outcome. Exercise replacement/client-loss interpretation through the existing deterministic status seams; retain the existing real Nomad replacement/guard tests rather than building another replacement simulator. Test cleanup may purge only its uniquely identified jobs after recording outcomes, then unregister its volumes and remove its directories. Add failure cleanup so partial preparation/registration is covered without deleting unrelated resources.

## Cluster prerequisite, documentation and evidence

- [ ] Run real acceptance on a disposable Linux checkout/host with the documented Docker/systemd prerequisites. Require `infra/nomad/cluster.sh assert-down` and free reserved ports before starting the local cluster. If an existing developer cluster is found, leave it running and report the prerequisite; never use `make nomad-down` to make preflight pass. Enable cluster teardown only after successful preflight and before attempting startup, covering a partial start, and finish with `assert-down`. Teardown removes the cluster's data volume and discards its local Nomad state.
- [ ] Record the outstanding Slice 18 relocated-cluster cold-start/lifecycle check separately from Slice 19 worker submission, even when they run on the same disposable host. Show the current revision, startup/readiness, systemd references into `infra/nomad`, existing generic `make test-nomad` results and teardown. Put these new observations in the new evidence record; preserve the historical Slice 18 script/capture unchanged and do not relabel its blocked run as a pass or rerun its cleanup-only source assertions against changed Slice 19 production code.
- [x] Update `README.md`, `CATALOG.md`, `TERMINOLOGY.md`, `docs/worker-handoff.md` and `docs/local-nomad.md` as appropriate. Document `start_worker` inputs, exact job-ID/handle semantics, the trusted caller's responsibility to keep one cluster/job binding per attempt, full-spec retry identity, original-allocation guard, uncertainty/conflict errors and ownership checks before stop. The caller-binding rule is documentation only here; do not implement persistent binding enforcement in this slice. State that trusted Python submission now connects the renderer and backend while operator launch authorization, MCP exposure and provisioning remain future work. Keep the pure renderer's standalone-wheel test and the existing CLI/MCP contracts intact.
- [ ] Run `make check`, `make test`, applicable production type checks and real Nomad acceptance through the supported targets/pytest marker. Run no signed-in operator or worker AI session. Record offline, generic Nomad, fixture-worker and relocated-cluster results separately; report unavailable prerequisites and remaining resources explicitly. A dry render or fake-server pass cannot substitute for real placement, mounts and worker exit evidence.
- [ ] Create and run `docs/phase3/SLICE19_EVIDENCE.sh`, capturing output in `SLICE19_EVIDENCE.md`. Invoke the focused tests and supported cluster commands instead of implementing acceptance twice. Record fresh fixture image identity, job/volume IDs, original allocation, marker/read-only checks, concurrent handles, conflicts, stop and cleanup outcomes. Preserve every pre-existing evidence script/capture byte-for-byte. Leave acceptance pending if cold-start, placement or teardown is blocked; add no automatic retry/scheduling machinery to obtain a pass.

Slice 19 is complete when the public trusted Python operation submits the full
rendered worker contract under its binding's job ID, existing inspect/stop work
with that handle, retained-job retries cannot create a second execution, and real Nomad
acceptance demonstrates the marker, read-only runtime mount and original worker
outcome with zero AI sessions.

## Implementation status

Trusted Python submission, full-job fingerprints, shared registration recovery,
validated worker handles and ownership checks before stop are implemented.
Offline verification passed 37 focused backend cases and the full 372-test suite,
plus lint/formatting, production type checks and the installed-wheel check.
The fresh fixture image built and passed a direct Docker self-check, including
rejection of a writable runtime mount. This is not Nomad placement evidence.

The evidence run in `/tmp/harness-slice19-acceptance` passed `assert-down`, then
reported the existing developer cluster on port 14646. It exited 1 without
startup, submission or teardown. Real worker placement, host-volume setup,
concurrent allocation/retained retry, stop/cleanup and the relocated-cluster
lifecycle therefore remain pending. Their checkboxes and the complete acceptance
run stay open. Historical evidence was not changed.

See [SLICE19_EVIDENCE.md](SLICE19_EVIDENCE.md) for captured results and rerun details.
