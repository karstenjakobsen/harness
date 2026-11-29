Production boundary. Put render_nomad_worker_job(attempt, runtime_binding) and its packaged Jinja template in packages/harness_api. Its inputs describe the worker attempt and the runtime resources already prepared for it. The Phase 2 command translates its own receipt and CLI flags into those inputs. All receipt parsing, fixture handling, checkpoints, and evidence capture stay under dev/phase2. Production code must never import, execute, or read files from dev/. Slice 17 ends when the renderer returns the job. NomadBackend submission belongs to a later slice.

**DONT WIRE IN anything from dev/phasexx - its ment for testing the docker image worklaunch specs!!**

The Phase 2 command owns its `phase2_attempt_id`, `phase2_work_item_id` and
`phase2_run_id` metadata and the optional Kiro `HARNESS_WORKER_BRIEF_ONLY` probe
flag. It adds them **after** calling the public renderer. Production rendering
requires no work-item ID, experiment metadata, receipt or probe flag.

# Slice 17 — Render a worker attempt into a Nomad job

Extract `render_nomad_worker_job(attempt, runtime_binding)` beside the existing
Nomad adapter and route the Phase 2 worker rendering command through it. The
function returns an inspectable job without a database, cluster or AI session.
This implements the final renderer-only proposal in the [Slice 17 discussion](SLICE17.md).

Acceptance uses **new Slice 17 inputs and reference jobs**, generated with the
existing rendering tools before extraction. Do not reuse earlier evidence work
specs, receipts, job JSON, saved workspaces or workload fixtures. The reusable
parts are the proven rendering code, worker configuration and Jinja template.

The evidence claim is precise: **the Phase 2 render command, using the extracted
renderer from a built wheel, reproduces its established complete output for
fresh inputs**. Earlier runs establish live behavior. The standalone wheel
renders the worker job without experiment metadata or the development probe
flag; the caller adds those fields and preserves its historical output exactly.

`ExecutionBackend`, `WorkloadSpec` and `NomadBackend.start/inspect/stop` retain
their contracts. Submission, registration fingerprints, allocation guards,
automatic retries, provider provisioning and operator launch tools remain future
work. This slice performs zero Nomad submissions and zero AI sessions, and adds
no database schema or domain persistence changes.

## Establish fresh reference jobs before extraction

- [x] Make the final renderer-only decision and this reference-generation rule explicit at the top of `SLICE17.md` and in the active phase pointer in `AGENTS.md`. Earlier proposals to submit through `NomadBackend` are context for a later slice.
- [x] Author a new, small Slice 17 assignment fixture, for example an equipment inventory delivered as `equipment-index.txt`. Use new titles, brief, output name, attempt/job identifiers and runtime bindings. Do not load or copy `cities.json`, `file-mode.json`, an earlier probe workload, or any saved evidence receipt/job. The same new assignment supplies the Codex and Kiro cases; its contents remain outside rendering.
- [x] Generate the reference specs with the **unchanged current** `dev/phase2/experiment.py` worker render path and `job.json.j2`, before replacing that path. Pass the new fixture explicitly to `seed --fixture`; never rely on its existing default. Use only a newly created disposable workspace, fresh receipts and fresh prepared attempts. Rendering must not issue credentials, start MCP, read provider secrets, build/pull images, or submit jobs.
- [x] Save the fresh input manifests and generated A/B/C job JSON in a dedicated Slice 17 fixture directory. Capture concrete attempt/job IDs, volume names, endpoint and UID/GID for renderer inputs, and the work-item ID and experiment flags separately as caller data. The complete Phase 2 command output is the reference, including the metadata that command owns. Keep one provenance note with the baseline commit and capture commands/options. Do not introduce a normalization framework or per-field digest inventory.
- [x] Freeze a small compatibility comparison from fresh receipts for the existing Codex invocation with **no launch flags and no saved launch configuration**, alongside an explicit `codex` / `auth-json` selection. Capture the bootstrap and complete task environment. Both use the saved-login bootstrap, but only the explicit selection emits `HARNESS_WORKER_ENGINE`, `HARNESS_WORKER_MODEL`, `HARNESS_WORKER_EFFORT` and `HARNESS_WORKER_AUTH`. Preserve their absence on the no-flags path without inventing a default model or effort.
- [x] Freeze those expected outputs before implementing the extracted renderer. Candidate tests must read the saved reference objects, never generate their expectation through the candidate function or its refactored caller. Keep one production worker renderer; do not retain a second copy of legacy Python rendering logic as a test oracle. Regeneration must be a deliberate, reviewable action using the recorded baseline tools and Slice 17 inputs.

