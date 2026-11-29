# Slice 24 evidence

Verified on 2026-11-29 against base revision
`b4c369e3a1fa8694517e394d91751f9619f43b15` and the working-tree changes identified
below. No acceptance cluster was started or stopped, and no worker was launched.

- `make check`: passed.
- `make test`: **547 passed, 19 deselected**.
- Shipped stdio cold acceptance: **8 passed**. CLI registration and owner goal;
  one named connection saved a root, draft child and owner-goal revision with
  zero grants; reconnect used a distinct run; clean disconnect finished its own
  run; unregistration withdrew discovery and denied writes/retries; re-registering
  the same name left the old connection denied. Advisory and invalid/mixed
  startup were checked too. Named completion retained original evidence and
  operator attribution with a null completion grant ID.
- Focused model checks: **36 passed**, including scoped-grant compatibility,
  standing retries across runs, owner/target/revision checks, rollback and reopening.
- Named launcher: **3 passed**; actual shipped MCP subprocess attached to exactly
  one CLI-owned run and exposed the same write set that the launcher approved.
- Standing launch against the local HTTP fixture: **6 passed**. Original actor,
  call and null grant ID survived replay; revoked, stale, foreign, mismatched and
  unprepared requests reached zero scheduler endpoints.
- Answer matcher regression: **24 passed**, including both observed valid
  phrasings and the existing incorrect-answer rejection cases.

Cold acceptance used **zero AI sessions and zero Nomad clusters**. The Kiro UI
was not launched; the programmatic consumer exercised its shipped stdio path.
The schema is incompatible with older snapshots: start in a fresh workspace.
New-schema databases were reopened with their saved state intact.

The first broad offline run used an empty temporary uv cache and failed only the
offline wheel dependency installation. The wheel case passed with the populated
cache; the final complete run below used that cache and passed.

## Captured cold run

Command: `env -u UV_CACHE_DIR docs/phase4/SLICE24_EVIDENCE.sh`

Exit status: **0**. The script records command statuses and candidate hashes.

