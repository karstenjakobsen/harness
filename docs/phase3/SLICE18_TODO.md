# Slice 18 — Retire Phase 2 experiments and simplify the repository

Implement the cleanup-only decision in [SLICE18.md](SLICE18.md). A new engineer
should be able to find the worker images, start the supported local Nomad
cluster, and identify the current interfaces without following an experiment.

Keep the public renderer, packaged Jinja template, domain operations, worker
contracts and `NomadBackend` behavior intact. Rendering a worker job and
submitting a workload remain separate capabilities. Connecting those capabilities,
`launch_attempt`, scheduling, credential changes and database changes belong to
later slices. Acceptance builds images and runs the existing deterministic Nomad
tests; it starts zero AI sessions.

**Nomad teardown discards local state.** `make nomad-down` invokes
`docker compose down --volumes`, removing the local cluster's data volume as well
as stopping its processes. Acceptance must use a disposable checkout and pass
the launcher's existing `assert-down` check before startup. If an existing
developer cluster is found, leave it running and report the prerequisite;
never use teardown to clear the way for acceptance.

## Establish the cleanup boundary

- [x] Inventory references to `dev/phase2`, `dev/worker`, `dev/nomad` and `test-phase2*` in active source, tests, Docker/build configuration, Make targets and root documentation. Record the tracked evidence scripts and captured Markdown that exist before implementation so their contents and paths can be compared afterward.
- [x] Retain every existing evidence `.sh` and captured `.md` under `docs/phase1/`, `docs/phase2/` and `docs/phase3/` byte-for-byte at its current path, including Slice 17 evidence. Do not repair their imports, commands or relative paths after removing the old runners. Keep earlier plans and checklists as historical context.
- [x] Add `docs/README.md` as the archive entry point. Explain that historical scripts run against their recorded revision, with that revision's prerequisites and paths. Link [298a880](https://github.com/karstenjakobsen/harness/tree/298a880) as the last reviewed revision containing the complete Phase 2 runner, fixtures, frozen references and tests. Current guides must not present archived commands as supported entry points.

## Retain the installed renderer check, then retire the experiments

- [x] Move the standalone wheel check out of `dev/phase2/test_slice17.py` into one package-owned test, such as `packages/harness_api/tests/test_nomad_worker_wheel.py`. Give it small, explicit rendering inputs independent of receipts, work items, assignments and the Phase 2 A/B/C captures. Do not copy the experiment command, legacy Jinja, reference directory or full-command comparison harness into the package tests.
- [x] Keep that one test focused on packaging and isolation: build a non-editable API wheel with the declared PEP 517 backend, install it outside the checkout, import the public renderer and both input types from the installed package, and render a worker job using its packaged template. Assert the expected task configuration, distinct writable workspace/read-only runtime mounts, and absence of experiment metadata and the Kiro probe flag. No checkout files, database, runtime credentials, Docker/Nomad/AI executables, subprocess or network calls may be needed by rendering. Reuse the existing isolation approach without constructing another rendering oracle.
- [x] Preserve reproducible test preparation after ordinary `make setup`. Use the locked build backend and populate the isolated environment's third-party dependencies directly from `uv.lock`, excluding editable workspace packages; install the wheel with `--no-deps`. Do not restore offline package-name resolution that depends on separately warmed registry metadata. Verify setup with a fresh environment and empty cache, then run the package wheel check offline using only what setup prepared.
- [x] Keep the existing public renderer tests in `packages/harness_api/tests/test_nomad_worker.py`, including identical-volume rejection, the shared attempt-ID rule, no-flags Codex behavior, credential-delivery distinctions and input validation. Keep the architecture checks. Retire caller-only metadata, saved-receipt, smoke, recovery and frozen A/B/C comparison tests with their caller rather than reproducing them in production tests.
- [x] Delete all of `dev/phase2/`, including experiment/service/watch runners, shell entry points, Jinja templates, assignment fixtures, Slice 17 reference files and experiment-only tests. Remove `test-phase2`, `test-phase2-smoke`, `test-phase2-standing` and `test-phase2-watch` from Make and `.PHONY`, and remove the directory from pytest discovery. Historical references remain accessible at the recorded revision; add no compatibility runner or replacement experiment framework.

## Move supported workers and local infrastructure

