# Slice 19 fixture worker

This new deterministic image implements `harness-worker run --attempt-id ID`.
It checks the assignment ID, reads a dummy sentinel, checks `/runtime` mount
flags and rejects a write there, appends one ID line to `/workspace/marker`,
and reports JSON. A prepared `/workspace/hold` file keeps it running for stop
acceptance. It starts no model session and calls neither MCP nor a provider.

Build from this directory, then supply the built image digest through
`HARNESS_NOMAD_WORKER_IMAGE` for the `nomad`-marked package tests. Tests prepare
fresh volumes and dummy bootstrap files; no Phase 2 fixture or receipt is used.
The original Slice 19 evidence script manages disposable cluster preflight and
cleanup. Slice 19a uses the same two tests with
`HARNESS_SLICE19_EXISTING_CLUSTER=1` on an explicitly selected, ready local
cluster; it requires two passes and zero skips and removes only test-owned jobs,
host volumes and directories. Neither mode runs a model or live MCP session.
