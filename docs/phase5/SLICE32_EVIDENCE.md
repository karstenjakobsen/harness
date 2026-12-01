# Slice 32 acceptance evidence

Tested the Slice 32 working tree based on `eeeff719124c62ec2e95a3198ae99a77f4a2a27b`
on 1 December 2026, with [SLICE32_EVIDENCE.sh](SLICE32_EVIDENCE.sh).

- `make test` passed all 562 offline tests.
- The focused run passed 22 tests, including the new
  [test_slice32.py](../../packages/harness_mcp/tests/test_slice32.py). Through the
  worker MCP server it reads an assigned skill, is denied an uncataloged skill,
  submits a file, is denied a second path and sends an invalid request. Through
  named operator stdio sessions it then checks `list_worker_calls`, the saved
  `get_run` work read and `get_goal_graph`:
  - the returned `read_skill` worker call has `returned_skills` and a
    `returned_skill` edge to `skill:handoff:1`, and the denied one has neither;
  - the denials carry `skill_not_in_catalog` and `path_already_submitted` in
    all three projections;
  - the invalid request, which has no code, has `reason: null` (unknown).
- The test fails on the base revision's `harness_api` sources.
- `make check` stopped at the existing Ruff SIM115 finding in
  `workers/worker_runtime.py`, recorded in Slice 31. Changed Python files pass
  Ruff lint and format. The script exits nonzero for that repository result
  after running all test commands.
- Not run: `make test-live` and Nomad acceptance. The change touches saved
  audit records only.

<details>
<summary>Offline capture (MCP "Processing request" log lines removed)</summary>

