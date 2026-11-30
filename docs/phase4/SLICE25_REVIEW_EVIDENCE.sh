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
echo 'Slice 25 review: layer boundaries, registration identity, MCP errors, authority tool mapping and verification.'
run git rev-parse HEAD
run git status --short
uv run --locked python - <<'PY'
import hashlib
import subprocess
from pathlib import Path
excluded = {'docs/phase4/SLICE25_REVIEW_EVIDENCE.md', 'docs/phase4/SLICE25_TODO.md'}
diff = subprocess.check_output(['git', 'diff', 'HEAD', '--', '.', *(':(exclude)' + path for path in sorted(excluded))])
print('Tested tracked diff SHA256 (excluding review capture and progress checklist):', hashlib.sha256(diff).hexdigest())
paths = subprocess.check_output(['git', 'diff', '--name-only', 'HEAD'], text=True).splitlines()
paths += subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], text=True).splitlines()
for name in sorted(set(paths) - excluded):
    path = Path(name)
    print('Candidate', hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else 'deleted', name)
PY
run make check
run env PYTHONWARNINGS=error make test
run uv tool run --offline ty --version
run uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
run git diff --check
echo 'PASS Slice 25 review offline/protocol verification. Signed-in acceptance is captured separately. Zero AI sessions or real scheduler requests in this script; no cluster lifecycle changes.'
