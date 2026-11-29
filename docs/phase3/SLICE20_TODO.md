# Slice 20 — Find a worker's Nomad job from its attempt ID

Implement [SLICE20.md](SLICE20.md): save a prepared attempt's intended Nomad
destination before submission, then recover that destination and inspect the
exact job from a fresh process using only the workspace and attempt ID.

Keep this to two public Python model operations on `WorkAPI`:

| Operation | Contract |
| --- | --- |
| `bind_attempt_execution(attempt_id, nomad_address, job_id)` | Persist the intended destination without contacting Nomad. An identical repeat returns the original binding; a competing binding conflicts without changing it. |
| `inspect_attempt_execution(attempt_id)` | Read the saved binding and inspect its exact job through `NomadBackend`. Report what was observed or why observation was unavailable. Never submit, stop or replace a job. |

The trusted caller still prepares runtime resources and calls
`NomadBackend.start_worker` separately, using the saved address and job ID.
Binding records submission intent, not a successful launch or new authority.
The existing `record_launch()` continues to mean a container ID and image digest
recorded after launch. Neither operation completes a goal or establishes that
an artifact was submitted.

[Work model](../../packages/harness_api/src/harness_api/models/work.py) ·
[Schema](../../packages/harness_api/src/harness_api/schema.sql) ·
[Backend](../../packages/harness_api/src/harness_api/nomad.py) ·
[Backend HTTP tests](../../packages/harness_api/tests/test_nomad.py) ·
[Worker handoff](../worker-handoff.md)

## Define the model contracts and saved identity

- [x] Add the two operations to the existing public `WorkAPI`. Define and export their typed results through `harness_api.__all__` as needed. Keep database access, ownership checks, validation and retry decisions in the model; require no FastAPI, Click, MCP or Codex process to call them.
- [x] Define one immutable binding per existing, owner-visible attempt: its attempt identity, explicit Nomad HTTP(S) address, exact job ID and binding timestamp. Persist the binding before the caller may submit. Accept no provider credentials, worker tokens or arbitrary job specification in this operation; provision no resources and make no network request during binding.
- [x] Validate attempt IDs and job handles consistently with the existing public contracts. Define address normalization narrowly and use the same saved address for submission and inspection; do not infer that different hostnames identify the same cluster. Reject invalid addresses and embedded credentials. Preserve the job ID unchanged and prevent path/query injection without inventing a second incompatible handle rule.
- [x] Enforce owner scope and the applicable existing work-item/attempt validity rules inside the first binding transaction. State identical-retry behavior explicitly: recovering an already saved binding grants no permission to launch or bypass current worker authority. Missing or inaccessible attempts must leave storage unchanged.
- [x] Make identical binding retries return the original record, including its timestamp. Reject a changed address or job ID under that attempt. Prevent two attempts in the same workspace from claiming the same saved cluster/job pair. Enforce these invariants atomically, including concurrent callers; never overwrite a competing binding.
- [x] Keep binding intent separate from `container_id`, `image_digest`, `launched_at`, `exit_code`, `exited_at`, artifact metadata and worker grants. Binding alone must not populate launch or outcome fields. Preserve the existing `record_launch`, `record_exit`, attempt inspection and worker submission contracts.

## Persist the binding in the workspace

- [x] Extend the unversioned `schema.sql` directly with the smallest storage needed for the binding, its attempt relationship and uniqueness constraints. Keep SQL and database paths behind `WorkAPI`; add no migration framework, cluster catalog or general execution registry.
- [x] Commit the binding before returning it, so a caller/process failure immediately afterward leaves a recoverable destination. A failed write or conflicting retry must preserve the prior attempt, binding, artifact and audit history.
- [x] Test initialization of an empty database and reopening a populated database created with the updated schema. Follow the POC rule for incompatible changes: use a fresh workspace rather than silently migrating an older schema.

## Inspect only the saved destination

- [x] Resolve the attempt and binding from a coherent SQLite read, then release the database transaction before network I/O. Construct `NomadBackend` for that saved address and call `inspect` with the exact saved job ID. Require no caller-supplied cluster/job mapping, environment destination, live runtime binding or process-local cache to recover it.
- [x] Define a typed inspection result that retains the saved destination and distinguishes an unbound attempt, an observed job, a missing retained job and an unavailable observation. Keep a nonexistent/inaccessible attempt distinct from an existing unbound attempt. Include the backend's original allocation, replacement IDs and exit information when observed; reuse `WorkloadStatus` meanings without extending the generic execution state contract for lookup errors.
- [x] Treat a missing job as a current scheduler observation, not proof that submission never happened. Report connection failures, HTTP rejection and unreadable responses honestly; only an actual not-found response may establish that the job is missing. Return no invented exit code or success, and do not substitute the legacy container record for a failed Nomad read.
- [x] Keep inspection read-only in both SQLite and Nomad. It must never call `start`, `start_worker`, `stop`, a registration endpoint or a fallback cluster, and must not allocate a new identity. A binding without a submitted job, an uncertain submission and a collected job all retain their saved destination. Add no cached outcome store or reconciliation loop.

## Focused offline verification