The current development `render` command also calls `operator work show` to save
inspection data. Fresh temporary database records are therefore permitted for
reference capture and full-command comparison setup. The standalone production
renderer and its tests must not open a database. No existing workspace or
database schema is changed by this preparation.

| Fresh reference case | Worker and provider auth | Delivery to the task | What it establishes |
| --- | --- | --- | --- |
| A | Codex, API key | Private runtime file reference | Codex image, environment, bootstrap and mounts. |
| B | Kiro, API key | Private runtime file reference | The same new assignment can render for another worker with its supported model/effort settings. |
| C | Codex, the same API-key method as A | Nomad Variable template reference | Provider delivery varies independently of worker choice and auth method. |

Use explicit digest-form image references and inert credential references for
these cold fixtures. They prove rendering, not that an image or credential has
been exercised live. A provider reference inherited from trusted tool defaults
is configuration, not evidence that a Nomad Variable exists. Do not contact
Nomad or retrieve a secret to generate an expected spec.

[Current renderer](../../dev/phase2/experiment.py) ·
[Current Jinja template](../../dev/phase2/job.json.j2)

## Define inputs from the freshly rendered jobs

- [x] Trace each meaningful field in A, B and C to its owner: attempt/request data, trusted worker configuration, per-attempt runtime binding, fixed Jinja defaults or the Phase 2 caller. Include job ID/name, image, task user, entrypoint/argv, worker environment, host networking, workspace/runtime volumes, mounts and credential templates. Explicitly assign all three `phase2_*` metadata fields and the Kiro probe flag to the development caller, not the production renderer or its packaged template.
- [x] Define two small typed inputs following existing Python conventions. The attempt/request fixture supplies only its attempt identity and any explicit worker/model/effort selection. Represent the absence of launch configuration explicitly for the legacy Codex path; do not silently turn it into an explicit selection. The trusted runtime binding supplies the job identity, pinned image, task user, prepared volume references, worker-reachable MCP endpoint and resolved credential-delivery references. Pass host-dependent values explicitly; avoid ambient CWD, environment, UID/GID or credential lookup in the pure function. Do not add a work-item ID, receipt, experiment metadata mapping or probe option to reconstruct caller-owned output.
- [x] Keep provider authority and worker MCP authority distinct. An owner-selected provider credential reference resolves outside the renderer to the supported delivery configuration; credential identity is not a required renderer input or job metadata field. The attempt's MCP credential is a separate runtime reference. The renderer accepts neither secret bytes nor provider-login discovery, and introduces no credential catalog or authorization workflow.
- [x] Keep the brief, skill hints, selected/read skill revisions, goal judgments and deliverable contents in Harness. The job starts the selected worker with its attempt ID; the worker obtains its assignment and chooses guidance through MCP. Neither a required `skill_ids` argument nor workload-specific branches belong in the renderer.
- [x] Define validation and errors for the supported combinations using current worker/configuration rules: require model and effort for an explicit launch selection, a digest-pinned image, usable runtime references and endpoint, and compatible auth/delivery. Preserve the distinct no-flags Codex saved-login path and saved-launch fallback on the development caller. Keep Kiro `--brief-only`, its validation and its added environment flag in the caller; production rendering must neither accept nor emit that probe option. Do not claim an offline string check verifies provider model availability, image existence, repository access or credential validity.

