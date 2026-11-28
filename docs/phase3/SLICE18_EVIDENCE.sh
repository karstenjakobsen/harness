#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
root=$(pwd -P)
baseline=835581d
nomad_started=0
goal_workspace=
failed=0
echo "Acceptance checkout: $root (baseline $baseline)"

cleanup() {
    local status=$?
    trap - EXIT
    if [[ -n $goal_workspace ]]; then rm -rf -- "$goal_workspace"; fi
    if (( nomad_started )); then
        make nomad-down || status=1
        infra/nomad/cluster.sh assert-down || status=1
    fi
    exit "$status"
}
trap cleanup EXIT

echo 'Historical evidence and retained production interfaces'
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
    original = subprocess.check_output(["git", "show", f"{baseline}:{path}"])
    assert Path(path).read_bytes() == original, path
for path in ("dev/phase2", "dev/worker", "dev/nomad"):
    assert not Path(path).exists(), path
print(f"{len(evidence)} historical evidence files preserved byte-for-byte at their original paths.")
PY
git diff --exit-code "$baseline" -- packages/harness_api/src packages/harness_mcp/src packages/harness_operator/src
for entrypoint in codex_worker.py kiro_worker.py worker_runtime.py; do
    git show "$baseline:dev/worker/$entrypoint" | cmp - "workers/$entrypoint"
done
bash -n infra/nomad/cluster.sh docs/phase3/SLICE18_EVIDENCE.sh

echo 'Offline package checks (including one installed-wheel rendering check)'
make check
PYTHONWARNINGS=error make test

echo 'README goal example: owner CLI, no AI session'
python_path=$(uv run --locked --package harness-operator python -c 'import sys; print(sys.executable)')
operator_cli="$(dirname -- "$python_path")/operator"
goal_workspace=$(mktemp -d)
(
    cd -- "$goal_workspace"
    "$operator_cli" goal create --title "Draft the library guide" \
        --duration one_time --assessment-type judgment \
        --success-criteria "The owner has reviewed the guide." > goal.json
    "$operator_cli" goal list > list.json
    "$operator_cli" goal show 1 > show.json
    "$python_path" - <<'PY'
import json
from pathlib import Path
goal = json.loads(Path("goal.json").read_text())
assert goal["id"] == 1 and goal["revision"] == 1
assert goal["title"] == "Draft the library guide" and goal["status"] == "active"
assert json.loads(Path("show.json").read_text()) == goal
listed, = json.loads(Path("list.json").read_text())
assert all(goal[key] == value for key, value in listed.items())
print("README create/list/show example passed in an empty workspace with zero AI sessions.")
PY
)
rm -rf -- "$goal_workspace"
goal_workspace=

echo 'Worker image builds (no AI sessions)'
if make worker-image WORKER_IMAGE=harness-codex-worker:slice18; then
    docker image inspect --format 'Codex image: {{.Id}}' harness-codex-worker:slice18
else
    echo 'FAILED: Codex image build.' >&2
    failed=1
fi
if docker build --provenance=false --tag harness-kiro-worker:slice18 --file workers/Dockerfile.Kiro .; then
    docker image inspect --format 'Kiro image: {{.Id}}' harness-kiro-worker:slice18
else
    echo 'FAILED: Kiro image build.' >&2
    failed=1
fi

echo 'Real Nomad acceptance: disposable checkout and cold-start preflight'
if [[ ${HARNESS_SLICE18_DISPOSABLE:-0} != 1 || ! -f .git ]]; then
    echo 'BLOCKED: run in a disposable worktree with HARNESS_SLICE18_DISPOSABLE=1; no cluster touched.'
    failed=1
elif ! infra/nomad/cluster.sh assert-down; then
    echo 'BLOCKED: cold-start check failed; existing resources left untouched, no teardown invoked.'
    failed=1
elif ! "$python_path" - <<'PY'
import socket
for port in range(14646, 14652):
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError as error:
            raise SystemExit(f"BLOCKED: local Nomad port {port} unavailable ({error}); leave the existing developer cluster running.")
print("Reserved ports are free.")
PY
then
    echo 'Existing developer cluster left running; no startup or teardown invoked.'
    failed=1
else
    # A passed preflight gives this run ownership of its checkout's startup,
    # including resources created before a startup error. No preflight failure
    # can set this flag or trigger teardown.
    nomad_started=1
    make nomad-up
    infra/nomad/cluster.sh identity
    make test-nomad
    make nomad-down
    infra/nomad/cluster.sh assert-down
    nomad_started=0
fi
exit "$failed"
