# Slice 17 — Standalone Nomad worker rendering

The active decision is the renderer-only checklist in [SLICE17_TODO.md](SLICE17_TODO.md).
Production owns `render_nomad_worker_job(attempt, runtime_binding)` and its packaged
Jinja template. It accepts worker selection, attempt identity and prepared runtime
bindings without a checkout, database, cluster or AI session. It contains no
Phase 2 metadata, work-item identity, receipt handling or development probe flag.
The development command calls the public function, then adds its own three
`phase2_*` metadata fields and optional Kiro probe flag before saving the job.

Acceptance uses fresh Slice 17 inputs and frozen jobs captured with the baseline
rendering tools, never earlier evidence workloads or receipts. The standalone
built wheel renders a worker job without experiment conventions; the development
command using that wheel reproduces its complete frozen A/B/C jobs with no masked
fields. No-flags Codex, explicit saved-login selection, caller-level assignment
independence and credential delivery independence remain distinct regressions.
`NomadBackend` submission and its allocation guard remain for a later slice.

## Earlier discussion

**Yes. I’d change the order. Slice 17 should connect the proven worker job specs to `NomadBackend`.** My earlier proposal would give the operator an MCP tool for saving an assignment. Slice 16 already proved the underlying model operation. The more valuable question now is whether a prepared attempt can run through the production Nomad adapter using the same worker configuration that worked in Phase 2.

