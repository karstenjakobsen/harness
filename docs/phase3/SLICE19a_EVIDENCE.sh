#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
: "${HARNESS_NOMAD_ADDR:?Select the existing cluster explicitly, e.g. http://127.0.0.1:14646}"
export HARNESS_NOMAD_ADDR
export HARNESS_SLICE19_EXISTING_CLUSTER=1
unset HARNESS_SLICE19_DISPOSABLE HARNESS_NOMAD_TEST_CLIENT_UNIT

echo 'Slice 19a: existing-cluster worker acceptance; zero AI sessions'
echo "Selected cluster: $HARNESS_NOMAD_ADDR"
git rev-parse HEAD
git status --short
make setup
uv run --locked --all-packages python - <<'PY'
import hashlib
import subprocess
from pathlib import Path

revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
paths = subprocess.check_output(
    ["git", "ls-tree", "-r", "--name-only", revision, "--", "docs"], text=True
).splitlines()
historical = [p for p in paths if p.endswith(("_EVIDENCE.sh", "_EVIDENCE.md"))
              and "/SLICE19a_EVIDENCE." not in p]
for path in [*historical, "infra/nomad/cluster.sh"]:
    content = Path(path).read_bytes()
    assert content == subprocess.check_output(["git", "show", f"{revision}:{path}"]), path
    print(f"Preserved {hashlib.sha256(content).hexdigest()}  {path}")
diff = subprocess.check_output(["git", "diff", "HEAD", "--", ".", ":(exclude)docs/phase3/SLICE19a_EVIDENCE.md"])
print(f"Candidate tracked diff SHA256: {hashlib.sha256(diff).hexdigest()}")
changed = subprocess.check_output(["git", "diff", "--name-only", "HEAD"], text=True).splitlines()
untracked = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard"], text=True).splitlines()
for path in sorted(set(changed + untracked) - {"docs/phase3/SLICE19a_EVIDENCE.md"}):
    print(f"Candidate {hashlib.sha256(Path(path).read_bytes()).hexdigest()}  {path}")
print(f"{len(historical)} historical evidence files preserved unchanged.")
PY

echo 'Offline backend regression, warnings treated as errors'
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_nomad.py

readiness() {
    uv run --locked --all-packages python - <<'PY'
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, "packages/harness_api/tests")
from test_nomad_worker_live import ready_client

try:
    ready_client(os.environ["HARNESS_NOMAD_ADDR"])
    daemon_host = subprocess.check_output(["docker", "info", "--format", "{{.Name}}"], text=True).strip()
    endpoint = os.environ.get("DOCKER_HOST") or subprocess.check_output(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], text=True
    ).strip()
    assert endpoint.startswith("unix://"), "Select the local Docker socket for host-volume tests."
    with TemporaryDirectory(prefix="slice19a-readiness-") as directory:
        path = Path(directory) / "writable"
        path.write_text("task UID can write host paths")
        assert path.stat().st_uid == os.getuid()
    print(f"Docker daemon={daemon_host} endpoint={endpoint}; host filesystem writable for UID:GID {os.getuid()}:{os.getgid()}")
except Exception as error:
    raise SystemExit(f"BLOCKED: existing-cluster readiness: {error}; existing workloads left untouched.") from error
PY
}
readiness

echo 'Build the existing deterministic fixture (no provider or MCP calls)'
fixture_tag="harness-slice19-worker:slice19a-$(date +%s)-$$"
docker build --provenance=false --tag "$fixture_tag" packages/harness_api/tests/fixtures/slice19
HARNESS_NOMAD_WORKER_IMAGE=$(docker image inspect --format '{{.Id}}' "$fixture_tag")
export HARNESS_NOMAD_WORKER_IMAGE
echo "Fixture image: $HARNESS_NOMAD_WORKER_IMAGE tag=$fixture_tag"

report_dir=$(mktemp -d /tmp/harness-slice19a-report.XXXXXX)
trap 'rm -rf -- "$report_dir"' EXIT
set +e
uv run --locked --all-packages pytest -q -s -W error --junitxml="$report_dir/worker.xml" \
    packages/harness_api/tests/test_nomad_worker_live.py::test_concurrent_worker_start_retained_retry_and_conflicts \
    packages/harness_api/tests/test_nomad_worker_live.py::test_running_worker_stop
test_status=$?
readiness
readiness_status=$?
set -e
echo "Worker pytest exit status: $test_status; post-run readiness exit status: $readiness_status"
uv run --locked --all-packages python - "$report_dir/worker.xml" <<'PY'
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
cases = list(root.iter("testcase"))
expected = {"test_concurrent_worker_start_retained_retry_and_conflicts", "test_running_worker_stop"}
assert len(cases) == 2 and {case.attrib["name"] for case in cases} == expected, "Require exactly the two worker cases."
assert not any(list(root.iter(tag)) for tag in ("skipped", "failure", "error")), "Acceptance requires 2 passed and zero skips, failures or errors (including cleanup)."
print("Worker acceptance: 2 passed, 0 skipped; both test-owned resource cleanups verified.")
PY
(( test_status == 0 && readiness_status == 0 ))
echo 'Slice 19 worker acceptance passed; existing cluster remains ready. Slice 18 cold startup/teardown pending separately.'
