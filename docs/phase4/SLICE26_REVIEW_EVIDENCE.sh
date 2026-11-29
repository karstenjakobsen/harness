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

echo 'Slice 26 review: reject raw non-object workspace input before FastMCP decoding; retain the retry key for a corrected request.'
run git rev-parse HEAD
run git status --short
run sha256sum CATALOG.md packages/harness_mcp/src/harness_mcp/server.py \
    packages/harness_mcp/tests/test_named_stdio.py \
    packages/harness_operator/tests/test_call.py \
    docs/phase4/SLICE26_REVIEW_EVIDENCE.sh
run make check
run make test
run uv run --locked --all-packages pytest -q -s -W error \
    packages/harness_mcp/tests/test_named_stdio.py \
    packages/harness_operator/tests/test_call.py \
    -k 'delegation_advisory or delegate_and_second'
run git diff --check
echo 'PASS Slice 26 review cold checks. Signed-in make test-live is reported separately; no real worker/Nomad or Kiro UI run.'
