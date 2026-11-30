#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

case "${1:-}" in
    --images)
        # Probe only acceptance-owned build artifacts; no Nomad service or job changes.
        .venv/bin/python - <<'PY'
import hashlib
import json
import shutil
import subprocess
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from harness_api import WorkerOptions

root = Path.cwd()
names = ("Dockerfile", "Dockerfile.Kiro", "worker_runtime.py", "kiro_worker.py", "codex_worker.py")
digest = hashlib.sha256(b"".join((root / "workers" / name).read_bytes() for name in names)).hexdigest()[:12]
docker = ["docker", "--host", "unix:///var/run/docker.sock"]
with TemporaryDirectory(prefix="harness-slice29-images-") as temporary:
    context = Path(temporary)
    (context / "workers").mkdir()
    for name in names:
        shutil.copy2(root / "workers" / name, context / "workers" / name)
    for worker, dockerfile in (("kiro", "Dockerfile.Kiro"), ("codex", "Dockerfile")):
        tag = f"harness-slice29-{worker}:{digest}"
        subprocess.run([*docker, "build", "--provenance=false", "--tag", tag,
                        "--file", str(context / "workers" / dockerfile), str(context)], check=True)
        image_id = subprocess.run([*docker, "image", "inspect", "--format", "{{.Id}}", tag],
                                  check=True, capture_output=True, text=True).stdout.strip()
        result = subprocess.run([*docker, "run", "--rm", "--pull=never", "--network=none",
                                 "--entrypoint", "harness-worker", image_id, "options"],
                                check=True, capture_output=True, text=True, timeout=40)
        catalog = json.loads(result.stdout)
        assert catalog["worker"] == worker
        # This is a local image-ID probe, not a claim about registry delivery or placement.
        options = WorkerOptions(image=f"local-worker@{image_id}",
                                observed_at=datetime.now(UTC).isoformat(), **catalog)
        print(json.dumps({"worker": worker, "tag": tag, "image_id": image_id,
                          "source": options.source, "models": len(options.models),
                          "defaults": options.defaults, "network": "none",
                          "provider_credentials": "none"}), flush=True)
PY
        exit
        ;;
    ""|--kiro|--live) ;;
    *) echo 'Usage: SLICE29_EVIDENCE.sh [--images|--kiro|--live]' >&2; exit 2 ;;
esac

echo 'Slice 29 source revision and working changes'
git rev-parse HEAD
git status --short

# Catalog imports require committed Git objects. Commit only an isolated source snapshot.
acceptance_snapshot=$(mktemp -d /tmp/harness-slice29-source.XXXXXXXX)
trap 'rm -rf -- "$acceptance_snapshot"' EXIT
.venv/bin/python - "$acceptance_snapshot" <<'PY'
import shutil
import subprocess
import sys
from pathlib import Path

root, snapshot = Path.cwd(), Path(sys.argv[1])
names = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                       check=True, capture_output=True).stdout.decode().split("\0")
for name in filter(None, names):
    if name == "docs/phase5/SLICE29_EVIDENCE.md":
        continue
    source, target = root / name, snapshot / name
    if source.is_file() or source.is_symlink():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target, follow_symlinks=False)
for args in (["init", "-q"], ["add", "."],
             ["-c", "user.name=Harness acceptance", "-c", "user.email=acceptance@localhost",
              "-c", "commit.gpgsign=false", "commit", "-qm", "Slice 29 acceptance snapshot"]):
    subprocess.run(["git", "-C", str(snapshot), *args], check=True)
print("Committed acceptance snapshot:", subprocess.run(["git", "-C", str(snapshot), "rev-parse", "HEAD"],
                                                        check=True, capture_output=True, text=True).stdout.strip())
PY
export PYTHONPATH="$acceptance_snapshot/packages/harness_api/src:$acceptance_snapshot/packages/harness_mcp/src:$acceptance_snapshot/packages/harness_operator/src"

make check
if [[ ${1:-} == --kiro ]]; then
    uv run --locked --all-packages pytest -q -s -m kiro packages/harness_operator/tests/test_worker_options_kiro.py
else
    if [[ ${1:-} != --live ]]; then
        make test
    fi
    make test-live
fi
bash -n docs/phase5/SLICE29_EVIDENCE.sh
git diff --check
echo 'Slice 29 fixture dispatch is verified separately from real worker delivery and provider entitlement.'