```text
Slice 32 acceptance. Candidate base: eeeff719124c62ec2e95a3198ae99a77f4a2a27b
 M docs/phase5/SLICE32_TODO.md
 M packages/harness_api/src/harness_api/models/graph.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_mcp/tests/test_slice30.py
?? docs/phase5/SLICE32_EVIDENCE.sh
?? packages/harness_mcp/tests/test_slice32.py
+ make check
make[1]: Entering directory '/home/jakokar/projects/github/karstenjakobsen/harness'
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
make[1]: *** [Makefile:25: check] Error 1
make[1]: Leaving directory '/home/jakokar/projects/github/karstenjakobsen/harness'
+ status=2
+ make test
make[1]: Entering directory '/home/jakokar/projects/github/karstenjakobsen/harness'
uv run --locked --all-packages pytest -m "not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.2, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/jakokar/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests
plugins: anyio-4.16.0
collected 572 items / 10 deselected / 562 selected
packages/harness_api/tests/test_accounts.py ........                     [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_artifact_review.py ....                  [  4%]
packages/harness_api/tests/test_attempt_execution.py ................... [  8%]
..................................                                       [ 14%]
packages/harness_api/tests/test_delegated_completion.py ........         [ 15%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 18%]
.........                                                                [ 19%]
packages/harness_api/tests/test_goal_graph.py .........                  [ 21%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 23%]
packages/harness_api/tests/test_goals.py ............................    [ 28%]
packages/harness_api/tests/test_http.py ..........                       [ 30%]
packages/harness_api/tests/test_launch.py .............................. [ 35%]
...........................                                              [ 40%]
packages/harness_api/tests/test_nomad.py ............................... [ 45%]
...................                                                      [ 49%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 53%]
...................                                                      [ 56%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 56%]
packages/harness_api/tests/test_registered_sessions.py ....              [ 57%]
packages/harness_api/tests/test_run_activity.py .....                    [ 58%]
packages/harness_api/tests/test_skill_source.py ..                       [ 58%]
packages/harness_api/tests/test_skills.py .....                          [ 59%]
packages/harness_api/tests/test_work.py ................................ [ 65%]
..                                                                       [ 65%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 69%]
..............................................                           [ 77%]
packages/harness_api/tests/test_work_handoff.py .                        [ 77%]
packages/harness_api/tests/test_work_review.py ......................    [ 81%]
packages/harness_api/tests/test_worker_entrypoint.py .............       [ 84%]
packages/harness_api/tests/test_worker_options.py .............          [ 86%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 87%]
packages/harness_mcp/tests/test_goal_graph_mcp.py .                      [ 87%]
packages/harness_mcp/tests/test_launch_handoff.py ....                   [ 88%]
packages/harness_mcp/tests/test_list_goals.py ................           [ 91%]
packages/harness_mcp/tests/test_named_stdio.py ............              [ 93%]
packages/harness_mcp/tests/test_prepare_handoff.py ..................... [ 97%]
.                                                                        [ 97%]
packages/harness_mcp/tests/test_slice30.py .....                         [ 98%]
packages/harness_mcp/tests/test_slice31.py .                             [ 98%]
packages/harness_mcp/tests/test_slice32.py .                             [ 98%]
packages/harness_mcp/tests/test_worker.py .......                        [ 99%]
packages/harness_mcp/tests/test_worker_review.py .                       [100%]
================ 562 passed, 10 deselected in 307.66s (0:05:07) ================
make[1]: Leaving directory '/home/jakokar/projects/github/karstenjakobsen/harness'
+ uv run --locked --all-packages pytest -s -q -m 'not live and not nomad' packages/harness_mcp/tests/test_slice32.py packages/harness_mcp/tests/test_slice30.py packages/harness_mcp/tests/test_worker.py packages/harness_api/tests/test_goal_graph.py
.Processing request of type CallToolRequest
{"same_run": true, "review": {"evidence_id": 1, "goal_id": 1, "revision": 1, "source": "artifact_review", "evidence": "The five required cities appear in order.", "reported_date": null, "occurred_at": "2026-12-01 10:56:33.430966", "recorded_at": "2026-12-01 10:56:33.430966", "submitted_by": null, "observed_by": null, "requested_by": null, "artifact_review": {"artifact_id": 1, "sha256": "9437f83af86c3ef8a1b091b44cc915bc38e8fac637a345b4c7c6ac7dc552967d", "attempt_id": "delivered", "worker_grant_id": 1, "reviewer_operator_id": 1, "content_read": {"run_id": 2, "sequence": 1}}}, "decision": {"event_id": 2, "goal_id": 1, "revision": 1, "recorded_at": "2026-12-01 10:56:36.065241", "evidence_ids": [1], "completion_grant_id": null, "recorded_by_operator_id": 1, "rationale": "The file satisfies all five requirements."}}
.Processing request of type CallToolRequest
{"same_run": false, "review": {"evidence_id": 1, "goal_id": 1, "revision": 1, "source": "artifact_review", "evidence": "The five required cities appear in order.", "reported_date": null, "occurred_at": "2026-12-01 10:56:43.841257", "recorded_at": "2026-12-01 10:56:43.841257", "submitted_by": null, "observed_by": null, "requested_by": null, "artifact_review": {"artifact_id": 1, "sha256": "9437f83af86c3ef8a1b091b44cc915bc38e8fac637a345b4c7c6ac7dc552967d", "attempt_id": "delivered", "worker_grant_id": 1, "reviewer_operator_id": 1, "content_read": {"run_id": 2, "sequence": 1}}}, "decision": {"event_id": 2, "goal_id": 1, "revision": 1, "recorded_at": "2026-12-01 10:56:46.676630", "evidence_ids": [1], "completion_grant_id": null, "recorded_by_operator_id": 1, "rationale": "The file satisfies all five requirements."}}
.Processing request of type ListToolsRequest
Tool 'record_artifact_review' not listed, no validation will be performed
Tool 'record_artifact_review' not listed, no validation will be performed
.Processing request of type CallToolRequest
.Processing request of type CallToolRequest
{"past_exit": {"attempt_id": "worker-attempt", "observed_at": "2026-12-01 10:56:55.477052", "launch": null, "inspection": {"attempt_id": "worker-attempt", "binding": {"attempt_id": "worker-attempt", "nomad_address": "http://127.0.0.1:39133", "job_id": "worker.named-01", "bound_at": "2026-12-01 10:56:54.851135"}, "availability": "observed", "status": {"state": "succeeded", "job_id": "worker.named-01", "allocation_id": "original", "exit_code": 0, "replacement_allocation_ids": []}, "error": null}}, "after_cleanup": {"attempt_id": "worker-attempt", "observed_at": "2026-12-01 10:56:56.344151", "launch": null, "inspection": {"attempt_id": "worker-attempt", "binding": {"attempt_id": "worker-attempt", "nomad_address": "http://127.0.0.1:39133", "job_id": "worker.named-01", "bound_at": "2026-12-01 10:56:54.851135"}, "availability": "missing", "status": null, "error": "Nomad returned HTTP 404 while inspecting the bound execution."}}, "worker_history": {"attempt_id": "worker-attempt", "calls": [{"tool": "get_work_brief", "outcome": "returned", "started_at": "2026-12-01 10:56:54.806149", "finished_at": "2026-12-01 10:56:54.808918", "artifact_id": null, "reason": null, "returned_skills": null}, {"tool": "submit_work_result", "outcome": "failed", "started_at": "2026-12-01 10:56:54.829389", "finished_at": "2026-12-01 10:56:54.830696", "artifact_id": null, "reason": null, "returned_skills": null}]}}
.................
22 passed, 1 deselected in 39.29s
+ exit 2
```

</details>
