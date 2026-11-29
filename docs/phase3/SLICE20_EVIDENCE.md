# Slice 20 evidence — durable attempt execution lookup

Completed against baseline `0b40d5f` plus the candidate hashes below.
`SLICE20_EVIDENCE.sh` exited **0**: **96 focused cases** and **431 offline cases**
passed with warnings treated as errors, followed by successful production type
checks. Lint and formatting passed. All 33 pre-existing evidence files retain
their recorded bytes and paths.

## What this run establishes

`WorkAPI.bind_attempt_execution` commits immutable submission intent before
returning, with one owner-visible attempt and one explicit cluster/job pair.
Identical retries retrieve its original timestamp; conflicting and concurrent
writes preserve one winner. First binding applies existing work validity checks.
Saved binding retrieval remains a read of intent after authority ends and grants
no launch permission. Rollback tests preserve artifact and worker audit history.
Binding changes no container launch or outcome field.

`WorkAPI.inspect_attempt_execution` releases its SQLite snapshot before using
`NomadBackend` at the saved destination. Tests distinguish unbound, observed,
missing and unavailable results, preserve original/replacement allocation facts,
and cover missing allocations, rejection, malformed responses and an unreachable
cluster without fallback. Legacy container success cannot replace an unavailable
Nomad observation. Inspection creates no job, stops no job and changes no history.

The fresh-process cases actually run separate Python processes. Process A creates
the workspace records, prepares/binds an attempt, submits through production
`start_worker` and exits. Process B receives only the database location and
attempt ID, with scheduler environment mappings removed and execution tools
absent from PATH. It finds the original fixture allocation and exit code. The
same test repeats after removing the retained job and verifies zero inspection
POSTs/deletes with an unchanged binding. Separate cases cover exit after binding
but before submission and `StartOutcomeUnknown` after a committed submission.
Their structured results, exact destinations and request-write counts appear
in the captured output below.

These are local HTTP-fixture observations, not real Nomad placement or an
authenticated model/worker handoff. No AI session ran and no existing Nomad
cluster, volume, workload or process was touched. The existing manual CLI/MCP
handoff, installed-wheel, authority, schema, backend and architecture tests ran
in the offline suite. Signed-in `make test-live` was not applicable to these
Python-only operations; real Nomad/disconnect tests were not selected.

## Captured command and output

```sh
docs/phase3/SLICE20_EVIDENCE.sh
```

