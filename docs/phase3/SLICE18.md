**Slice 18 — Retire the Phase 2 experiments and simplify the repository.** I’d make this a cleanup-only slice. Its deliverable is a repo where a new engineer can find the worker images, start the local Nomad cluster, and understand the supported interfaces without reading the development history.

| Current path | Proposed change |
|---|---|
| `dev/phase2/` | Delete the experiment runners, fixtures, and experiment-only tests. Keep one standalone wheel test under `packages/harness_api/tests/` to prove the installed renderer can load its template outside the checkout. The existing package tests already cover rendering behavior. |
| `dev/worker/` | Move to **`workers/`**. Keep the two Dockerfiles, their entrypoints, and the shared runtime together. Update Docker `COPY` paths, Make targets, and entrypoint tests. |
| `dev/nomad/` | Move to **`infra/nomad/`**. This is the supported **local cluster setup**. The Python `NomadBackend` and worker job renderer stay in `harness_api`. Preserve the existing `make nomad-up`, `nomad-down`, and `test-nomad` commands. |
| `docs/phase1/`, `docs/phase2/`, `docs/phase3/` | **Keep every evidence `.sh` and its captured `.md` unchanged.** Add one note in `docs/README.md` explaining that historical scripts run against their recorded revision. Link `298a880` as the last reviewed revision containing the complete Phase 2 runner. |

**For documentation, give each root file one job.** At the reviewed revision, `README.md` is 871 lines, `CATALOG.md` is 235, and `TERMINOLOGY.md` is 225. Most of the gain comes from removing duplication and retired walkthroughs.

- **`README.md`** — What Harness does today, setup, one working goal example, and links to the worker handoff and local Nomad guides. Make clear that rendering a worker job and submitting one are separate capabilities.
- **`CATALOG.md`** — A lookup for supported CLI commands, MCP tools, public operations, and Make targets. Give each entry a purpose and a link where a walkthrough exists. Remove `test-phase2*`.
- **`TERMINOLOGY.md`** — Keep the distinctions that prevent implementation mistakes: owner vs. registered operator vs. assistant, work item vs. attempt, observation vs. decision, provider credential vs. worker MCP credential. Move command examples to the catalog and procedural instructions to guides.
- **`AGENTS.md`** — Update the active phase pointer and paths. Keep the existing MVC, thin-adapter, authority, and audit rules. Agents should still read the root terminology file.

**One operational detail worth calling out:** the current Nomad launcher installs a systemd unit symlink pointing into `dev/nomad`. Moving the directory can leave an existing local cluster with a dangling link. The transition guide must state that `make nomad-down` runs `docker compose down --volumes` and **discards the local cluster's Nomad state**. A developer intentionally retiring that cluster runs teardown on the old checkout before switching, then `make nomad-up` from the new one. Update the unit and launcher paths together. Implementation and acceptance must leave an existing developer cluster and its checkout untouched.

**Nomad acceptance uses a disposable checkout.** Require the launcher's existing `assert-down` check to pass before startup, and check that the fixed cluster ports are available. If an existing developer cluster is found, leave it running and report the prerequisite. Only after successful preflight may the evidence run start its own cluster and arrange teardown, including cleanup of a partial start. Require `assert-down` again after teardown; never invoke `nomad-down` to satisfy a failed preflight.

**Acceptance:** `make check` and `make test` pass after deleting `dev/phase2`; the standalone wheel renders a worker job; both worker images build from `workers/`; and local Nomad starts, passes `make test-nomad`, and shuts down from `infra/nomad/`. Check active docs, Make targets, pytest discovery, and build configuration for stale paths. Historical evidence is deliberately exempt from that check.

I’d keep `launch_attempt`, scheduler integration, and credential changes for Slice 19. That makes the Slice 18 diff easy to judge: everything removed was experimental, and everything retained still has a supported entry point or a clear historical purpose.
