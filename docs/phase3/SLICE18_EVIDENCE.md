# Slice 18 evidence

Recorded on 2026-11-28 against implementation baseline `835581d`.
Implementation and acceptance used the disposable worktree
`/tmp/harness-slice18-worktree`; the original developer checkout retains its
running local Nomad cluster and existing source layout.

**Status: offline checks and both image builds passed; real Nomad acceptance is
blocked by the existing developer cluster on port 14646.** The evidence script
exited 1 to report that prerequisite. It invoked neither `make nomad-up`,
`make test-nomad` nor `make nomad-down`. No AI session was started.

## Changes and retained coverage

- Removed all Phase 2 runners, fixtures, frozen command comparisons and
  experiment-only tests. Moved supported worker files to `workers/` and local
  infrastructure to `infra/nomad/`, updating their callers and configuration.
- Worker entrypoint/runtime bytes match the originals exactly. Production Python
  interfaces, packaged renderer/template, schema and Nomad adapter are unchanged.
- Retained all 335 existing offline package cases, removed 67 experiment cases,
  and added six focused package cases: four worker selection/auth cases, one Kiro
  probe/login case and the single installed-wheel check. The result is 341
  offline tests. The 14 live/Nomad cases were deselected from this run.
- The wheel test authors fresh explicit inputs and reads no Phase 2 reference,
  receipt or assignment. It installs locked runtime dependencies and the API
  wheel in isolation, then renders with checkout reads, network, subprocess,
  database and credential access blocked. Ordinary setup used a new `.venv`
  and empty `/tmp/harness-slice18-cache`; acceptance ran with `UV_OFFLINE=1`.
- The README non-AI goal example passed create/list/show in a new temporary
  workspace. Current documentation links and anchors, stale active-path checks,
  shell syntax and executable modes passed. The root README is 68 lines;
  supported procedures now live in linked worker, local Nomad, operator and
  HTTP guides. The archive note links the complete Phase 2 revision `298a880`.
- All 26 pre-existing evidence scripts/captures match their baseline bytes and
  original paths. No historical evidence was executed or rewritten.

## Other checks

Production type checking:

```sh
UV_CACHE_DIR=/tmp/harness-uv-cache UV_TOOL_DIR=/tmp/harness-uv-tools \
  uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
```

```text
All checks passed!
```

The focused wheel and entrypoint check passed 12 cases before the full run.
`git diff --check`, `bash -n` and current documentation link/anchor checks passed.
Ordinary setup printed the existing uv 0.12.5 fast-build warning about the
project's uv-build 0.9 requirement; the acceptance wheel build explicitly uses
the declared PEP 517 backend and passes.

## Captured run

From the disposable checkout, after `make setup` with a fresh cache:

```sh
HARNESS_SLICE18_DISPOSABLE=1 UV_CACHE_DIR=/tmp/harness-slice18-cache UV_OFFLINE=1 \
  bash docs/phase3/SLICE18_EVIDENCE.sh
```

Output (exit status 1 for the reported Nomad prerequisite):

