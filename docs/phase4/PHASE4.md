**Phase 4 as giving the operator an audited MCP interface to delegate work, launch a one-shot worker, and inspect what it delivered.** Phase 3 gives a trusted Python caller the execution interface. Slice 20 adds the durable link from an attempt ID to its Nomad job.

The first Phase 4 slice can be small: **launch one already-prepared attempt through MCP**. The operator supplies the attempt ID. Harness checks the grant, records the call, and uses the existing Python interface to launch the worker. A later session can use that same attempt ID to find out what happened.

From there, add delegation and review. **The operator decides** what work to request, whether the artifact meets the goal, and whether another attempt is worthwhile. **Harness enforces authority and preserves the evidence.** Nomad stays behind the Python interface, so the operator never needs to construct a job spec.

## First launch contract

This is the contract for the first actual Phase 4 slice. The pre-slice defines
the handoff and verifies inspection; it adds no launch operation, grant or MCP
tool. The existing consumer path still ends at trusted Python submission.
The [pre-slice checklist](PHASE4_TODO.md) records this handoff.

### Prepared versus ready to launch

**Prepared** means `WorkAPI.create_attempt()` has saved a durable attempt ID under
an immutable work item. **Execution-bound** means `bind_attempt_execution()` has
also saved its Nomad address and job ID. Neither operation constructs a complete
worker/runtime specification, provisions resources or authorizes launch.

**Ready to launch** additionally requires a trusted, preconfigured runtime to
resolve that attempt to validated `NomadWorkerAttempt` and
`NomadWorkerRuntimeBinding` inputs, with their resources prepared. The launch
operation must check that the selection's attempt ID and runtime's job ID agree
with the saved attempt and binding. Readiness is checked for each call; it is not
a permanent permission flag. Launch authority is checked separately below.

The operator-facing argument remains **only `attempt_id`**. Input sources are:

| Input consumed by submission | Source and current availability |
| --- | --- |
| `NomadBackend` address | The existing saved execution binding's `nomad_address`; never an MCP argument or fallback destination. |
| `NomadWorkerAttempt.attempt_id` | The existing prepared attempt's public `id`, resolved in the selected workspace. |
| `worker`, `model`, `effort` | Trusted runtime configuration. Explicit worker selection requires both model and effort; absent selection uses the supported Codex saved-login defaults. These selections are not saved by `create_attempt()` or resolved by an existing model operation. |
| `NomadWorkerRuntimeBinding.job_id` | The existing execution binding's exact `job_id`; a configured runtime must match it. |
| `image` | A digest-pinned worker image supplied by the trusted runtime. The post-launch `record_launch()` image field is not a source of launch intent. |
| `user` | Numeric task UID:GID supplied by the trusted host preparer, with access to the prepared workspace/runtime paths. |
| `workspace_volume`, `runtime_volume` | Distinct, already-registered host-volume references supplied by the trusted preparer. Harness already records `scratch_path` via `set_scratch()` and optional repository/base-SHA input in the work item; it does not turn those records into registered mounts. The separate private runtime directory is also prepared externally. |
| `mcp_url` | A worker-reachable endpoint supplied by the trusted runtime, serving the selected Harness workspace. No model operation currently resolves that endpoint for an attempt. |
| `auth`, optional `provider_variable` | Trusted provider-delivery configuration supported by the existing renderer. The preparer stages private runtime files or the referenced Nomad Variable beforehand. Provider authentication and the worker MCP credential are separate authorities. |
| Credential contents and workspace bytes | Trusted preparation, outside tool arguments, launch records and job metadata. Existing APIs can bind scratch and issue the attempt credential; they do not supply provider credentials, clone the checkout or provision volumes at launch. |

**At the pre-slice boundary, missing:** a production resolver from an attempt ID to the complete
trusted worker/runtime inputs. The first slice should supply a small explicit
configuration mapping or resolver through trusted application/session setup.
The public launch operation uses it; the MCP handler must not assemble jobs,
select images/mounts, discover credentials or import test fixtures. The resolver
does not create missing resources. Known incomplete preparation fails locally;
a resource that disappears afterward may still be rejected by Nomad.

### Authority and the consumer path

The intended path is:

**recorded operator MCP call → public Harness launch operation → existing
`NomadBackend.start_worker()`**.

The future public operation can be `WorkAPI.launch_attempt(attempt_id, *, call)`.
The MCP server supplies the trusted recorded run/call reference. The model
derives the registered operator and exact grant from that recorded context,
validates its action and target, and resolves the prepared inputs. Submission
uses `NomadBackend(saved_address).start_worker(selection, runtime_binding)`;
the backend retains responsibility for rendering, fingerprints and create-only
scheduler submission. Use the same explicit workspace for call history and work.

**A distinct attempt-scoped launch grant is needed.** The current work-delegation
grant permits saving work items; an assignment records responsibility; the worker
credential permits worker MCP operations. None authorizes scheduler launch, and
the saved Nomad binding grants no authority. The actual slice must add an
owner-issued launch grant and bind its exact identity to the recorded session,
preserving the existing one-grant-per-run rule.

