#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
: "${HARNESS_NOMAD_ADDR:?Select an existing ready local Nomad cluster explicitly}"
export HARNESS_NOMAD_ADDR HARNESS_SLICE19_EXISTING_CLUSTER=1
unset HARNESS_SLICE19_DISPOSABLE HARNESS_NOMAD_TEST_CLIENT_UNIT

echo 'Slice 21: recorded stdio launch, one deterministic allocation per acceptance case, zero AI sessions'
git rev-parse HEAD
git status --short
uv run --locked --all-packages python - <<'PY'
import hashlib
import subprocess
from pathlib import Path

excluded = {'docs/phase4/SLICE21_EVIDENCE.md'}
diff = subprocess.check_output(['git', 'diff', 'HEAD', '--', '.', ':(exclude)docs/phase4/SLICE21_EVIDENCE.md'])
print('Tested tracked diff SHA256:', hashlib.sha256(diff).hexdigest())
changed = subprocess.check_output(['git', 'diff', '--name-only', 'HEAD'], text=True).splitlines()
untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], text=True).splitlines()
for name in sorted(set(changed + untracked) - excluded):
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
run make setup
run make check
run env PYTHONWARNINGS=error make test
run uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
run uv run --locked --all-packages pytest -q -s -W error \
    packages/harness_api/tests/test_launch.py \
    packages/harness_operator/tests/test_launch_handoff.py

echo 'Signed-in make test-live: NOT RUN; this slice requires zero AI sessions.'
echo 'Existing-cluster acceptance only: no startup, teardown or lifecycle transition.'
readiness() {
    uv run --locked --all-packages python - <<'PY'
import os
import subprocess
import sys
sys.path.insert(0, 'packages/harness_api/tests')
from test_nomad_worker_live import ready_client
ready_client(os.environ['HARNESS_NOMAD_ADDR'])
endpoint = os.environ.get('DOCKER_HOST') or subprocess.check_output(
    ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'], text=True).strip()
assert endpoint.startswith('unix://'), 'Select the local Docker socket for host-volume acceptance.'
print('Local Docker endpoint:', endpoint)
PY
}
run readiness
fixture_tag="harness-slice21-worker:acceptance-$(date +%s)-$$"
run docker build --provenance=false --tag "$fixture_tag" packages/harness_api/tests/fixtures/slice19
HARNESS_NOMAD_WORKER_IMAGE=$(docker image inspect --format '{{.Id}}' "$fixture_tag")
export HARNESS_NOMAD_WORKER_IMAGE
echo "Fixture image: $HARNESS_NOMAD_WORKER_IMAGE tag=$fixture_tag"
report_dir=$(mktemp -d /tmp/harness-slice21-report.XXXXXX)
trap 'rm -rf -- "$report_dir"' EXIT
set +e
uv run --locked --all-packages pytest -q -s -W error --junitxml="$report_dir/launch.xml" \
    packages/harness_api/tests/test_launch_nomad.py::test_recorded_stdio_launch_one_real_worker
acceptance_status=$?
readiness
readiness_status=$?
set -e
echo "Real acceptance exit status: $acceptance_status; post-cleanup readiness exit status: $readiness_status"
uv run --locked --all-packages python - "$report_dir/launch.xml" <<'PY'
import sys
import xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
cases = list(root.iter('testcase'))
assert len(cases) == 1 and cases[0].attrib['name'] == 'test_recorded_stdio_launch_one_real_worker'
assert not any(list(root.iter(tag)) for tag in ('skipped', 'failure', 'error'))
print('Real acceptance: 1 passed, 0 skipped; existing fixture owned-resource cleanup verified.')
PY
(( acceptance_status == 0 && readiness_status == 0 ))
echo 'PASS: one authorized recorded stdio call -> one real allocation; fresh-process lookup; denied scheduler requests=0; cleanup verified. Developer cluster remains ready. Slice 18 lifecycle acceptance remains separate and pending.'