```text
Slice 20 offline acceptance; baseline=0b40d5f; zero AI sessions
0b40d5fa7eaa56b76943c018a74dd9973151c946
 M CATALOG.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/nomad.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/tests/test_nomad.py
?? docs/phase3/SLICE20_EVIDENCE.sh
?? packages/harness_api/src/harness_api/nomad_identity.py
?? packages/harness_api/tests/test_attempt_execution.py
uv sync --locked --all-packages
Resolved 51 packages in 1ms
Checked 48 packages in 0.34ms
Preserved d4c33289f3ded723cc7ca591ead0df90b6373362c0d7b9d0956046ba120773b1  docs/phase1/SLICE10_EVIDENCE.md
Preserved 47f452de4d2abac9488af7db0c587a1df2331cc032caa2ef7bf96d642a2d294e  docs/phase1/SLICE10_EVIDENCE.sh
Preserved 1752ba738d662faf6d2cfbb939cc4b841c6df1edc3c91d87371c9435304db2b6  docs/phase1/SLICE6_EVIDENCE.md
Preserved 2139ce3cff985e7b17ff6cad4e75aa4772f3da7a9b31d9e0015500ce2999f47e  docs/phase1/SLICE6_EVIDENCE.sh
Preserved ff4715a583d5d502e0223182716da11534b11d667970ad920bda296912e33a76  docs/phase1/SLICE7_EVIDENCE.md
Preserved 7656f7001bec94d2dc1462a0360103ba68e24833ccdb2a29ae1bad344b8ff132  docs/phase1/SLICE7_EVIDENCE.sh
Preserved eebafa7a4058e6a709ca88b4ee634a1c6d60a47c89d0957dc342e4918b68e578  docs/phase1/SLICE8_EVIDENCE.md
Preserved 7965aa9a7746a2c2f3e9d399c440e177c2ce024bab70fffdc0513ffea8fa429a  docs/phase1/SLICE8_EVIDENCE.sh
Preserved 2c17dd85e5d2faacfced36bc43d8bc50fa438f2259247343ebda22096358ac18  docs/phase1/SLICE9_EVIDENCE.md
Preserved b80eeafc21c9a6d267b1710e616a34da08769af1351dade76154445516ce89a4  docs/phase1/SLICE9_EVIDENCE.sh
Preserved 731f0462919e7bc527e5ccef5194cfa200ed99942214a6e85f1aeafa4caaad55  docs/phase2/PHASE2_DECOUPLING_EVIDENCE.md
Preserved 3bba8736a0a6039a1e60b024eb31cd45fc71b4d91266e7bac807b99834e1b496  docs/phase2/PHASE2_DECOUPLING_EVIDENCE.sh
Preserved acf99e2633a7d109ac56613ea9432663f643efce808363538981a78ad71b172a  docs/phase2/SLICE11_EVIDENCE.md
Preserved 5e938f992e689e38c5f65c8cb6391aed1636a652dce7514836b7befc01dd07f7  docs/phase2/SLICE11_EVIDENCE.sh
Preserved 611fd7bacb38ac49d22e21352840ed9b3fa6cd724f6a4038dc5d66679ba08e55  docs/phase2/SLICE12_EVIDENCE.md
Preserved 9e386d57611c1df624a443d592763a72d53232fc509ddb1da91ac32243f5bc51  docs/phase2/SLICE12_EVIDENCE.sh
Preserved b0e640fbfb6170c81c6f3020c808a82a850a36d6c1932adb13254df9960d6d2d  docs/phase2/SLICE13_EVIDENCE.md
Preserved 0bc6250d4b96731976cd36715b704fce4dc237005b5857e98a2c8a3311302912  docs/phase2/SLICE13_EVIDENCE.sh
Preserved d0cbe302247d3d6a49f1e114402eee0267636ebf08e10220194198dfb35a445a  docs/phase2/SLICE14_EVIDENCE.md
Preserved c0199d4ae05c23da361db6c209e101ac8affa705a014ac5304235e7df62e5cd9  docs/phase2/SLICE14_EVIDENCE.sh
Preserved 6f87e49c7ee5362ed414386b5ffd9ff1ceb0bfbafcfa95773c9670f424d1a888  docs/phase2/SLICE15_EVIDENCE.md
Preserved e2ce3e9932c787faa43c85da3dade6df5f38907b7ac25b58ecdf0676b64f4085  docs/phase2/SLICE15_EVIDENCE.sh
Preserved 31ab0c890015055b060856941661b33baabb0f6af87614f91db931858ee96211  docs/phase3/SLICE16_EVIDENCE.md
Preserved 8e05b6cd7cb2180abcaf88b25fde10f2e3df0fd7bd348432e167a62faf719878  docs/phase3/SLICE16_EVIDENCE.sh
Preserved 94b7e5a165719e55c8ffa79560cabd586434d9a5689ced73325227aca14b3aa1  docs/phase3/SLICE17_EVIDENCE.md
Preserved 88093dc1aff8b2b0a5b5030d2e8bd1c31d96ffb7f9c2cc83476bbd83e20640da  docs/phase3/SLICE17_EVIDENCE.sh
Preserved 1b95e0c89c62fc1a8b4e1da838594368e743997fdfd26fe9c50c516be3b28f1c  docs/phase3/SLICE18_EVIDENCE.md
Preserved aceb99e15cb59b08bdf8693aac0b5e125a417db4598420e51131c85e267d001a  docs/phase3/SLICE18_EVIDENCE.sh
Preserved 9d30c80456dd381a0ba70fdb68df49a0dde367eb0ed08fc934678cf63aaf8f87  docs/phase3/SLICE19_EVIDENCE.md
Preserved 66b966775af1be6b05fda0f883844e58f032fb0e7539a89e4db92ca1ff6218ff  docs/phase3/SLICE19_EVIDENCE.sh
Preserved 8962a601c50b897c40749435b0886f0ab5ae1a31aa2f0fc3e1bfd2d06d780a3f  docs/phase3/SLICE19a_EVIDENCE.md
Preserved 20ce100284d22be9d18c3f600e84a8cd40ebec1f8352c4b707da498378ec5e3e  docs/phase3/SLICE19a_EVIDENCE.sh
Preserved a0ec0c112104aa8a972497e1dac2a1f0cfdc84098fd62341a07f4f6244440978  docs/phase3/SLICE19a_FORBIDDEN_EVIDENCE.md
All 33 historical evidence files preserved unchanged.
Candidate tracked diff SHA256: 2080178aac3bc40bb4db88d27d0705e0dd9f8e780a50b137da3849d5203d2580
Candidate 65d7eeeec4481f748106e164adacb06950dfac22985d5dc1a821b77a443c22a0  CATALOG.md
Candidate 73842d1a4094b80bbab7bc6765dd5db473e83a9165f1bd593db454d661fedcde  docs/phase3/SLICE20_EVIDENCE.sh
Candidate 283dfa71dd03acc38ed7c8901d03f9c7369f9f3671613f3ede5498e55c8b1fa7  docs/worker-handoff.md
Candidate b0cb8c9531258dcd9ad47868c22ced4439527b2f3451f5f738d1332c59e91f78  packages/harness_api/src/harness_api/__init__.py
Candidate 441012deee65bd724ddaa095de08a3f44fffa1fb409f5332ecf3b2d2b9c5367b  packages/harness_api/src/harness_api/models/work.py
Candidate 25756b3fbd41efa4f34a1d12250f5c344d3043142db0148243143bb68e29c579  packages/harness_api/src/harness_api/nomad.py
Candidate 395eb1330375810efdf3911166fffe6fabf73d4454a9e4ec9afb683321f0afe2  packages/harness_api/src/harness_api/nomad_identity.py
Candidate b18d004c8e4f7a7fe70c687d6a6dbea236a78bd4bb2d2d4c3b6776f7d1cb271d  packages/harness_api/src/harness_api/schema.sql
Candidate 174bb0c6367cd2cb357a1acc751e97bf77274ea5b7f8771e6cacfe5aaadea915  packages/harness_api/tests/test_attempt_execution.py
Candidate db2bb1854061236b1b46a8b1cded406e60a4b6714b358a686014d8bc7fa63e72  packages/harness_api/tests/test_nomad.py
Worker guide: 319 -> 202 lines; 2188 -> 1259 words; local links resolve.
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
155 files already formatted
Model binding, concurrency, rollback, inspection and fresh-process HTTP acceptance
...........................................Process A exited: submission=submitted binding={'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41201', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:41.118976'}
Process B (workspace/attempt only): {'attempt_id': 'process-attempt', 'binding': {'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41201', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:41.118976'}, 'availability': 'observed', 'status': {'state': 'succeeded', 'job_id': 'process.worker-1', 'allocation_id': 'original-process-allocation', 'exit_code': 0, 'replacement_allocation_ids': []}, 'error': None}
Fresh process after job removal: {'attempt_id': 'process-attempt', 'binding': {'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41201', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:41.118976'}, 'availability': 'missing', 'status': None, 'error': 'Nomad returned HTTP 404 while inspecting the bound execution.'}; inspection POSTs=0 DELETEs=0
.Process A exited: submission=not-submitted binding={'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41559', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:41.862459'}
Process B (workspace/attempt only): {'attempt_id': 'process-attempt', 'binding': {'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41559', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:41.862459'}, 'availability': 'missing', 'status': None, 'error': 'Nomad returned HTTP 404 while inspecting the bound execution.'}
Fresh process after job removal: {'attempt_id': 'process-attempt', 'binding': {'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41559', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:41.862459'}, 'availability': 'missing', 'status': None, 'error': 'Nomad returned HTTP 404 while inspecting the bound execution.'}; inspection POSTs=0 DELETEs=0
.Process A exited: submission=uncertain binding={'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41737', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:42.591742'}
Process B (workspace/attempt only): {'attempt_id': 'process-attempt', 'binding': {'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41737', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:42.591742'}, 'availability': 'observed', 'status': {'state': 'succeeded', 'job_id': 'process.worker-1', 'allocation_id': 'original-process-allocation', 'exit_code': 0, 'replacement_allocation_ids': []}, 'error': None}
Fresh process after job removal: {'attempt_id': 'process-attempt', 'binding': {'attempt_id': 'process-attempt', 'nomad_address': 'http://127.0.0.1:41737', 'job_id': 'process.worker-1', 'bound_at': '2026-11-29 06:33:42.591742'}, 'availability': 'missing', 'status': None, 'error': 'Nomad returned HTTP 404 while inspecting the bound execution.'}; inspection POSTs=0 DELETEs=0
...................................................
96 passed in 33.48s
Full offline suite, including existing CLI/MCP handoff and installed wheel
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 447 items / 16 deselected / 431 selected

packages/harness_api/tests/test_accounts.py .....                        [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  4%]
packages/harness_api/tests/test_attempt_execution.py ................... [  8%]
...........................                                              [ 15%]
packages/harness_api/tests/test_delegated_completion.py ......           [ 16%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 19%]
....                                                                     [ 20%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 23%]
packages/harness_api/tests/test_goals.py ............................    [ 29%]
packages/harness_api/tests/test_http.py ..........                       [ 32%]
packages/harness_api/tests/test_nomad.py ............................... [ 39%]
...................                                                      [ 43%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 49%]
...................                                                      [ 53%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 54%]
packages/harness_api/tests/test_run_activity.py .....                    [ 55%]
packages/harness_api/tests/test_skill_source.py ..                       [ 55%]
packages/harness_api/tests/test_skills.py .....                          [ 56%]
packages/harness_api/tests/test_work.py ................................ [ 64%]
                                                                         [ 64%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 69%]
...........................                                              [ 75%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 76%]
packages/harness_mcp/tests/test_list_goals.py ..............             [ 80%]
packages/harness_mcp/tests/test_worker.py .......                        [ 81%]
packages/harness_operator/tests/test_accounts_cli.py ....                [ 82%]
packages/harness_operator/tests/test_ask.py ........                     [ 84%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 84%]
packages/harness_operator/tests/test_create_goal.py ....                 [ 85%]
packages/harness_operator/tests/test_goal_cli.py ....                    [ 86%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 90%]
....................                                                     [ 95%]
packages/harness_operator/tests/test_register.py ...                     [ 96%]
packages/harness_operator/tests/test_work_cli.py ....                    [ 96%]
packages/harness_operator/tests/test_work_handoff.py ..                  [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [100%]

================ 431 passed, 16 deselected in 63.21s (0:01:03) =================
All checks passed!
Preserved d4c33289f3ded723cc7ca591ead0df90b6373362c0d7b9d0956046ba120773b1  docs/phase1/SLICE10_EVIDENCE.md
Preserved 47f452de4d2abac9488af7db0c587a1df2331cc032caa2ef7bf96d642a2d294e  docs/phase1/SLICE10_EVIDENCE.sh
Preserved 1752ba738d662faf6d2cfbb939cc4b841c6df1edc3c91d87371c9435304db2b6  docs/phase1/SLICE6_EVIDENCE.md
Preserved 2139ce3cff985e7b17ff6cad4e75aa4772f3da7a9b31d9e0015500ce2999f47e  docs/phase1/SLICE6_EVIDENCE.sh
Preserved ff4715a583d5d502e0223182716da11534b11d667970ad920bda296912e33a76  docs/phase1/SLICE7_EVIDENCE.md
Preserved 7656f7001bec94d2dc1462a0360103ba68e24833ccdb2a29ae1bad344b8ff132  docs/phase1/SLICE7_EVIDENCE.sh
Preserved eebafa7a4058e6a709ca88b4ee634a1c6d60a47c89d0957dc342e4918b68e578  docs/phase1/SLICE8_EVIDENCE.md
Preserved 7965aa9a7746a2c2f3e9d399c440e177c2ce024bab70fffdc0513ffea8fa429a  docs/phase1/SLICE8_EVIDENCE.sh
Preserved 2c17dd85e5d2faacfced36bc43d8bc50fa438f2259247343ebda22096358ac18  docs/phase1/SLICE9_EVIDENCE.md
Preserved b80eeafc21c9a6d267b1710e616a34da08769af1351dade76154445516ce89a4  docs/phase1/SLICE9_EVIDENCE.sh
Preserved 731f0462919e7bc527e5ccef5194cfa200ed99942214a6e85f1aeafa4caaad55  docs/phase2/PHASE2_DECOUPLING_EVIDENCE.md
Preserved 3bba8736a0a6039a1e60b024eb31cd45fc71b4d91266e7bac807b99834e1b496  docs/phase2/PHASE2_DECOUPLING_EVIDENCE.sh
Preserved acf99e2633a7d109ac56613ea9432663f643efce808363538981a78ad71b172a  docs/phase2/SLICE11_EVIDENCE.md
Preserved 5e938f992e689e38c5f65c8cb6391aed1636a652dce7514836b7befc01dd07f7  docs/phase2/SLICE11_EVIDENCE.sh
Preserved 611fd7bacb38ac49d22e21352840ed9b3fa6cd724f6a4038dc5d66679ba08e55  docs/phase2/SLICE12_EVIDENCE.md
Preserved 9e386d57611c1df624a443d592763a72d53232fc509ddb1da91ac32243f5bc51  docs/phase2/SLICE12_EVIDENCE.sh
Preserved b0e640fbfb6170c81c6f3020c808a82a850a36d6c1932adb13254df9960d6d2d  docs/phase2/SLICE13_EVIDENCE.md
Preserved 0bc6250d4b96731976cd36715b704fce4dc237005b5857e98a2c8a3311302912  docs/phase2/SLICE13_EVIDENCE.sh
Preserved d0cbe302247d3d6a49f1e114402eee0267636ebf08e10220194198dfb35a445a  docs/phase2/SLICE14_EVIDENCE.md
Preserved c0199d4ae05c23da361db6c209e101ac8affa705a014ac5304235e7df62e5cd9  docs/phase2/SLICE14_EVIDENCE.sh
Preserved 6f87e49c7ee5362ed414386b5ffd9ff1ceb0bfbafcfa95773c9670f424d1a888  docs/phase2/SLICE15_EVIDENCE.md
Preserved e2ce3e9932c787faa43c85da3dade6df5f38907b7ac25b58ecdf0676b64f4085  docs/phase2/SLICE15_EVIDENCE.sh
Preserved 31ab0c890015055b060856941661b33baabb0f6af87614f91db931858ee96211  docs/phase3/SLICE16_EVIDENCE.md
Preserved 8e05b6cd7cb2180abcaf88b25fde10f2e3df0fd7bd348432e167a62faf719878  docs/phase3/SLICE16_EVIDENCE.sh
Preserved 94b7e5a165719e55c8ffa79560cabd586434d9a5689ced73325227aca14b3aa1  docs/phase3/SLICE17_EVIDENCE.md
Preserved 88093dc1aff8b2b0a5b5030d2e8bd1c31d96ffb7f9c2cc83476bbd83e20640da  docs/phase3/SLICE17_EVIDENCE.sh
Preserved 1b95e0c89c62fc1a8b4e1da838594368e743997fdfd26fe9c50c516be3b28f1c  docs/phase3/SLICE18_EVIDENCE.md
Preserved aceb99e15cb59b08bdf8693aac0b5e125a417db4598420e51131c85e267d001a  docs/phase3/SLICE18_EVIDENCE.sh
Preserved 9d30c80456dd381a0ba70fdb68df49a0dde367eb0ed08fc934678cf63aaf8f87  docs/phase3/SLICE19_EVIDENCE.md
Preserved 66b966775af1be6b05fda0f883844e58f032fb0e7539a89e4db92ca1ff6218ff  docs/phase3/SLICE19_EVIDENCE.sh
Preserved 8962a601c50b897c40749435b0886f0ab5ae1a31aa2f0fc3e1bfd2d06d780a3f  docs/phase3/SLICE19a_EVIDENCE.md
Preserved 20ce100284d22be9d18c3f600e84a8cd40ebec1f8352c4b707da498378ec5e3e  docs/phase3/SLICE19a_EVIDENCE.sh
Preserved a0ec0c112104aa8a972497e1dac2a1f0cfdc84098fd62341a07f4f6244440978  docs/phase3/SLICE19a_FORBIDDEN_EVIDENCE.md
All 33 historical evidence files preserved unchanged.
Slice 20 passed: persistent destination, fresh-process observation and zero inspection writes.
No real Nomad cluster touched. Slice 18 cold startup/teardown remains pending separately.

Evidence entry point exit status: 0
```