Inside its write transaction, the public operation must check the recorded call,
launch action, target attempt, owner/workspace, current work-item goal revision,
registered operator and exact active grant, including on replay. Withdrawal or
unregistration denies a later call; a replacement grant requires a fresh session.
Record the admitted call-to-attempt/execution link before scheduler mutation,
then release SQLite before network I/O. SQLite and Nomad do not form an atomic
transaction: an admitted submission may have reached Nomad even if later audit
finalization or reply delivery fails. Preserve the call link and uncertainty.

Both future launch and execution-inspection tools require a recorded run. Test
their discovery and direct invocation; hiding a tool is not an authority check.
Advisory/unrecorded sessions cannot launch. The compatibility decision about the
three existing standalone goal reads remains separate.

### Failure, replay and first-slice acceptance

Missing attempts/bindings, absent or invalid runtime inputs, mismatched prepared
identities and denied authority must produce actionable errors **before any
scheduler call**, including inspection/readiness reads. Explain which preparation
step is missing without exposing secrets. The handler must not repair preparation,
silently rebind an attempt or provision a replacement runtime.

A lost launch reply retains the original attempt, cluster, job ID and prepared
selection/runtime inputs. A repeated MCP invocation is a new recorded call and
must recheck its exact authority. An authorized identical replay uses the
existing retained-job recovery path; changed inputs conflict. It never silently
creates a fresh attempt, chooses another cluster or restarts a retained job.
Recovery observations depend on Nomad retaining its records. A durable dispatch
admission permits only its first caller to enter create-capable submission. After
admission, replay is read-only even if the job is missing or collected. Saved
confirmation remains `confirmed`; without saved confirmation the original outcome
remains `unknown`. A later observation never rewrites that fact or permits another
registration. This prevents automatic redispatch, without promising atomic commit
across SQLite and Nomad or exactly-once worker execution. A returned handle establishes
submission/retrieval, not worker success, artifact delivery or goal completion.

The first actual slice should prove **one authorized recorded MCP launch call,
one ready attempt, one deterministic worker and zero AI sessions** on Nomad.
Check the structured result and audit link to the attempt/operator/exact grant,
then use a fresh process with only the workspace and attempt ID to find the same
execution. Separately, invoke the same tool/attempt directly without authority
and prove zero scheduler requests, not merely zero extra allocations. Production
must remain independent of `tests/`, archived evidence scripts and phase-specific
fixtures; deterministic workers are supplied only by acceptance setup.

### Inspection prerequisite

The between-reads finding at `944f2a9` was fixed in `2c41786`. Bound inspection
checks both the first job response and the returned allocation's embedded job
against the saved worker identity, and checks its `JobID`, before attributing an
allocation, status or exit code. A mismatch is `unavailable` with no attributed
outcome. The [existing fixture regression and capture](../phase3/SLICE20_ALLOCATION_EVIDENCE.md)
cover job-ID reuse between reads and the matching-attempt case. Preserve the
initial-job identity and redirect regressions as well; add no second inspector.

The Kiro probe, shared skill-prompt wording, CLI catalog/checkout dependency and
validator-import cleanup remain separate from this first consumer boundary.

### Pre-slice verification

The inspection correction was already present at code revision `2c41786`; no
new production or test changes were needed for this handoff. Verification used
only local HTTP fixtures and temporary workspaces, with zero AI sessions and no
live cluster:

```text
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_attempt_execution.py -k 'between_reads or fresh_process_finds_original_execution'
5 passed, 48 deselected in 3.35s

make check
All checks passed! (lint and formatting)

PYTHONWARNINGS=error make test
================ 438 passed, 16 deselected in 67.94s (0:01:07) =================
```

The focused cases verify refusal of another attempt's allocation and successful
fresh-process lookup of the matching attempt, including an uncertain submission.
All 37 pre-existing evidence scripts/captures passed their recorded SHA-256
comparison. The next implementation is the actual recorded MCP launch consumer
and its missing trusted runtime/grant plumbing, followed by the real-cluster
acceptance described above.

## Boundary review at `02c8e22`

The observations below retain their recorded revision and verification scope;
they do not describe new consumer paths implemented by this pre-slice.

> I would like to do some boundary inspections on the whole system especially look for consumer paths or accidental wired in paths o old tests or one off scripts

I traced the shipped entrypoints at `02c8e22`. **I found no production path that invokes a historical slice evidence script, imports the deterministic Nomad fixture, or launches a worker from the web mock.** I did find one old experiment mode baked into a shipped image, one CLI dependency on the source checkout, and one audit boundary worth settling before Phase 4.

### Findings

