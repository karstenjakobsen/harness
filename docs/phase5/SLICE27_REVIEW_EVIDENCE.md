# Slice 27 credential review evidence

Before the fix, both installed CLI regressions failed because launch succeeded
with a revoked or replaced grant. After the fix, both deny launch and
preparation replay with zero scheduler requests. An already-admitted launch
can still be inspected after worker credential revocation.

The tested package and worker-guide diff has SHA-256 `886608da4b1b190199b530a1c7fdb28b43da786f6cb0f31fa66d3c3cedeb182a`.

```text
Command: git rev-parse HEAD
3c37f24c6924d370782be1638aeeccf57abee3a6
Exit status: 0
Command: git diff --check
Exit status: 0
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
193 files already formatted
Exit status: 0
Command: uv run --locked --all-packages pytest -q -W error -m not live and not nomad packages/harness_api/tests/test_launch.py packages/harness_operator/tests/test_prepare_handoff.py packages/harness_operator/tests/test_launch_handoff.py
..................................................................       [100%]
66 passed, 1 deselected in 72.18s (0:01:12)
Exit status: 0
Command: make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 594 items / 21 deselected / 573 selected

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
...........................                                              [ 37%]
packages/harness_api/tests/test_nomad.py ............................... [ 42%]
...................                                                      [ 45%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 50%]
...................                                                      [ 53%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 53%]
packages/harness_api/tests/test_registered_sessions.py ....              [ 54%]
packages/harness_api/tests/test_run_activity.py .....                    [ 55%]
packages/harness_api/tests/test_skill_source.py ..                       [ 55%]
packages/harness_api/tests/test_skills.py .....                          [ 56%]
packages/harness_api/tests/test_work.py ................................ [ 61%]
..                                                                       [ 62%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 65%]
..............................................                           [ 73%]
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
packages/harness_operator/tests/test_launch_handoff.py ....              [ 96%]
packages/harness_operator/tests/test_prepare_handoff.py .....            [ 97%]
packages/harness_operator/tests/test_work_handoff.py .                   [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 573 passed, 21 deselected in 183.39s (0:03:03) ================
Exit status: 0
```

## Signed-in acceptance

The fixture recorded one accepted job for the attempt returned by preparation.

```text
Command: make test-live
Signed-in request: Launch the work we just delegated for goal 1.
Goal 1 · **Write hello.py** · Draft. The scheduler confirmed the launch of work item 1 at 06:18:17 on November 30.

Attempt `harness-afaf363d0896410f9aa0bab7b7e65ee3` was prepared with the Codex worker, `gpt-6.2-sol`, and low effort. Execution and file submission are unverified.
Fixture confirmed one scheduler submission.
.

================ 11 passed, 583 deselected in 285.51s (0:04:45) ================
Exit status: 0
```
