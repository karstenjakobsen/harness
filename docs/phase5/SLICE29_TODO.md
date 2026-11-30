# Slice 29 — Discover worker models and effort through MCP

A named operator should be able to start saved work using MCP alone. Today,
`prepare_attempt` requires a worker, model and effort, but discovery advertises
only the configured worker. Operators search runtime files, worker source or
historical evidence scripts to find usable settings. Those are implementation
details, not a supported discovery interface.

Expose the configured worker's supported selections and workspace defaults
through MCP, then validate the effective selection before reserving an attempt.
The operator client (Kiro CLI or Codex) and the selected worker are separate:
running the operator in Kiro must not imply that every worker is Kiro.

## Worker options and defaults

- [x] Define a shared worker-options result containing the configured worker,
  supported model IDs, supported effort levels for each model, and the workspace's
  default model/effort pair. Include the pinned image and the capability source
  and observation time so callers can distinguish an observed catalog from a
  guess. Return only non-secret execution metadata, not credential contents,
  credential paths, private runtime paths or provider authentication details.
- [x] Derive capabilities from the configured worker image/CLI using a runtime
  adapter. Reuse available CLI catalogs or worker-owned capability data; avoid
  maintaining separate allowlists in the API, MCP descriptions, skills and
  entrypoints. Keep dependencies pointing inward and retain worker-side
  validation as defense in depth. Cover both existing Kiro and Codex workers.
- [x] Define what "supported" establishes: compatibility with the configured
  worker image/CLI, not guaranteed account access, quota or provider availability.
  Do not claim account availability unless an adapter actually checked it. Do not
  add provider account discovery or a live provider request to every tool call.
- [x] Have `operator setup` capture the configured image's capabilities and save
  a valid default pair with the workspace runtime. Define one documented default
  policy and how the owner overrides it. Validate owner choices against the same
  catalog. Defaults are workspace preferences, not skill text or historical
  experiment settings. Preserve existing settings on an identical setup rerun;
  apply the existing explicit replacement policy to changed saved preferences.
- [x] Bind any saved capability snapshot to the exact image it describes. Define
  clear unavailable/error results for missing configuration, missing or malformed
  catalogs, an image mismatch and invalid defaults. An operator must not silently
  use another worker, image, workspace or an unrelated host CLI's catalog.
  Refresh through setup without requiring a database reset; explain recovery for
  existing runtime files that lack the new metadata. Keep discovery bounded and
  avoid launching containers or querying providers on every MCP initialization.

## Public model and MCP contract

- [x] Add a public `WorkAPI.get_worker_options` operation and a thin read-only
  `get_worker_options()` MCP tool, with no caller-supplied workspace or file path.
  Resolve the destination from the established session. Keep capability access,
  default resolution and selection validation callable through the public Python
  model without starting Click, FastAPI, MCP or an assistant.
- [x] Make the read available to recorded owner-visible sessions, including
  advisory sessions, without granting preparation or launch authority. Keep the
  existing workspace-only stdio three-read surface. Enforce the recorded-read
  boundary in callable code, audit the returned options or unavailability, and
  retain enough of the returned snapshot to explain which choices were exposed.
  Discovery must create no attempt, grant, volume or scheduler job.
- [x] Extend `prepare_attempt` so callers can omit worker/model/effort and use
  the configured worker and default pair. Preserve existing fully explicit calls.
  For this slice, model and effort overrides must be supplied together; reject
  partial overrides instead of inventing a combination. An explicitly supplied
  worker must match the configured image. Use the same field meanings and
  validation through the public model, MCP and generic `operator call`.
- [x] Validate the effective worker/model/effort combination in the public
  preparation operation before a new reservation or runtime provisioning. Reject
  unknown models, unsupported effort levels, invalid pairs and unusable metadata
  with actionable errors. Invalid selections create no attempt, directories,
  credentials, volumes or jobs; recording the failed tool call remains allowed.
  Do not rely on prompts or postpone this validation until a worker exits.
