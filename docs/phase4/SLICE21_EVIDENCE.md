# Slice 21 evidence

Command: `HARNESS_NOMAD_ADDR=http://127.0.0.1:14646 docs/phase4/SLICE21_EVIDENCE.sh`

Exit status: **0**. Tested base revision: `e62c7b5b849958d8974848edf71cbbff85f0744e`
plus the candidate diff and new-file hashes printed below. The completion
checkboxes/handoff prose in `SLICE21_TODO.md` and this capture were written after
the run; production code, tests and the evidence script match the recorded hashes.
Existing historical evidence files were left unchanged.

- `make check`: passed; production `ty` check: passed.
- `PYTHONWARNINGS=error make test`: **478 passed**, 17 live/Nomad cases deselected.
- Focused model/stdio checks: **40 passed**, including original confirmed versus
  unknown outcomes, collection, lost replies, read-only recovery, interruption,
  rollback, competing admission, exact grants and zero-request denials.
- Real acceptance: **1 passed, zero skipped**, one authorized recorded MCP call
  through the shipped stdio module, one original allocation, exit 0, expected
  attempt marker/output and read-only runtime mount. Fresh-process workspace/
  attempt lookup found that same execution. Goal status/revision stayed open.
- Separate advisory and standalone direct invocations made **zero scheduler
  GET/POST/DELETE requests** at the counted HTTP boundary. Advisory denial is in
  run history; standalone fabricated no run. The successful call's exact grant,
  operator, attempt and original confirmation remain linked.
- Existing `prepared_worker` cleanup removed its owned job, both registered
  volumes and directories, including its normal partial-setup protection.
  Post-cleanup cluster readiness passed; unrelated workloads and the developer
  cluster stayed running. The deterministic fixture image remains a build artifact.
- Signed-in `make test-live`: **not run**, under this slice's zero-AI constraint.
  No provider/model session or live worker MCP service was started. Slice 18
  lifecycle acceptance remains separate and pending.

The real case uses a counting HTTP endpoint forwarding to the selected real
Nomad cluster, so the shipped subprocess's scheduler requests are observable.
Its immutable execution binding names that endpoint throughout the test; no
fallback destination or in-process-only launch substitutes for the stdio path.
The owner CLI issues the grant; `operator ask` startup is captured without AI,
then a fresh recorded run uses the same shared startup argument construction.

