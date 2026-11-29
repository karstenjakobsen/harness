# Slice 20 allocation identity follow-up

Base revision: `53d69c9009dc141784176817598ee5f7500abfc9`.

The existing HTTP fixture now changes the returned execution between the job
read and the allocation reads. One case reuses the job ID for another worker
attempt; another returns an allocation with a different `JobID`. Both offer a
successful exit code. Before the correction, both incorrectly returned
`observed` instead of `unavailable`:

```text
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_attempt_execution.py -k between_reads
=========================== short test summary info ============================
FAILED packages/harness_api/tests/test_attempt_execution.py::test_bound_inspection_rechecks_allocation_identity_between_reads[attempt]
FAILED packages/harness_api/tests/test_attempt_execution.py::test_bound_inspection_rechecks_allocation_identity_between_reads[job-id]
2 failed, 51 deselected in 1.20s
```

Bound inspection now reuses `_check_worker_identity` for the initial job and
the returned allocation's embedded `Job`, and requires its `JobID` to match the
binding. It checks these before attributing allocation IDs, states or exit codes.
A mismatch returns `unavailable` with `status=None` and an unchanged binding.
The regression checks the exact three GETs, no registration retry, zero deletes
and unchanged workspace history. Positive fixtures include the embedded job
snapshot. Generic inspection behavior remains unchanged.

Verification commands all exited 0:

```text
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_attempt_execution.py packages/harness_api/tests/test_nomad.py
103 passed in 37.74s

make check
All checks passed! (lint and formatting)

PYTHONWARNINGS=error make test
================ 438 passed, 16 deselected in 68.02s (0:01:08) =================

uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
All checks passed!
```

No schema, persistence model, execution protocol or retry mechanism changed.
All 36 pre-existing evidence files retain their recorded SHA-256 hashes. The
walkthrough describes both identity checks. No real Nomad cluster or signed-in
AI session was used; the fix is verified through the existing offline fixture.

Verified file hashes:

```text
eb24193f28de8d54bcebf28e1fecdc0005f5a13ecb4fb8f33e78ba2f84aaee98  packages/harness_api/src/harness_api/nomad.py
33f1869f517a5679179084a69da69e5ede1a795325cd129b386fbd12ebe89488  packages/harness_api/tests/test_attempt_execution.py
033a8fc973606bed608fd98659baf24fb8bc25cabd66b396cc6d535cdae81fb5  docs/worker-handoff.md
```
