#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
echo 'Slice 22 review: deterministic model/audit and shipped stdio checks; no AI sessions'
git rev-parse HEAD
git status --short
uv run --locked --all-packages python - <<'PY'
import hashlib, subprocess
from pathlib import Path
capture='docs/phase4/SLICE22_REVIEW_EVIDENCE.md'
diff=subprocess.check_output(['git','diff','HEAD','--','.',f':(exclude){capture}'])
print('Tested tracked diff SHA256:',hashlib.sha256(diff).hexdigest())
paths=subprocess.check_output(['git','diff','--name-only','HEAD'],text=True).splitlines()+subprocess.check_output(['git','ls-files','--others','--exclude-standard'],text=True).splitlines()
for name in sorted(set(paths)-{capture}):
    print('Candidate',hashlib.sha256(Path(name).read_bytes()).hexdigest(),name)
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
run uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_work_review.py packages/harness_operator/tests/test_worker_review.py
echo 'Signed-in regressions and combined live acceptance: not rerun for these deterministic audit/read fixes. Their prior captures remain unchanged; combined worker/advisory case was not repeated.'
echo 'PASS: content hashes/representation verified before audit projection; timestamps follow observation; owner reads do not reserve a writer; recorded reads retain audit and no domain writes.'
