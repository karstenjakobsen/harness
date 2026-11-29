#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
: "${HARNESS_SLICE23_LIVE:?Set to 1 to authorize the two-session planning acceptance}"
[[ "$HARNESS_SLICE23_LIVE" == 1 ]]
planning=packages/harness_operator/tests/test_planning_live.py::test_one_planning_conversation_saves_a_tree_a_fresh_session_retrieves
combined=packages/harness_operator/tests/test_worker_review_live.py::test_launched_worker_delivery_review
report_dir=$(mktemp -d /tmp/harness-slice23-report.XXXXXX)
echo "Report directory: $report_dir"
git rev-parse HEAD
git status --short
uv run --locked --all-packages python - <<'PY'
import hashlib, subprocess
from pathlib import Path
excluded='docs/phase4/SLICE23_EVIDENCE.md'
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
echo '== Cold baseline (create_goal grant, zero AI sessions) =='
run uv run --locked --all-packages python docs/phase4/SLICE23_COLD.py 2>&1 | grep -v 'Processing request'
echo '== Offline and protocol checks =='
run make check
run env PYTHONWARNINGS=error make test
run uv tool run ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
echo '== Cold protocol proof (shipped stdio, zero AI sessions) =='
run uv run --locked --all-packages pytest -q -W error \
    packages/harness_mcp/tests/test_list_goals.py -k planning \
    packages/harness_api/tests/test_delegated_definitions.py \
    packages/harness_operator/tests/test_ask.py
echo '== Live planning acceptance: one planning session, one fresh advisory session =='
run codex login status
set +e
uv run --locked --all-packages pytest -q -s -W error -m live --junitxml="$report_dir/planning.xml" "$planning"
planning_status=$?
set -e
echo "Planning live exit status: $planning_status"
if [[ -n "${HARNESS_SLICE23_REGRESSION_REPORT:-}" ]]; then
    echo "Reusing completed signed-in regressions (planning and Nomad nodes deselected): $HARNESS_SLICE23_REGRESSION_REPORT"
    cp -- "$HARNESS_SLICE23_REGRESSION_REPORT" "$report_dir/regressions.xml"
    regression_status=0
else
    set +e
    PYTHONWARNINGS=error PYTEST_ADDOPTS="--deselect=$planning --deselect=$combined --junitxml=$report_dir/regressions.xml" make test-live
    regression_status=$?
    set -e
fi
echo "Signed-in regression exit status: $regression_status"
uv run --locked --all-packages python - "$report_dir/planning.xml" "$report_dir/regressions.xml" <<'PY'
import sys, xml.etree.ElementTree as ET
planning, regressions = [ET.parse(p).getroot() for p in sys.argv[1:]]
cases = list(planning.iter('testcase'))
name = 'test_one_planning_conversation_saves_a_tree_a_fresh_session_retrieves'
assert len(cases) == 1 and cases[0].attrib['name'] == name
assert not any(list(planning.iter(t)) for t in ('skipped', 'failure', 'error')), 'Planning acceptance pending.'
assert all(c.attrib['name'] != name for c in regressions.iter('testcase')), 'Planning case ran twice.'
assert not any(list(regressions.iter(t)) for t in ('skipped', 'failure', 'error')), 'Signed-in regressions have failures/skips.'
print(f'Planning acceptance: 1 passed, 0 skipped; signed-in regressions: {len(list(regressions.iter("testcase")))} passed.')
PY
(( planning_status == 0 && regression_status == 0 ))
echo 'PASS Slice 23: one planning grant, one recorded conversation saved the tree, fresh advisory session retrieved it; no worker, launch or Nomad.'
