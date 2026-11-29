# Phase 4 pre-slice — Prepare the operator launch boundary

**Done when** a trusted caller has a clear contract for launching one prepared attempt, inspection can safely attribute the result to that attempt, and the engineer implementing the first MCP launch tool knows which existing operations to call. This pre-slice adds no launch tool.

## 1. Close the remaining inspection bug

- [x] Add one regression to the existing Nomad HTTP fixture. The first job read returns attempt A. Before the allocation read, the same job ID is reused for attempt B, whose worker exited successfully.
- [x] Make bound inspection check the allocation’s job identity before returning its allocation ID, status or exit code. If ownership cannot be established, use the existing inspection failure contract.
- [x] Verify that inspecting A never reports B’s success and that an allocation belonging to A still returns its actual outcome.

## 2. Define what `launch_attempt(attempt_id)` consumes

- [x] In the existing Phase 4 plan, distinguish **prepared** from **ready to launch**. A prepared attempt has a durable ID and work item. A launch also needs a saved cluster/job binding, a worker specification and a trusted runtime binding.
- [x] For each input required by `NomadBackend.start_worker(attempt, runtime_binding)`, name its source. Identify which values already exist in Harness, which the trusted runtime supplies, and which still lack a resolver. The operator-facing argument stays `attempt_id`.
- [x] Define the authority check. The MCP server supplies the recorded run and call identity. The public Harness operation checks that the active grant authorizes launch for the target attempt. State explicitly whether an existing grant covers launch or a distinct grant is needed. A saved Nomad binding alone grants no authority.
- [x] Define the failure and retry behavior. Missing inputs or denied authority produce zero scheduler calls. A lost launch reply keeps the original attempt, cluster and job ID. Repeating the MCP call must never silently create a fresh attempt.

## 3. Keep the first consumer small

- [x] Record the intended call path in the plan: **recorded operator MCP call → public Harness launch operation → existing `NomadBackend.start_worker()`**. The MCP handler passes the request and trusted call context. The backend owns rendering and scheduler submission.
- [x] Require a recorded run for the future launch and execution-inspection tools. Check discovery **and** direct invocation when those tools are implemented. Leave the existing standalone goal reads as a separate compatibility decision.
- [x] Keep the production path independent of `tests/`, archived evidence scripts and phase-specific fixtures. A deterministic fixture can exercise the public operation from the test side.

## Verification and handoff

- [x] Run the focused inspection regression, `make check` and `make test`. The pre-slice needs zero AI sessions and no live cluster.
- [x] Update only the existing Phase 4 plan with the launch contract and any missing input resolver. Keep the Kiro probe, skill-prompt wording and CLI catalog cleanup off the critical path.

**The first actual Phase 4 slice** then proves one thing end to end: a recorded, authorized MCP call launches one prepared attempt on Nomad, and a fresh process can follow that attempt to the correct execution. That is where I’d spend the real-cluster test.

## Completion

The inspection regression and allocation identity check were already implemented
at `2c41786` and were reverified for this pre-slice. The existing
[Phase 4 plan](PHASE4.md#first-launch-contract) now defines prepared versus ready,
every submission input's source, the missing trusted resolver, a distinct launch
grant, recorded-run requirements and failure/replay behavior. Its verification
section records 5 focused cases and 438 offline tests passing, plus lint and
formatting. No production consumer, launch tool or schema was added; the recorded
boundary review and all earlier evidence remain unchanged.