- [x] Return and retain the resolved worker/model/effort with the preparation
  result so an operator can report what it actually selected. Preserve the
  existing registration, work-item owner, goal revision and open-status checks,
  including their transaction boundaries and rechecks after external work.
- [x] Define retries using saved effective settings. A retry that originally
  omitted settings must recover its original selection even after defaults change.
  Explicit settings that differ from the saved selection still conflict. A
  preference or catalog-observation timestamp change must not masquerade as a
  changed execution destination; real image/runtime changes must retain the
  existing conflict rules. Preserve attribution, credential checks, readiness,
  launch admission and replay behavior. Do not create replacement attempts to
  work around a configuration or validation error.
- [x] Update named MCP discovery, tool descriptions, audit handling and response
  schemas together. Keep Click generic: use `operator call get_worker_options`
  and the existing preparation/launch tools, with no per-tool Click command.
  Keep model lookup and runtime file access out of the MCP adapter.

## Operator guidance

- [x] Update the versioned goal-planning skill to discover execution choices with
  `get_worker_options`, use valid defaults or select an advertised pair appropriate
  to the work, prepare, and launch the returned ready attempt ID when authorized.
  Ordinary starts must not require the owner to supply model/effort or require
  searches of source, runtime files or historical evidence scripts. Report an
  unavailable configuration as a blocker with its recovery action.
- [x] Bump the skill manifest revision when changing its instructions. Preserve
  earlier revisions and test import from committed Git content. Keep model names
  and effort catalogs out of the skill; it explains the workflow, not a second
  source of capability data. Keep saving a goal, approval to start work, scheduler
  acceptance, artifact review and goal completion distinct.

## Verification and acceptance

- [x] First reproduce the missing-discovery and late-validation behavior through
  public entry points. Test capability parsing and default resolution with small
  fixtures for both workers, real temporary runtime files and controlled external
  dependencies. Cover malformed, unavailable and mismatched catalogs, invalid
  defaults, and supported models with different effort sets. Verify no secrets
  appear in results, errors, traces or audit records.
- [x] Test explicit selections, omitted defaults, partial overrides and rejected
  combinations. Assert invalid new requests cause no reservation or external
  provisioning. Test reopening, concurrent retries and changed defaults after
  reservation: the same key retains the original selection and attempt; changed
  explicit selections conflict. Failed writes preserve prior history. If the
  unversioned schema changes, test first use and reopening and document the fresh
  workspace requirement; do not introduce a migration framework.
- [x] Test MCP discovery, structured results, argument mapping and direct
  invocation from named and advisory sessions. Verify that reading options does
  not enable advisory preparation/launch, and that withdrawn registrations and
  old sessions after re-registration still cannot write. Test workspace isolation
  and missing configuration without fallback to the current directory.
- [x] Through installed CLI registration and separate MCP `call` processes,
  create a goal and delegate an empty-input brief in an isolated workspace.
  Retrieve worker options, prepare using defaults, launch and replay. Check the
  structured options and resolved selection, one attempt, exactly one scheduler
  submission, stable destination and attribution, and an unchanged open goal.
  Repeat with a supported explicit pair and verify unsupported pairs submit zero
  jobs. Exercise both worker capability fixtures without real provider calls.
- [x] In a signed-in operator session, ask “Start work on goal 1” with no model,
  effort, file paths or tool instructions. Inspect the live trace and saved state:
  the operator retrieves options through MCP, uses a valid selection, prepares and
  launches the same attempt, and accurately reports scheduler acceptance. Assert
  there is no shell/file search for model or effort and no request to the owner
  for those settings when valid defaults exist. Test unavailable options too: the
  operator reports the blocker and launches nothing.
- [x] Repeat the MCP-only discovery/start scenario with Kiro CLI as the operator
  client in an isolated workspace. Capture tool results and saved state, including
  the selected worker/model/effort. Record client/authentication prerequisites and
  any blocked check separately. A fixture scheduler proves orchestration, not
  real worker delivery or provider account entitlement.