| Priority | Finding | What I’d change |
|---|---|---|
| **Before Phase 4** | **MCP audit depends on how the server starts.** `operator ask` starts a recorded run. Starting the shipped `harness_mcp` executable directly without a run ID skips the recorder and still exposes `list_goals`, `get_goal_tree` and `get_goal_progress`. History and write tools are restricted. This was an intentional standalone mode, but “all operator reads are audited” only holds for the recorded path. [Server registration](https://github.com/karstenjakobsen/harness/blob/02c8e22/packages/harness_mcp/src/harness_mcp/server.py#L121-L142) | Make a recorded run a prerequisite for every Phase 4 operator tool, including execution inspection. Decide separately whether anyone still consumes the three standalone reads before retiring them. |
| **Small cleanup** | **The Kiro image still ships the Slice 14 brief-only probe.** Setting `HARNESS_WORKER_BRIEF_ONLY=1` replaces the assignment prompt with “report that you read it” and removes submission from the trusted tool list. The production renderer never sets it. Its identifiable callers are the archived experiment and an entrypoint test. This is the clearest case of a test scenario surviving inside the product. [Kiro entrypoint](https://github.com/karstenjakobsen/harness/blob/02c8e22/workers/kiro_worker.py#L22-L61) | Remove the switch and its dedicated test unless there’s a current caller that needs a brief-only worker. A diagnostic can call `get_work_brief` directly. Preserve the archived evidence. |
| **Packaging boundary** | **`operator work create` reads the Harness Git checkout even when the caller supplies zero skills.** The command imports the catalog unconditionally. The default reader locates `skills/` by walking four directories up from the installed Python module. That works in the supported editable checkout, but it makes a simple owner-created brief depend on that checkout. The standalone wheel test proves the **renderer** works independently. [CLI consumer](https://github.com/karstenjakobsen/harness/blob/02c8e22/packages/harness_operator/src/harness_operator/commands/work.py#L34-L47) · [Git reader](https://github.com/karstenjakobsen/harness/blob/02c8e22/packages/harness_api/src/harness_api/skill_source.py#L10-L15) | Skip catalog import on this command when no skill pins were requested. Keep the intentional catalog refresh at `operator ask` startup. |
| **While the engineer is already in Slice 20** | **The work model and Nomad adapter import each other.** `WorkAPI.inspect_attempt_execution()` imports `NomadBackend` inside the method. The comment explains why: the backend imports `validate_attempt_id` from the work model. The renderer imports that validator from the same place. [Work model](https://github.com/karstenjakobsen/harness/blob/02c8e22/packages/harness_api/src/harness_api/models/work.py#L805-L825) · [Backend](https://github.com/karstenjakobsen/harness/blob/02c8e22/packages/harness_api/src/harness_api/nomad.py#L9-L17) | Move the shared attempt-ID validator into a small dependency-free module. That removes the cycle without introducing a backend factory or plugin framework. |

### Where the consumers actually are

- **Worker launch:** `NomadBackend.start_worker()` is a trusted Python operation. The integration tests call it. I found no launch caller in Click, FastAPI, operator MCP, worker MCP or `web/`. **That gap is intentional** and is the boundary Phase 4 will cross.
- **Worker delivery:** Both worker images copy their provider entrypoint and the shared runtime from `workers/`. They fetch the assignment over worker MCP and submit a workspace-relative file. I found no baked-in chess or Danish-city task in either image. One wording mismatch remains: the shared prompt tells workers to read assigned skills before starting, while delegated workers are meant to choose useful skills themselves. I’d change that sentence to “Discover and read skills relevant to your assignment.” [Shared worker instruction](https://github.com/karstenjakobsen/harness/blob/02c8e22/workers/worker_runtime.py#L12-L18)
- **Web:** The browser consumes its own `/api/events`, `/api/commands` and `/api/secrets` demo routes. Those routes use the web scenario store. I found no connection from them to the Harness workspace database or Nomad. [Web store](https://github.com/karstenjakobsen/harness/blob/02c8e22/web/components/operator/store.tsx)
- **Historical examples:** Chess remains in the skills catalog, where domain-specific instructions belong. The operator draft prompt does still use “track food for seven days” as an example. It isn’t a hardcoded branch, but the generic instruction about extracting an explicitly stated duration already covers it. [Draft prompt](https://github.com/karstenjakobsen/harness/blob/02c8e22/packages/harness_operator/src/harness_operator/codex.py#L77-L90)

**My recommendation:** settle the recorded-run rule before adding the first MCP launch tool. Remove the Kiro probe and fix the shared skill wording in a small worker cleanup. I wouldn’t open a broad refactor or add a new architecture-test framework for these findings.

This was a source and consumer-path inspection. I independently ran **29 focused architecture, worker-entrypoint, CLI handoff and worker-MCP tests**. All passed. I didn’t run a live AI session or a Nomad job for this review.

Slice 21 implements this boundary with owner-controlled `PreparedLaunch` mappings,
`WorkAPI.launch_attempt`, an exact attempt launch grant and shared stdio startup
configuration. See the [current caller walkthrough](../worker-handoff.md#launch-through-a-recorded-operator-session).
