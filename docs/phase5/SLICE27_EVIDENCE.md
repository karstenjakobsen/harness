# Slice 27 evidence

The cold run used a loopback scheduler fixture. It recovered a committed volume
registration after a lost reply, converged on one attempt across processes,
and recorded one job submission with delegation, preparation and launch
attribution recoverable from the goal ID. The goal stayed draft.

The focused run includes the final extra owner and tool discovery assertions.
The cold focused run used `test_prepare_handoff.py` with SHA-256 `7b79c0501637e59fc91f7e37cfd581b3fffbe44cd6f74ce32404699fe5201ebd`.

```text
Slice 27 cold acceptance (local scheduler fixture, no real Nomad or model sessions)
Command: git rev-parse HEAD
00784c107058962eba33849678fa5d95cb6bbf46
Exit status: 0
Candidate a80c12b0574c8fa8341ff4eaa463a5f1acdd82002a745be285dc7a502300cc28 CATALOG.md
Candidate 7a30354f3f4f05ad62769abf8a95014c530c648fb475fb5f5897d73b7334ca9a TERMINOLOGY.md
Candidate 2e2b8573bbefb95fd83ce38c6e123a775dd7e9606a9dfdc6bdab7c51742880c5 docs/http-api.md
Candidate 47d05f04e6f0bcd39e8cbd66c5220f099556db3684c32f9a04362ba28e204cf4 docs/operator.md
Candidate 09fcb238474d2db84fc69c32224434ea7df6f561b734904843fcb5679990909c docs/phase5/SLICE27_EVIDENCE.sh
Candidate 82035de80c5d8c04b52c9cf9eb3f3880989b742e5463d480d004c2d998bc73ff docs/worker-handoff.md
Candidate 960cc90c7e06aea9d010593b6f31ac0e2e91a9a44f9534a4f3a775715dea1dfa packages/harness_api/src/harness_api/__init__.py
Candidate aa837cb8461c8bf818226eb6d05c643ef4ef8002c8e8c988c598ec355b23d8b3 packages/harness_api/src/harness_api/models/activity.py
Candidate 690989e53b7b6f590d69d797dbad4780477f88f654e65cc68d3db871f3cf8b9c packages/harness_api/src/harness_api/models/goals.py
Candidate 1a22fbc87fd8760ab0638234e4e99f04e7b80f3ef7debbb3423988bf45f27065 packages/harness_api/src/harness_api/models/launch.py
Candidate 89550bddb4d176f2b88ed75ea4d1549a7052d30413e7f24165c3d8745b05bffa packages/harness_api/src/harness_api/models/work.py
Candidate 662947544646d4c46518c5700d871d7435aa1a21d23fb10c52529c2693b5dcbc packages/harness_api/src/harness_api/nomad_worker.py
Candidate 9efa5e43a4a1d3865ab66accc1827fcd169eefff336b0e814b5510f231b0bf31 packages/harness_api/src/harness_api/schema.sql
Candidate 4ab6f844395e439deebb00133d84ccc9ba567b37fd5444fbb25d0dc2c3651801 packages/harness_api/src/harness_api/templates/nomad_worker_job.json.j2
Candidate 873e42105422124ae8398716744888bd73e7187d3af37844f03946c90f3db7d0 packages/harness_api/src/harness_api/worker_runtime.py
Candidate 4c5194bfb60b8e995a6906783a3884ee62efa0317eea3f9d181712d260e80fcc packages/harness_api/tests/test_nomad.py
Candidate 5101a59a16a9da1d3b315d3380dc56905d488434b60099809410c6087145a780 packages/harness_api/tests/test_workspace_ids.py
Candidate 66ac59ab24285e1ffcc26dd429e5c8469cd17f4a7444d30279989ebc95a0326f packages/harness_mcp/src/harness_mcp/server.py
Candidate e198ca7fe965527df5cc3d80dbc4945935da67a26b0710ddbc5f1875f028187c packages/harness_operator/src/harness_operator/codex.py
Candidate c5d7bb687fb6ea84883d7e69762252d922241f5690032da745b95ca36a753b02 packages/harness_operator/tests/test_prepare_handoff.py
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
192 files already formatted
Exit status: 0
Command: make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 591 items / 21 deselected / 570 selected

packages/harness_api/tests/test_accounts.py ........                     [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  7%]
..................................                                       [ 13%]
packages/harness_api/tests/test_delegated_completion.py ........         [ 14%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 17%]
.........                                                                [ 18%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 20%]
packages/harness_api/tests/test_goals.py ............................    [ 25%]
packages/harness_api/tests/test_http.py ..........                       [ 27%]
packages/harness_api/tests/test_launch.py .............................. [ 32%]
..........................                                               [ 37%]
packages/harness_api/tests/test_nomad.py ............................... [ 42%]
...................                                                      [ 45%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 50%]
...................                                                      [ 53%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 53%]
packages/harness_api/tests/test_registered_sessions.py ....              [ 54%]
packages/harness_api/tests/test_run_activity.py .....                    [ 55%]
packages/harness_api/tests/test_skill_source.py ..                       [ 55%]
packages/harness_api/tests/test_skills.py .....                          [ 56%]
packages/harness_api/tests/test_work.py ................................ [ 62%]
..                                                                       [ 62%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 66%]
..............................................                           [ 74%]
packages/harness_api/tests/test_work_review.py .....................     [ 77%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 78%]
packages/harness_mcp/tests/test_list_goals.py ................           [ 81%]
packages/harness_mcp/tests/test_named_stdio.py ..........                [ 83%]
packages/harness_mcp/tests/test_worker.py .......                        [ 84%]
packages/harness_operator/tests/test_ask.py .......                      [ 85%]
packages/harness_operator/tests/test_call.py ..............              [ 88%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 88%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 91%]
...........................                                              [ 96%]
packages/harness_operator/tests/test_launch_handoff.py ....              [ 97%]
packages/harness_operator/tests/test_prepare_handoff.py ...              [ 97%]
packages/harness_operator/tests/test_work_handoff.py .                   [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 570 passed, 21 deselected in 170.14s (0:02:50) ================
Exit status: 0
Command: uv run --locked --all-packages pytest -q -s -W error -m not live packages/harness_operator/tests/test_prepare_handoff.py
Cold fixture: one brief, one attempt, two verified volumes, one job submission and three attributable decisions.
.Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'prepare_attempt' not listed, no validation will be performed
Processing request of type CallToolRequest
Tool 'prepare_attempt' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'prepare_attempt' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'prepare_attempt' not listed, no validation will be performed
..
3 passed, 1 deselected in 22.37s
Exit status: 0
Command: git diff --check
Exit status: 0
```

## Signed-in fixture-backed acceptance

The signed-in trace contains a successful preparation and a launch for the same
attempt. The saved launch result confirms one scheduler submission. The prior
two replies also reported acceptance accurately. Their reply assertions rejected
the phrases “confirmed launch” and “confirmed submission” before the assertion
was widened. The final run used the same production code.

The final SHA-256 of `test_prepare_handoff.py` is `8921b7ae5f6020dd831d5f62b2d44d7b54f5ea3570b2927e0372fcb4a46f1cac`.

```text
Command: make test-live
Signed-in request: Launch the work we just delegated for goal 1.
Goal 1, **Write hello.py**, is in draft. The scheduler confirmed launch of work item 1 at 21:46 on November 29.

Attempt `harness-910dc3d42292428eb99f51e83fa3a3ce` was prepared with the Codex worker, `gpt-5.4`, low effort, and empty workspace input.
Fixture confirmed one scheduler submission.
.

================ 11 passed, 580 deselected in 274.62s (0:04:34) ================
Exit status: 0
```
