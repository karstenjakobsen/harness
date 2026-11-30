# Slice 26 evidence — 2026-11-29

The following is the complete cold evidence-script output. Candidate hashes
exclude this capture and the progress checklist. Local HTTP fixtures stand in
for the scheduler; no real cluster was started, stopped or changed.

## Cold acceptance

```text
Slice 26 cold acceptance: immutable MCP delegation and goal-based handoff; zero AI sessions and real Nomad jobs.
Command: git rev-parse HEAD
ba57d150cab9450b4552b97aff9a550a6783d26d
Exit status: 0
Command: git status --short
 M CATALOG.md
 M TERMINOLOGY.md
 M docs/http-api.md
 M docs/operator.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/tests/test_work_delegation.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_mcp/tests/test_named_stdio.py
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/tests/test_ask.py
 M packages/harness_operator/tests/test_call.py
 M packages/harness_operator/tests/test_planning_live.py
?? docs/phase4/SLICE26_EVIDENCE.md
?? docs/phase4/SLICE26_EVIDENCE.sh
?? docs/phase4/SLICE26_TODO.md
Exit status: 0
Tested tracked diff SHA256 (excluding capture and progress checklist): 2e082b4573049ffaa372f7402b7bb447ca295a8f9307151195aef858b83ff5d5
Candidate ed38ed55e4a2c2461ce5796b468355aa4361e302ebbc32ac95e3751e7640ebee CATALOG.md
Candidate aeacf31098f475687c9773a86f5b475741155c7a7bc9d562114cc2641efe58bc TERMINOLOGY.md
Candidate e2bc7862fd8e7704b2aed189aac7807bd85fe3e44ab9916b72e484ff0bc5dbcc docs/http-api.md
Candidate 75827d3a49adf6a0c8e34d7d21231d3f10a74b4a7ee2b7f6372a69c0692c6a2b docs/operator.md
Candidate 5c5d5993ead071ef427711b18af55f5d290f19fc165e3ca7ee98ff0350d3b7c9 docs/phase4/SLICE26_EVIDENCE.sh
Candidate 05c83ae9ab0e55a8b4497cbcde098f67dff35658bb428bde95eee6ef991e6264 docs/worker-handoff.md
Candidate 212e5f4295812978b53a7135fdb92e655aa17291ef82655b11877efd6a381973 packages/harness_api/src/harness_api/models/activity.py
Candidate 70217ad24c320cecb47e84b9b66b7ec78040a43c75de0f81c860727c8e6a828f packages/harness_api/src/harness_api/models/work.py
Candidate 431588828fc3050679b93a79616cfd50de2671a466d7dc1991635640cca4bea8 packages/harness_api/src/harness_api/schema.sql
Candidate 7b2c2503b8001ab26c672e044a7ac4ddb143020a27a04bd5caf5d8b06f0fcd7e packages/harness_api/tests/test_work_delegation.py
Candidate 7af5fa25993b598183ddebc6ebaa2cec5f9a83af777bf0a83e7828a579f56dd4 packages/harness_mcp/src/harness_mcp/server.py
Candidate e4dd1c309ee3fbd796d55b3c64fd086ed9f8a3b3371adbdf021f007fd5fbf0b4 packages/harness_mcp/tests/test_named_stdio.py
Candidate b2968ff1fab80b16f0e62c4b353a93c65ff3cf6ebd461ef176040151bdf439fe packages/harness_operator/src/harness_operator/codex.py
Candidate 5e0769c389d2c16da87cac02a4fa9105d31b1200ec9e08a6869aea925c545a06 packages/harness_operator/tests/test_ask.py
Candidate ac86d9f7e3cc60dd8992c1fb137bc18b5b9fbcf8323f92cb1288f533d6f25bbe packages/harness_operator/tests/test_call.py
Candidate c0f32a4a96676fdf99e9d31f64c69dbab80eeea69b7c5831bb150e69b2d74e71 packages/harness_operator/tests/test_planning_live.py
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
187 files already formatted
Exit status: 0
Command: make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 587 items / 20 deselected / 567 selected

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
...................                                                      [ 46%]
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
packages/harness_api/tests/test_work_review.py .....................     [ 78%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 79%]
packages/harness_mcp/tests/test_list_goals.py ................           [ 82%]
packages/harness_mcp/tests/test_named_stdio.py ..........                [ 83%]
packages/harness_mcp/tests/test_worker.py .......                        [ 85%]
packages/harness_operator/tests/test_ask.py .......                      [ 86%]
packages/harness_operator/tests/test_call.py ..............              [ 88%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 89%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 92%]
...........................                                              [ 97%]
packages/harness_operator/tests/test_launch_handoff.py ....              [ 97%]
packages/harness_operator/tests/test_work_handoff.py .                   [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 567 passed, 20 deselected in 149.95s (0:02:29) ================
Exit status: 0
== Delegation model, recorded stdio, separate CLI processes and ask approval; warnings are errors ==
Command: uv run --locked --all-packages pytest -q -s -W error packages/harness_api/tests/test_work_delegation.py packages/harness_api/tests/test_work_review.py packages/harness_mcp/tests/test_named_stdio.py packages/harness_operator/tests/test_call.py packages/harness_operator/tests/test_ask.py
........................................................................................Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'create_goal' not listed, no validation will be performed
Processing request of type CallToolRequest
Tool 'create_goal' not listed, no validation will be performed
Processing request of type CallToolRequest
Tool 'create_subgoal' not listed, no validation will be performed
Processing request of type ListToolsRequest
Cold first connection: operator=1, run=1; root=2, draft child=3, owner revision=2; 3 committed calls, 0 grants
Cold reconnect: same operator, distinct run=2, saved tree retrieved; clean disconnect finished only run 2
Cold revocation: discovery withdrawn; valid retry, new write and old session after same-name registration denied and audited; prior state intact
Cold new registration: fresh run=3 bound to replacement ID; old run retained original ID
.Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'create_goal' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'create_goal' not listed, no validation will be performed
Cold advisory: workspace-only and recorded advisory discovery/direct invocation denied; attached run lifecycle remains with caller
.....Processing request of type CallToolRequest
Processing request of type ListToolsRequest
.Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'delegate_work' not listed, no validation will be performed
Processing request of type CallToolRequest
Tool 'delegate_work' not listed, no validation will be performed
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Cold registered delegation: exact authority, out-of-scope denial where scoped, revocation, old-session regrant denial, fresh identity accepted; denied calls have zero item links.
.Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'delegate_work' not listed, no validation will be performed
Processing request of type CallToolRequest
Tool 'delegate_work' not listed, no validation will be performed
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
Cold scoped delegation: exact authority, out-of-scope denial where scoped, revocation, old-session regrant denial, fresh identity accepted; denied calls have zero item links.
.Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'delegate_work' not listed, no validation will be performed
Processing request of type ListToolsRequest
Processing request of type CallToolRequest
Tool 'delegate_work' not listed, no validation will be performed
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type CallToolRequest
.Processing request of type ListToolsRequest
Cold installed CLI: exactly register/ask/call; repeat registration ID=1; discovery parity; goal=1 created, read and replayed across processes; committing run=3; zero AI sessions/jobs.
.............Cold delegation: planner=1 committed item=1 at {'run_id': 3, 'sequence': 1}; reviewer=2 recovered brief and commit using only goal lookup; fresh-process replay retrieved one item; zero attempts, grants, AI sessions and scheduler calls.
......Processing request of type ListToolsRequest
Processing request of type CallToolRequest
.Processing request of type ListToolsRequest
Processing request of type CallToolRequest
.
119 passed in 45.41s
Exit status: 0
Command: git diff --check
Exit status: 0
PASS Slice 26 cold acceptance. Signed-in make test-live is reported separately. No worker/Nomad or Kiro UI run; no cluster resources created or changed.
```