## Review corrections and final handoff

The first full offline run caught the schema convention that `_id` columns are
integer foreign keys. The external Nomad job string is now stored as `job_key`
and returned as public `job_id`, matching the existing attempt/container pattern.
A focused regression also reproduced a raw `AttributeError` for malformed
allocation task-state data before its correction; the final test verifies an
unavailable observation with no mutation. The final complete run above includes
both corrections and the unchanged Slice 19a truncated-403 regression.

The caller guide was replaced with one walkthrough and reduced from 319 to 202
lines and from 2,188 to 1,259 words, including the new example. Existing guide
anchors are retained; the manual protocol transcript is replaced by a link to
its executable test. The catalog has one discovery entry; no new glossary entry
was needed. Candidate source, test, guide and script hashes match this capture.
After this run only the completion checklist/status and this capture were written.

The schema remains unversioned: use a **fresh workspace** after this incompatible
schema addition. Initialization and reopening with saved bindings are covered;
no automatic migration is added. A saved destination records intent, not a
launch receipt, runtime specification, durable scheduler outcome or exactly-once
execution guarantee after Nomad garbage collection. The trusted caller still
prepares resources and submits separately using the saved address/job.

Operator launch tools, delegated launch authorization/audit, HTTP/CLI/MCP
exposure, provisioning, credential discovery and automatic retries remain
separate work. Slice 18 cold startup and cluster teardown remain pending for
an intentional downtime window and do not block this completed slice.
