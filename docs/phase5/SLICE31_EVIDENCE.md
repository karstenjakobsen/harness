# Slice 31 acceptance evidence

Tested the Slice 31 working tree based on `ddaadc3c2bf34838b9555ed34d0357cf3e65a45b`
on 1 December 2026, with [SLICE31_EVIDENCE.sh](SLICE31_EVIDENCE.sh).

- `make test` passed all 658 offline tests.
- The focused run passed all 11 Slice 31 tests:
  - 9 model and HTTP tests;
  - 1 MCP stdio test covering unrecorded, advisory and scoped sessions;
  - the Goal 1 replay through `operator register`, a named stdio session and
    `operator call`.
- In the replay graph, run 1 is the planning session. All seven of its calls
  appear, including `list_skills`, `read_skill`, `list_goals` and
  `get_worker_options`. Calls that targeted no goal have no `concerns` edge.
  A separate `operator call list_skills` run with no goal link is absent.
- The replay chain goes from `goal:1` through `revision:1:1`, `work_item:1`,
  `attempt:worker-attempt` and the saved exit-0 `execution:3:1`. It also links
  `artifact:1 → evidence:1 ← decision:2 → revision:1:1`. Worker call 2,
  `submit_work_result`, links to the artifact. The graph call saved its node IDs
  as the history reference.
- `make check` stopped at the existing Ruff SIM115 finding in
  `workers/worker_runtime.py`. Ruff format also flags that file. Changed Python
  files pass Ruff lint and format. The script exits nonzero for that repository
  result after running all test commands.
- Not run: `make test-live` and Nomad acceptance. The graph reads saved records
  only and contacts neither the scheduler nor a signed-in operator.

<details>
<summary>Offline capture</summary>

````text
Slice 31 acceptance. Candidate base: ddaadc3c2bf34838b9555ed34d0357cf3e65a45b
 M CATALOG.md
 M TERMINOLOGY.md
 M docs/http-api.md
 M docs/operator.md
 M docs/phase5/SLICE31_TODO.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/app.py
 M packages/harness_api/src/harness_api/controllers/goals.py
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/goals.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/src/harness_api/views/goals.py
 M packages/harness_mcp/src/harness_mcp/server.py
?? docs/phase5/SLICE31_EVIDENCE.sh
?? packages/harness_api/src/harness_api/models/graph.py
?? packages/harness_api/tests/test_goal_graph.py
?? packages/harness_mcp/tests/test_goal_graph_mcp.py
?? packages/harness_operator/tests/test_slice31.py
+ make check
uv run --locked ruff check .
SIM115 Use a context manager for opening files
  --> workers/worker_runtime.py:76:11
   |
74 |     # TODO(temporary): remove this hardcoded run.log copy once we have enough run data.
75 |     # shortcut: fixed /workspace path, stdout and stderr interleaved, no size cap.
76 |     log = open("/workspace/run.log", "ab", buffering=0)
   |           ^^^^
