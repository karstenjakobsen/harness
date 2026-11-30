# Slice 28 — Set up a local worker runtime

Implement [SLICE28,md](SLICE28,md): separate installation from workspace setup
and make a fresh local workspace ready to prepare and launch workers. Setup is an
owner action; preparation, launch, worker submission and goal completion remain
separate operations.

## Installation and setup

- [x] Rename `make setup` to `make install`, retaining locked dependency
  installation without starting services or changing workspace data. Update current
  callers, tests and documentation; preserve historical evidence scripts and
  captures unchanged. Expose `operator setup [--workspace PATH] [--worker
  kiro|codex]`, defaulting to the current workspace and Kiro. Update the CLI
  boundary in `AGENTS.md` for this owner-facing command.
- [x] Validate the supported Linux host, workspace access, Docker/Compose, systemd
  user session, required tools and selected provider key before dependent changes.
  Accept `KIRO_API_KEY` and `OPENAI_API_KEY` as the setup inputs for Kiro and
  Codex respectively; stage the selected key in the format expected by the
  existing worker runtime. Never expose key contents in output or errors.
- [x] Start or reuse the existing local Nomad infrastructure using its supported
  procedures. Verify a healthy Docker-capable client and record its full node ID.
  Never replace or tear down an existing cluster, stop workloads, or reset data.
- [x] Build both existing worker images and produce digest-pinned references that
  the selected Nomad client can actually pull or use. Define and manage any local
  image delivery needed for this, with clear failure if a reference is unusable.
- [x] Create private credential files and separate scratch and runtime roots under
  the selected workspace, with task UID:GID and host path permissions compatible
  with the existing preparation flow. Stage the other provider key only when it
  is present. Preserve existing credentials; report differences and require an
  explicit replacement option for rotation.
- [x] Start or reuse a managed, workspace-specific worker MCP service that
  survives setup and points to the same workspace database. Verify its identity
  before reuse and its advertised URL from the worker network; fail on a port
  conflict or unreachable endpoint. Keep per-attempt worker authentication.
- [x] Write `.harness/worker-runtime.json` using the existing runtime contract,
  including the selected worker and usable image, explicit Nomad destination,
  client, task identity, endpoint, provider file and disjoint roots. Preserve an
  existing configuration by default; report differences and require an explicit
  replacement option, including when switching workers. Publish configuration
  atomically only after its dependencies are ready. Report non-secret readiness
  details and actionable failures without silently selecting another workspace or
  destination.
- [x] Make reruns and interrupted setup safe: reuse verified resources, preserve
  goals, attempts, credentials and running workloads, and avoid deleting resources
  owned by another process or workspace. Define recovery and conflict behavior
  for concurrent setup and partial service, image or file creation.

## Verification and acceptance

- [x] Test installed CLI argument mapping, default and explicit workspace/worker,
  prerequisite failures, key privacy, configuration and credential conflicts,
  explicit replacement, reruns and interrupted or concurrent setup. Verify
  existing workspace data and unrelated services remain intact. Exercise both
  provider inputs and the existing runtime's validation using real temporary files
  and controlled external dependencies.
- [x] Test service identity and workspace isolation, port conflicts, unavailable
  Nomad or Docker, client and image resolution failures, and worker-network MCP
  reachability. Verify setup never claims readiness for an unusable configuration
  and never removes an existing cluster or workload on failure.
- [ ] On a supported host, run `make install` and `operator setup` in a fresh
  workspace with Kiro credentials; verify both images are usable by Nomad. Run
  Codex setup with its key in a separate workspace. Register an operator, delegate
  an empty-input brief, prepare and launch an attempt, and verify a real worker
  reaches the correct MCP endpoint and submits an artifact. Confirm the goal
  remains open and a second setup preserves the saved state and running resources.
- [x] Run `make check`, `make test` and signed-in `make test-live`; report live
  results and unavailable prerequisites separately.

## Documentation and evidence

- [x] Update `README.md`, `CATALOG.md`, `AGENTS.md`, and the affected current
  operator, worker handoff and local Nomad guides for installation, setup, service
  lifecycle, credential rotation, recovery and supported host prerequisites.
  Update terminology if this slice changes domain meanings.
- [x] After implementation, create and run `SLICE28_EVIDENCE.sh` and capture
  `SLICE28_EVIDENCE.md` here. Record the revision, commands, results and separate
  live results, then add a handoff with verified behavior and remaining limits.
  Preserve existing evidence scripts and captures.

Nomad lifecycle acceptance requires a disposable checkout, `assert-down` and
free reserved ports before startup, as specified in [local Nomad](../local-nomad.md).
Leave an existing developer cluster running and report a failed prerequisite;
never tear down after failed preflight. Clean up only acceptance-owned resources,
including a partial start.


## Handoff

`make install` installs the locked dependencies. `operator setup` prepares one
local workspace with Kiro by default and supports Codex explicitly. It verifies
the checkout's Nomad client, both digest-pinned images and the workspace's
authenticated worker endpoint before saving runtime configuration. Reruns reuse
the workspace service and require `--replace` for configuration or supplied
credential changes. Setup prints phase progress and a readiness summary.

`make check` passed. The offline suite passed 583 tests, including all 10
setup tests. The managed service smoke check and 11 signed-in operator tests passed.
The [evidence capture](SLICE28_EVIDENCE.md) records the offline checks, service
smoke check and blocked real handoff. Reserved Nomad ports were already occupied.
Real image delivery, placement and artifact submission remain pending.

## Docker Desktop follow-up

On the local WSL host, the Docker Desktop worker containers reached the loopback
MCP service through `host.docker.internal`. Setup now advertises that address on
Docker Desktop and permits its exact Host header alongside Kiro's loopback
relay. The listener still binds to loopback.

A clean install from `infra/nomad` produced the Kiro runtime and verified both
worker images from their containers. A second setup reused the new Nomad client,
worker MCP service and runtime file. This check ran through setup readiness.