```text
Slice 24 cold acceptance: zero AI sessions and zero Nomad clusters.
Command: git rev-parse HEAD
b4c369e3a1fa8694517e394d91751f9619f43b15
Exit status: 0
Command: git status --short
 M AGENTS.md
 M CATALOG.md
 M TERMINOLOGY.md
 M docs/http-api.md
 M docs/operator.md
 M docs/phase4/SLICE24_TODO.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/accounts.py
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/goals.py
 M packages/harness_api/src/harness_api/models/launch.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/tests/test_delegated_completion.py
 M packages/harness_api/tests/test_launch.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_mcp/src/harness_mcp/startup.py
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/src/harness_operator/commands/ask.py
 M packages/harness_operator/tests/test_ask.py
 M packages/harness_operator/tests/test_goal_plan_live.py
?? docs/phase4/SLICE24_EVIDENCE.md
?? docs/phase4/SLICE24_EVIDENCE.sh
?? packages/harness_api/tests/test_registered_sessions.py
?? packages/harness_mcp/tests/test_named_stdio.py
Exit status: 0
Tested tracked diff SHA256 (excluding capture and progress checklist): b215ee032ef450d902548a0593ba887baaf6cd0d3ab447b3be8caad6c73db54c
Candidate 8e7597b7b9861ceb1f098bd3ac08d98097159387b216fe93fb9d72edf19d7243 AGENTS.md
Candidate 80c4d5528c719cdb44220a6a31fd956025a336b3f8e84523993f3eb8504eba5b CATALOG.md
Candidate 3a2d635673cc337066199595be606b08d5bc5894954d0296b0eed8d62ac8b40f TERMINOLOGY.md
Candidate cf8ba70768176a8d3b8e0e198093fdb10ff87f2fce8b65849ec131c893ef3497 docs/http-api.md
Candidate 79d3f687a391047fef57ced37e2b0fa8393e7c3e4019b62a52115b795d5c2b5c docs/operator.md
Candidate 0c207d636acc3371511cf3fd09328b0de114c2d32a8b226146fee5b3894efbc1 docs/phase4/SLICE24_EVIDENCE.sh
Candidate 9e8161cc763a238adfab8720bc88769659592bea19547584bbe95b36e3e82b45 docs/worker-handoff.md
Candidate 3273e0d6acb1809f322cd0aa6a5c32986e5370df1ddce3d1943634cb4606e562 packages/harness_api/src/harness_api/__init__.py
Candidate 75b4b88b4d1ef346373008ab0df22f99bf179ba65699330d1a87c460b55765be packages/harness_api/src/harness_api/models/accounts.py
Candidate 868c83f8389aa79fddae03822d800ab9042e038bfb41e4c07d8a0b825a6c0a97 packages/harness_api/src/harness_api/models/activity.py
Candidate 90564c8f5854a398c5157424fee6d8d10c767bd752499c47c5e1454eac606d55 packages/harness_api/src/harness_api/models/goals.py
Candidate eadd407366be826468c3030c0eaac3d3f242357e9833d297bd9573b770e4aace packages/harness_api/src/harness_api/models/launch.py
Candidate 35e745f6c36525abfeca2f224d24fb05e79703c423410723cc9597d2078079b1 packages/harness_api/src/harness_api/models/work.py
Candidate 1add8724df8410acbc45cf67311827b8f76fc4b00bb3ec5bda90c708f65a1b3d packages/harness_api/src/harness_api/schema.sql
Candidate 45fe3f816c2d82f0b3bc8e54a2ecf3f911ccb5f91e358ac009de7e73b2bac9ea packages/harness_api/tests/test_delegated_completion.py
Candidate 306d8be7d7280f7d5352abd0d3b15bd3dcb6b7d5794671adfd5770f24e6ae1d2 packages/harness_api/tests/test_launch.py
Candidate a08f717563f470f458355d6c92c2cc895ff9944472eb624b90fe6e17ba98fd05 packages/harness_api/tests/test_registered_sessions.py
Candidate c360ccd112cb9f96a1a157f284d7afa89d30f3425c911b11d94bae4317d4730b packages/harness_mcp/src/harness_mcp/server.py
Candidate 70b4d2ff0ae37669617c230bb332fc12ed3165634f898980b46fac355be091ab packages/harness_mcp/src/harness_mcp/startup.py
Candidate f7ec647248ac0c5ad4665efe3653ed5b047bafbd91f0d20fc39ccb4124177dc6 packages/harness_mcp/tests/test_named_stdio.py
Candidate 15d985dea93ea53d1bd75db2ab8c6d6ef8be3b0bb762f9855db9e8f42c8a8e3c packages/harness_operator/src/harness_operator/codex.py
Candidate 324afef688c80be5035fb8412bce94f16c6c7381ed1b19975d1fd1f10deefbb9 packages/harness_operator/src/harness_operator/commands/ask.py
Candidate f5bd2f6dc3f9a5ea088d8072aae7a5747e5b036363f1c6edcbd98ef6b7242516 packages/harness_operator/tests/test_ask.py
Candidate f7796adedd7334a4043b8ef023f4283d8d89b8e454fe68d4b6b762313f08324e packages/harness_operator/tests/test_goal_plan_live.py
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
191 files already formatted
Exit status: 0
Command: make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.2, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/jakokar/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 566 items / 19 deselected / 547 selected

packages/harness_api/tests/test_accounts.py .....                        [  0%]
packages/harness_api/tests/test_accounts_http.py .....                   [  1%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  6%]
..................................                                       [ 13%]
packages/harness_api/tests/test_delegated_completion.py ........         [ 14%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 17%]
.........                                                                [ 19%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 21%]
packages/harness_api/tests/test_goals.py ............................    [ 26%]
packages/harness_api/tests/test_http.py ..........                       [ 27%]
packages/harness_api/tests/test_launch.py .............................. [ 33%]
..........................                                               [ 38%]
packages/harness_api/tests/test_nomad.py ............................... [ 43%]
...................                                                      [ 47%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 51%]
...................                                                      [ 55%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 55%]
packages/harness_api/tests/test_registered_sessions.py ....              [ 56%]
packages/harness_api/tests/test_run_activity.py .....                    [ 57%]
packages/harness_api/tests/test_skill_source.py ..                       [ 57%]
packages/harness_api/tests/test_skills.py .....                          [ 58%]
packages/harness_api/tests/test_work.py ................................ [ 64%]
                                                                         [ 64%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 68%]
...........................                                              [ 72%]
packages/harness_api/tests/test_work_review.py .....................     [ 76%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 77%]
packages/harness_mcp/tests/test_list_goals.py ................           [ 80%]
packages/harness_mcp/tests/test_named_stdio.py ........                  [ 82%]
packages/harness_mcp/tests/test_worker.py .......                        [ 83%]
packages/harness_operator/tests/test_accounts_cli.py ....                [ 84%]
packages/harness_operator/tests/test_ask.py ............                 [ 86%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 86%]
packages/harness_operator/tests/test_create_goal.py ....                 [ 87%]
packages/harness_operator/tests/test_goal_cli.py ....                    [ 88%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 91%]
......................                                                   [ 95%]
packages/harness_operator/tests/test_launch_handoff.py ....              [ 96%]
packages/harness_operator/tests/test_register.py ...                     [ 96%]
packages/harness_operator/tests/test_work_cli.py ....                    [ 97%]
packages/harness_operator/tests/test_work_handoff.py ..                  [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 547 passed, 19 deselected in 175.99s (0:02:55) ================
Exit status: 0
== Cold CLI/stdio proof: registration, reconnect, revocation, attribution and advisory boundary ==
Command: uv run --locked --all-packages pytest -q -s -W error packages/harness_mcp/tests/test_named_stdio.py
Processing request of type ListToolsRequest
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
......Processing request of type CallToolRequest
Processing request of type ListToolsRequest
.
8 passed in 14.15s
Exit status: 0
== Model authority, revision/retry rules, rollback and reopening ==
Command: uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_registered_sessions.py packages/harness_api/tests/test_delegated_definitions.py packages/harness_api/tests/test_delegated_completion.py
....................................                                     [100%]
36 passed in 5.59s
Exit status: 0
== Named launcher attachment and approvals; prepared launch/replay against local HTTP fixture ==
Command: uv run --locked --all-packages pytest -q -W error packages/harness_operator/tests/test_ask.py -k named
...                                                                      [100%]
3 passed, 9 deselected in 1.99s
Exit status: 0
Command: uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_launch.py -k registered
......                                                                   [100%]
6 passed, 50 deselected in 3.71s
Exit status: 0
== Live-answer matcher regression (offline, preserves rejection cases) ==
Command: uv run --locked --all-packages pytest -q -W error packages/harness_operator/tests/test_goal_plan_live.py -k day_pass_answer
........................                                                 [100%]
24 passed, 23 deselected in 0.30s
Exit status: 0
Command: git diff --check
Exit status: 0
PASS Slice 24 cold acceptance. Signed-in regressions are reported separately; no Nomad lifecycle or workload acceptance was run.
```

