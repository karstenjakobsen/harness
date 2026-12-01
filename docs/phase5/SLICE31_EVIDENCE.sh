#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

printf 'Slice 31 acceptance. Candidate base: '
git rev-parse HEAD
git status --short

# The goal graph reads saved records only, so no Nomad or signed-in run is needed.
status=0
set -x
make check || status=$?
make test || status=$?
uv run --locked --all-packages pytest -s -q -m 'not live and not nomad' \
    packages/harness_api/tests/test_goal_graph.py \
    packages/harness_mcp/tests/test_goal_graph_mcp.py \
    packages/harness_operator/tests/test_slice31.py || status=$?
exit "$status"
