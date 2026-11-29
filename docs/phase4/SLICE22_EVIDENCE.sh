#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
: "${HARNESS_NOMAD_ADDR:?Select the existing local Nomad cluster}"
: "${HARNESS_SLICE22_MCP_HOST:?Select the worker-reachable MCP host}"
: "${HARNESS_SLICE22_LIVE:?Set to 1 to authorize the combined live selection}"
[[ "$HARNESS_SLICE22_LIVE" == 1 ]]
export HARNESS_NOMAD_ADDR HARNESS_SLICE22_MCP_HOST HARNESS_SLICE22_LIVE
export HARNESS_SLICE19_EXISTING_CLUSTER=1
unset HARNESS_SLICE19_DISPOSABLE HARNESS_NOMAD_TEST_CLIENT_UNIT
combined=packages/harness_operator/tests/test_worker_review_live.py::test_launched_worker_delivery_review
report_dir=$(mktemp -d /tmp/harness-slice22-report.XXXXXX)
echo "Report directory: $report_dir"
echo 'Slice 22: cold baseline is recorded separately in SLICE22_COLD_EVIDENCE.md'
git rev-parse HEAD
git status --short
uv run --locked --all-packages python - <<'PY'
import hashlib, subprocess
from pathlib import Path
excluded='docs/phase4/SLICE22_EVIDENCE.md'
diff=subprocess.check_output(['git','diff','HEAD','--','.',f':(exclude){excluded}'])
print('Tested tracked diff SHA256:',hashlib.sha256(diff).hexdigest())
paths=subprocess.check_output(['git','diff','--name-only','HEAD'],text=True).splitlines()+subprocess.check_output(['git','ls-files','--others','--exclude-standard'],text=True).splitlines()
for name in sorted(set(paths)-{excluded}):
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
run codex login status
run docker build --provenance=false --tag harness-codex-worker:slice22 --file workers/Dockerfile .
HARNESS_NOMAD_WORKER_IMAGE=$(docker image inspect --format '{{.Id}}' harness-codex-worker:slice22)
export HARNESS_NOMAD_WORKER_IMAGE
echo "Production worker image: $HARNESS_NOMAD_WORKER_IMAGE"
echo 'Combined case has not run in make test-live. Invoke exactly once by node ID; one worker AI and one fresh advisory AI.'
set +e
uv run --locked --all-packages pytest -q -s -W error -m 'live and nomad' --junitxml="$report_dir/combined.xml" "$combined"
combined_status=$?
set -e
echo "Combined live exit status: $combined_status"
# Never run the expensive node a second time, including after a failed case.
if [[ -n "${HARNESS_SLICE22_REGRESSION_REPORT:-}" ]]; then
    echo "Reusing completed signed-in regressions (combined node deselected): $HARNESS_SLICE22_REGRESSION_REPORT"
    cp -- "$HARNESS_SLICE22_REGRESSION_REPORT" "$report_dir/regressions.xml"
    regression_status=0
else
    echo "Signed-in regressions: make test-live with --deselect=$combined; combined case will not run again."
    set +e
    PYTHONWARNINGS=error PYTEST_ADDOPTS="--deselect=$combined --junitxml=$report_dir/regressions.xml" make test-live
    regression_status=$?
    set -e
fi
echo "Signed-in regression exit status: $regression_status"
uv run --locked --all-packages python - "$report_dir/combined.xml" "$report_dir/regressions.xml" <<'PY'
import sys, xml.etree.ElementTree as ET
combined, regressions = [ET.parse(p).getroot() for p in sys.argv[1:]]
cases=list(combined.iter('testcase'))
assert len(cases)==1 and cases[0].attrib['name']=='test_launched_worker_delivery_review'
assert not any(list(combined.iter(tag)) for tag in ('skipped','failure','error')), 'Combined acceptance pending: require one pass and zero skips/errors, including cleanup.'
assert all(c.attrib['name']!='test_launched_worker_delivery_review' for c in regressions.iter('testcase')), 'Combined case ran twice.'
assert not any(list(regressions.iter(tag)) for tag in ('skipped','failure','error')), 'Signed-in regressions have failures/skips.'
print(f'Combined acceptance: 1 passed, 0 skipped; signed-in regressions: {len(list(regressions.iter("testcase")))} passed; combined node selected once.')
PY
(( combined_status == 0 && regression_status == 0 ))
echo 'PASS Slice 22: exact saved delivery reviewed after cleanup, audit appended, domain writes=0; owned resource cleanup verified; developer cluster left running.'
