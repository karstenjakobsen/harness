#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

printf 'Slice 32 acceptance. Candidate base: '
git rev-parse HEAD
git status --short

# Worker skill references and denial reasons are saved records; no Nomad or signed-in run.
status=0
set -x
make check || status=$?
make test || status=$?
uv run --locked --all-packages pytest -s -q -m 'not live and not nomad' \
    packages/harness_mcp/tests/test_slice32.py \
    packages/harness_mcp/tests/test_slice30.py \
    packages/harness_mcp/tests/test_worker.py \
    packages/harness_api/tests/test_goal_graph.py || status=$?
exit "$status"
