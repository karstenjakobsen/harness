# Slice 20 inspection follow-up evidence

Base revision: `02c8e221e6d3840e2c502fe084564a0035fac102`.
The existing Slice 20 binding/schema model is unchanged. This follow-up prevents
an inspection from attributing another execution's outcome or silently following
an HTTP redirect away from its saved destination. It adds no MCP exposure.

## Reproduction before production changes

```sh
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_attempt_execution.py -k 'never_attributes or rejects_redirect'
```

All five cases failed because inspection returned `observed` rather than
`unavailable`. Four cases exercise a mismatched worker attempt, worker job ID,
job record ID or missing metadata. Each fixture offers an allocation that exited
0, reproducing the erroneous success attribution. The fifth uses two real local
HTTP servers, with the saved address returning HTTP 302 to the other server's
successful job.

```text
packages/harness_api/tests/test_attempt_execution.py:396: AssertionError
=========================== short test summary info ============================
FAILED packages/harness_api/tests/test_attempt_execution.py::test_bound_inspection_never_attributes_another_execution[attempt]
FAILED packages/harness_api/tests/test_attempt_execution.py::test_bound_inspection_never_attributes_another_execution[job]
FAILED packages/harness_api/tests/test_attempt_execution.py::test_bound_inspection_never_attributes_another_execution[record-id]
FAILED packages/harness_api/tests/test_attempt_execution.py::test_bound_inspection_never_attributes_another_execution[missing-metadata]
FAILED packages/harness_api/tests/test_attempt_execution.py::test_bound_inspection_rejects_redirect_without_contacting_another_cluster
5 failed, 46 deselected in 3.36s
```

## Corrected behavior

The model passes its saved attempt ID to the backend's optional bound-inspection
check. The backend validates recognized worker bookkeeping, the fetched job ID,
metadata job ID and worker attempt ID before reading allocations. A mismatch
raises the existing conflict error; the model returns `unavailable` with no
status, allocation or exit code. It retains the binding and changes no history.
The positive observation fixtures now identify the same attempt they bind.

Every HTTP read in that bound inspection rejects redirects before following
one. The two-server regression verifies the second server receives zero reads,
registrations or deletes during inspection. Direct generic inspection retains
its existing behavior; its protocol and execution status meanings are unchanged.

The walkthrough now supplies `model=os.environ["WORKER_MODEL"]` and `effort="low"`
and explains that both are required for explicit worker selection. The exact
selection statement was extracted from the guide, constructed with a fixture
model and successfully passed to the public renderer; no submission or provider
call ran. The guide remains shorter than before Slice 20: 209 lines / 1,313
words, versus the original 319 / 2,188.

## Verification

```text
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_attempt_execution.py packages/harness_api/tests/test_nomad.py
........................................................................ [ 71%]
.............................                                            [100%]
101 passed in 36.68s

make check
All checks passed!
156 files already formatted

PYTHONWARNINGS=error make test
================ 436 passed, 16 deselected in 67.35s (0:01:07) =================

uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
All checks passed!
```

All verification commands exited 0. The offline suite includes fresh-process
lookup, immutable/concurrent bindings, rollback, installed-wheel rendering,
generic backend and truncated-403 coverage. No signed-in AI session or real
Nomad cluster was used; live operator behavior is not exposed in this slice.

All 35 pre-existing evidence scripts/captures passed their recorded SHA-256
comparison, including the original Slice 20 script and capture. They remain
unchanged. The corrected code, tests and guide have these hashes:

```text
16d59aaf2361db6cca57b9e78cd6645bebb7e06613139276520e2c8c2680dccc  packages/harness_api/src/harness_api/nomad.py
e82ccffe1415feb6c18fb723756fc4adcc0dcb829aa3d8579e87f7bbf757d57a  packages/harness_api/src/harness_api/models/work.py
403233ec4be801ad5ff1d4120911ac01db8dbcaf1513d6377c454f96b892be2c  packages/harness_api/tests/test_attempt_execution.py
12e621171b7a081c5bff10f4a9b11d9f7571197bc52099dd1597616b6b339145  docs/worker-handoff.md
```
