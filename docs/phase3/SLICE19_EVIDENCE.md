# Slice 19 evidence

Recorded on 2026-11-28 against baseline `8ac6200` with the candidate changes.

**Status: implementation and offline checks passed; real Nomad acceptance is
blocked by the existing developer cluster on port 14646.** The evidence script
exited 1 after successful disposable-checkout `assert-down` and a failed port
check. It invoked no cluster startup, worker submission or cluster teardown.
Both the outstanding Slice 18 relocated-cluster lifecycle check and Slice 19
worker placement/stop acceptance remain pending. No AI session was started.

## Implemented contract

`NomadBackend.start_worker(attempt, runtime_binding)` calls the existing pure
renderer, preserves its worker configuration, adds the original-allocation guard
and deterministic scheduler bookkeeping, then shares create-only registration
and lost-reply recovery with generic start. The binding's job ID is returned
unchanged and accepted by inspect/stop. Safe IDs contain ASCII letters/digits,
dots, underscores and hyphens, beginning with a letter or digit.

Worker fingerprints cover the complete desired job, guard and `worker-1` version
before inserting the hash itself. Secret values and server-assigned fields are
not read. Generic start keeps its previous fingerprint, metadata and hashed
handles. The generic protocol, pure renderer/template, schema, CLI and MCP
contracts are unchanged.

Stop checks recognized Harness bookkeeping consistent with the selected ID
before issuing a delete. The foreign-job regression proves both worker start
and subsequent stop refuse that job, leave it running and send zero deletes.
Recognized legacy generic jobs remain stoppable even when retrying start would
reject their older bookkeeping.

The trusted caller assigns one cluster and job ID per attempt and reuses both
after a timeout or lost reply. This stateless adapter neither persists nor
enforces that cross-cluster/ID binding, and provides no recovery or exactly-once
execution promise after Nomad job purge/garbage collection. It provisions no
resources or credentials and changes no goal or workspace state.

## Offline verification

New tests failed before the worker operation existed. The HTTP-server suite
then passed all 37 cases with warnings treated as errors. It covers the exact
renderer-plus-guard contract, lost reply, unavailable recovery, explicit HTTP
rejection, changed worker/model/effort/image/user/endpoint/volume/auth/delivery
inputs, missing bookkeeping, foreign stop refusal, invalid IDs, retained retries,
original worker exits, explicit stop and replacement/client-loss uncertainty.
The unavailable-recovery case exposed an HTTPError response that needed closing;
the implementation now closes that response before raising StartOutcomeUnknown.

```text
.....................................                                    [100%]
37 passed in 17.89s
```

The full offline suite passed 372 cases with warnings treated as errors. This
includes existing generic/backend regressions, public rendering validation,
architecture boundaries and the installed non-editable wheel rendering outside
the checkout. Sixteen live/Nomad cases were deselected, including the two new
worker-placement tests. Their collection passed; their execution is pending.

Production type checking across all three source packages:

```sh
UV_CACHE_DIR=/tmp/harness-uv-cache UV_TOOL_DIR=/tmp/harness-uv-tools \
  uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
```

```text
All checks passed!
```

Lint, formatting, current documentation links/anchors, shell syntax and whitespace
checks passed. Slice 18's non-evidence checklist merge markers were reconciled
without changing its historical scripts or captures. All 28 pre-existing evidence
files matched their baseline bytes and paths.

## Fresh fixture image self-check

The new test-only image under `packages/harness_api/tests/fixtures/slice19` pins
its BusyBox base and implements the standard worker entrypoint. The planned
Nomad tests prepare distinct fresh directories/host volumes, dummy bootstrap
files and an explicit task UID:GID. No old evidence work spec, receipt, assignment
or retired Phase 2 helper is imported or executed.

The fixture was checked directly with Docker, network disabled, the host UID:GID,
a writable workspace bind mount and an otherwise host-writable runtime bind
mount. It reported its exact attempt ID, produced one marker and verified the
runtime mount's read-only flags and rejected write. A second run with runtime
mounted writable failed before creating a marker. Containers and temporary
directories were removed. This validates the fixture image itself; it does not
validate Nomad placement, its allocation guard or registered host-volume behavior.

```text
Docker fixture self-check only (not Nomad acceptance): {"attempt_id":"fixture-smoke","runtime_read_only":true} image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb
Writable runtime mount rejected before marker creation; containers and temporary directories removed.
```

## Captured evidence run

The candidate was copied into disposable worktree
`/tmp/harness-slice19-acceptance`, with a new Python environment populated by
ordinary locked setup from the prepared dependency cache. The run used:

```sh
UV_CACHE_DIR=/tmp/harness-slice18-cache UV_OFFLINE=1 make setup
HARNESS_SLICE19_DISPOSABLE=1 UV_CACHE_DIR=/tmp/harness-slice18-cache UV_OFFLINE=1 \
  bash docs/phase3/SLICE19_EVIDENCE.sh
```

