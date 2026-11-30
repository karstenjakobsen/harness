#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

if [[ ${1:-} != --real ]]; then
    echo 'Slice 28 offline verification'
    git rev-parse HEAD
    make install
    make check
    make test
    uv run --locked --all-packages pytest -q -W error packages/harness_operator/tests/test_setup.py
    bash -n infra/nomad/cluster.sh docs/phase5/SLICE28_EVIDENCE.sh
    docker compose --file infra/nomad/compose.yaml --profile workers config --quiet
    git diff --check
    exit
fi

echo 'Slice 28 real worker handoff preflight'
if [[ ${HARNESS_SLICE28_DISPOSABLE:-} != 1 || ! -f .git ]]; then
    echo 'BLOCKED: run --real from a disposable Git worktree with HARNESS_SLICE28_DISPOSABLE=1.'
    exit 1
fi
make install
if ! infra/nomad/cluster.sh assert-down; then
    echo 'BLOCKED: cluster resources predate this run. No startup or teardown invoked.'
    exit 1
fi
.venv/bin/python - <<'PY'
import socket
occupied = []
for port in range(14646, 14653):
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError:
            occupied.append(port)
if occupied:
    raise SystemExit(
        f"BLOCKED: reserved loopback ports unavailable: {occupied}. "
        "No startup or teardown invoked."
    )
print("Disposable checkout is down and reserved ports are free.")
PY
if [[ -z ${KIRO_API_KEY:-} || -z ${OPENAI_API_KEY:-} ]]; then
    echo 'BLOCKED: real acceptance requires KIRO_API_KEY and OPENAI_API_KEY.'
    exit 1
fi

root=$(pwd -P)
base=$(mktemp -d "$root/.harness/slice28.XXXXXXXX")
cli="$root/.venv/bin/operator"
cluster_attempted=0

cleanup() {
    local status=$? service_failed=0 workspace unit properties
    trap - EXIT
    for workspace in "$base/kiro" "$base/codex"; do
        unit="harness-worker-mcp-$(printf '%s' "$workspace" | sha256sum | cut -c1-16).service"
        properties=$(systemctl --user show "$unit" --property=LoadState,WorkingDirectory,Description,Transient) || true
        if [[ $properties == *'LoadState=not-found'* ]]; then continue; fi
        if grep -Fxq "WorkingDirectory=$workspace" <<<"$properties" &&
            grep -Fxq 'Description=Harness workspace worker MCP' <<<"$properties" &&
            grep -Fxq 'Transient=yes' <<<"$properties"; then
            systemctl --user stop "$unit" || service_failed=1
        else
            echo "Cannot verify ownership of $unit. Retaining $workspace." >&2
            service_failed=1
        fi
    done
    if (( cluster_attempted )); then
        make nomad-down || status=1
        infra/nomad/cluster.sh assert-down || status=1
    fi
    if (( service_failed )); then
        status=1
    else
        rm -rf -- "$base"
    fi
    exit "$status"
}
trap cleanup EXIT

call() { "$cli" call --workspace "$workspace" --operator builder "$@"; }

for worker in kiro codex; do
    workspace="$base/$worker"
    mkdir "$workspace"
    cluster_attempted=1
    setup_args=(--workspace "$workspace")
    model=claude-sonnet-4.6
    if [[ $worker == codex ]]; then
        setup_args+=(--worker codex)
        model=gpt-5.4
    fi
    "$cli" setup "${setup_args[@]}"
    "$cli" register --workspace "$workspace" builder
    goal=$(call create_goal --json '{"title":"Write a local worker acceptance file","retry_key":"goal"}' | jq -er .goal_id)
    item=$(call delegate_work --json "$(jq -n --argjson id "$goal" '{
        goal_id: $id, expected_revision: 1, retry_key: "slice28-brief",
        brief: "Write result.txt containing the exact line slice28-worker-ready and submit it with the worker MCP tool.",
        workspace_input: {source_path: null, base_sha: null}
    }')" | jq -er .id)
    attempt=$(call prepare_attempt --json "$(jq -n --argjson id "$item" --arg worker "$worker" --arg model "$model" '{
        work_item_id: $id, worker: $worker, model: $model, effort: "low", retry_key: "slice28-attempt"
    }')" | jq -er .attempt_id)
    attempt_args=$(jq -n --arg id "$attempt" '{attempt_id: $id}')
    launch=$(call launch_attempt --json "$attempt_args")
    jq -e '.launch.outcome == "confirmed"' <<<"$launch"
    goal_args=$(jq -n --argjson id "$goal" '{goal_id: $id}')

    # Reuse setup while the admitted attempt is still eligible to run.
    before=$(sha256sum "$workspace/.harness/worker-runtime.json")
    "$cli" setup "${setup_args[@]}"
    [[ $(sha256sum "$workspace/.harness/worker-runtime.json") == "$before" ]]

    artifact=null
    deadline=$((SECONDS + 300))
    while (( SECONDS < deadline )); do
        work=$(call get_goal_work --json "$goal_args")
        artifact=$(jq -r --arg id "$attempt" '.items[].attempts[] | select(.id == $id) | .artifact.id' <<<"$work")
        if [[ -n $artifact && $artifact != null ]]; then break; fi
        sleep 3
    done
    if [[ -z $artifact || $artifact == null ]]; then
        call inspect_attempt_execution --json "$attempt_args"
        echo "$worker did not submit an artifact before the deadline." >&2
        exit 1
    fi
    call read_work_artifact --json "$(jq -n --argjson id "$artifact" '{artifact_id: $id}')" |
        jq -e '.artifact.relative_path == "result.txt" and (.text | rtrimstr("\n")) == "slice28-worker-ready"'
    call get_goal_tree --json "$goal_args" | jq -e '.goals[0].status == "draft"'
    echo "$worker delivered artifact $artifact through worker MCP for attempt $attempt."
done