| Current path | Supported destination | Responsibility retained |
| --- | --- | --- |
| `dev/worker/` | `workers/` | Both Dockerfiles, Codex/Kiro entrypoints and shared worker runtime. |
| `dev/nomad/` | `infra/nomad/` | Compose server, client/server HCL, cluster launcher and systemd client unit. |
| API renderer and Nomad adapter | Existing `packages/harness_api/` paths | Job construction and scheduler adapter behavior. |

- [x] Move the complete worker directory to `workers/`. Update Docker `COPY` paths, `worker-image`, package entrypoint-test paths and supported build instructions together. Preserve pinned base images, executable permissions, container users, `/workspace`, worker argv/environment and authentication behavior. Do not change worker/model support or remove a worker probe option as part of the move.
- [x] Before deleting experiment tests, retain their focused checks of supported worker behavior where package coverage is missing. In particular, separate any Codex/Kiro command, provider-environment and Kiro MCP-configuration assertions from experiment receipts and staging helpers. Extend the existing package entrypoint tests with direct worker inputs; keep the retained checks small and avoid porting the experiment lifecycle fixtures.
- [x] Move the complete Nomad directory to `infra/nomad/` in a disposable checkout, leaving any existing developer cluster and its checkout untouched. Update `cluster.sh`, its Compose invocation, source-unit path, `HARNESS_NOMAD_DIR` drop-in value, unit comments/configuration references and Make targets together. Preserve checkout identity, ports, image pins, ownership checks, locking, readiness checks, systemd compatibility and failure reporting. Keep `nomad-server`, `nomad-agent`, `nomad-up`, `nomad-down` and `test-nomad` working through their existing contracts.
- [x] Document the directory transition before the new startup instructions. State plainly that intentionally retiring an existing cluster with `make nomad-down` discards its local Nomad state because it removes the data volume. A developer choosing that transition runs teardown from the old checkout while `dev/nomad` still exists, then switches revisions and starts the new layout. Explain removal of the old client-unit symlink/drop-in and creation of new references into `infra/nomad`. Do not perform this destructive transition on an existing developer cluster during implementation or acceptance. Preserve the launcher's refusal to take over an unrelated unit; do not add automatic stale-unit adoption or a migration subsystem.

## Give current documentation one home

- [x] Rewrite `README.md` around what Harness supports today: setup, one working goal example through an existing entry point, and links to current guides. Remove retired Phase 2 walkthroughs and duplicate command inventories. Keep the goal example usable in a new isolated workspace and make any sign-in requirement explicit; prefer an owner CLI example that needs no AI session.
- [x] Create `docs/worker-handoff.md` and `docs/local-nomad.md` for the retained procedures. The worker guide covers both image builds from `workers/`, work items versus attempts, worker MCP and provider credentials, the public renderer's real inputs and the current submission boundary. The local guide covers prerequisites, ports, `infra/nomad` lifecycle commands, the systemd transition and cleanup/recovery. Move other still-supported HTTP/API details into an appropriate linked guide or catalog section instead of dropping them when shortening the README. Do not invent a supported worker launch command to replace the retired runner.
- [x] Make `CATALOG.md` the lookup for supported CLI commands, MCP tools, public operations, HTTP entry points and Make targets, linking to walkthroughs. Remove `test-phase2*` and retired development commands. Preserve destination selection, authority and error semantics; document that the pure renderer is public Python functionality and is not wired to `NomadBackend` submission.
- [x] Reduce `TERMINOLOGY.md` to definitions and distinctions needed for correct implementation: owner/registered operator/assistant, work item/attempt, observation/decision, execution/operator run, and provider/worker MCP credentials. Retain revision, grant, attribution, retry and audit meanings. Move procedural material to the guides, remove retired experiment-receipt descriptions from the active glossary, and update links after moving README sections. Do not rename domain concepts as a cleanup shortcut.
- [x] Update `AGENTS.md` to point at Slice 18 and the supported paths/guides. Keep the MVC, thin-adapter, inward-dependency, authorization, atomicity, attribution and audit guidance. Agents must still read root `TERMINOLOGY.md` and `CATALOG.md`. Review Docker ignores, packaging configuration and development dependencies for now-unused entries; remove only those with no remaining owner, retaining Jinja in the API package and the build backend needed by the wheel test.