```text
Slice 21: recorded stdio launch, one deterministic allocation per acceptance case, zero AI sessions
e62c7b5b849958d8974848edf71cbbff85f0744e
 M CATALOG.md
 M TERMINOLOGY.md
 M docs/http-api.md
 M docs/phase4/PHASE4.md
A  docs/phase4/SLICE21.md
A  docs/phase4/SLICE21_TODO.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/goals.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/nomad.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/tests/test_nomad.py
 M packages/harness_api/tests/test_workspace_ids.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_operator/src/harness_operator/__init__.py
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/src/harness_operator/commands/ask.py
 M packages/harness_operator/src/harness_operator/commands/work.py
 M packages/harness_operator/tests/test_ask.py
?? docs/phase4/SLICE21_EVIDENCE.sh
?? packages/harness_api/src/harness_api/models/launch.py
?? packages/harness_api/tests/launch_support.py
?? packages/harness_api/tests/test_launch.py
?? packages/harness_api/tests/test_launch_nomad.py
?? packages/harness_mcp/src/harness_mcp/startup.py
?? packages/harness_operator/tests/test_launch_handoff.py
Tested tracked diff SHA256: b46112fb4a210a884fb2028ac8dc7e161877871d49e767329a8acf1cd2200e85
Candidate 6cf7267a9f7f7febfc46b4a30cf051a752d8f2c547d4b95442f7a416a4511201 CATALOG.md
Candidate fb7d184b212c3208d157677bd29c9713994a3b9036769f4809647419f019f0d3 TERMINOLOGY.md
Candidate d3bf6c9bc8d80b07cc76fa6bf2eba2c75387c4d20e6e13f46077ebf4ad87ef07 docs/http-api.md
Candidate a932d0fb015a951fbb186b9a5ba84d6feac054b91710f1751a98cd71b22a8fcb docs/phase4/PHASE4.md
Candidate f63614a2ffa97ae0e82401968391c7119cb0409569dc05e57ac9ece35a63cd64 docs/phase4/SLICE21.md
Candidate c7a12678535a14ade576495ea599b6da75bbaf652f17167a64c6d240de9a411b docs/phase4/SLICE21_EVIDENCE.sh
Candidate a67f24115430d0a7ce38acb13084276c9eae007e938f43e322192629dcd12c3a docs/phase4/SLICE21_TODO.md
Candidate 4dcb106c84eb464aff780d87b602830ac8d3636e22ce826aff5e7c3c6931b750 docs/worker-handoff.md
Candidate eb7abb54f02718e46b14fe4c9a1b4878e2c7f57550d2e9c321c90502710c812a packages/harness_api/src/harness_api/__init__.py
Candidate a16321758f13b615c2bd026e124b5c3dde2c0e4cf1edf044ed6169eb4d1db602 packages/harness_api/src/harness_api/models/activity.py
Candidate 8c286c22de3ecbc17f3c1bbaf7788e97b1079eae52ba099eda1b9970acc7e1a1 packages/harness_api/src/harness_api/models/goals.py
Candidate 7887d135b9bdcfab5d094ad3bce75eaef4853950094961fdbdee48d0b6e5d58b packages/harness_api/src/harness_api/models/launch.py
Candidate be68bdaabceec9fd21fea29c6617798cbdd949834bf97956becf715f5c2ae3f8 packages/harness_api/src/harness_api/models/work.py
Candidate 799440d9efbb1f91497337f2bdac8399014350112139393baad8af08a1c69a81 packages/harness_api/src/harness_api/nomad.py
Candidate c79d83ef43beb0c0bbb832b85c0bbcd7172319edd50c39f8391460ef30ebc4bc packages/harness_api/src/harness_api/schema.sql
Candidate 8b336024433d935d2c82773815e8910aee028d336a1c6d81a0fa18c9db2fb515 packages/harness_api/tests/launch_support.py
Candidate ca4044d1ac7d6f54170331d617d00da657f8dc2dfddaa9bd623bc07bfd7a0564 packages/harness_api/tests/test_launch.py
Candidate b1051bc87c8c8d233923b57ed1f0baad911a39a221b97148c8947ef6dcfa3fb4 packages/harness_api/tests/test_launch_nomad.py
Candidate 9afa7a008d1140862ac8b0defd18dfdf794ee95d6d32bcb5044dab78de885368 packages/harness_api/tests/test_nomad.py
Candidate 93aea12eeacb8664a45d87872e2c1308db41be277bc8535bff7f1d03c093b887 packages/harness_api/tests/test_workspace_ids.py
Candidate 804690a6ab7df88543b523fc24b0158bf0f9e316aa9395cba24766f444c25b09 packages/harness_mcp/src/harness_mcp/server.py
Candidate 10c094ef4bad6d0f865e95576d608b68517c9e31720ec7be197eff850b951b4e packages/harness_mcp/src/harness_mcp/startup.py
Candidate 7b9897dc5835233a1f3e84cb0d0d6abedc74610b3a4987b9f861c29543b9246c packages/harness_operator/src/harness_operator/__init__.py
Candidate e026996bd931f5212234337e492f0325a1ba360070bf551c1c6cefe5238fcd9c packages/harness_operator/src/harness_operator/codex.py
Candidate 65fab53eeba3646c60ab3c0e2b4bb3933f2ecf95dcbaa4a9b60c58da5ef180ee packages/harness_operator/src/harness_operator/commands/ask.py
Candidate d7d97802b0344aba997149f62f71a0a1f110eac019247661a22d1b5d02daa829 packages/harness_operator/src/harness_operator/commands/work.py
Candidate 63cfaa365c33c519fe5a5a0de9f798125852183c79265830fc6534beb26c4306 packages/harness_operator/tests/test_ask.py
Candidate 96cab50d8dc833ef6fec3667f593c56faea700821b873e3055713ccbc1cd4caa packages/harness_operator/tests/test_launch_handoff.py
Command: make setup
uv sync --locked --all-packages
Resolved 51 packages in 1ms
Checked 48 packages in 0.41ms
Exit status: 0
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
167 files already formatted
Exit status: 0
Command: env PYTHONWARNINGS=error make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 495 items / 17 deselected / 478 selected

packages/harness_api/tests/test_accounts.py .....                        [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  7%]
..................................                                       [ 15%]
packages/harness_api/tests/test_delegated_completion.py ......           [ 16%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 19%]
....                                                                     [ 20%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 22%]
packages/harness_api/tests/test_goals.py ............................    [ 28%]
packages/harness_api/tests/test_http.py ..........                       [ 30%]
packages/harness_api/tests/test_launch.py .............................. [ 36%]
.......                                                                  [ 38%]
packages/harness_api/tests/test_nomad.py ............................... [ 44%]
...................                                                      [ 48%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 53%]
...................                                                      [ 57%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 57%]
packages/harness_api/tests/test_run_activity.py .....                    [ 58%]
packages/harness_api/tests/test_skill_source.py ..                       [ 59%]
packages/harness_api/tests/test_skills.py .....                          [ 60%]
packages/harness_api/tests/test_work.py ................................ [ 67%]
                                                                         [ 67%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 71%]
...........................                                              [ 77%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 78%]
packages/harness_mcp/tests/test_list_goals.py ..............             [ 81%]
packages/harness_mcp/tests/test_worker.py .......                        [ 82%]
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

================ 478 passed, 17 deselected in 95.91s (0:01:35) =================
Exit status: 0
Command: uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
All checks passed!
Exit status: 0
Command: uv run --locked --all-packages pytest -q -s -W error packages/harness_api/tests/test_launch.py packages/harness_operator/tests/test_launch_handoff.py
confirmed launch + lost MCP reply + collection: original confirmed, current missing; registrations=1
.unknown launch retained=True: fresh-process replay registrations=0; original call unchanged
.unknown launch retained=False: fresh-process replay registrations=0; original call unchanged
...................................Processing request of type ListToolsRequest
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
40 passed in 28.71s
Exit status: 0
Signed-in make test-live: NOT RUN; this slice requires zero AI sessions.
Existing-cluster acceptance only: no startup, teardown or lifecycle transition.
Command: readiness
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Local Docker endpoint: unix:///var/run/docker.sock
Exit status: 0
Command: docker build --provenance=false --tag harness-slice21-worker:acceptance-1795939384-30642 packages/harness_api/tests/fixtures/slice19
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 264B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#2 DONE 0.0s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [1/3] FROM docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#4 resolve docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec 0.0s done
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 31B done
#5 DONE 0.0s

#6 [2/3] COPY --chmod=0755 worker.sh /usr/local/bin/harness-worker
#6 CACHED

#7 [3/3] WORKDIR /workspace
#7 CACHED

#8 exporting to image
#8 exporting layers done
#8 exporting manifest sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb done
#8 exporting config sha256:c952b4750ab592440b4f0f4047c5c3b1de783f2c34baed8573da75ea9c1405ce done
#8 naming to docker.io/library/harness-slice21-worker:acceptance-1795939384-30642 done
#8 unpacking to docker.io/library/harness-slice21-worker:acceptance-1795939384-30642
#8 unpacking to docker.io/library/harness-slice21-worker:acceptance-1795939384-30642 0.0s done
#8 DONE 0.0s
Exit status: 0
Fixture image: sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb tag=harness-slice21-worker:acceptance-1795939384-30642
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'launch_attempt' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'launch_attempt' not listed, no validation will be performed
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Planned fixture job=slice19-2af08ead69954b0797ef2980d768f88b attempt=slice19-2af08ead69954b0797ef2980d768f88b uid_gid=1000:1000 image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb directory=/tmp/pytest-of-karsten/pytest-522/test_recorded_stdio_launch_one0/prepared
Planned volume: name=slice19-2af08ead69954b0797ef2980d768f88b-workspace (server assigns ID) node=25c34a9c-5807-8d2b-2759-9c30ab16e645 host_path=/tmp/pytest-of-karsten/pytest-522/test_recorded_stdio_launch_one0/prepared/workspace
Planned volume: name=slice19-2af08ead69954b0797ef2980d768f88b-runtime (server assigns ID) node=25c34a9c-5807-8d2b-2759-9c30ab16e645 host_path=/tmp/pytest-of-karsten/pytest-522/test_recorded_stdio_launch_one0/prepared/runtime
Prepared volume: 7de93c55-0880-4bc8-52f8-2cc49bc69efc name=slice19-2af08ead69954b0797ef2980d768f88b-workspace node=25c34a9c-5807-8d2b-2759-9c30ab16e645
Prepared volume: a305af9c-245a-0450-e2fa-0a5fbcf28195 name=slice19-2af08ead69954b0797ef2980d768f88b-runtime node=25c34a9c-5807-8d2b-2759-9c30ab16e645
Worker result: WorkloadStatus(state='succeeded', job_id='slice19-2af08ead69954b0797ef2980d768f88b', allocation_id='e573e271-8cfb-a888-6472-91c31823ff7d', exit_code=0, replacement_allocation_ids=()) marker=slice19-2af08ead69954b0797ef2980d768f88b runtime_read_only=true image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb
Recorded shipped stdio: one authorized call run=2 sequence=1 attempt=slice19-2af08ead69954b0797ef2980d768f88b grant=1 operator=1 outcome=confirmed; one allocation=e573e271-8cfb-a888-6472-91c31823ff7d; fresh-process lookup matched; AI sessions=0
Separate recorded advisory and standalone denials: scheduler GET/POST/DELETE requests=0; denied audit retained, standalone fabricated runs=0; goal remains open.
.Cleanup scope job=slice19-2af08ead69954b0797ef2980d768f88b volumes={'slice19-2af08ead69954b0797ef2980d768f88b-workspace': '7de93c55-0880-4bc8-52f8-2cc49bc69efc', 'slice19-2af08ead69954b0797ef2980d768f88b-runtime': 'a305af9c-245a-0450-e2fa-0a5fbcf28195'} paths={'slice19-2af08ead69954b0797ef2980d768f88b-workspace': PosixPath('/tmp/pytest-of-karsten/pytest-522/test_recorded_stdio_launch_one0/prepared/workspace'), 'slice19-2af08ead69954b0797ef2980d768f88b-runtime': PosixPath('/tmp/pytest-of-karsten/pytest-522/test_recorded_stdio_launch_one0/prepared/runtime')}
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Cleaned fixture job/volumes/directories: slice19-2af08ead69954b0797ef2980d768f88b

1 passed in 12.18s
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Local Docker endpoint: unix:///var/run/docker.sock
Real acceptance exit status: 0; post-cleanup readiness exit status: 0
Real acceptance: 1 passed, 0 skipped; existing fixture owned-resource cleanup verified.
PASS: one authorized recorded stdio call -> one real allocation; fresh-process lookup; denied scheduler requests=0; cleanup verified. Developer cluster remains ready. Slice 18 lifecycle acceptance remains separate and pending.

```
