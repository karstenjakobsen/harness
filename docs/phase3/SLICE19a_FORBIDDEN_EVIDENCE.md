# Slice 19a follow-up — truncated rejection remains rejected

Base revision: `fd6e82b`, plus the four-line registration correction and one
regression in `test_nomad.py`. The prior [worker acceptance capture](SLICE19a_EVIDENCE.md)
and its script are preserved unchanged.

The regression first registers a worker job, then retries against HTTP 403 with
an incomplete body. Before the correction, it failed because the backend
returned the retained handle:

```text
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_nomad.py -k truncated_forbidden
Failed: DID NOT RAISE RuntimeError
1 failed, 49 deselected in 0.57s
```

If an HTTP error body cannot be read, a status below 500 other than 409 now
raises the registration-rejected error instead of attempting recovery. This
preserves definite rejections including 401 and 403. Recovery-eligible 409/500
truncation coverage remains passing. Responses still close on failure.

The new regression asserts the truncated 403 raises, issues **zero recovery
reads**, leaves the retained job unchanged and issues no deletes.

Post-correction commands and captured results (combined command exit 0):

```text
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_nomad.py
50 passed in 24.49s

make check
All checks passed!
150 files already formatted

PYTHONWARNINGS=error make test
385 passed, 16 deselected in 55.87s

uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
All checks passed!
```

All 32 pre-existing evidence scripts/captures, including the Slice 19a pair,
passed their recorded SHA-256 comparison after this correction. No Nomad
workload, volume, cluster process or cluster data was modified in this follow-up.
The prior real worker acceptance remains `2 passed, 0 skipped`; it was not
rerun for this offline HTTP-rejection correction. No AI session ran.

Slice 19a closes with this additional regression passing. Slice 18 cold startup
and teardown remain pending for a separate downtime window.