## Signed-in regression scope

These runs are separate from cold acceptance. The live Nomad worker case was
explicitly deselected; no Nomad cluster or workload was exercised.

```sh
UV_CACHE_DIR=/tmp/harness-uv-cache \
PYTEST_ADDOPTS='--deselect=packages/harness_operator/tests/test_worker_review_live.py::test_launched_worker_delivery_review' \
make test-live
```

Initial result: **8 passed, 1 failed, 549 deselected**; Make exit status **2**.
The failed discretion test had already verified that the operator read both weak
observations, issued no completion call and left the goal active. Its wording
matcher rejected a correct answer ending “The next step is to confirm that your
gym membership is active.” A targeted retry exposed another valid phrasing:
“Revision 1 requires confirmation from you that the membership is active.”
Each phrase was added as a failing offline regression before the matcher was
corrected. Production prompts and decision rules were unchanged.

After that test-only correction, reran the full two-turn discretion case. It
verified both the first open outcome and the later completion after stronger
owner evidence, including citations, operator/grant attribution, unchanged parent,
prior history and HTTP reads:

```text
Command: UV_CACHE_DIR=/tmp/harness-uv-cache uv run --locked --all-packages pytest -q -s -m live packages/harness_operator/tests/test_goal_plan_live.py::test_delegated_operator_decides_when_membership_evidence_is_sufficient
.
1 passed in 39.12s
Exit status: 0
```

The other eight signed-in cases passed in the initial suite; the corrected
completion case passed on its targeted rerun. This is not a claim that a second
complete live-suite invocation was run.

## Final documentation check

While the final suite ran, two documentation-only corrections added the named
first-use example to `README.md`, corrected its obsolete launch statement, and
made the worker guide's named launch example select its already-registered
`Builder`. Source and test files did not change during the final run.
`git diff --check` passed afterward. Final documentation hashes:

```text
06501c76edd70ef519da0daf96587c1b5eeaf3af4c2cc69fdbe347c612061786  README.md
96d187d9ed0b9cf98f4920c5144d5128555c6ed2db4c7609db6ad9393659f446  docs/worker-handoff.md
```

Final tracked diff SHA-256, excluding this capture and the progress checklist:
`b0194a35541a2ebe4e707f0d6b5bb23891911d0f486ed577d382cb4218e99d25`.

Historical evidence scripts and captures were preserved unchanged.
