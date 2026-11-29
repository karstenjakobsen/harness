#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
echo 'Slice 21 dispatch errors: offline fixtures and shipped stdio, zero AI sessions'
git rev-parse HEAD
git status --short
uv run --locked --all-packages python - <<'PY'
import hashlib
import subprocess
from pathlib import Path

capture = 'docs/phase4/SLICE21_ERRORS_EVIDENCE.md'
diff = subprocess.check_output(['git', 'diff', 'HEAD', '--', '.', f':(exclude){capture}'])
print('Tested tracked diff SHA256:', hashlib.sha256(diff).hexdigest())
changed = subprocess.check_output(['git', 'diff', '--name-only', 'HEAD'], text=True).splitlines()
untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], text=True).splitlines()
for name in sorted(set(changed + untracked) - {capture}):
    print('Candidate', hashlib.sha256(Path(name).read_bytes()).hexdigest(), name)
PY
run() {
    echo "Command: $*"
    set +e
    "$@"
    status=$?
    set -e
    echo "Exit status: $status"
    return "$status"
}
run make check
run env PYTHONWARNINGS=error make test
run uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
run uv run --locked --all-packages pytest -q -W error \
    packages/harness_api/tests/test_launch.py \
    packages/harness_operator/tests/test_launch_handoff.py
echo 'Signed-in make test-live: NOT RUN; retained zero-AI constraint.'
echo 'Real Nomad acceptance: not rerun for this error-only fix; accepted at 301a102. No cluster resources accessed.'
echo 'PASS: explicit conflict and failed programming-error calls; normal unknown only for typed submission uncertainty; durable admission prevents redispatch.'
