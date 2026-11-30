# Local Nomad cluster

## Directory transition and data loss

The old layout installed a systemd unit symlink pointing into `dev/nomad`.
**`make nomad-down` runs `docker compose down --volumes`: it discards this local
cluster's Nomad state, not just its processes.** A developer intentionally
retiring that cluster runs teardown from the old checkout while the old unit
target still exists, then switches revisions and starts the new layout. Teardown
removes the old unit link/drop-in; startup creates references into `infra/nomad`.
The launcher refuses to take over a unit owned by another checkout.

Implementation and cluster lifecycle acceptance leave an existing developer cluster and its
checkout untouched. Use a disposable checkout for lifecycle acceptance. Before startup,
run `infra/nomad/cluster.sh assert-down` and check that ports 14646–14651 are free.
If either prerequisite fails, report it and leave the existing cluster running;
do not invoke teardown to make preflight pass. Also check port 14652 when
acceptance runs `operator setup`. Only after successful preflight
may an evidence run start its own cluster and register cleanup for its resources,
including partial startup. After teardown, require `assert-down` again.

## Local Nomad workloads

Use a Linux host with Docker Compose, a running systemd user manager with access
to the local Docker Engine, and `bash`, `flock`, `curl`, `jq`, GNU Make and
`uv`. Compose runs the digest-pinned Nomad **2.1.1** server, publishes its
loopback ports, and checks for an elected leader. The systemd user service
copies the matching binary from that container into its runtime directory and
runs the client on the Linux host. The client uses the Docker driver to launch
workloads. The server API is at `http://127.0.0.1:14646`. Reserve local ports
14646–14651 for this setup. [Compose definition](../infra/nomad/compose.yaml) · [Client unit](../infra/nomad/harness-nomad-client@.service)

```sh
make nomad-up       # Start the server, then the host client. Wait for Docker readiness.
make test-nomad    # Starts or reuses the cluster and runs the real workload tests.
make nomad-down    # Discard the cluster state and local worker registry data.
```

`make nomad-up` links a checkout-specific unit into the systemd user manager
for the current login session. A generated drop-in records the checkout's
`infra/nomad` path, so the unit works with systemd 249 and later. While it is running, `infra/nomad/cluster.sh identity`
prints the container ID for `docker logs` and the unit name for `journalctl --user -u`.
After a server-only or partial startup, `make nomad-down` still attempts Compose
cleanup if the systemd user session is unavailable. It returns a nonzero status
and reports when client cleanup could not be verified.

`operator setup` starts or reuses the cluster for the Harness checkout used for
installation. If a different checkout owns the reserved ports, use that
checkout's installed CLI. Setup also starts the checkout's worker image registry
on loopback port 14652. It publishes digest-pinned images there and verifies that
the local Docker Engine can pull them. `make nomad-down` also removes that registry's
data volume. Workspace worker MCP services have their own lifecycle.
See [worker runtime setup](worker-handoff.md#set-up-a-local-worker-runtime).

In Python, construct `NomadBackend(address)` with an already-running cluster.
`start(run_id, WorkloadSpec(image, argv))` accepts an image pinned by digest
and a literal argument tuple starting with the executable. It returns a handle
for one batch job. For example, `("printf", "%s", "${NOMAD_ALLOC_ID}")` prints
`${NOMAD_ALLOC_ID}`. Repeating the same request retrieves that handle. A changed spec under
the same ID raises `WorkloadConflictError`. If registration cannot be
confirmed, retry `StartOutcomeUnknown` with the original ID and spec.

`inspect(handle)` reports state, job ID, allocation ID once placed and exit code
when observed. After `stop(handle)`, poll for `stopped`. A task that exits
unsuccessfully reports `failed`. A disconnected or lost allocation reports
`unknown` with an unknown exit code. The original allocation can reconnect
within a one-hour window. Nomad is configured to keep it and suppress replacement
during that window. [Nomad disconnect policy](https://developer.hashicorp.com/nomad/docs/job-specification/disconnect)

Before the workload starts, a pinned Nomad CLI prestart task checks its allocation
and the job’s placements through the task-local API socket. Only a sole allocation
with no predecessor or successor passes. A failed read also blocks launch. On a
cluster with ACLs, the prestart task’s workload identity needs access to read its
allocation and the job’s allocations. This check also covers a placement created
after disconnect expiry or by a scheduler override.

If multiple placements are observed, `inspect` returns `unknown`. It keeps
the original `allocation_id` when identifiable and exposes additional IDs in
`replacement_allocation_ids`. Inspect and stop remain available for older jobs.
A start retry against a job registered before the prestart check raises
`WorkloadConflictError`. Capture outcomes before Nomad collects their records.

## Prepared worker submission

`NomadBackend.start_worker(attempt, runtime_binding)` submits the public renderer's
worker job plus the same original-allocation guard used by generic workloads.
The binding's job ID is returned unchanged and works with `inspect` and `stop`.
The trusted caller assigns one cluster and job ID per attempt and reuses both
after a timeout or lost reply. See the [complete contract](worker-handoff.md#submit-a-prepared-worker-job)
for fingerprints, resource preparation and retention limits.

Slice 19a explicitly supports worker acceptance on the existing local cluster:

```sh
HARNESS_NOMAD_ADDR=http://127.0.0.1:14646 docs/phase3/SLICE19a_EVIDENCE.sh
```

This entry point uses locked setup, checks server/local Docker-client readiness,
builds the deterministic fixture and selects exactly the two worker cases. It
sets `HARNESS_SLICE19_EXISTING_CLUSTER=1` and requires **2 passed, zero skips**,
including successful cleanup. Each case registers fresh, individually identified
host volumes and uses its own job, attempt and directories. Cleanup validates
ownership before deleting only those resources, including partial setup. It
reports exact remaining identities if cleanup cannot finish. The entry point
checks readiness afterward and leaves the cluster and other workloads running.
It invokes no cluster startup, shutdown, free-port checks or disconnect tests.
The built fixture image remains available as a build artifact.

Slice 18 cold startup and teardown remain pending until an intentional downtime
window and do not block Slice 20. Existing-cluster worker acceptance proves no
cluster lifecycle transition or authenticated worker MCP/model handoff.

Both registration paths share create-only registration and recovery. Generic
`start(run_id, spec)` retains its previous hashed handles and fingerprint format.
Before stopping a job, the backend requires recognized Harness bookkeeping
consistent with that ID; a valid name alone does not establish ownership.

The `nomad` package tests include a deterministic fixture image that exercises
worker submission, volume mounts, concurrent starts and stop with zero model or
MCP sessions. The separate cold-start path remains available: run
`docs/phase3/SLICE19_EVIDENCE.sh` from a disposable checkout after
ordinary setup, with `HARNESS_SLICE19_DISPOSABLE=1`. The script builds the fixture,
checks `assert-down` and reserved ports before startup, and enables teardown only
for its own attempted startup. It reports relocated-cluster acceptance separately
from fixture-worker submission. An existing developer cluster remains running;
a failed preflight never triggers teardown.