## Acceptance and evidence

<<<<<<< HEAD
- [ ] Check active source, tests, pytest discovery, Make targets, Docker/build configuration and current guides for stale retired paths and commands. Check active documentation links and moved README anchors. Scope the scan to current files: archived phase documents/evidence, the archive note and this slice's explicit old-to-new path/migration descriptions may mention retired paths. Do not use a blanket replacement over historical evidence. Confirm `dev/phase2`, `dev/worker` and `dev/nomad` are absent and no production package imports or reads retired development code.
- [ ] Run `make check`, `make test` and applicable production type checks after the moves and deletions. Record the actual remaining test count and distinguish removed experiment tests from retained package coverage. Run the single wheel check after ordinary setup with a fresh environment/cache, as described above. Check shell syntax and executable modes for moved launchers and entrypoints; run the new non-AI goal example in a disposable workspace.
=======
- [x] Check active source, tests, pytest discovery, Make targets, Docker/build configuration and current guides for stale retired paths and commands. Check active documentation links and moved README anchors. Scope the scan to current files: archived phase documents/evidence, the archive note and this slice's explicit old-to-new path/migration descriptions may mention retired paths. Do not use a blanket replacement over historical evidence. Confirm `dev/phase2`, `dev/worker` and `dev/nomad` are absent and no production package imports or reads retired development code.
- [x] Run `make check`, `make test` and applicable production type checks after the moves and deletions. Record the actual remaining test count and distinguish removed experiment tests from retained package coverage. Run the single wheel check after ordinary setup with a fresh environment/cache, as described above. Check shell syntax and executable modes for moved launchers and entrypoints; run the new non-AI goal example in a disposable workspace.
>>>>>>> e381c0e3435bdb574b3e8311e4bff6f1647571e8
- [ ] Build both worker images using the documented repository-root build commands and `workers/Dockerfile` / `workers/Dockerfile.Kiro`. Record the resulting image identities. For real Nomad acceptance, use a disposable checkout and require `infra/nomad/cluster.sh assert-down` to succeed **before** startup; also check that the fixed local cluster ports are available. If preflight finds an existing developer cluster, leave it running and report the prerequisite, without invoking teardown. After successful preflight, exercise `make nomad-up`, `make test-nomad` and `make nomad-down`, then require `assert-down` to pass again. Use fresh deterministic backend test workloads, no Phase 2 runners, evidence work specs, provider credentials or AI sessions. Keep image-build, real Nomad and offline results separate; report unavailable prerequisites or failed cleanup explicitly rather than claiming acceptance from a dry run.
- [ ] Create and run `docs/phase3/SLICE18_EVIDENCE.sh`, capturing output in `SLICE18_EVIDENCE.md`. Invoke the existing checks, package wheel test, image build commands and Nomad targets once rather than reimplementing them. Gate Nomad startup and cleanup on successful cold-start preflight in the disposable checkout. Install failure cleanup before attempting startup so a partial start is covered, but tear down only resources created or partially created by this run; a failed preflight must never invoke `nomad-down`. Record any remaining resource. Compare the original evidence file inventory against the implementation baseline and confirm every pre-existing script/capture is unchanged; the new Slice 18 evidence pair is the only addition. Do not execute archived evidence as part of current acceptance or rewrite old captures to match the new layout.

Slice 18 is complete when the experiment directory is gone, supported workers
and local infrastructure use their new paths, the installed renderer still works,
the retained commands pass their checks, and historical evidence remains intact.

## Implementation status

Implemented in the disposable checkout `/tmp/harness-slice18-worktree` to leave
the existing developer cluster and its checkout intact. Offline acceptance passed:
341 tests (14 live/Nomad cases deselected), lint/formatting, production type checks,
the installed wheel, direct worker entrypoints and the README goal example.
Both worker images built. All 26 historical evidence files are unchanged.

Real Nomad acceptance remains pending. The disposable checkout passed
`assert-down`, but port 14646 is occupied by the existing developer cluster.
The evidence script reported that prerequisite and exited 1 without invoking
startup or teardown. Its complete successful-run checkbox therefore remains open.
See [the captured evidence](SLICE18_EVIDENCE.md) for results and the rerun command.
