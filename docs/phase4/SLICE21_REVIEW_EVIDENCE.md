# Slice 21 review and follow-up evidence

Reviewed on 2026-11-29 against the requested layer boundaries, API/naming
consistency, cleanup, behavior, conventions, verification and testability checks.
The original `SLICE21_EVIDENCE.sh` and `SLICE21_EVIDENCE.md` remain unchanged.

## Findings fixed

1. **Prepared-input verification had a gap between reads.** Replay verified one
   job response, then performed an independent identity-only inspection. A job
   with the same attempt/job IDs but changed prepared fingerprint could supply
   an attributed successful exit, including through its allocation's embedded
   job. `NomadBackend.inspect_worker` now uses the existing shared inspector and
   compares full expected metadata on both observed job records. Replay performs
   one inspection instead of a separate preliminary read. Owner inspection loads
   admitted inputs from SQLite, so fresh-process lookup enforces the same contract
   without startup configuration or staged resources. Original launch outcomes
   remain separate and unchanged.
2. **Malformed destination errors could echo configuration text.** urllib's
   invalid-port and invalid-IPv6 messages include their input. The shared address
   validator now maps parser failures to a fixed message. Preparation failures
   still consume no admission and make zero scheduler requests.
3. **Generic backend `RuntimeError` failures were silently returned as ordinary
   launch uncertainty.** The model now catches the specific `StartOutcomeUnknown`
   type. Unrelated runtime failures surface to the recorder as failed calls while
   the already-committed admission remains unknown and closed to redispatch.

The first two findings were reproduced before the fixes: the regression command
below produced **4 failures** (two configuration-echo cases and two changed-spec
inspection cases). Tests now cover the single-read success path, allocation
fingerprint mutation, durable owner inspection and unclassified runtime failure.

```sh
uv run --locked --all-packages pytest -q packages/harness_api/tests/test_launch.py \
  -k 'does_not_echo or changed_prepared_spec'
```

## Boundaries, naming and cleanup

- SQL, exact grants, current-revision checks and durable admission remain in the
  public models. Click and MCP still translate arguments and results through the
  public `harness_api` interface; neither constructs jobs or performs SQL.
- The backend owns rendering, fingerprints and scheduler I/O. A single inspector
  handles generic, bound and fully prepared worker observation; the redundant
  recovery pre-read and its duplicate error mapping were removed.
- The temporary boolean `recover_worker` helper was replaced with the more precise
  `inspect_worker(attempt, runtime_binding) -> WorkloadStatus`, matching the
  backend's existing naming and return type. The launch operation, CLI commands
  and MCP argument schema retain their names and shapes. `recovered` means the
  current read-only inspection matched the admitted inputs, not worker success.
- Trusted stdio configuration now has an explicit mapping type. Write-tool
  selection uses straightforward branches, and launch guidance uses the same
  named-instruction pattern as other grant types. The caller guide and catalog
  describe prepared-worker inspection. No schema change was needed during review.
- Tests use temporary SQLite databases, real files and the existing local HTTP
  fixture. The unexpected-failure test patches only the external backend entry
  point. Protocol and real-cluster tests still launch the shipped stdio module.
- The pre-existing renderer/backend dependency on the work model's attempt-ID
  validator remains the separately scoped cleanup recorded in `PHASE4.md`. This
  review does not claim to remove that import cycle. No new transport dependency
  was introduced into the model layer.

## Verification

Command: `HARNESS_NOMAD_ADDR=http://127.0.0.1:14646 docs/phase4/SLICE21_EVIDENCE.sh`

Exit status: **0**. The base revision and candidate diff/new-file hashes are in
the capture below. Only this capture and the review handoff prose in
`SLICE21_TODO.md` were written afterward; tested code matches the captured hashes.

- `make check`: passed; supplemental production `ty` check: passed.
- `PYTHONWARNINGS=error make test`: **484 passed**, 17 live/Nomad cases deselected.
- Focused launch/stdio suite with warnings as errors: **46 passed**.
- Real Nomad acceptance: **1 passed, zero skips**, one recorded authorized stdio
  call, one original allocation, exit 0, fresh-process lookup and exact audit links.
- Advisory/standalone denials: **zero scheduler requests**. Existing fixture-owned
  cleanup removed its job, volumes and directories; post-cleanup readiness passed.
  The developer cluster and unrelated workloads stayed running.
- Signed-in `make test-live`: **not run** under the retained zero-AI constraint.
  No provider/model session or live worker MCP service was started.