[Execution protocol](../../packages/harness_api/src/harness_api/execution.py) ·
[Nomad adapter](../../packages/harness_api/src/harness_api/nomad.py) ·
[Worker launchers](../../dev/worker)

## Extract one Nomad renderer and connect its current caller

- [x] Implement `render_nomad_worker_job(attempt, runtime_binding)` in `packages/harness_api` alongside the Nomad adapter, with a documented Nomad job envelope and worker task configuration. Its output omits the three experiment metadata entries and `HARNESS_WORKER_BRIEF_ONLY`. Export its public function and input types through `harness_api.__all__`. Keep Nomad fields and Jinja inside this adapter; leave `WorkloadSpec` free of Nomad-specific fields and add no speculative Docker/Kubernetes abstraction.
- [x] Reuse the existing Jinja template as the single canonical production worker template, preserving the task layout and lifecycle settings while keeping experiment metadata and the probe flag outside it. Include it in the built wheel and declare Jinja as a runtime dependency of the package that owns rendering. Production must not depend on a development-only install or read a `dev/` path.
- [x] Make the existing Phase 2 worker render command build the two inputs and call the public renderer, then add its own `phase2_attempt_id`, `phase2_work_item_id` and `phase2_run_id` metadata and, only when requested, the validated Kiro `HARNESS_WORKER_BRIEF_ONLY=1` flag. Compute and save the job digest after these additions. Keep receipt inspection, file writes, scratch preparation and credential staging in the development runtime. Remove its duplicate worker job-building path. Preserve no-flags Codex, explicit Codex saved-login, saved launch selections and development-only smoke rendering without broadening the worker contract.
- [x] Preserve the reference bootstrap, exact argument boundaries, environment names, read-only runtime mount, writable workspace mount, provider-file handling and Nomad Variable template permissions. Preserve JSON quoting and Nomad/HCL escaping where applicable. Do not add the backend's prestart allocation guard or change registration ownership to make a comparison pass; those decisions belong to the submission slice.

## Cold acceptance against the new references

