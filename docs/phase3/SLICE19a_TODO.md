# Slice 19a — Complete Slice 19 worker acceptance on the existing cluster

Follow [SLICE19a.md](SLICE19a.md) to close the outstanding worker acceptance in
[Slice 19](SLICE19_TODO.md). This is a continuation of that slice, not another
launch capability. Run the production renderer and `NomadBackend.start_worker`
on the existing dev cluster on the current VPS, using the existing deterministic
fixture and **zero AI sessions**.

Only the new test jobs, allocations, volumes and temporary directories belong
to this run. The cluster and its other workloads do not. Keep the caller's stable
cluster/job binding, retained-job retry limits, ownership checks before stop and
generic execution contracts intact. Durable execution binding belongs to Slice 20.

[Cold-start evidence entry point](SLICE19_EVIDENCE.sh) ·
[Worker integration tests](../../packages/harness_api/tests/test_nomad_worker_live.py) ·
[Fixture image](../../packages/harness_api/tests/fixtures/slice19/README.md) ·
[Local cluster guide](../local-nomad.md)

## Narrow offline recovery regression

- [x] Reproduce the truncated-response failure through the existing small HTTP server in `packages/harness_api/tests/test_nomad.py` before changing production code. Retain a job, then return a conflict/recovery-eligible error response whose declared `Content-Length` exceeds the bytes sent before closing the connection. Cover the HTTPError-body read, not just a successful response with invalid JSON or the already-tested connection drop before any reply. Parameterize the shared generic/worker registration paths where useful instead of creating another server harness.
- [x] Make the smallest correction in `harness_api/nomad.py` needed to keep that response-read failure inside registration recovery. Recover the original job/handle when retained bookkeeping matches; if recovery cannot confirm registration, preserve `StartOutcomeUnknown` and the original inputs/identity. Assert no extra retained job, overwrite or delete. Keep definite request rejection and conflicting metadata distinct, close responses on failure and let no raw truncated-read exception escape the uncertain-registration path. If a case is already handled, retain its regression without adding a second recovery mechanism.
- [x] Run the focused backend tests with warnings treated as errors, then `make check`, `make test` and applicable production type checks after the fix. Keep the installed-wheel test, generic start, foreign-job stop refusal and worker retry/status coverage passing. No signed-in operator or worker session is required.

## Add one existing-cluster entry point

- [x] Update the non-evidence guidance in `AGENTS.md`, `docs/local-nomad.md` and the Slice 19 checklist/status text to distinguish existing-cluster worker acceptance from disposable-cluster lifecycle acceptance. Authorize the former explicitly for 19a. Keep the latter's `assert-down`, free-port, startup-ownership and destructive-teardown safeguards intact. Preserve `SLICE18_EVIDENCE.*`, `SLICE19_EVIDENCE.*` and `infra/nomad/cluster.sh` unchanged.
- [x] Add `SLICE19a_EVIDENCE.sh` as a small existing-cluster entry point. Use an explicit `HARNESS_NOMAD_ADDR` consistently for readiness and both tests; record the revision/candidate diff, selected cluster/client and fixture image digest. Check the existing server is responsive and an appropriate Docker-capable client is ready/eligible, with the local filesystem and task UID:GID needed for host volumes. Use ordinary locked setup and the existing fixture image/build path. Report unavailable readiness or scheduling prerequisites without modifying existing workloads to make room.
- [x] Permit the existing worker fixture to run under an explicit existing-cluster opt-in, such as `HARNESS_SLICE19_EXISTING_CLUSTER=1`, while retaining its original disposable-cluster mode for the unchanged cold-start script. The new entry point must not set `HARNESS_SLICE19_DISPOSABLE=1` for the existing cluster. Keep this a test-entry/fixture adjustment; add no production launch API, resource registry or second implementation of the worker assertions.
- [x] Require exactly **2 passed and zero skips, failures or cleanup errors** from the machine-readable pytest report; a successful pytest exit alone is insufficient. Invoke exactly the two existing pytest cases listed below, with the selected address, explicit opt-in and built image digest. Do not delegate to `SLICE19_EVIDENCE.sh`, run `make test-nomad`, select the whole Nomad suite or set `HARNESS_NOMAD_TEST_CLIENT_UNIT`. Do not invoke cluster startup, shutdown, `assert-down`, client stop/disconnect signals, unit relinking, data-volume removal or free-port checks. The existing cluster's occupied ports are expected in this mode.

