# Slice 20 — Durable execution binding and fresh-process inspection

Handoff from [Slice 19a](SLICE19a_TODO.md). The next deliverable is to give a
prepared attempt's selected Nomad cluster and job ID a durable home. Starting
with the workspace and attempt ID in a fresh Python process, Harness should
find that assigned execution and inspect what happened through `NomadBackend`.

Slice 19's adapter remains stateless. Its caller must reuse one cluster/job ID
per attempt after an uncertain reply. Persistence should make that identity
recoverable across process exit without weakening the retained-job fingerprint,
create-only registration, original-allocation guard or stop ownership checks.

## Scope for the next implementation decision

- Put binding validation, persistence, retry rules and inspection coordination
  behind the public Harness model interface. Keep SQL and database paths out of
  transport adapters; the operation must work in a plain Python test.
- Save the exact destination and job identity before submission can become
  uncertain. Repeated binding of the same attempt must recover the same record;
  conflicting destinations or job identities must leave it unchanged. Define
  transaction and concurrent-caller behavior before adding the write.
- A fresh process must use the saved destination and exact job ID. An unavailable
  cluster or missing/collected job must produce an explicit unavailable or
  uncertain observation, never a local fallback, replacement identity or
  automatic execution retry.
- Keep attempt preparation, scheduler outcome and artifact submission distinct.
  Inspection does not establish goal completion or replace worker attribution.
  Persist execution references without provider or worker credential bytes.
- Specify any model operation and schema change in the Slice 20 decision and
  checklist before implementation. The POC uses an unversioned schema: test
  empty initialization and saved-data reopening, and use a fresh workspace for
  an incompatible change.

## Acceptance to carry forward

Prove binding creation, identical retry, conflicting retry and concurrent binding
through the public model. Reopen the same workspace in another process using
only its attempt ID and verify that inspection addresses the original cluster
and job. Exercise unavailable destinations, uncertain registration and missing
retained records without creating another execution. Preserve generic backend,
worker retry, foreign-job stop refusal and installed-wheel coverage.

An audited operator launch tool, operator authorization workflow, provisioning
layer, credential discovery and automatic execution retries are separate work;
this handoff does not introduce them. Slice 19a adds no execution schema or
binding operation.

Slice 18 cold startup and cluster teardown remain pending for an intentional
downtime window. That independent lifecycle acceptance does not block this work.
