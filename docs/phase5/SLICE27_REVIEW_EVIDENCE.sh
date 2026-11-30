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

run git rev-parse HEAD
run git diff --check
run make check
run uv run --locked --all-packages pytest -q -W error -m 'not live and not nomad' \
    packages/harness_api/tests/test_launch.py \
    packages/harness_operator/tests/test_prepare_handoff.py \
    packages/harness_operator/tests/test_launch_handoff.py
run make test
