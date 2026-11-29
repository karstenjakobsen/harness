# Slice 22 review evidence

Reviewed on 2026-11-29 against base `6b32e0ebca57d93d866864bda7108f7b181d69ac`
plus the candidate hashes below. The review checked layer boundaries, naming and
public API consistency, simple cleanup, behavior and failure modes, repository
conventions, verification and test quality. This capture and the TODO review
follow-up were written after verification; production code and tests match the
captured hashes. Original cold/live evidence files and scripts are unchanged.

Three concrete issues were reproduced and fixed:

- Audit finalization discarded artifact text before checking the saved reference.
  An altered or omitted payload could therefore be accepted with the original
  metadata. Content is now checked against UTF-8 encoding, byte count, saved size
  and SHA-256 before projection. Unsupported/oversized results cannot carry text,
  and unrelated reads cannot silently discard an unexpected text field. Rejected
  finalization preserves prior history; the correct result can still finalize.
- Execution `observed_at` preceded the scheduler read. It now dates the completed
  observation, with a controlled clock advanced by the real HTTP test fixture.
- Unrecorded owner reads reserved a SQLite writer despite creating no audit.
  They now use read-only snapshot transactions and succeed while another
  connection holds `BEGIN IMMEDIATE`. Recorded reads retain the write transaction
  needed for their immutable audit references.

The first six regression cases failed before the corresponding fixes; a seventh
case for unexpected text on discovery also failed before its fix. All now pass.
Tests use public model operations, temporary SQLite databases and saved artifacts;
only the clock is replaced for the timing regression. The existing shipped-stdio
integration remains part of focused verification. No new mocks or framework were
introduced. DTO declarations now follow their dependencies, and the inline limit
sits beside the existing artifact limit; public names and result shapes stay the
same.

MCP remains a thin adapter importing the public API. Models retain visibility,
target validation, saved-content retrieval and audit persistence. Execution uses
the existing inspector, and Harness adds no content judgment or automatic goal
transition. Error handling reuses `GoalValidationError`. The worker handoff and
HTTP history guides describe the clarified behavior; no further schema change
was needed for these fixes.

Command: `docs/phase4/SLICE22_REVIEW_EVIDENCE.sh`, exit **0**.

- `make check`: lint and formatting passed.
- `PYTHONWARNINGS=error make test`: **514 passed**, 18 live/Nomad cases deselected.
- Production `ty check`: passed for API, operator and MCP packages.
- Focused owner-model and shipped-stdio checks with `-W error`: **22 passed**.
- `git diff --check`: passed after the code changes.

This review started **zero AI sessions** and accessed no real scheduler. Signed-in
and combined live tests were **not rerun** for these deterministic fixes. The
[original acceptance capture](SLICE22_EVIDENCE.md) separately records eight
signed-in regressions and one successful combined live handoff with one worker
AI session and one fresh advisory AI session, zero skips and scoped cleanup.
Those results describe the earlier candidate; the new review changes have the
offline/protocol verification recorded here. The expensive combined case was
not repeated.

## Verification output

