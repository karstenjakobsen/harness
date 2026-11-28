#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

uv run --locked --all-packages pytest -q -s -W error \
    packages/harness_api/tests/test_nomad_worker.py \
    packages/harness_api/tests/test_architecture.py \
    dev/phase2/test_slice17.py