I checked `main` at `fdc330f`. The two implementations are already close. Both submit a single batch task named `workload`, disable automatic retries, and use create-only Nomad registration. The difference is that `NomadBackend.start()` builds a job from just **image and argv**, while the Phase 2 renderer also supplies the **task user, environment, volumes, mounts, and credential-delivery templates**. The backend already knows how to inspect the original allocation and report its exit. That is the part I’d reuse. [Nomad backend](https://github.com/karstenjakobsen/harness/blob/fdc330f/packages/harness_api/src/harness_api/nomad.py) · [Worker job template](https://github.com/karstenjakobsen/harness/blob/fdc330f/dev/phase2/job.json.j2)

### Slice 17 — Run a prepared worker job through `NomadBackend`

I’d make one small architectural change: **separate building a Nomad job from registering it**. Keep the existing `start(run_id, spec)` entry point for its callers. Give the Phase 2 runner a Nomad-specific entry point for submitting its rendered worker job. Both paths should use the same registration and lost-response handling.

| Component | Responsibility in Slice 17 |
|---|---|
| **`WorkAPI`** | Supplies the existing work item and prepared attempt. Its domain contract can stay as it is. |
| **Phase 2 runner and Jinja** | Prepare scratch, bind worker MCP, stage credentials, and render the selected worker image and configuration. The runner calls the backend for job submission and inspection. |
| **`NomadBackend`** | Own the Nomad job identity, register the rendered job once, reconcile an uncertain response, inspect the allocation, and stop it when requested. |

**The one detail I’d insist on is retry identity.** Today the backend fingerprints `[image, argv]`. Two rendered jobs can have identical image and argv but mount different workspaces or reference different credentials. Reusing the same execution ID with either change must produce a conflict. Have the backend fingerprint the effective rendered job configuration, including mount and credential **references**, before it adds its own fingerprint metadata. Give one component ownership of the job ID and registration envelope. [Current registration logic](https://github.com/karstenjakobsen/harness/blob/fdc330f/packages/harness_api/src/harness_api/nomad.py#L77)

**The acceptance test can run with zero AI sessions.** Prepare one attempt, render the existing Phase 2 probe job, submit it through `NomadBackend`, and have it read its own brief through worker MCP. Verify the audited read, one allocation, and the scheduler-observed exit code. While Nomad retains the job, repeat the identical submission and recover the same handle. Change only a mount reference under the same execution ID and verify a conflict. Existing Phase 2 runs already demonstrated that Codex and Kiro can do the work. This slice proves the new connection.

I’d keep raw Nomad job submission callable only by trusted runtime code. The eventual operator tool can stay small: `launch_attempt(work_item_id, worker, model, effort, credential_ref, retry_key)`. The operator chooses **whether and how to try the assignment**. The runtime translates that choice into an approved job. Connecting the renderer and backend first gives us a working implementation to put behind that tool.

> I want us to work backwards from the good known job specs onto the next layer."

Yes. I’d revise my Slice 17 proposal. **Start with the Nomad jobs we know work and build the function that produces them.** `NomadBackend` is the next consumer once we trust that function.

### Slice 17 — Render a worker attempt into a known-good Nomad job

Take the successful Phase 2 Codex and Kiro jobs as reference outputs. Pick two that performed the same assignment. Read them side by side and trace each meaningful difference back to its source. That gives us the inputs for the renderer.

| What appears in the working job | Who supplies it |
|---|---|
| Attempt ID, worker choice, model, supported effort setting, selected credential reference | The saved execution request. For Slice 17, a fixture can supply these values. |
| Pinned image, entrypoint, worker-specific arguments and environment | Trusted worker configuration derived from the working Codex and Kiro jobs. |
| Workspace volume, worker MCP address, and how the selected credential is made available | The runtime preparing this particular attempt. The provider credential and the attempt’s Harness MCP credential serve separate purposes. |
| Task group, batch lifecycle, restart policy, resource defaults | The existing Nomad Jinja template. Fixed settings can stay in the template. |

The interface I’d aim for is this small:

```python
job = render_worker_job(attempt, runtime_binding)
```

The **brief and skill hints stay in Harness**. Both images already know how to start from an attempt ID and fetch their assignment. Changing “write five Danish cities” to “fix the chess test” should require zero changes to rendering.

**Acceptance can run cold.** Feed the renderer the inputs from the two successful runs. Compare the resulting job objects with the known-good specs, accounting explicitly for run-specific IDs and paths. Include the Phase 2 case where the same Codex worker receives its API key through a different supported delivery mechanism. That third case proves something the Codex/Kiro pair alone cannot: credential delivery can vary independently of worker choice. Use the existing Jinja template and have the Phase 2 rendering command call the extracted function so there is one implementation to maintain.

**I’d stop Slice 17 at the rendered job.** Zero Nomad submissions, zero AI sessions, zero database changes. The deliverable is an inspectable spec and a tested answer to *“What information does Harness actually need to produce this?”* Then the next slice connects that exact output to `NomadBackend` and proves registration and inspection on the real cluster.

> And if ever introduce a Kubernetes- or DockerBackend how do we add a interface for NomadBackend to follow ? Python does not use interfaces as i remember . Correct me if I’m wrong on that. Analyze how we make the NomadBackend for this slice

Python has interfaces, and **Harness already has the one you’re asking for**. Slice 9 defined `ExecutionBackend` using `typing.Protocol`. `NomadBackend` satisfies it by providing `start`, `inspect`, and `stop` with compatible signatures. It doesn’t need to inherit from `ExecutionBackend`. A future `DockerBackend` or `KubernetesBackend` can satisfy the same contract, and a type checker can check any of them where a caller expects an `ExecutionBackend`. [Current execution contract](https://github.com/karstenjakobsen/harness/blob/fdc330f/packages/harness_api/src/harness_api/execution.py)

**For Slice 17, I’d keep that interface and extract the Nomad worker renderer beside `NomadBackend`.** There are two distinct questions here:

| Question | What we know today |
|---|---|
| **How does a caller control a workload?** | Slice 9 established `start(run_id, spec)`, `inspect(handle)`, and `stop(handle)`. |
| **What does a worker need in order to start?** | The current `WorkloadSpec` carries only an image and argv. The working Nomad jobs also need a workspace, worker MCP access, and provider credential delivery. Phase 2 proved concrete ways to supply them. |

The second question is where working backwards matters. If we add `nomad_variables`, `task_groups`, or a rendered job dictionary to `WorkloadSpec` today, every future backend inherits a Nomad-shaped input. If we design a universal credential-and-volume abstraction today, we’re guessing what Docker and Kubernetes will need. **We can make progress without doing either.**

### What I’d build in Slice 17

1. **Extract one function** alongside the existing Nomad adapter, for example `render_nomad_worker_job(attempt, runtime_binding)`. Keep it callable without a cluster, database, or AI session. Keep Jinja and Nomad field names inside that implementation. The renderer returns the inspectable job.
2. **Give it two small inputs derived from the proven jobs.** The attempt supplies its ID, worker, model, and supported effort setting. The trusted runtime binding supplies the pinned image, prepared workspace, MCP endpoint, and resolved credential-delivery information. The operator’s credential choice remains independent of the worker choice. The renderer receives the references it needs to construct the job.
3. **Make the existing Phase 2 render command call it.** That gives the extracted function a real caller and removes the old rendering path. Compare its output with the known-good Codex and Kiro jobs, including the case where the same Codex credential method uses a different delivery mechanism.

I’d leave `NomadBackend.start()` unchanged in this slice. There is a concrete reason: **the existing backend adds a prestart allocation guard, while the Phase 2 worker template shown in the repo defines only the workload task.** If we merge rendering and submission in one change, we have to decide immediately whether every worker gets that guard and which component owns it. A renderer-only slice can faithfully reproduce the proven worker jobs. The subsequent submission slice can make that lifecycle decision explicitly and verify it on Nomad. [Backend guard](https://github.com/karstenjakobsen/harness/blob/fdc330f/packages/harness_api/src/harness_api/nomad.py) · [Phase 2 job template](https://github.com/karstenjakobsen/harness/blob/fdc330f/dev/phase2/job.json.j2)

When a second backend arrives, take **the same worker attempt** and produce a working Docker container configuration or Kubernetes Job. At that point we’ll know which inputs are genuinely shared. The operator should be able to say *“run this attempt with Kiro and this credential.”* Only the selected backend needs to know how that becomes a Nomad task, a Kubernetes Job, or a Docker container.