## Separate signed-in verification

Command: `make test-live` — exit status **0**.

Terminal result:

```text
10 passed, 572 deselected in 278.80s (0:04:38)
```

The signed-in run included the new delegation check and all nine existing
operator checks. Its collection preceded five final cold-only parameterizations;
production files were unchanged afterward. The final cold candidate above
includes those additional cases.

New delegation check output:

```text
Live named delegation: item=1, call={'run_id': 2, 'sequence': 2}; zero attempts.
Saved assignment **ID 1** for goal 1 (draft, revision 1) with empty workspace input. The brief asks the worker to write `report.txt` with Copenhagen on the first line and Aarhus on the second.
```

The check verified the structured MCP result in the live trace against the saved
item, registration and submission revision, the committing call's returned
outcome, zero attempts and the goal's unchanged draft status.

## Initial failures and verification limits

Before implementation, the three new named-session model regressions failed on
the existing grant-only authorization check. The first expanded run then passed
91 focused cases and exposed two fixture expectations in the new named lifecycle
parameterizations: a deleted goal is missing rather than an inactive grant, and
unregistration must use the saved operator ID when no grant exists. Those test
expectations were corrected; the final 119-case run above passed.

An initial sandbox invocation could not write the existing uv cache. Subsequent
sandbox HTTP/stdio checks stalled and were interrupted. Final verification ran
outside the sandbox with access to the existing cache and local subprocesses.
No automatic approval rejection occurred.

No real worker/Nomad or Kiro UI acceptance was run. Cold checks started zero AI
sessions. The signed-in operator suite is reported separately above. Older
workspaces are not migrated; use a fresh workspace after the schema change.
Existing evidence scripts and captures were preserved unchanged.
