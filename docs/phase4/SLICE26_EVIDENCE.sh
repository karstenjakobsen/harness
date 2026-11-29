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

echo 'Slice 26 cold acceptance: immutable MCP delegation and goal-based handoff; zero AI sessions and real Nomad jobs.'
run git rev-parse HEAD
run git status --short
uv run --locked python - <<'PY'
import hashlib
import subprocess
from pathlib import Path

excluded = {'docs/phase4/SLICE26_EVIDENCE.md', 'docs/phase4/SLICE26_TODO.md'}
diff = subprocess.check_output(['git', 'diff', 'HEAD', '--', '.', *(':(exclude)' + path for path in sorted(excluded))])
print('Tested tracked diff SHA256 (excluding capture and progress checklist):', hashlib.sha256(diff).hexdigest())
paths = subprocess.check_output(['git', 'diff', '--name-only', 'HEAD'], text=True).splitlines()
paths += subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], text=True).splitlines()
for name in sorted(set(paths) - excluded):
    path = Path(name)
    print('Candidate', hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else 'deleted', name)
PY
run make check
run make test
echo '== Delegation model, recorded stdio, separate CLI processes and ask approval; warnings are errors =='
run uv run --locked --all-packages pytest -q -s -W error \
    packages/harness_api/tests/test_work_delegation.py \
    packages/harness_api/tests/test_work_review.py \
    packages/harness_mcp/tests/test_named_stdio.py \
    packages/harness_operator/tests/test_call.py \
    packages/harness_operator/tests/test_ask.py
run git diff --check
echo 'PASS Slice 26 cold acceptance. Signed-in make test-live is reported separately. No worker/Nomad or Kiro UI run; no cluster resources created or changed.'
