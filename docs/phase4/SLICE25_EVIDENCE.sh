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
echo 'Slice 25 cold acceptance: installed register/ask/call CLI; zero AI sessions and zero real Nomad jobs.'
run git rev-parse HEAD
run git status --short
uv run --locked python - <<'PY'
import hashlib
import subprocess
from pathlib import Path
excluded = {'docs/phase4/SLICE25_EVIDENCE.md', 'docs/phase4/SLICE25_TODO.md'}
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
echo '== Separate installed CLI processes: inventory, admin registration, discovery parity, create/read/retry, audit, errors and destinations =='
run uv run --locked --all-packages pytest -q -s -W error packages/harness_operator/tests/test_call.py
echo '== Prepared launch through call: fixture-only submission and read-only replay =='
run uv run --locked --all-packages pytest -q -s -W error packages/harness_operator/tests/test_launch_handoff.py -k call_launch
echo '== Public registration identity and HTTP response contract =='
run uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_accounts.py packages/harness_api/tests/test_accounts_http.py
run git diff --check
echo 'PASS Slice 25 cold acceptance. Signed-in ask acceptance is reported separately. No Nomad lifecycle or real workload acceptance was run.'