- [x] Test the binding rules through `WorkAPI` with temporary SQLite databases: valid binding, identical retry, changed cluster, changed job ID, a cluster/job pair claimed by another attempt, invalid inputs, missing/foreign attempts and rollback. Check that binding makes zero scheduler requests and leaves existing handoff fields unchanged.
- [x] Exercise concurrent identical binds and competing binds through independent model instances/connections. Identical requests must recover one original record; competing requests must produce one winner and a conflict without partial or overwritten state.
- [x] Reuse the small local Nomad HTTP-server pattern for inspection mapping. Check that requests address only the saved cluster/job, preserve original-allocation and unknown-outcome information, and handle unbound, missing, unreachable and rejected/unreadable observations without scheduler writes. Keep domain rules in model tests rather than duplicating the backend's full status suite.
- [x] Preserve Slice 19a's registration regressions, including truncated 403 rejection with zero recovery reads and recovery-eligible truncated replies. Keep generic start, worker retries/conflicts, foreign-job stop refusal, worker status handling, architecture boundaries and the installed-wheel renderer test passing.

## Fresh-process acceptance with zero AI sessions

- [x] Use an isolated workspace and a small local Nomad HTTP fixture. In process A, create the required records through public APIs, prepare the attempt, save its binding, submit through the production `NomadBackend.start_worker` and exit. Record the exact saved address/job ID and the fixture's original allocation; use explicit dummy prepared runtime references and no provider or worker MCP session.
- [x] Start process B with only that workspace and attempt ID as lookup inputs. Instantiate `WorkAPI` afresh and call `inspect_attempt_execution`; assert it finds the original destination, allocation and observed outcome. Supply no job/address argument, inherited mapping or saved handle to process B. Check the actual HTTP requests and structured result, not just printed wording.
- [x] Repeat inspection after removing the fixture's retained job. Assert an explicit missing observation, an unchanged binding and zero new registrations or deletes. Also cover process exit after binding but before submission, and uncertain registration followed by fresh-process inspection of the same identity. Inspection must not retry execution in any case.
- [x] Run acceptance offline with zero AI sessions. This fixture proves persistence and model/backend integration; it does not claim real placement, authenticated worker handoff or cluster lifecycle acceptance. Do not start/stop the existing developer cluster or rerun the Nomad suite to prove this lookup. Slice 18 cold startup and teardown remain pending for an intentional downtime window and do not block Slice 20.

## Documentation, evidence and handoff

- [x] **Condense `docs/worker-handoff.md` into one caller walkthrough.** Show how to prepare an attempt, save its cluster and job ID, submit through `NomadBackend.start_worker()`, and inspect it from a fresh process using only the workspace and attempt ID. Explain what an unbound attempt, a missing job and an unreachable cluster mean. Keep a short description of how the worker reads its brief and returns an artifact. Link to the existing executable test for the full manual handoff. Replace and shorten existing material: the guide must be shorter at the end of Slice 20, including the new example. Preserve historical evidence as recorded. A one-line `CATALOG.md` entry is optional if developers discover public Python operations there; add a glossary entry only if the walkthrough cannot explain the concept in a sentence.
- [x] Run `make check`, `make test` and applicable production type checks. Include the fresh-process acceptance in ordinary offline tests; start no signed-in operator or worker AI session. Record actual results and any unavailable check separately.
- [x] Create and run `SLICE20_EVIDENCE.sh`, capturing command output and exit status in `SLICE20_EVIDENCE.md`. Invoke the focused tests and required checks rather than reimplementing assertions. Record the candidate revision/diff, process boundaries, saved destination, original allocation, missing-job result and zero inspection writes. Inventory and compare every pre-existing evidence script/capture, including Slice 19a and its forbidden-response follow-up, preserving all bytes and paths unchanged.
- [x] Hand off the implemented model contracts, schema compatibility requirement and remaining limitations. An operator launch tool, delegated launch authorization/audit, HTTP/CLI/MCP exposure, credential discovery, runtime provisioning, automatic execution retry and durable outcome history remain separate work.

Slice 20 is complete when a fresh process can find and inspect the saved Nomad
execution from the workspace and attempt ID alone, immutable binding retries
and conflicts are enforced atomically, and absent or unavailable jobs cause no
execution or destination change.


## Completion status

Closed by [SLICE20_EVIDENCE.md](SLICE20_EVIDENCE.md): 96 focused backend/model
cases and the full 431-test offline suite passed, along with lint, formatting
and production type checks. Three subprocess cases prove fresh-process lookup
after submission, before submission and after an uncertain reply; removing the
retained fixture job yields an explicit missing result with zero inspection
writes. Concurrent binding and rollback preserve the original identity/history.
All 33 pre-existing evidence files are unchanged. The worker guide is shorter
(202 lines / 1,259 words, previously 319 / 2,188), including its new example.

Use a fresh workspace for the incompatible unversioned schema addition. The
binding stores intent, while `record_launch` and `record_exit` keep their existing
container meanings. No operator launch surface, provisioning, automatic execution
retry or durable outcome history was added. Slice 18 lifecycle acceptance stays
pending for a separate downtime window; this run touched no real Nomad cluster.


## Inspection follow-up

[SLICE20_INSPECTION_EVIDENCE.md](SLICE20_INSPECTION_EVIDENCE.md) records the two
inspection corrections after review: match the fetched worker attempt/job
metadata to the saved binding before attributing an outcome, and reject HTTP
redirects during bound inspection. Five regressions reproduced the failures;
101 focused cases and 436 offline cases now pass, with lint, formatting and
production type checks passing. The submission walkthrough also supplies the
required model and effort. The original evidence capture remains unchanged.


The [allocation identity follow-up](SLICE20_ALLOCATION_EVIDENCE.md) also verifies
the embedded allocation job against the binding, reusing the same identity check.
Two between-reads regressions now return unavailable without attributing another
execution's outcome; 103 focused cases and 438 offline tests pass. No schema
change or retry mechanism was added, and all earlier evidence is unchanged.
