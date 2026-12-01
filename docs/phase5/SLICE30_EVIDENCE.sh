#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

printf 'Slice 30 acceptance. Candidate base: '
git rev-parse HEAD
git status --short

case "${1:---offline}" in
    --offline)
        status=0
        set -x
        make check || status=$?
        make test || status=$?
        uv run --locked --all-packages pytest -s -q -m 'not live and not nomad' \
            packages/harness_operator/tests/test_slice30.py || status=$?
        exit "$status"
        ;;
    --live)
        set -x
        make test-live
        ;;
    --nomad)
        if [[ ${HARNESS_SLICE30_DISPOSABLE:-0} != 1 || ! -f .git ]]; then
            echo 'BLOCKED: run --nomad from a disposable Git worktree with HARNESS_SLICE30_DISPOSABLE=1.'
            exit 1
        fi
        if ! infra/nomad/cluster.sh assert-down; then
            echo 'BLOCKED: assert-down failed. No cluster startup or teardown attempted.'
            exit 1
        fi
        if ! python3 - <<'PY'
import socket

for port in range(14646, 14652):
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError as error:
            raise SystemExit(f"BLOCKED: reserved Nomad port {port} is unavailable ({error}).")
PY
        then
            echo 'No cluster startup or teardown attempted. Leave the existing cluster running.'
            exit 1
        fi

        image_tag="harness-slice30-fixture:run-$BASHPID"
        started=0
        cleanup() {
            local status=$?
            trap - EXIT
            if (( started )); then
                make nomad-down || status=1
                infra/nomad/cluster.sh assert-down || status=1
            fi
            if docker image inspect "$image_tag" >/dev/null 2>&1; then
                docker image rm "$image_tag" || status=1
            fi
            exit "$status"
        }
        trap cleanup EXIT
        docker build --provenance=false --tag "$image_tag" packages/harness_api/tests/fixtures/slice19
        export HARNESS_NOMAD_WORKER_IMAGE
        HARNESS_NOMAD_WORKER_IMAGE=$(docker image inspect --format '{{.Id}}' "$image_tag")
        export HARNESS_NOMAD_ADDR=http://127.0.0.1:14646
        export HARNESS_SLICE19_DISPOSABLE=1
        started=1
        make nomad-up
        uv run --locked --all-packages pytest -s -q \
            packages/harness_operator/tests/test_slice30.py::test_nomad_exit_without_submission_survives_cleanup
        ;;
    *)
        echo "Usage: $0 [--offline|--live|--nomad]" >&2
        exit 2
        ;;
esac