77 |     with log, subprocess.Popen(
78 |         argv, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE
   |

Found 1 error.
make: *** [Makefile:25: check] Error 1
+ status=2
+ make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 684 items / 26 deselected / 658 selected

packages/harness_api/tests/test_accounts.py ........                     [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  1%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_artifact_review.py ....                  [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  6%]
..................................                                       [ 12%]
packages/harness_api/tests/test_delegated_completion.py ........         [ 13%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 15%]
.........                                                                [ 16%]
packages/harness_api/tests/test_goal_graph.py .........                  [ 18%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 19%]
packages/harness_api/tests/test_goals.py ............................    [ 24%]
packages/harness_api/tests/test_http.py ..........                       [ 25%]
packages/harness_api/tests/test_launch.py .............................. [ 30%]
...........................                                              [ 34%]
packages/harness_api/tests/test_nomad.py ............................... [ 39%]
...................                                                      [ 41%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 45%]
...................                                                      [ 48%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 48%]
packages/harness_api/tests/test_registered_sessions.py ....              [ 49%]
packages/harness_api/tests/test_run_activity.py .....                    [ 50%]
packages/harness_api/tests/test_skill_source.py ..                       [ 50%]
packages/harness_api/tests/test_skills.py .....                          [ 51%]
packages/harness_api/tests/test_work.py ................................ [ 55%]
..                                                                       [ 56%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 59%]
..............................................                           [ 66%]
packages/harness_api/tests/test_work_review.py ......................    [ 69%]
packages/harness_api/tests/test_worker_options.py .............          [ 71%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 72%]
packages/harness_mcp/tests/test_goal_graph_mcp.py .                      [ 72%]
packages/harness_mcp/tests/test_list_goals.py ................           [ 75%]
packages/harness_mcp/tests/test_named_stdio.py ............              [ 77%]
packages/harness_mcp/tests/test_worker.py .......                        [ 78%]
packages/harness_operator/tests/test_ask.py .......                      [ 79%]
packages/harness_operator/tests/test_call.py ..............              [ 81%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 81%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 84%]
...........................                                              [ 88%]
packages/harness_operator/tests/test_launch_handoff.py ....              [ 88%]
packages/harness_operator/tests/test_prepare_handoff.py ................ [ 91%]
............                                                             [ 93%]
packages/harness_operator/tests/test_setup.py ........................   [ 96%]
packages/harness_operator/tests/test_slice30.py .....                    [ 97%]
packages/harness_operator/tests/test_slice31.py .                        [ 97%]
packages/harness_operator/tests/test_work_handoff.py .                   [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py .............  [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 658 passed, 26 deselected in 299.36s (0:04:59) ================
+ uv run --locked --all-packages pytest -s -q -m 'not live and not nomad' packages/harness_api/tests/test_goal_graph.py packages/harness_mcp/tests/test_goal_graph_mcp.py packages/harness_operator/tests/test_slice31.py
.........Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'get_goal_graph' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
.Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
{
 "nodes": [
  "grant:worker:1",
  "operator:1",
  "skill:chess-rules:1",
  "skill:go-testing:1",
  "skill:goal-planning:3",
  "skill:worker-handoff:1",
  "run:1",
  "call:1:1",
  "call:1:2",
  "call:1:3",
  "call:1:4",
  "goal:1",
  "revision:1:1",
  "call:1:5",
  "call:1:6",
  "call:1:7",
  "work_item:1",
  "attempt:worker-attempt",
  "worker_call:worker-attempt:1",
  "worker_call:worker-attempt:2",
  "artifact:1",
  "run:3",
  "call:3:1",
  "execution:3:1",
  "run:4",
  "call:4:1",
  "run:5",
  "call:5:1",
  "evidence:1",
  "run:6",
  "call:6:1",
  "decision:2"
 ],
 "edges": [
  "artifact:1 -reviewed_in-> evidence:1",
  "attempt:worker-attempt -produced-> artifact:1",
  "attempt:worker-attempt -observed_as-> execution:3:1",
  "attempt:worker-attempt -worker_called-> worker_call:worker-attempt:1",
  "attempt:worker-attempt -worker_called-> worker_call:worker-attempt:2",
  "call:1:1 -next-> call:1:2",
  "call:1:1 -returned_skill-> skill:chess-rules:1",
  "call:1:1 -returned_skill-> skill:go-testing:1",
  "call:1:1 -returned_skill-> skill:goal-planning:3",
  "call:1:1 -returned_skill-> skill:worker-handoff:1",
  "call:1:2 -next-> call:1:3",
  "call:1:2 -returned_skill-> skill:goal-planning:3",
  "call:1:3 -next-> call:1:4",
  "call:1:4 -next-> call:1:5",
  "call:1:4 -concerns-> goal:1",
  "call:1:4 -committed-> revision:1:1",
  "call:1:5 -next-> call:1:6",
  "call:1:5 -concerns-> goal:1",
  "call:1:6 -next-> call:1:7",
  "call:1:7 -concerns-> goal:1",
  "call:1:7 -committed-> work_item:1",
  "call:3:1 -read-> attempt:worker-attempt",
  "call:3:1 -committed-> execution:3:1",
  "call:3:1 -concerns-> goal:1",
  "call:4:1 -read-> artifact:1",
  "call:4:1 -concerns-> goal:1",
  "call:5:1 -read-> artifact:1",
  "call:5:1 -committed-> evidence:1",
  "call:5:1 -concerns-> goal:1",
  "call:6:1 -committed-> decision:2",
  "call:6:1 -concerns-> goal:1",
  "decision:2 -cites-> evidence:1",
  "decision:2 -completes-> revision:1:1",
  "goal:1 -has_revision-> revision:1:1",
  "grant:worker:1 -authorized-> artifact:1",
  "operator:1 -made-> run:1",
  "operator:1 -made-> run:3",
  "operator:1 -made-> run:4",
  "operator:1 -made-> run:5",
  "operator:1 -made-> run:6",
  "revision:1:1 -has_evidence-> evidence:1",
  "revision:1:1 -delegated_as-> work_item:1",
  "run:1 -contains-> call:1:1",
  "run:1 -contains-> call:1:2",
  "run:1 -contains-> call:1:3",
  "run:1 -contains-> call:1:4",
  "run:1 -contains-> call:1:5",
  "run:1 -contains-> call:1:6",
  "run:1 -contains-> call:1:7",
  "run:3 -contains-> call:3:1",
  "run:4 -contains-> call:4:1",
  "run:5 -contains-> call:5:1",
  "run:6 -contains-> call:6:1",
  "work_item:1 -attempted_by-> attempt:worker-attempt",
  "worker_call:worker-attempt:1 -next-> worker_call:worker-attempt:2",
  "worker_call:worker-attempt:2 -submitted-> artifact:1"
 ]
}
.
11 passed in 8.59s
+ exit 2
````

</details>