```text
Slice 22 review: deterministic model/audit and shipped stdio checks; no AI sessions
6b32e0ebca57d93d866864bda7108f7b181d69ac
 M CATALOG.md
 M TERMINOLOGY.md
 M docs/http-api.md
 M docs/phase4/SLICE22_TODO.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/goals.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/tests/test_workspace_ids.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_operator/src/harness_operator/codex.py
 M pyproject.toml
?? docs/phase4/SLICE22_COLD_EVIDENCE.md
?? docs/phase4/SLICE22_EVIDENCE.md
?? docs/phase4/SLICE22_EVIDENCE.sh
?? docs/phase4/SLICE22_REVIEW_EVIDENCE.sh
?? packages/harness_api/tests/test_work_review.py
?? packages/harness_operator/tests/test_worker_review.py
?? packages/harness_operator/tests/test_worker_review_live.py
Tested tracked diff SHA256: 1e4973b50dbc511a3a3372aa9f2eab50797f3b8c8f19ab26268a2c4140a5c069
Candidate 418f467f3f2f302f23a6a964eda36b6b248570fa4348403419571f46d54cb733 CATALOG.md
Candidate 309abb2ba3fdcbe21a9b391d688cf76f433fabafcd26b6e96eaab127a43c3edf TERMINOLOGY.md
Candidate c0615c2c03452084701fe00e5b62a8811e3b1962ce4d80c58f795cfec8a0e637 docs/http-api.md
Candidate de7bfc5d87de8744fc9cee0ada1d3a0b195956aae8dd51f1e1e435fe18a9a5f7 docs/phase4/SLICE22_COLD_EVIDENCE.md
Candidate 19cce18a42e9fc0aabffc0062a1d0e28d252865ec636436aebe73bf0a15756c3 docs/phase4/SLICE22_EVIDENCE.md
Candidate 139865241534be05512d9645cbda3c8b8f1082855c8dace1625048fc4cfd7c77 docs/phase4/SLICE22_EVIDENCE.sh
Candidate 083f75060ca652b6294a17d99725fe839515feb8631d7d232c7fdcbd8d840037 docs/phase4/SLICE22_REVIEW_EVIDENCE.sh
Candidate f1c843b651c290d79c2835e538ae52e535dad41f494cda3920df7afea8f624fe docs/phase4/SLICE22_TODO.md
Candidate 728770889cb66c0ead50863f9203f28d7165251150dc41e9534a232d2965bca4 docs/worker-handoff.md
Candidate 134ee0fa8eeab3dc4ce9ef26ae3842cd925034e59c504369735059cb31369b88 packages/harness_api/src/harness_api/__init__.py
Candidate ff4ee51240d4865a3c3228652ea9d12ca59e5a011c7f1b20fe1e15d6b3e19f84 packages/harness_api/src/harness_api/models/activity.py
Candidate a8672f0ea8c4ce27b37a50753f08d200b227dc0b38d516f6516c534cf7a2cf04 packages/harness_api/src/harness_api/models/goals.py
Candidate e49c45cc7a1e5bef20ad520073fd375b8c2435c08e15d80d84b84bdd544ccebf packages/harness_api/src/harness_api/models/work.py
Candidate 99d41f719db56952a1ebf28ab4b2be3a09a8754d78a97593b27b1843bbc13e67 packages/harness_api/src/harness_api/schema.sql
Candidate e7a02517b2ead7e43056c722629565e3ef693b71b7fc294c90c655a385c8a0a4 packages/harness_api/tests/test_work_review.py
Candidate 839b0711870d91525b2be8f9c6b197e1010569ffba7395bc075c6fe452f1dd6d packages/harness_api/tests/test_workspace_ids.py
Candidate 6941733bb8a3f4369fa916901f92b25e3dcf05802fffdc1f112add108c7f161a packages/harness_mcp/src/harness_mcp/server.py
Candidate 978facd0f8fc7c6a84cec6818e86f794790287a7a20260bdbf248b8a94a68f80 packages/harness_operator/src/harness_operator/codex.py
Candidate 56e5063cb6e52e1b5492a49d3892582a7988c96bdd71ae3d66ee821e9584bcde packages/harness_operator/tests/test_worker_review.py
Candidate 45dc7c81dc050203b313611e13fd7fbbbc7557f0553046e026f97446c1e7ebf8 packages/harness_operator/tests/test_worker_review_live.py
Candidate a8c08d9d796fe2f6bf5a9a84ace20737a936b1d07684dc45ffee1a1b80ac0377 pyproject.toml
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
177 files already formatted
Exit status: 0
Command: env PYTHONWARNINGS=error make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 532 items / 18 deselected / 514 selected

packages/harness_api/tests/test_accounts.py .....                        [  0%]
packages/harness_api/tests/test_accounts_http.py .....                   [  1%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  7%]
..................................                                       [ 14%]
packages/harness_api/tests/test_delegated_completion.py ......           [ 15%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 18%]
....                                                                     [ 18%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 21%]
packages/harness_api/tests/test_goals.py ............................    [ 26%]
packages/harness_api/tests/test_http.py ..........                       [ 28%]
packages/harness_api/tests/test_launch.py .............................. [ 34%]
....................                                                     [ 38%]
packages/harness_api/tests/test_nomad.py ............................... [ 44%]
...................                                                      [ 47%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 52%]
...................                                                      [ 56%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 56%]
packages/harness_api/tests/test_run_activity.py .....                    [ 57%]
packages/harness_api/tests/test_skill_source.py ..                       [ 57%]
packages/harness_api/tests/test_skills.py .....                          [ 58%]
packages/harness_api/tests/test_work.py ................................ [ 64%]
                                                                         [ 64%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 69%]
...........................                                              [ 74%]
packages/harness_api/tests/test_work_review.py .....................     [ 78%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 79%]
packages/harness_mcp/tests/test_list_goals.py ..............             [ 82%]
packages/harness_mcp/tests/test_worker.py .......                        [ 83%]
packages/harness_operator/tests/test_accounts_cli.py ....                [ 84%]
packages/harness_operator/tests/test_ask.py ........                     [ 85%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 86%]
packages/harness_operator/tests/test_create_goal.py ....                 [ 87%]
packages/harness_operator/tests/test_goal_cli.py ....                    [ 87%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 91%]
....................                                                     [ 95%]
packages/harness_operator/tests/test_launch_handoff.py ....              [ 95%]
packages/harness_operator/tests/test_register.py ...                     [ 96%]
packages/harness_operator/tests/test_work_cli.py ....                    [ 97%]
packages/harness_operator/tests/test_work_handoff.py ..                  [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 514 passed, 18 deselected in 114.19s (0:01:54) ================
Exit status: 0
Command: uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
All checks passed!
Exit status: 0
Command: uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_work_review.py packages/harness_operator/tests/test_worker_review.py
......................                                                   [100%]
22 passed in 8.14s
Exit status: 0
Signed-in regressions and combined live acceptance: not rerun for these deterministic audit/read fixes. Their prior captures remain unchanged; combined worker/advisory case was not repeated.
PASS: content hashes/representation verified before audit projection; timestamps follow observation; owner reads do not reserve a writer; recorded reads retain audit and no domain writes.
```
