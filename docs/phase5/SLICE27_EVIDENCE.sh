#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

run() {
    local status=0
    printf 'Command: %s\n' "$*"
    "$@" || status=$?
    printf 'Exit status: %s\n' "$status"
    return "$status"
}

echo 'Slice 27 cold acceptance (local scheduler fixture, no real Nomad or model sessions)'
run git rev-parse HEAD
uv run --locked python - <<'PY'
import hashlib
import subprocess
from pathlib import Path

excluded = {"docs/phase5/SLICE27_EVIDENCE.md", "docs/phase5/SLICE27_TODO.md"}
paths = subprocess.check_output(["git", "diff", "--name-only", "HEAD"], text=True).splitlines()
paths += subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard"], text=True).splitlines()
for name in sorted(set(paths) - excluded):
    path = Path(name)
    print("Candidate", hashlib.sha256(path.read_bytes()).hexdigest(), name)
PY
run make check
run make test
run uv run --locked --all-packages pytest -q -s -W error -m 'not live' packages/harness_operator/tests/test_prepare_handoff.py
run git diff --check