- [x] **Independent full-command comparison.** Run the Phase 2 render command using the production renderer installed from the built wheel for A, B and C, with their saved concrete caller and renderer inputs. Compare the command's complete parsed job objects directly with the frozen jobs, including all three `phase2_*` metadata fields. Ignore JSON key order only; compare bootstrap strings, template content, mounts, environment and lifecycle settings exactly. No ID/path/UID normalization, masked fields or dropped job sections. Do not require the bare production output to reproduce caller-owned fields.
- [x] **Credential identity and delivery.** With all other inputs fixed, different owner credentials resolving to the same `/runtime/provider-key` delivery can correctly produce identical jobs. Do not require a credential ID or label to change the job or add one to metadata for a test. Switching Codex API-key delivery from the runtime file to a Nomad Variable must change the bootstrap and template while worker/model/effort stay fixed. Changing the variable path must change the template reference while retaining its destination and permissions. Compare B with A using the input-to-field map rather than masking worker-specific differences.
- [x] **Existing invocation compatibility.** Exercise the worker render caller with a fresh receipt lacking both launch flags and saved launch configuration, and compare its bootstrap/environment with the frozen compatibility capture. Assert all four launch-selection environment variables are absent. Exercise explicit Codex `auth-json` with model/effort and assert those variables are present; do not equate the two cases. Retain the saved-launch fallback and Kiro `--brief-only` behavior, including its `HARNESS_WORKER_BRIEF_ONLY=1` environment, without running a worker.
- [x] **Assignment independence through the caller.** Exercise the Phase 2 worker render path with two fresh fixture/receipt contexts containing different briefs, optional hints and deliverable filenames, while holding attempt/work-item/job identities and all execution/runtime inputs fixed. Compare the complete worker jobs. Assert neither filename nor brief leaks into environment, bootstrap or metadata, and `OUTPUT_FILE` is absent. Keep the smoke-path regression showing that it still supplies `OUTPUT_FILE` for its own workload. Do not substitute a pure-function test that changes data the function never receives.
- [x] **Parameter sensitivity.** Separately change attempt/job identity, image, explicit model/effort, MCP URL and volume reference, and assert each affects its expected fields. Test credential delivery changes as specified above, rather than assuming every owner credential reference must affect the job. Check that the caller has not silently substituted defaults for supplied values.
- [x] **Purity and validation.** Exercise invalid worker/auth/delivery combinations, missing or invalid required fields and mutable image tags through the public function. Verify deterministic output, no mutation of input records and safe handling of special characters supported by the current tools. Run outside the checkout with Docker, Nomad, Codex/Kiro executables, provider keys and login files unavailable. Assert no database, runtime credential file, subprocess or network dependency is needed to render.
- [x] **Real caller integration.** Use the development render command, a new isolated workspace and the explicit new Slice 17 fixture with the wheel-installed production renderer. Verify the command actually imports the wheel's implementation, not an editable source install or a duplicate function. Check that its saved job equals the production job plus exactly the command-owned metadata and optional probe flag, its receipt digest covers that complete saved job, and repeated rendering preserves the output. Verify preparation has no execution outcome or worker calls. The frozen full-command comparisons above remain the correctness oracle. Keep existing Phase 2 tests as regressions, not Slice 17 evidence fixtures.
- [x] **Standalone built-wheel boundary.** Build and install a non-editable wheel in an isolated environment with no checkout or `dev/` tree available, and no checkout on the import path. Through the public API, render from only worker selection, attempt identity and prepared runtime bindings. Assert the expected task configuration, packaged Jinja availability, absence of `phase2_attempt_id`, `phase2_work_item_id`, `phase2_run_id` metadata and absence of `HARNESS_WORKER_BRIEF_ONLY`. No work-item ID or experiment receipt may be needed. This is one installed-package check, not another reference-generation path. Run import-boundary checks and confirm no new dispatch entry point or change to `ExecutionBackend` or `NomadBackend.start/inspect/stop` behavior.

## Documentation and verification

- [x] Update [terminology](../../TERMINOLOGY.md), the [command catalog](../../CATALOG.md) and [README](../../README.md) for the extracted renderer, its actual inputs, independent credential-delivery choice, built-wheel behavior and unchanged explicit submission boundary. Document caller ownership of experiment metadata/probe flags, how to reproduce the new full-command references, and the distinction between cold render agreement and live execution evidence.
- [x] Run `make check`, `make test` and the applicable production type checks after implementation. Report actual results. Nomad and signed-in acceptance are outside this renderer-only slice; do not submit a workload or start an AI session to create Slice 17 evidence.
- [x] After completing the checklist, create and run `docs/phase3/SLICE17_EVIDENCE.sh` and capture its output in `docs/phase3/SLICE17_EVIDENCE.md`. Reuse the focused tests and one readable fresh-input/full-command comparison rather than reimplementing acceptance in the script. Link the single provenance note and report the standalone built-wheel result, the command's exact A/B/C comparisons using that wheel, and actual check results, including any blocker. State that this preserves established Phase 2 rendering for fresh inputs, not new live execution. The script must not consume earlier evidence receipts/specs, initialize an existing workspace, submit a Nomad job or launch an AI session.

Slice 17 is done when the standalone wheel renders a worker job without
experiment conventions and the development command reproduces its frozen jobs
using that wheel, with zero masked fields.


Completed on 2026-11-28. The [evidence record](SLICE17_EVIDENCE.md) captures
64 focused tests, the standalone wheel and exact full-command comparisons,
repository checks and the 402-test offline suite. No workload was submitted
and no AI session was started.
