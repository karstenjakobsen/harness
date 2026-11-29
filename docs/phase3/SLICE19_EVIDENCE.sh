#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
root=$(pwd -P)
baseline=8ac6200
nomad_started=0

cleanup() {
    local status=$?
    trap - EXIT
    if (( nomad_started )); then
        make nomad-down || status=1
        infra/nomad/cluster.sh assert-down || status=1
    fi
    exit "$status"
}
trap cleanup EXIT

echo "Slice 19 acceptance checkout: $root (baseline $baseline)"
uv run --locked --all-packages python - "$baseline" <<'PY'
import subprocess
import sys
from pathlib import Path
baseline = sys.argv[1]
paths = subprocess.check_output(
    ["git", "ls-tree", "-r", "--name-only", baseline, "--", "docs"], text=True
).splitlines()
evidence = [p for p in paths if p.endswith(("_EVIDENCE.sh", "_EVIDENCE.md"))]
for path in evidence:
    assert Path(path).read_bytes() == subprocess.check_output(["git", "show", f"{baseline}:{path}"]), path
print(f"{len(evidence)} historical evidence files preserved unchanged.")
PY
git diff --exit-code "$baseline" -- packages/harness_api/src/harness_api/execution.py packages/harness_api/src/harness_api/schema.sql packages/harness_api/src/harness_api/nomad_worker.py packages/harness_api/src/harness_api/templates
bash -n infra/nomad/cluster.sh docs/phase3/SLICE19_EVIDENCE.sh
sh -n packages/harness_api/tests/fixtures/slice19/worker.sh

echo 'Offline checks (including focused worker/generic HTTP cases and installed wheel)'
make check
PYTHONWARNINGS=error make test

echo 'Fresh Slice 19 deterministic fixture image (zero AI sessions)'
docker build --provenance=false --tag harness-slice19-worker:local packages/harness_api/tests/fixtures/slice19
image=$(docker image inspect --format '{{.Id}}' harness-slice19-worker:local)
echo "Fixture image: $image"

echo 'Slice 18 relocated-cluster acceptance: cold-start prerequisite'
if [[ ${HARNESS_SLICE19_DISPOSABLE:-0} != 1 || ! -f .git ]]; then
    echo 'BLOCKED: use a disposable worktree and HARNESS_SLICE19_DISPOSABLE=1; no cluster touched.'
    exit 1
fi
if ! infra/nomad/cluster.sh assert-down; then
    echo 'BLOCKED: assert-down failed. Existing resources left untouched; no teardown invoked.'
    exit 1
fi
echo 'Disposable checkout assert-down passed before startup.'
if ! uv run --locked --all-packages python - <<'PY'
import socket
for port in range(14646, 14652):
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError as error:
            raise SystemExit(f"BLOCKED: local Nomad port {port} unavailable ({error}); leave the developer cluster running.")
print("Reserved cluster ports are free.")
PY
then
    echo 'Slice 18 cold-start and Slice 19 worker placement remain pending. No startup or teardown invoked.'
    exit 1
fi

# This flag is enabled only after both prerequisites, before attempting startup,
# so failure cleanup covers partial startup without adopting existing resources.
nomad_started=1
make nomad-up
identity=$(infra/nomad/cluster.sh identity)
echo "$identity"
unit=$(printf '%s\n' "$identity" | sed -n 's/.*client_unit=\([^ ]*\).*/\1/p')
[[ -n $unit ]]
unit_link="$XDG_RUNTIME_DIR/systemd/user/$unit"
[[ $unit_link -ef "$root/infra/nomad/harness-nomad-client@.service" ]]
grep -F -- "HARNESS_NOMAD_DIR=$root/infra/nomad" "$unit_link.d/checkout.conf"
export HARNESS_NOMAD_TEST_CLIENT_UNIT="$unit"
unset HARNESS_NOMAD_WORKER_IMAGE
echo 'Relocated cluster ready; generic backend acceptance (worker fixture cases intentionally not enabled yet)'
make test-nomad

echo 'Slice 19 worker submission acceptance: fresh volumes, concurrent starts, conflicts and stop'
export HARNESS_NOMAD_WORKER_IMAGE="$image"
HARNESS_NOMAD_ADDR=http://127.0.0.1:14646 uv run --locked --all-packages pytest -q -s -W error \
    -m nomad packages/harness_api/tests/test_nomad_worker_live.py

echo 'Relocated-cluster teardown: only resources created by this run'
make nomad-down
infra/nomad/cluster.sh assert-down
nomad_started=0
echo 'Slice 18 relocated-cluster lifecycle and Slice 19 worker acceptance passed separately; zero AI sessions.'
