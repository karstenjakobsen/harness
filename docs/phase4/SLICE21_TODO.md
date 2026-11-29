# Slice 21 — Launch one prepared attempt through recorded MCP

Implement [SLICE21.md](SLICE21.md) and the [Phase 4 launch contract](PHASE4.md#first-launch-contract).
Prove one new consumer path:

**recorded operator MCP call → public Harness launch operation → existing
`NomadBackend.start_worker()`**.

The tool accepts only `attempt_id`. The public model checks the exact
attempt-scoped launch grant and resolves trusted prepared inputs; the backend
owns rendering and scheduler submission. Acceptance uses **one authorized
recorded MCP call, one prepared worker, one real Nomad allocation and zero AI
sessions**, plus separate negative and recovery cases.
The operator decides when to launch; a successful launch leaves the goal open
for later review.

The last sentence of `SLICE21.md` tightens the earlier handoff: after a dispatch
may have reached Nomad, absence of the job must not make replay submit again.
The existing create-only backend alone cannot enforce that after collection.
Keep the original submission outcome separate from current scheduler state:
saved confirmation remains `confirmed` after the job disappears, while a launch
without saved confirmation remains `unknown`. Neither case permits another POST.

[Work model](../../packages/harness_api/src/harness_api/models/work.py) ·
[Run/call model](../../packages/harness_api/src/harness_api/models/goals.py) ·
[Operator MCP](../../packages/harness_mcp/src/harness_mcp/server.py) ·
[Nomad backend](../../packages/harness_api/src/harness_api/nomad.py)

## Preserve the completed inspection boundary

- [x] Carry forward the allocation identity correction at `2c41786` and the [completed pre-slice](PHASE4_TODO.md). The [allocation evidence](../phase3/SLICE20_ALLOCATION_EVIDENCE.md) records refusal of another attempt's outcome when a job ID is reused between reads; matching-attempt fresh-process inspection also passes. This prerequisite needs no second implementation.
- [x] Keep initial-job identity, allocation identity, redirect, generic backend, retained-job and truncated-response regressions passing. Use `WorkAPI.inspect_attempt_execution` for fresh-process outcome verification. An unavailable observation must not become worker success, artifact submission or a goal decision.

## Resolve trusted inputs and add launch authority

- [x] Add the public model operation `WorkAPI.launch_attempt(attempt_id, *, call)` with typed results/errors exported through `harness_api.__all__` as needed. Keep domain validation, grant checks, persistence and dispatch coordination in the model, callable without starting MCP, Click or FastAPI. Work and run/call operations must use the same explicit workspace.
- [x] Supply a small trusted runtime mapping/resolver through application/session setup, keyed by attempt ID. Resolve the existing durable attempt/work item and cluster/job binding, plus complete `NomadWorkerAttempt` and `NomadWorkerRuntimeBinding` inputs. Follow the input-source table in `PHASE4.md`: the trusted preparer supplies worker/model/effort, pinned image, UID:GID, registered workspace/runtime volumes, MCP endpoint and credential-delivery references. Explicit worker selection requires model and effort. Neither the operator nor the handler selects these values.
- [x] Validate complete, consistent preparation before any scheduler request. Selection attempt ID, runtime job ID and destination must match the saved binding; validate supported input shapes and known local readiness. Missing/invalid configuration returns an actionable preparation error, not implicit binding, provisioning, credential discovery or a fallback destination. Keep credential bytes out of tool arguments, persistent launch records and audit results. Production must import no tests, historical evidence script or phase-specific fixture.
- [x] Add owner-managed grant/withdraw operations for a distinct launch action scoped to one attempt and registered operator, tied to its work item/goal revision. Assignments, work-delegation grants, completion grants, worker credentials and execution bindings do not authorize launch. Bind the exact grant to a recorded run while preserving the existing one-grant-per-run rule.
- [x] Derive the operator and grant from the trusted recorded call. In the model transaction, recheck the call's action and target, session/run state, owner/workspace, attempt, registered operator, current goal revision and exact active launch grant. Recheck on every invocation, including replay. Withdrawal or unregistration invalidates later admission; regranting requires a fresh session and cannot restore an old session's authority. Denied authority must cause zero scheduler reads, registrations or deletes.

## Persist admission and preserve the original launch outcome

- [x] Persist the authorized launch intent and its call-to-attempt/execution/grant links before scheduler mutation. Keep immutable references to the prepared effective inputs, without secret bytes, so a changed runtime configuration cannot change an admitted execution on replay. Use the smallest schema/audit extensions required; retain the existing binding uniqueness and legacy container-history meanings. Follow the unversioned schema policy: fresh workspace for incompatible changes, empty initialization and saved-data reopening tests.
- [x] Enforce a durable dispatch admission per attempt across concurrent calls, sessions, grant replacement and process restarts. Only the first admitted dispatch may enter `start_worker`; later invocations must not blindly call the create-capable method again. Preparation/authority failures before admission must not consume the attempt's dispatch. Commit admission and release SQLite before network I/O; preserve an admitted/unknown record if the process exits before it can prove whether a request was sent.
- [x] Define typed results that separate the original call's launch outcome (`confirmed`, definite rejection or `unknown`) from current execution inspection and from the MCP recorder's delivery/outcome fields. If Harness saved Nomad acceptance, the original launch remains `confirmed` even if a later read finds no job; its current execution state is unknown. If no confirmation was saved after a lost submission reply, the original launch remains `unknown`. Later reads/replay may record new observations but must not rewrite that original fact. Losing the MCP response after confirmation was saved must not downgrade it either. A handle confirms submission/retrieval, not a new allocation, worker completion or goal completion. Preserve admission and finalize in a separate transaction without pretending SQLite and Nomad commit atomically.
- [x] Make authorized replay recover by read-only checks of the exact retained job, using existing worker identity/fingerprint rules and stable prepared inputs. A missing, collected or unreachable job yields the existing missing/unavailable inspection result with no attributed exit; retain the original call's stored `confirmed` or `unknown` outcome. **Never turn that observation into another registration, a fresh attempt, a changed job/cluster or a reset admission.** Recovery observations belong to the replay's result/audit, not a rewrite of the first call. If a narrow backend recovery helper is needed, reuse its renderer/identity logic rather than creating another job implementation. Add no polling service, retry loop or reconciliation daemon, and permit no transport retry/redirect fallback that silently changes the dispatch destination.

## Wire one thin, recorded MCP tool

- [x] Add thin owner CLI commands to issue and withdraw an attempt-scoped launch grant, and an `operator ask --launch-grant GRANT_ID` selection path. Supply the trusted runtime configuration through an explicit owner-controlled startup setting. Reuse the same model grant operations and one-grant-per-run checks. Have `operator ask` pass the selected workspace, recorded run, exact grant and runtime configuration to the shipped stdio server through shared startup argument/configuration construction; keep image, mount and credential decisions out of Click and the prompt. The tool itself still accepts only `attempt_id`.
- [x] Register `launch_attempt(attempt_id)` on the supported recorded MCP startup path, with trusted runtime configuration and the launch grant bound at session creation. The handler passes only the requested attempt and trusted call context to the public operation and maps its result/error. It accepts no runtime spec, cluster/job override, actor/grant override or secrets; it performs no SQL, job construction or resource preparation.
- [x] Require a recorded run for every new Phase 4 tool. Discovery must reflect the session's live launch authority, while the public model also enforces direct invocation. Advisory and standalone sessions cannot launch. Test both discovery and direct protocol invocation; leave the existing three standalone goal reads as a separate compatibility decision. Do not bundle a new execution-inspection MCP tool in this slice.
- [x] Extend the existing recorder and structured run/history results to retain requested/resolved attempt identity, exact launch grant, registered operator, saved execution, original launch outcome and the originating call. A recorded advisory session has a run: its denied direct invocation must appear as denied in that run's history. A standalone server without a run must reject the request with zero scheduler calls; it must not create a synthetic run or a second audit mechanism. Record failed calls and later retrieval within their existing run contexts, preserving earlier history and the original call link/outcome after interruption or scheduler collection.

## Offline model and protocol verification

- [x] Test public model authority with temporary SQLite databases and the existing local HTTP fixture: a valid grant, out-of-scope attempt, assignment without grant, grant withdrawn after session start, regrant with the old session still denied, stale revision, unregistered operator, advisory run and mismatched call/action. Assert denied calls make zero scheduler requests and preserve work, binding, artifact and prior audit history.
- [x] Test missing/inconsistent runtime inputs, rollback and concurrent launch calls. Prove incomplete preparation makes zero scheduler requests, a failed transaction does not admit dispatch, and competing authorized calls cause at most one registration with one immutable attempt/destination. Reopen the database in a fresh process and verify the admission and original call links survive.
- [x] Reproduce the critical recovery case in the existing HTTP fixture: registration commits, its reply/recovery read is lost or unavailable before confirmation can be saved, and the job is then removed. Replay from a fresh process under a newly recorded authorized call. Assert the original launch outcome stays `unknown`, the binding/admission/original audit remains, and **registration count does not increase**. Cover interruption after admission but before sending and failure after submission but before finalization; neither may reopen dispatch. Also prove a retained matching job can be recovered read-only, with mismatched retained/prepared inputs refused, without rewriting the original unknown call outcome.
- [x] Test a confirmed launch whose job is later collected. Fresh-process lookup and replay must preserve the original call's `confirmed` launch outcome while reporting the current job as missing and its execution state as unknown, with zero additional registrations. Also cover loss of the MCP reply after confirmation was saved. Assert that neither confirmation nor worker exit changes the goal's status or revision.
- [x] Exercise the owner CLI grant commands and capture the stdio startup configuration produced by `operator ask` without running an AI session. Have a programmatic MCP client launch the **shipped stdio executable/module as a subprocess**, with that same workspace, recorded run, grant and trusted runtime configuration. Constructing a server directly in Python alone cannot satisfy this wiring check. Test authorized discovery/result/audit, recorded advisory denial in run history, standalone rejection without a new run/audit entry, and withdrawal/regrant behavior; both denial modes must make zero scheduler calls. Keep domain rules in model tests and use focused CLI/MCP mapping checks and a narrow external-service seam or HTTP fixture.

## Real acceptance: one allocation, zero AI sessions

- [x] Populate an isolated workspace through supported owner entry points; prepare one work item/attempt, its immutable execution binding and trusted runtime inputs. Issue the launch grant through the shipped owner CLI and select it through the same recorded-run/startup configuration that `operator ask` uses. Use the existing [deterministic Slice 19 worker](../../packages/harness_api/tests/fixtures/slice19/README.md) with dummy bootstrap credentials and the fixture's prepared resources. Start no provider/model session and require no live worker MCP service.
- [x] Start the shipped stdio server as a subprocess from a programmatic MCP client, supplying the same workspace, recorded run, exact grant and runtime configuration that `operator ask` would supply. Invoke one authorized `launch_attempt(attempt_id)`. Prove the bound job launches on real Nomad with one original allocation, expected attempt-ID output and marker, read-only runtime mount and exit 0. Follow the public audit from call to attempt, exact grant, operator and saved confirmation. A fresh process given only workspace and attempt ID must find that same execution and outcome; the goal remains open for later review. An in-process server-only test is insufficient acceptance.
- [x] In separate negative cases, directly invoke the same tool/attempt from a recorded advisory session and verify its denied call in run history; invoke from a standalone server without a run and verify rejection without a fabricated audit entry. Both must make zero scheduler calls, not merely avoid another allocation. Use request counts at the existing narrow backend/HTTP boundary. The successful real acceptance still launches only one deterministic worker; local fixture results alone cannot substitute for the real allocation.
- [x] Reuse the existing worker fixture's cluster readiness, explicit opt-in and scoped cleanup checks, including partial setup. Clean up only its owned job, volumes and directories and report any remaining identities; leave the developer cluster and unrelated workloads running. Do not duplicate a cluster lifecycle/cleanup framework or invoke teardown as a fallback. Slice 18 lifecycle acceptance remains separate and pending.

## Documentation, evidence and handoff

- [x] Update the concise caller walkthrough for trusted preparation, owner CLI grant issuance, `operator ask` grant/runtime selection and launch results. Explain the difference between the original launch outcome and current scheduler state, and read-only replay after a lost reply or collected job. Add the new command/tool authority to `CATALOG.md`; update `TERMINOLOGY.md` only for new meanings that need shared definitions. Reconcile the older Phase 4 replay paragraph with this rule: a missing job never triggers another registration or rewrites saved confirmation. Keep unrelated cleanups separate.
- [x] Run `make check`, `make test` and applicable production type checks. This slice's acceptance explicitly uses zero AI sessions; report signed-in `make test-live` separately as not run under that constraint. Separate offline authority/recovery results, real Nomad placement and scoped cleanup; leave acceptance pending if the real allocation or cleanup cannot be verified.
- [x] Create and run `SLICE21_EVIDENCE.sh`, capturing the tested revision/diff, command and exit status in `SLICE21_EVIDENCE.md`. Invoke tests and reuse fixture cleanup rather than duplicating assertions. Require real acceptance to pass with zero skips. Center the evidence on **one authorized MCP call through the shipped stdio path, one real allocation, a fresh-process lookup and zero scheduler requests on denial**, with the grant/attempt/audit links. Include focused results for confirmed-versus-unknown original outcomes and zero replay registrations, plus the existing cleanup result. Preserve historical evidence unchanged; an exhaustive hash inventory of every historical file is not an acceptance requirement.

Slice 21 is complete when the recorded MCP consumer launches one authorized,
fully prepared attempt, its audit and execution remain identifiable after process
exit, unauthorized invocation reaches no scheduler endpoint, and uncertainty
after a possible dispatch cannot cause replay to launch another worker. Scheduler
collection never rewrites the original launch outcome, and the goal stays open
for the operator's later review.


## Completion and handoff

Implemented and verified on 2026-11-29. The public `WorkAPI.launch_attempt`
operation owns exact grant/current-revision checks, trusted `PreparedLaunch`
resolution, durable admission and separate outcome finalization. The recorded
stdio tool accepts only `attempt_id`; owner CLI grant commands and
`operator ask --workspace/--launch-grant/--launch-config` share startup construction
with programmatic clients. History retains requested/resolved attempt identity,
exact session authority, original call/execution/outcome and later result snapshots.

Replay reads the admitted destination and fingerprint without another
registration. Confirmation survives collection and lost MCP delivery; an original
unknown outcome stays unknown after retained-job recovery or collection. Failed
preparation and denied authority reach no scheduler endpoint. Concurrent callers,
rollback, interruption on either side of submission and fresh-process recovery
are covered. Worker exit and launch confirmation leave goal decisions unchanged.

The [executable evidence](SLICE21_EVIDENCE.sh) and [capture](SLICE21_EVIDENCE.md)
record `make check`, production type checks, **478 offline tests**, **40 focused
model/stdio tests**, and **one real-allocation acceptance with zero skips**. The
real case follows one authorized shipped-stdio call through grant/operator/attempt
and saved confirmation, observes the original allocation and exit 0 from a fresh
process, and separately proves zero scheduler requests for advisory/standalone
denials. Existing fixture cleanup and post-run readiness passed. The developer
cluster and unrelated workloads stayed running; no cluster lifecycle transition
was attempted. Historical evidence remains unchanged.

Signed-in `make test-live` was not run under the explicit zero-AI acceptance
constraint. Trusted preparation still supplies registered volumes, task-user
access, provider delivery and the worker MCP endpoint; launch provisions none of
these. After the incompatible unversioned schema change, use a fresh workspace.
A staged-resource failure after admission leaves that dispatch closed; automatic
retry/reconciliation and execution-inspection MCP remain outside this slice.
Slice 18 cold startup/teardown acceptance remains separately pending.


## Review follow-up

The [review capture](SLICE21_REVIEW_EVIDENCE.md) records fixes for a prepared-input
verification gap between scheduler reads, configuration text in malformed-URL
errors, and swallowed generic backend runtime failures. Replay and fresh-process
owner lookup now share full prepared-metadata inspection on both job and
allocation records. The redundant recovery pre-read is gone. Runtime failures
retain admission and surface as failed calls; they cannot reopen dispatch.
The original evidence script and capture remain unchanged.

Verification after review: `make check`, production type checks, **484 offline
tests**, **46 focused launch/stdio tests**, and **one real Nomad acceptance with
zero skips** all passed. Scoped cleanup and post-run readiness passed; developer
cluster/unrelated workloads stayed running. Signed-in tests remain not run under
the zero-AI constraint. The pre-existing validator import cycle remains the
separate cleanup already noted in the Phase 4 plan.


## Dispatch-error follow-up to `301a102`

The launch operation now catches only typed submission uncertainty for a normal
`unknown` result. A retained-job metadata conflict raises public
`LaunchConflictError` (a `WorkConflictError` subtype), and MCP delivers that error
and records a failed dispatch call. Unexpected language and I/O exceptions
propagate as failed calls. Admission and the original call/grant/execution links
remain saved in every case; replay never enters registration, even after the
foreign job is collected. The saved original unknown fact remains separate from
the error delivered to the operator. No schema or retry/judgment logic changed.

The [error evidence script](SLICE21_ERRORS_EVIDENCE.sh) and
[capture](SLICE21_ERRORS_EVIDENCE.md) record the failing regressions and final
verification: `make check`, production type checks, **492 offline tests** and
**54 focused model/stdio tests** passed. The stdio test verifies an explicit
conflict, failed-call audit and read-only retrieval; the HTTP fixture and fresh
process verify zero replay registrations and unchanged foreign-job/history data.
Earlier evidence scripts and captures remain unchanged. Signed-in tests stayed
off under the retained zero-AI constraint; real Nomad placement was not rerun for
this error-only fix, and no developer cluster resources were accessed.
