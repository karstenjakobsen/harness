# Slice 26 review evidence — 2026-11-29

Both added regressions failed before the fix: raw JSON strings committed a work
item through the shipped stdio server and installed `operator call`. The MCP
boundary now rejects non-object `workspace_input` before FastMCP's JSON decoding.
Both paths verify a denied audit call without committed/retrieved item links,
zero work items after denial, and a fresh commit from the corrected object using
the same retry key. The catalog now states the brief/attempt preparation boundary
and includes scoped delegation in the MCP inventory.

## Cold verification

Complete output from `SLICE26_REVIEW_EVIDENCE.sh`, exit status **0**:

```text
Slice 26 review: reject raw non-object workspace input before FastMCP decoding; retain the retry key for a corrected request.
Command: git rev-parse HEAD
f7ec8999ae4526c37b5f1417909714f7fb70ef7b
Exit status: 0
Command: git status --short
 M CATALOG.md
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_mcp/tests/test_named_stdio.py
 M packages/harness_operator/tests/test_call.py
?? docs/phase4/SLICE26_REVIEW_EVIDENCE.md
?? docs/phase4/SLICE26_REVIEW_EVIDENCE.sh
Exit status: 0
Command: sha256sum CATALOG.md packages/harness_mcp/src/harness_mcp/server.py packages/harness_mcp/tests/test_named_stdio.py packages/harness_operator/tests/test_call.py docs/phase4/SLICE26_REVIEW_EVIDENCE.sh
c7e2de44268a5ae659aeccc8094336a3c07559deae7ea069bed90bc2889751b0  CATALOG.md
5fe45a002621c652b2a3ef8ea4dc1669fa4ffc2a7fb08d4bc0e996744569a851  packages/harness_mcp/src/harness_mcp/server.py
c54cf1bc6adb7064086ed9dbcd60b677e103636e010dfb0dfc879bef7de1bab8  packages/harness_mcp/tests/test_named_stdio.py
884e06e37e08eca8cc7e7d6369e409f9f57eeee3520c6d7ae402e14e5058aadb  packages/harness_operator/tests/test_call.py
338bb5f868c03a0e86b7c78fdffc739612eb6dfa0003e6fe25936600ad5cbcb9  docs/phase4/SLICE26_REVIEW_EVIDENCE.sh
Exit status: 0
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
188 files already formatted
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

================ 567 passed, 20 deselected in 148.05s (0:02:28) ================
Exit status: 0
Command: uv run --locked --all-packages pytest -q -s -W error packages/harness_mcp/tests/test_named_stdio.py packages/harness_operator/tests/test_call.py -k delegation_advisory or delegate_and_second
Processing request of type ListToolsRequest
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
Processing request of type CallToolRequest
Processing request of type CallToolRequest
Processing request of type ListToolsRequest
.Cold delegation: planner=1 committed item=1 at {'run_id': 4, 'sequence': 1}; reviewer=2 recovered brief and commit using only goal lookup; fresh-process replay retrieved one item; zero attempts, grants, AI sessions and scheduler calls.
.
2 passed, 22 deselected in 8.63s
Exit status: 0
Command: git diff --check
Exit status: 0
PASS Slice 26 review cold checks. Signed-in make test-live is reported separately; no real worker/Nomad or Kiro UI run.
```

## Separate signed-in verification

`make test-live` returned nonzero. Its terminal summary was:

```text
1 failed, 9 passed, 577 deselected in 283.35s (0:04:43)
```

The existing `test_operator_creates_and_revises_draft_with_http_attribution`
failed because its creation reply omitted revision 1. The saved goal and audit
assertions had passed. The reply was:

> Join my library — saved as draft goal #1. Success means the library confirms your membership is active.
>
> Next step is to check your library’s sign-up requirements.

The actual live delegation check passed in that same run:

```text
Live named delegation: item=1, call={'run_id': 2, 'sequence': 2}; zero attempts.
Saved assignment **ID 1** for goal 1 (draft, revision 1) with empty workspace input. The brief asks the worker to create `report.txt` with Copenhagen on the first line and Aarhus on the second.
```

The existing attribution check was then rerun unchanged, exit status **0**:

```sh
uv run --locked --all-packages pytest -q -s -m 'live and not nomad' packages/harness_operator/tests/test_goal_plan_live.py::test_operator_creates_and_revises_draft_with_http_attribution
```

```text
1 passed in 26.10s
```

All ten applicable signed-in checks passed across the full run and unchanged
rerun. No matcher, prompt, or unrelated production code was changed to obtain
that result; this existing check remains sensitive to the reply mentioning its
revision explicitly.

No real worker/Nomad or Kiro UI checks ran. The developer cluster and original
Slice 26 evidence script/capture were left unchanged.
