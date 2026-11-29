# Slice 19a — Complete worker acceptance on the existing dev cluster

The next deliverable remains Slice 19's outstanding real Nomad worker run.
One VPS is enough: use the existing dev cluster to prove that the production
renderer and `NomadBackend.start_worker()` work together. Start zero AI sessions.

Give each of the two existing worker acceptance tests its own fresh job ID,
registered volumes and scratch/runtime directories. Reuse the deterministic
Slice 19 fixture. Clean up only those test-owned resources, including partial
setup, and leave existing workloads, cluster processes and cluster data intact.

The current `SLICE19_EVIDENCE.sh` couples worker acceptance to cold startup and
teardown. Leave that script and its safeguards unchanged. Give 19a a small
existing-cluster entry point that checks the selected cluster and Docker-capable
client are ready, prepares the fixture image, and invokes the same two pytest
cases directly. It must not call `nomad-up`, `nomad-down`, `assert-down`, or the
client disconnect/heartbeat tests. The occupied dev-cluster ports are expected.
The fixture needs an explicit existing-cluster opt-in instead of pretending the
cluster is disposable.

The worker acceptance bar is unchanged:

- Two concurrent starts return the same binding job ID and produce one original
  allocation. The worker writes the expected marker once, observes `/runtime`
  mounted read-only and exits 0.
- Replaying the same request after exit preserves that allocation and marker.
  Changing inputs under the same job ID conflicts without changing the job.
- A separate long-running fixture stops on request. Record its final state and
  original allocation, then remove only its test-owned resources.

Keep the truncated-response correction in Slice 19 as a small offline regression.
Record the new run separately, preserving all historical evidence scripts and
captures unchanged. Update the non-evidence checklist/status text only for
outcomes demonstrated by the new capture.

A passing run closes **Slice 19 worker acceptance**. **Slice 18 cold startup and
cluster teardown stay pending** until the owner intentionally retires the dev
cluster; retiring it removes its local Nomad state. That lifecycle check needs
downtime and does not block Slice 20. The cold-start path remains available for
its later independent run.

Slice 20 can then give the prepared attempt's cluster/job binding a durable home:
starting from an attempt ID in a fresh process, Harness should be able to find
the assigned execution and inspect what happened. Persistence and an audited
operator launch tool remain outside 19a.