Captured output (exit status 1 for the reported prerequisite):

```text
Slice 19 acceptance checkout: /tmp/harness-slice19-acceptance (baseline 8ac6200)
28 historical evidence files preserved unchanged.
Offline checks (including focused worker/generic HTTP cases and installed wheel)
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
145 files already formatted
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /tmp/harness-slice19-acceptance
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 388 items / 16 deselected / 372 selected

packages/harness_api/tests/test_accounts.py .....                        [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  5%]
packages/harness_api/tests/test_delegated_completion.py ......           [  6%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 10%]
....                                                                     [ 11%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 14%]
packages/harness_api/tests/test_goals.py ............................    [ 22%]
packages/harness_api/tests/test_http.py ..........                       [ 25%]
packages/harness_api/tests/test_nomad.py ............................... [ 33%]
......                                                                   [ 34%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 41%]
...................                                                      [ 46%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 46%]
packages/harness_api/tests/test_run_activity.py .....                    [ 48%]
packages/harness_api/tests/test_skill_source.py ..                       [ 48%]
packages/harness_api/tests/test_skills.py .....                          [ 50%]
packages/harness_api/tests/test_work.py ................................ [ 58%]
                                                                         [ 58%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 64%]
...........................                                              [ 71%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 73%]
packages/harness_mcp/tests/test_list_goals.py ..............             [ 76%]
packages/harness_mcp/tests/test_worker.py .......                        [ 78%]
packages/harness_operator/tests/test_accounts_cli.py ....                [ 79%]
packages/harness_operator/tests/test_ask.py ........                     [ 81%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 82%]
packages/harness_operator/tests/test_create_goal.py ....                 [ 83%]
packages/harness_operator/tests/test_goal_cli.py ....                    [ 84%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 89%]
....................                                                     [ 94%]
packages/harness_operator/tests/test_register.py ...                     [ 95%]
packages/harness_operator/tests/test_work_cli.py ....                    [ 96%]
packages/harness_operator/tests/test_work_handoff.py ..                  [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [100%]

===================== 372 passed, 16 deselected in 52.95s ======================
Fresh Slice 19 deterministic fixture image (zero AI sessions)
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 264B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#2 DONE 0.0s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [internal] load build context
#4 DONE 0.0s

#5 [1/3] FROM docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#5 resolve docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec 0.1s done
#5 CACHED

#4 [internal] load build context
#4 transferring context: 644B done
#4 DONE 0.0s

#6 [2/3] COPY --chmod=0755 worker.sh /usr/local/bin/harness-worker
#6 DONE 0.0s

#7 [3/3] WORKDIR /workspace
#7 DONE 0.0s

#8 exporting to image
#8 exporting layers 0.1s done
#8 exporting manifest sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb 0.0s done
#8 exporting config sha256:c952b4750ab592440b4f0f4047c5c3b1de783f2c34baed8573da75ea9c1405ce 0.0s done
#8 naming to docker.io/library/harness-slice19-worker:local done
#8 unpacking to docker.io/library/harness-slice19-worker:local 0.0s done
#8 DONE 0.3s
Fixture image: sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb
Slice 18 relocated-cluster acceptance: cold-start prerequisite
Disposable checkout assert-down passed before startup.
BLOCKED: local Nomad port 14646 unavailable ([Errno 98] Address already in use); leave the developer cluster running.
Slice 18 cold-start and Slice 19 worker placement remain pending. No startup or teardown invoked.
```

## Remaining acceptance and resources

A post-run inspection confirmed that the developer server
`harness-nomad-0b269c4e35b3-server-1` (`c04986a178bf`) was still healthy and running
for 44 hours; its worker registry (`8d7ff2fb3306`) also remained running.
The run created no Nomad job, registered volume, cluster server, client unit or
cluster data volume. Only its fixture image/tag, dependency cache, Python
environment and disposable checkout remain as review/build artifacts.

When the documented disposable Linux host and reserved ports are available,
rerun the evidence command from the disposable checkout. It first records the
relocated cluster's startup/systemd references and existing generic Nomad tests,
then enables the fresh fixture for worker concurrency/retry/conflict and explicit
stop tests. The new tests are collected but have not yet been executed against
Nomad, including their volume registration and failure cleanup paths.

Only successful preflight enables cleanup for the run's attempted startup,
including a partial start. An existing cluster is never torn down to make
preflight pass. Successful acceptance must capture original allocations, marker
bytes, runtime read-only evidence, conflicts and stop, then purge only test-owned
jobs, unregister owned volumes, remove temporary directories, tear down the
run's cluster and pass assert-down again. Teardown discards that local cluster's
Nomad state. Signed-in operator/worker acceptance remains outside this slice.