- [x] Run `make check`, `make test` and signed-in `make test-live`; report offline,
  live operator and Kiro-client results separately. A scheduler fixture is
  sufficient for dispatch acceptance. If real Nomad lifecycle acceptance is added,
  use a disposable checkout and the preflight/cleanup rules in
  [local Nomad](../local-nomad.md). Leave an existing developer cluster running;
  never tear down after failed preflight.

## Documentation and evidence

- [x] Update `CATALOG.md` for the options tool, preparation defaults and any setup
  command changes; `docs/worker-handoff.md` for catalog sources, owner defaults,
  validation and retry behavior; and `docs/operator.md` for the MCP-only workflow.
  Define worker capabilities and workspace defaults in `TERMINOLOGY.md`, including
  the distinction between CLI support and provider availability. Update README
  setup instructions if choosing or changing defaults affects first use.
- [x] After implementation, create and run `SLICE29_EVIDENCE.sh` and capture
  `SLICE29_EVIDENCE.md` in this directory. Record the candidate revision, exact
  commands, structured results, saved state, separate live results and remaining
  limitations. Preserve all existing evidence scripts and captures unchanged.
  Add a handoff here describing the shipped contract and verified behavior.


## Handoff

`get_worker_options()` now exposes an audited, non-secret snapshot for the
selected workspace: configured worker/image, CLI source, observation time,
models, per-model effort levels and defaults. Recorded advisory sessions can
read it but cannot prepare or launch. Plain workspace-only stdio keeps its
original three reads. Catalog/default validation is shared through public
`WorkerOptions`; MCP remains a thin adapter.

Both worker images provide `harness-worker options` without credentials. Setup
captures the selected pinned image's catalog with networking disabled and saves
`.harness/worker-options.json` separately from execution bindings. Initial defaults
use the first worker-catalog model (Kiro: low; Codex: medium when supported,
otherwise its first effort). Owner `--model`/`--effort` preferences are validated,
require explicit replacement when changed, and survive identical setup reruns.

`prepare_attempt` accepts omitted selection fields, validates new selections
before reservation, and returns its resolved worker/model/effort. Retries retain
saved selections after preference or observation-time changes. Explicitly changed
selections and real runtime/image changes still conflict. Registration, revision,
credential, readiness and launch-admission checks remain in the public models.
The goal-planning skill is revision 3 and uses MCP discovery rather than file
searches; commit the skill before reconnecting to import that revision.

`make check` and all 623 offline tests passed. The clean final signed-in suite
passed all 14 cases, including available/unavailable options and Kiro as an
MCP-only operator with verified reply facts. An initial Kiro trace check rejected
a Harness-only routing wrapper after a successful launch; the classifier was
corrected and both the focused case and full live suite passed. Both native image
catalog probes passed without networking or credentials. See the
[script](SLICE29_EVIDENCE.sh) and [capture](SLICE29_EVIDENCE.md), which retain the
initial failure, follow-up results, structured options and saved state.

The unversioned schema changed for the new tool and workspace-wide read audit.
Upgrade into a fresh workspace; existing databases were not reset or migrated.
Catalog/default metadata refresh on the current schema uses setup without a
reset. Account entitlement, quota, real Nomad placement and worker delivery are
not established by this slice's catalog and fixture-dispatch acceptance.

### Review fixes

Preparation preserves literal selection strings through MCP validation, including
`"null"`, while actual JSON null values still use defaults. A same-worker image
refresh preserves valid owner preferences and checks them against the new catalog.
Worker options accept the runtime's bare image digests as well as repository
references. Regression tests cover all three review findings; follow-up results
are recorded in [SLICE29_REVIEW_FIXES.md](SLICE29_REVIEW_FIXES.md). The original
evidence script and capture remain unchanged.

Follow-up verification: 631 offline tests and six trace-parser tests passed.
The signed-in run passed 13 cases, including Kiro; one overly broad trace
assertion rejected an installed skill read. After correcting that assertion,
both affected live cases passed. The follow-up capture retains the initial
failure and the successful rerun separately.
