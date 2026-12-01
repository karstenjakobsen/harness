"""Undo infra/setup.py: remove the worker MCP project, tear down local Nomad and delete workspace state.

Keeps .harness/credentials so infra/setup.py --replace can check or rotate saved keys.
Run from the Harness checkout: python infra/reset_env.py [--workspace DIR]
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from setup import worker_compose

STATE = (
    "nomad",
    "runtime",
    "scratch",
    "worker-runtime",
    "workspaces",
    "worker-options.json",
    "worker-runtime.json",
    *(f"goals.sqlite3{suffix}" for suffix in ("", "-wal", "-shm", "-journal")),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    workspace = parser.parse_args().workspace.resolve()
    checkout = Path(__file__).resolve().parents[1]

    compose, env = worker_compose(workspace)
    print(f"Harness reset\n  {workspace}", file=sys.stderr)

    print(f"  > Remove worker MCP project {compose[3]}", file=sys.stderr)
    if subprocess.run(
        [*compose, "down", "--remove-orphans"], env={**os.environ, **env}, check=False
    ).returncode:
        print(
            "Error: worker MCP teardown failed; state left in place.", file=sys.stderr
        )
        return 1

    print("  > Tear down local Nomad and its registry", file=sys.stderr)
    if subprocess.run(
        [checkout / "infra/nomad/cluster.sh", "down"], cwd=checkout, check=False
    ).returncode:
        print(
            "Error: Nomad teardown failed; workspace state left in place.",
            file=sys.stderr,
        )
        return 1
    subprocess.run(["systemctl", "--user", "reset-failed", "harness-*"], check=False)

    print("  > Delete workspace runtime state and database", file=sys.stderr)
    area = workspace / ".harness"
    for name in STATE:
        path = area / name
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    print("\nReset complete. Run: make setup SETUP_ARGS=--replace")
    return 0


if __name__ == "__main__":
    sys.exit(main())
