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
echo 'Slice 24 cold acceptance: zero AI sessions and zero Nomad clusters.'
run git rev-parse HEAD
run git status --short
uv run --locked python - <<'PY'
import hashlib
import subprocess
from pathlib import Path
excluded = {'docs/phase4/SLICE24_EVIDENCE.md', 'docs/phase4/SLICE24_TODO.md'}
diff = subprocess.check_output(['git', 'diff', 'HEAD', '--', '.', *(':(exclude)' + path for path in sorted(excluded))])
print('Tested tracked diff SHA256 (excluding capture and progress checklist):', hashlib.sha256(diff).hexdigest())
paths = subprocess.check_output(['git', 'diff', '--name-only', 'HEAD'], text=True).splitlines()
paths += subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], text=True).splitlines()
for name in sorted(set(paths) - excluded):
    print('Candidate', hashlib.sha256(Path(name).read_bytes()).hexdigest(), name)
PY
run make check
run make test
echo '== Cold CLI/stdio proof: registration, reconnect, revocation, attribution and advisory boundary =='
run uv run --locked --all-packages pytest -q -s -W error packages/harness_mcp/tests/test_named_stdio.py
echo '== Model authority, revision/retry rules, rollback and reopening =='
run uv run --locked --all-packages pytest -q -W error \
    packages/harness_api/tests/test_registered_sessions.py \
    packages/harness_api/tests/test_delegated_definitions.py \
    packages/harness_api/tests/test_delegated_completion.py
echo '== Named launcher attachment and approvals; prepared launch/replay against local HTTP fixture =='
run uv run --locked --all-packages pytest -q -W error \
    packages/harness_operator/tests/test_ask.py -k named
run uv run --locked --all-packages pytest -q -W error \
    packages/harness_api/tests/test_launch.py -k registered
echo '== Live-answer matcher regression (offline, preserves rejection cases) =='
run uv run --locked --all-packages pytest -q -W error \
    packages/harness_operator/tests/test_goal_plan_live.py -k day_pass_answer
run git diff --check
echo 'PASS Slice 24 cold acceptance. Signed-in regressions are reported separately; no Nomad lifecycle or workload acceptance was run.'