```text
Slice 21: recorded stdio launch, one deterministic allocation per acceptance case, zero AI sessions
e62c7b5b849958d8974848edf71cbbff85f0744e
 M CATALOG.md
 M TERMINOLOGY.md
 M docs/http-api.md
 M docs/phase4/PHASE4.md
A  docs/phase4/SLICE21.md
AM docs/phase4/SLICE21_TODO.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/goals.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/nomad.py
 M packages/harness_api/src/harness_api/nomad_identity.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/tests/test_nomad.py
 M packages/harness_api/tests/test_workspace_ids.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_operator/src/harness_operator/__init__.py
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/src/harness_operator/commands/ask.py
 M packages/harness_operator/src/harness_operator/commands/work.py
 M packages/harness_operator/tests/test_ask.py
?? docs/phase4/SLICE21_EVIDENCE.md
?? docs/phase4/SLICE21_EVIDENCE.sh
?? packages/harness_api/src/harness_api/models/launch.py
?? packages/harness_api/tests/launch_support.py
?? packages/harness_api/tests/test_launch.py
?? packages/harness_api/tests/test_launch_nomad.py
?? packages/harness_mcp/src/harness_mcp/startup.py
?? packages/harness_operator/tests/test_launch_handoff.py
Tested tracked diff SHA256: 22528b845e98ed5e00c97f7e847995c294b591bd9bdc5ce7b641d9297c9da7ba
Candidate a530f321bf42dc786827fb054ad6368248754d80403d8c3b70ac61b787f5be49 CATALOG.md
Candidate fb7d184b212c3208d157677bd29c9713994a3b9036769f4809647419f019f0d3 TERMINOLOGY.md
Candidate d3bf6c9bc8d80b07cc76fa6bf2eba2c75387c4d20e6e13f46077ebf4ad87ef07 docs/http-api.md
Candidate a932d0fb015a951fbb186b9a5ba84d6feac054b91710f1751a98cd71b22a8fcb docs/phase4/PHASE4.md
Candidate f63614a2ffa97ae0e82401968391c7119cb0409569dc05e57ac9ece35a63cd64 docs/phase4/SLICE21.md
Candidate c7a12678535a14ade576495ea599b6da75bbaf652f17167a64c6d240de9a411b docs/phase4/SLICE21_EVIDENCE.sh
Candidate 75a4e637b664790cf10c2266de183a718a2fcf70f35f637007b9e21e248ebdb6 docs/phase4/SLICE21_TODO.md
Candidate 4e06e9648d7d9c830a0c8b5357639aefc32b5a2b567e045262a6d739cbdc8212 docs/worker-handoff.md
Candidate eb7abb54f02718e46b14fe4c9a1b4878e2c7f57550d2e9c321c90502710c812a packages/harness_api/src/harness_api/__init__.py
Candidate a16321758f13b615c2bd026e124b5c3dde2c0e4cf1edf044ed6169eb4d1db602 packages/harness_api/src/harness_api/models/activity.py
Candidate 8c286c22de3ecbc17f3c1bbaf7788e97b1079eae52ba099eda1b9970acc7e1a1 packages/harness_api/src/harness_api/models/goals.py
Candidate 7887d135b9bdcfab5d094ad3bce75eaef4853950094961fdbdee48d0b6e5d58b packages/harness_api/src/harness_api/models/launch.py
Candidate 21779e645d51e011af4944b3a493753142e6d9ebce8d68031409ea1f56ef7c72 packages/harness_api/src/harness_api/models/work.py
Candidate 0d172470c4c6bbfe4156acd115889b35cb746c2536b68346ef4bc557f92a832b packages/harness_api/src/harness_api/nomad.py
Candidate f126a2f77603c3775c5dd00d1dbf0d0e50fb45b06138dfcbbbd35fd8896f760e packages/harness_api/src/harness_api/nomad_identity.py
Candidate c79d83ef43beb0c0bbb832b85c0bbcd7172319edd50c39f8391460ef30ebc4bc packages/harness_api/src/harness_api/schema.sql
Candidate 8b336024433d935d2c82773815e8910aee028d336a1c6d81a0fa18c9db2fb515 packages/harness_api/tests/launch_support.py
Candidate 0d8bfb0bd33e686f4c919b84411df857d1c8d0cc66679a0b0cea45e403770a10 packages/harness_api/tests/test_launch.py
Candidate b1051bc87c8c8d233923b57ed1f0baad911a39a221b97148c8947ef6dcfa3fb4 packages/harness_api/tests/test_launch_nomad.py
Candidate 9afa7a008d1140862ac8b0defd18dfdf794ee95d6d32bcb5044dab78de885368 packages/harness_api/tests/test_nomad.py
Candidate 93aea12eeacb8664a45d87872e2c1308db41be277bc8535bff7f1d03c093b887 packages/harness_api/tests/test_workspace_ids.py
Candidate 3e0b03c4663d1dbd5e8ae4ef313beeee9fbab570cdccf7ddf72b4cb389e2ca69 packages/harness_mcp/src/harness_mcp/server.py
Candidate 10c094ef4bad6d0f865e95576d608b68517c9e31720ec7be197eff850b951b4e packages/harness_mcp/src/harness_mcp/startup.py
Candidate 7b9897dc5835233a1f3e84cb0d0d6abedc74610b3a4987b9f861c29543b9246c packages/harness_operator/src/harness_operator/__init__.py
Candidate 7615d0859cbee5a1aff8890f41f183a7f7e5d05f242ffe45ecc19b7f5695e98b packages/harness_operator/src/harness_operator/codex.py
Candidate 65fab53eeba3646c60ab3c0e2b4bb3933f2ecf95dcbaa4a9b60c58da5ef180ee packages/harness_operator/src/harness_operator/commands/ask.py
Candidate d7d97802b0344aba997149f62f71a0a1f110eac019247661a22d1b5d02daa829 packages/harness_operator/src/harness_operator/commands/work.py
Candidate 63cfaa365c33c519fe5a5a0de9f798125852183c79265830fc6534beb26c4306 packages/harness_operator/tests/test_ask.py
Candidate 96cab50d8dc833ef6fec3667f593c56faea700821b873e3055713ccbc1cd4caa packages/harness_operator/tests/test_launch_handoff.py
Command: make setup
uv sync --locked --all-packages
Resolved 51 packages in 1ms
Checked 48 packages in 0.63ms
Exit status: 0
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
168 files already formatted
Exit status: 0
Command: env PYTHONWARNINGS=error make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 501 items / 17 deselected / 484 selected

packages/harness_api/tests/test_accounts.py .....                        [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  7%]
..................................                                       [ 14%]
packages/harness_api/tests/test_delegated_completion.py ......           [ 16%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 19%]
....                                                                     [ 20%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 22%]
packages/harness_api/tests/test_goals.py ............................    [ 28%]
packages/harness_api/tests/test_http.py ..........                       [ 30%]
packages/harness_api/tests/test_launch.py .............................. [ 36%]
.............                                                            [ 39%]
packages/harness_api/tests/test_nomad.py ............................... [ 45%]
...................                                                      [ 49%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 54%]
...................                                                      [ 58%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 58%]
packages/harness_api/tests/test_run_activity.py .....                    [ 59%]
packages/harness_api/tests/test_skill_source.py ..                       [ 59%]
packages/harness_api/tests/test_skills.py .....                          [ 60%]
packages/harness_api/tests/test_work.py ................................ [ 67%]
                                                                         [ 67%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 71%]
...........................                                              [ 77%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 78%]
packages/harness_mcp/tests/test_list_goals.py ..............             [ 81%]
packages/harness_mcp/tests/test_worker.py .......                        [ 83%]
packages/harness_operator/tests/test_accounts_cli.py ....                [ 83%]
packages/harness_operator/tests/test_ask.py ........                     [ 85%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 85%]
packages/harness_operator/tests/test_create_goal.py ....                 [ 86%]
packages/harness_operator/tests/test_goal_cli.py ....                    [ 87%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 91%]
....................                                                     [ 95%]
packages/harness_operator/tests/test_launch_handoff.py ...               [ 95%]
packages/harness_operator/tests/test_register.py ...                     [ 96%]
packages/harness_operator/tests/test_work_cli.py ....                    [ 97%]
packages/harness_operator/tests/test_work_handoff.py ..                  [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [100%]

================ 484 passed, 17 deselected in 99.39s (0:01:39) =================
Exit status: 0
Command: uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
All checks passed!
Exit status: 0
Command: uv run --locked --all-packages pytest -q -s -W error packages/harness_api/tests/test_launch.py packages/harness_operator/tests/test_launch_handoff.py
confirmed launch + lost MCP reply + collection: original confirmed, current missing; registrations=1
.unknown launch retained=True: fresh-process replay registrations=0; original call unchanged
.unknown launch retained=False: fresh-process replay registrations=0; original call unchanged
.........................................Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'launch_attempt' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'launch_attempt' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
.Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'launch_attempt' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'launch_attempt' not listed, no validation will be performed
shipped stdio: advisory denied in history; standalone rejected without run; scheduler requests=0
..
46 passed in 31.39s
Exit status: 0
Signed-in make test-live: NOT RUN; this slice requires zero AI sessions.
Existing-cluster acceptance only: no startup, teardown or lifecycle transition.
Command: readiness
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Local Docker endpoint: unix:///var/run/docker.sock
Exit status: 0
Command: docker build --provenance=false --tag harness-slice21-worker:acceptance-1795940022-35159 packages/harness_api/tests/fixtures/slice19
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 264B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#2 ...

#3 [auth] library/busybox:pull token for registry-1.docker.io
#3 DONE 0.0s

#2 [internal] load metadata for docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#2 DONE 1.0s

#4 [internal] load .dockerignore
#4 transferring context: 2B done
#4 DONE 0.0s

#5 [1/3] FROM docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#5 resolve docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 31B done
#6 DONE 0.0s

#7 [2/3] COPY --chmod=0755 worker.sh /usr/local/bin/harness-worker
#7 CACHED

#8 [3/3] WORKDIR /workspace
#8 CACHED

#9 exporting to image
#9 exporting layers done
#9 exporting manifest sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb done
#9 exporting config sha256:c952b4750ab592440b4f0f4047c5c3b1de783f2c34baed8573da75ea9c1405ce done
#9 naming to docker.io/library/harness-slice21-worker:acceptance-1795940022-35159 done
#9 unpacking to docker.io/library/harness-slice21-worker:acceptance-1795940022-35159 0.0s done
#9 DONE 0.1s
Exit status: 0
Fixture image: sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb tag=harness-slice21-worker:acceptance-1795940022-35159
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'launch_attempt' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'launch_attempt' not listed, no validation will be performed
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Planned fixture job=slice19-e6fdc2c8aece4385b4f878f5228aab5d attempt=slice19-e6fdc2c8aece4385b4f878f5228aab5d uid_gid=1000:1000 image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb directory=/tmp/pytest-of-karsten/pytest-527/test_recorded_stdio_launch_one0/prepared
Planned volume: name=slice19-e6fdc2c8aece4385b4f878f5228aab5d-workspace (server assigns ID) node=25c34a9c-5807-8d2b-2759-9c30ab16e645 host_path=/tmp/pytest-of-karsten/pytest-527/test_recorded_stdio_launch_one0/prepared/workspace
Planned volume: name=slice19-e6fdc2c8aece4385b4f878f5228aab5d-runtime (server assigns ID) node=25c34a9c-5807-8d2b-2759-9c30ab16e645 host_path=/tmp/pytest-of-karsten/pytest-527/test_recorded_stdio_launch_one0/prepared/runtime
Prepared volume: 6788e54c-a92c-9708-b430-c7699d29c3e4 name=slice19-e6fdc2c8aece4385b4f878f5228aab5d-workspace node=25c34a9c-5807-8d2b-2759-9c30ab16e645
Prepared volume: a3bacd67-83ae-20c4-e372-c19eefc56d5d name=slice19-e6fdc2c8aece4385b4f878f5228aab5d-runtime node=25c34a9c-5807-8d2b-2759-9c30ab16e645
Worker result: WorkloadStatus(state='succeeded', job_id='slice19-e6fdc2c8aece4385b4f878f5228aab5d', allocation_id='5e88b686-b8dd-da3c-24a1-76d72c0b6b5e', exit_code=0, replacement_allocation_ids=()) marker=slice19-e6fdc2c8aece4385b4f878f5228aab5d runtime_read_only=true image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb
Recorded shipped stdio: one authorized call run=2 sequence=1 attempt=slice19-e6fdc2c8aece4385b4f878f5228aab5d grant=1 operator=1 outcome=confirmed; one allocation=5e88b686-b8dd-da3c-24a1-76d72c0b6b5e; fresh-process lookup matched; AI sessions=0
Separate recorded advisory and standalone denials: scheduler GET/POST/DELETE requests=0; denied audit retained, standalone fabricated runs=0; goal remains open.
.Cleanup scope job=slice19-e6fdc2c8aece4385b4f878f5228aab5d volumes={'slice19-e6fdc2c8aece4385b4f878f5228aab5d-workspace': '6788e54c-a92c-9708-b430-c7699d29c3e4', 'slice19-e6fdc2c8aece4385b4f878f5228aab5d-runtime': 'a3bacd67-83ae-20c4-e372-c19eefc56d5d'} paths={'slice19-e6fdc2c8aece4385b4f878f5228aab5d-workspace': PosixPath('/tmp/pytest-of-karsten/pytest-527/test_recorded_stdio_launch_one0/prepared/workspace'), 'slice19-e6fdc2c8aece4385b4f878f5228aab5d-runtime': PosixPath('/tmp/pytest-of-karsten/pytest-527/test_recorded_stdio_launch_one0/prepared/runtime')}
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Cleaned fixture job/volumes/directories: slice19-e6fdc2c8aece4385b4f878f5228aab5d

1 passed in 11.86s
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Local Docker endpoint: unix:///var/run/docker.sock
Real acceptance exit status: 0; post-cleanup readiness exit status: 0
Real acceptance: 1 passed, 0 skipped; existing fixture owned-resource cleanup verified.
PASS: one authorized recorded stdio call -> one real allocation; fresh-process lookup; denied scheduler requests=0; cleanup verified. Developer cluster remains ready. Slice 18 lifecycle acceptance remains separate and pending.

```
