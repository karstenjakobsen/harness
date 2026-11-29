# Slice 21 dispatch-error evidence

Follow-up to the review of `301a102`. Command:

```sh
docs/phase4/SLICE21_ERRORS_EVIDENCE.sh
```

Exit status: **0**. The capture records the base revision, tested candidate diff
and new-file hashes. Tested code matches those hashes; this capture and the
handoff note were written afterward. Earlier evidence scripts and captures are
unchanged.

The fix preserves admission and distinguishes caller-visible errors from the
original saved launch fact:

- `WorkloadConflictError` becomes public `LaunchConflictError`, a subtype of
  `WorkConflictError`, with the backend's explicit conflicting-metadata message.
  MCP returns an error and records a **failed** dispatch call. Pre-admission
  conflicts keep their existing denial behavior.
- Only typed `StartOutcomeUnknown` returns a normal `unknown` submission result;
  definite registration rejection still returns `rejected`.
- Unexpected `RuntimeError`, `ValueError`, `KeyError`, `TypeError`, `AttributeError`,
  `OSError` and `HTTPException` from dispatch propagate. Tests record failed calls
  with the original admission/link intact, and verify replay never registers.
- Raised failures leave the original admission unfinalized/unknown. That saved
  fact does not replace the explicit error delivered to the operator. No new
  outcome value, schema, retry, provisioning or judgment rule was added.

Regression verification before the implementation change:

```text
uv run --locked --all-packages pytest -q packages/harness_api/tests/test_launch.py -k 'unexpected_dispatch_error or foreign_job_conflict'
7 failed, 1 passed, 42 deselected in 4.57s

uv run --locked --all-packages pytest -q packages/harness_api/tests/test_launch.py packages/harness_operator/tests/test_launch_handoff.py -k returns_conflict
1 failed, 53 deselected in 2.72s
```

The retained-job case uses the existing HTTP fixture: one setup registration
creates the foreign job, one create-only dispatch attempt conflicts, and every
subsequent invocation performs **zero additional registrations**. The foreign
job remains unchanged. After its collection, a fresh-process replay still finds
the same admission and originating call and makes no registration. The shipped
stdio case verifies the operator receives the conflict, the first call stays
failed in history, later retrieval calls return their observations, and the goal
remains open. Existing lost-reply cases continue to prove genuine submission
uncertainty returns `unknown` without redispatch.

Final checks: `make check`, production `ty`, **492 offline tests** and **54 focused
model/stdio tests** passed with Python warnings treated as errors. Signed-in
`make test-live` was not run under the retained zero-AI constraint. Real Nomad
acceptance was not rerun for this error-only fix; the accepted placement evidence
at `301a102` remains unchanged. This run accessed no real cluster resources.

```text
Slice 21 dispatch errors: offline fixtures and shipped stdio, zero AI sessions
301a102f23f1dbb92b41528e993626c853dcc6bc
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/tests/test_launch.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_operator/tests/test_launch_handoff.py
?? docs/phase4/SLICE21_ERRORS_EVIDENCE.sh
?? docs/phase4/SLICE22.md
Tested tracked diff SHA256: 9f983e39c3042ed6682392a54fe81cbff40303eb87335ea1eb781be050b574bc
Candidate 17ca41042ab7b08bd953345c82b749e11870d4a83fa4853568e6f63aabb00b8f docs/phase4/SLICE21_ERRORS_EVIDENCE.sh
Candidate 722e609d93f3eb7d1d14a15a792a254e3c82fd49a66880407e435f8e15192d76 docs/phase4/SLICE22.md
Candidate 2c9b4af0e916e638f4534da227a3fa111d4e33e773a0b3466d85255011f33bc6 docs/worker-handoff.md
Candidate 472ec787f64e96b0f0a1b0c45867bbed17fba8417bc4e77b910405a408d8059b packages/harness_api/src/harness_api/__init__.py
Candidate 1b98352696cd47005ed80c10a76d2a43f28b4dfdefcdbb97952085646c3741f4 packages/harness_api/src/harness_api/models/work.py
Candidate aa04f0f999a626f3085f9037715fe1a79f5cbbb3bf30cf4f0ac76ec7a92077bb packages/harness_api/tests/test_launch.py
Candidate 74c628e0add57dae2032c47a220f73f0f9dc10be1047c81c13071a2d9449cc8c packages/harness_mcp/src/harness_mcp/server.py
Candidate 681aa87b200f3487a18eac14977d3346367fe0b861040202efb6cec5c139fd96 packages/harness_operator/tests/test_launch_handoff.py
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
170 files already formatted
Exit status: 0
Command: env PYTHONWARNINGS=error make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 509 items / 17 deselected / 492 selected

packages/harness_api/tests/test_accounts.py .....                        [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  7%]
..................................                                       [ 14%]
packages/harness_api/tests/test_delegated_completion.py ......           [ 15%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 18%]
....                                                                     [ 19%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 21%]
packages/harness_api/tests/test_goals.py ............................    [ 27%]
packages/harness_api/tests/test_http.py ..........                       [ 29%]
packages/harness_api/tests/test_launch.py .............................. [ 35%]
....................                                                     [ 39%]
packages/harness_api/tests/test_nomad.py ............................... [ 46%]
...................                                                      [ 50%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 54%]
...................                                                      [ 58%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 58%]
packages/harness_api/tests/test_run_activity.py .....                    [ 59%]
packages/harness_api/tests/test_skill_source.py ..                       [ 60%]
packages/harness_api/tests/test_skills.py .....                          [ 61%]
packages/harness_api/tests/test_work.py ................................ [ 67%]
                                                                         [ 67%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 72%]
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
packages/harness_operator/tests/test_launch_handoff.py ....              [ 95%]
packages/harness_operator/tests/test_register.py ...                     [ 96%]
packages/harness_operator/tests/test_work_cli.py ....                    [ 97%]
packages/harness_operator/tests/test_work_handoff.py ..                  [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [100%]

================ 492 passed, 17 deselected in 105.17s (0:01:45) ================
Exit status: 0
Command: uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
All checks passed!
Exit status: 0
Command: uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_launch.py packages/harness_operator/tests/test_launch_handoff.py
......................................................                   [100%]
54 passed in 38.25s
Exit status: 0
Signed-in make test-live: NOT RUN; retained zero-AI constraint.
Real Nomad acceptance: not rerun for this error-only fix; accepted at 301a102. No cluster resources accessed.
PASS: explicit conflict and failed programming-error calls; normal unknown only for typed submission uncertainty; durable admission prevents redispatch.

```