```text
Acceptance checkout: /tmp/harness-slice18-worktree (baseline 835581d)
Historical evidence and retained production interfaces
26 historical evidence files preserved byte-for-byte at their original paths.
Offline package checks (including one installed-wheel rendering check)
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
140 files already formatted
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /tmp/harness-slice18-worktree
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 355 items / 14 deselected / 341 selected

packages/harness_api/tests/test_accounts.py .....                        [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  5%]
packages/harness_api/tests/test_delegated_completion.py ......           [  7%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 11%]
....                                                                     [ 12%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 16%]
packages/harness_api/tests/test_goals.py ............................    [ 24%]
packages/harness_api/tests/test_http.py ..........                       [ 27%]
packages/harness_api/tests/test_nomad.py ......                          [ 29%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 36%]
...................                                                      [ 41%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 41%]
packages/harness_api/tests/test_run_activity.py .....                    [ 43%]
packages/harness_api/tests/test_skill_source.py ..                       [ 43%]
packages/harness_api/tests/test_skills.py .....                          [ 45%]
packages/harness_api/tests/test_work.py ................................ [ 54%]
                                                                         [ 54%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 60%]
...........................                                              [ 68%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 70%]
packages/harness_mcp/tests/test_list_goals.py ..............             [ 74%]
packages/harness_mcp/tests/test_worker.py .......                        [ 76%]
packages/harness_operator/tests/test_accounts_cli.py ....                [ 78%]
packages/harness_operator/tests/test_ask.py ........                     [ 80%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 80%]
packages/harness_operator/tests/test_create_goal.py ....                 [ 82%]
packages/harness_operator/tests/test_goal_cli.py ....                    [ 83%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 88%]
....................                                                     [ 94%]
packages/harness_operator/tests/test_register.py ...                     [ 95%]
packages/harness_operator/tests/test_work_cli.py ....                    [ 96%]
packages/harness_operator/tests/test_work_handoff.py ..                  [ 96%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [100%]

===================== 341 passed, 14 deselected in 35.25s ======================
README goal example: owner CLI, no AI session
README create/list/show example passed in an empty workspace with zero AI sessions.
Worker image builds (no AI sessions)
docker build --provenance=false --tag harness-codex-worker:slice18 --file workers/Dockerfile .
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 496B done
#1 DONE 0.0s

#2 [internal] load metadata for ghcr.io/icoretech/codex-docker:0.166.0@sha256:c0568397f66fb8cc22c541fbafe26948da5000d24770b0ac2e918517dfc02615
#2 DONE 0.8s

#3 [internal] load .dockerignore
#3 transferring context: 117B done
#3 DONE 0.0s

#4 [1/5] FROM ghcr.io/icoretech/codex-docker:0.166.0@sha256:c0568397f66fb8cc22c541fbafe26948da5000d24770b0ac2e918517dfc02615
#4 resolve ghcr.io/icoretech/codex-docker:0.166.0@sha256:c0568397f66fb8cc22c541fbafe26948da5000d24770b0ac2e918517dfc02615 0.0s done
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 6.62kB done
#5 DONE 0.0s

#6 [2/5] RUN apt-get update     && apt-get install --yes --no-install-recommends python3     && rm -rf /var/lib/apt/lists/*
#6 CACHED

#7 [3/5] COPY workers/worker_runtime.py /usr/local/bin/worker_runtime.py
#7 CACHED

#8 [4/5] COPY --chmod=0755 workers/codex_worker.py /usr/local/bin/harness-worker
#8 CACHED

#9 [5/5] WORKDIR /workspace
#9 CACHED

#10 exporting to image
#10 exporting layers done
#10 exporting manifest sha256:8d8b63587559b37d4700d45dfec6a44a1774978e95d7551b20ba6fe25be9ee11 0.0s done
#10 exporting config sha256:3578608712a6579e9e31cc9dfdc51aa0def0e8b34c67ec5a606cb14d1bb58967 0.0s done
#10 naming to docker.io/library/harness-codex-worker:slice18 done
#10 unpacking to docker.io/library/harness-codex-worker:slice18
#10 unpacking to docker.io/library/harness-codex-worker:slice18 0.4s done
#10 DONE 0.5s
Codex image: sha256:8d8b63587559b37d4700d45dfec6a44a1774978e95d7551b20ba6fe25be9ee11
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile.Kiro
#1 transferring dockerfile: 388B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/sbx/kiro-image@sha256:5f6b354c985a032743ee995b58dad0dae5971b20bc73c4dd6402d39d8426fa18
#2 DONE 0.1s

#3 [internal] load .dockerignore
#3 transferring context: 117B done
#3 DONE 0.0s

#4 [internal] load build context
#4 DONE 0.0s

#5 [1/4] FROM docker.io/sbx/kiro-image@sha256:5f6b354c985a032743ee995b58dad0dae5971b20bc73c4dd6402d39d8426fa18
#5 resolve docker.io/sbx/kiro-image@sha256:5f6b354c985a032743ee995b58dad0dae5971b20bc73c4dd6402d39d8426fa18 0.0s done
#5 DONE 0.0s

#4 [internal] load build context
#4 transferring context: 4.41kB done
#4 DONE 0.0s

#6 [2/4] COPY workers/worker_runtime.py /usr/local/bin/worker_runtime.py
#6 CACHED

#7 [3/4] COPY --chmod=0755 workers/kiro_worker.py /usr/local/bin/harness-worker
#7 CACHED

#8 [4/4] WORKDIR /workspace
#8 CACHED

#9 exporting to image
#9 exporting layers 0.0s done
#9 exporting manifest sha256:52fc44a9fd53f87cde4f47b65369727293e7a685e18b912432bcbe5c19783e63 0.0s done
#9 exporting config sha256:c7bbb6ca90f4bc70bf281040651848f356c29ed0172b0313be92b14b6be68747 0.0s done
#9 naming to docker.io/library/harness-kiro-worker:slice18 done
#9 unpacking to docker.io/library/harness-kiro-worker:slice18
#9 unpacking to docker.io/library/harness-kiro-worker:slice18 0.5s done
#9 DONE 0.6s
Kiro image: sha256:52fc44a9fd53f87cde4f47b65369727293e7a685e18b912432bcbe5c19783e63
Real Nomad acceptance: disposable checkout and cold-start preflight
BLOCKED: local Nomad port 14646 unavailable ([Errno 98] Address already in use); leave the existing developer cluster running.
Existing developer cluster left running; no startup or teardown invoked.
```

## Remaining acceptance and resources

The existing `assert-down` check returned success for the disposable checkout.
The subsequent port check failed at 14646. That failure never enables the
cleanup flag, so no existing cluster can be torn down by the script's EXIT trap.
A post-run Docker inspection confirmed the developer server
`harness-nomad-0b269c4e35b3-server-1` (`c04986a178bf`) was still healthy and had
been running for 42 hours; its worker registry also remained running.

The run created no Nomad job, server, client unit or data volume. Its README
workspace was removed. The disposable worktree, Python environment, dependency
cache and two built worker image tags remain as review/build artifacts.

After the existing developer cluster is independently and intentionally retired
(or the documented host prerequisites are available), rerun the command above
from the disposable checkout. Teardown discards local Nomad state; it must not
be used to make a failed preflight pass. A successful rerun must start this
checkout's cluster, verify its new systemd references, pass `make test-nomad`,
remove only the run's resources and pass `assert-down` again. Signed-in operator
acceptance is outside this cleanup slice and was not run.