```text
packages/harness_api/tests/test_nomad_worker_live.py::test_concurrent_worker_start_retained_retry_and_conflicts
packages/harness_api/tests/test_nomad_worker_live.py::test_running_worker_stop
```

## Isolate the tests and capture the missing worker outcomes

- [x] Give each case a fresh, unique job/attempt ID, exact registered-volume names/IDs and separate workspace/runtime directories. Track planned resource identities before mutating calls so partial setup remains identifiable. Keep dummy bootstrap contents, the explicit task UID:GID and digest-pinned fixture; call no provider or live worker MCP service. Do not reuse historical work specs, receipts, job IDs, registered volumes or scratch directories.
- [x] Keep cleanup inside the test-owned scope, including partial registration or a lost setup reply. Before stopping/purging a job or unregistering a volume, validate its exact planned identity and Harness bookkeeping or name/node/host-path ownership as appropriate. Never sweep all jobs/volumes, delete by a broad shared prefix, remove a cluster data volume or use cluster teardown as a cleanup fallback. Report remaining IDs/paths when cleanup cannot safely finish. Check cluster readiness afterward without requiring unrelated live workloads to remain frozen or stopping them.
- [x] Execute both worker cases without skips. Prove two concurrent starts return the binding's job ID and produce one original allocation, no replacement links or restart, the exact marker once, matching attempt-ID output, read-only runtime mount evidence and exit code 0. The runtime directory must otherwise be writable by the task UID; permissions failure alone is insufficient. Replay after exit and exercise the existing changed-model, volume and delivery conflicts, preserving the allocation and marker. Record the actual image, job/volume/attempt IDs, UID:GID and allocation.
- [x] For the separate long-running fixture, stop only that job through the public backend, record its observed final `stopped` state, original allocation and actual exit information, and verify removal of its owned resources. A passing run must demonstrate scoped cleanup and that the existing dev cluster remains available. Collection, skipped tests, a dry render or Docker-only smoke check cannot substitute for these real Nomad results.

## Evidence, separate status and handoff

- [x] Capture the new entry point's command/output and exit status in `SLICE19a_EVIDENCE.md`, including the offline regression result, actual worker test counts, image/identity data, placement, marker/read-only checks, replay/conflicts, stop and cleanup. Record pre-existing evidence paths/hashes before implementation and compare them afterward; preserve every existing script/capture's bytes and path. Reuse the two pytest cases rather than reimplementing acceptance in the entry point. This evidence proves scheduler/fixture execution, not an authenticated worker MCP or model handoff.
- [x] If the worker run passes, close Slice 19's worker acceptance items in its non-evidence checklist/status text and link the new capture. If readiness, placement, stop or scoped cleanup fails, leave those items pending and report the actual failure. Keep Slice 18 cold startup/cluster teardown explicitly pending until the owner chooses a separate downtime window; do not relabel earlier blocked captures or mark lifecycle acceptance complete because tests passed on an already-running cluster. That independent lifecycle check must not block Slice 20.
- [x] Hand off Slice 20 as the separate durable attempt-to-cluster/job binding and fresh-process inspection capability. Implement no schema, persistence, execution ledger, new public launch operation, authorization/audit workflow or automatic execution retry in this follow-up.

Slice 19a is complete when the two existing tests prove Slice 19's worker
submission, retained retry/conflicts, read-only mounts, explicit stop and scoped
cleanup on the existing cluster with zero AI sessions. The cluster remains
running. Slice 18 lifecycle acceptance stays separate and pending.


## Completion status

The [truncated-403 follow-up](SLICE19a_FORBIDDEN_EVIDENCE.md) also passes:
definite HTTP rejections remain rejected with incomplete bodies, and the new
regression verifies zero recovery reads and no retained-job mutation. Final
offline verification passed 50 backend tests and the 385-test suite, plus lint,
formatting and production type checks. The original evidence capture is unchanged.

Closed by [SLICE19a_EVIDENCE.md](SLICE19a_EVIDENCE.md): both selected cases
passed without skips, both scoped cleanups completed, and the existing cluster
remained ready. The truncated-response regression passed for generic and worker
registration. All 30 pre-existing evidence files and `infra/nomad/cluster.sh`
remain unchanged.

[Slice 20 handoff](SLICE20.md) covers durable attempt-to-cluster/job binding and
fresh-process inspection. Slice 18 cold startup/teardown remains pending for a
separate downtime window and does not block that work.
