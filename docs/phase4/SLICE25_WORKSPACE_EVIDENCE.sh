#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
run() {
    echo "Command: $*"
    set +e
    "$@"
    status=$?
    set -e
    echo "Exit status: $status"
    return "$status"
}
echo 'Slice 25 workspace follow-up: one resolved workspace for run storage, Codex and MCP.'
run git rev-parse HEAD
run git status --short
uv run --locked python - <<'PY'
import hashlib
from pathlib import Path
for name in (
    'CATALOG.md',
    'TERMINOLOGY.md',
    'packages/harness_operator/src/harness_operator/codex.py',
    'packages/harness_operator/tests/test_ask.py',
    'docs/phase4/SLICE25_WORKSPACE_EVIDENCE.sh',
):
    print('Candidate', hashlib.sha256(Path(name).read_bytes()).hexdigest(), name)
PY
run make check
run make test
echo '== Signed-in operator acceptance, separate from cold/offline checks =='
run make test-live
run git diff --check
echo 'PASS workspace follow-up. No real Nomad/worker acceptance or cluster lifecycle changes.'
