#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
baseline=0b40d5f
echo "Slice 20 offline acceptance; baseline=$baseline; zero AI sessions"
git rev-parse HEAD
git status --short
make setup

preserve_evidence() {
    uv run --locked --all-packages python - "$baseline" <<'PY'
import hashlib
import subprocess
import sys
from pathlib import Path

baseline = sys.argv[1]
paths = subprocess.check_output(
    ["git", "ls-tree", "-r", "--name-only", baseline, "--", "docs"], text=True
).splitlines()
evidence = [p for p in paths if p.endswith(("_EVIDENCE.sh", "_EVIDENCE.md"))]
for path in evidence:
    actual = Path(path).read_bytes()
    assert actual == subprocess.check_output(["git", "show", f"{baseline}:{path}"]), path
    print(f"Preserved {hashlib.sha256(actual).hexdigest()}  {path}")
print(f"All {len(evidence)} historical evidence files preserved unchanged.")
PY
}
preserve_evidence
git diff --exit-code "$baseline" -- infra/nomad workers \
    packages/harness_api/src/harness_api/execution.py \
    packages/harness_api/src/harness_api/nomad_worker.py \
    packages/harness_api/src/harness_api/templates

uv run --locked --all-packages python - "$baseline" <<'PY'
import hashlib
import re
import subprocess
import sys
from pathlib import Path

diff = subprocess.check_output(["git", "diff", sys.argv[1], "--", ".", ":(exclude)docs/phase3/SLICE20_EVIDENCE.md"])
print(f"Candidate tracked diff SHA256: {hashlib.sha256(diff).hexdigest()}")
changed = subprocess.check_output(["git", "diff", "--name-only", sys.argv[1]], text=True).splitlines()
untracked = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard"], text=True).splitlines()
for path in sorted(set(changed + untracked) - {"docs/phase3/SLICE20_EVIDENCE.md"}):
    print(f"Candidate {hashlib.sha256(Path(path).read_bytes()).hexdigest()}  {path}")
guide = Path("docs/worker-handoff.md")
old = subprocess.check_output(["git", "show", f"{sys.argv[1]}:{guide}"], text=True)
new = guide.read_text()
assert len(new.splitlines()) < len(old.splitlines())
assert len(new.split()) < len(old.split())
for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", new):
    assert (guide.parent / target).exists(), target
print(f"Worker guide: {len(old.splitlines())} -> {len(new.splitlines())} lines; {len(old.split())} -> {len(new.split())} words; local links resolve.")
PY

make check
echo 'Model binding, concurrency, rollback, inspection and fresh-process HTTP acceptance'
uv run --locked --all-packages pytest -q -s -W error \
    packages/harness_api/tests/test_attempt_execution.py \
    packages/harness_api/tests/test_nomad.py
echo 'Full offline suite, including existing CLI/MCP handoff and installed wheel'
PYTHONWARNINGS=error make test
uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
preserve_evidence
echo 'Slice 20 passed: persistent destination, fresh-process observation and zero inspection writes.'
echo 'No real Nomad cluster touched. Slice 18 cold startup/teardown remains pending separately.'
