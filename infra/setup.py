"""Prepare local workers: Nomad, images, worker MCP (Compose), runtime files and the planner operator.

Run from the activated Harness environment: python infra/setup.py [--workspace DIR] [--worker kiro|codex]
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from harness_api import (
    ADMIN_USER_ID,
    DATABASE_PATH,
    AccountConflictError,
    LaunchPreparationError,
    OperatorAPI,
    WorkAPI,
    WorkerOptions,
    WorkerRuntime,
    WorkspaceStorageError,
)

NOMAD_ADDRESS = "http://127.0.0.1:14646"
REGISTRY = "127.0.0.1:14652"
PROVIDERS = {"kiro": "KIRO_API_KEY", "codex": "OPENAI_API_KEY"}
DOCKER_SOCKET = "unix:///var/run/docker.sock"


class SetupError(RuntimeError):
    pass


def _run(*args: str, error: str, env: dict[str, str] | None = None) -> str:
    env = {**os.environ, **(env or {})}
    for key in (*PROVIDERS.values(), "CODEX_API_KEY"):
        env.pop(key, None)
    try:
        result = subprocess.run(
            args,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=1800,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SetupError(error) from exc
    if result.returncode:
        raise SetupError(error)
    return result.stdout.strip()


def _preflight(checkout: Path) -> str:
    if sys.platform != "linux":
        raise SetupError("Local worker setup requires Linux.")
    if not (checkout / "infra/nomad/cluster.sh").is_file():
        raise SetupError("Run infra/setup.py from the Harness checkout.")
    for tool in (
        "bash",
        "docker",
        "systemctl",
        "curl",
        "jq",
        "flock",
        "sha256sum",
    ):
        if not shutil.which(tool):
            raise SetupError(f"Install {tool} and ensure it is on PATH.")
    if not os.environ.get("XDG_RUNTIME_DIR"):
        raise SetupError(
            "Run setup from a systemd user session with XDG_RUNTIME_DIR set."
        )
    _run(
        "systemctl",
        "--user",
        "show",
        "--property=Version",
        error="Cannot reach the systemd user manager. Run setup in your Linux user session.",
    )
    endpoint = (
        os.environ.get("DOCKER_HOST") if not os.environ.get("DOCKER_CONTEXT") else None
    )
    if not endpoint:
        endpoint = _run(
            "docker",
            "context",
            "inspect",
            "--format",
            "{{.Endpoints.docker.Host}}",
            error="Cannot inspect the current Docker context.",
        )
    if endpoint != DOCKER_SOCKET:
        raise SetupError(
            f"Select the local Docker Engine at {DOCKER_SOCKET} before setup."
        )
    operating_system = _run(
        "docker",
        "info",
        "--format",
        "{{.OperatingSystem}}",
        error="Cannot reach the local Docker Engine. Start Docker and check socket access.",
    )
    _run("docker", "compose", "version", error="Install the Docker Compose plugin.")
    return (
        "host.docker.internal" if operating_system == "Docker Desktop" else "127.0.0.1"
    )


def _directory(path: Path, *, private: bool = True) -> None:
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or info.st_mode & (0o077 if private else 0o022)
        or not os.access(path, os.W_OK | os.X_OK)
    ):
        raise SetupError(f"Expected a writable owner-controlled directory at {path}.")


def _regular(path: Path, *, private: bool = False) -> os.stat_result | None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.getuid()
        or info.st_mode & (0o077 if private else 0o022)
        or info.st_nlink != 1
    ):
        raise SetupError(f"Expected an owner-controlled regular file at {path}.")
    return info


def _publish(path: Path, contents: bytes) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def worker_compose(
    workspace: Path, worker_host: str = "127.0.0.1"
) -> tuple[tuple[str, ...], dict[str, str]]:
    """Compose command and variables for this workspace's worker MCP project."""
    key = hashlib.sha256(os.fsencode(workspace)).hexdigest()[:16]
    command = (
        "docker",
        "compose",
        "--project-name",
        f"harness-worker-{key}",
        "--file",
        str(Path(__file__).resolve().parent / "worker/compose.yaml"),
    )
    return command, {
        "HARNESS_WORKSPACE": str(workspace),
        "HARNESS_UID": str(os.getuid()),
        "HARNESS_GID": str(os.getgid()),
        "HARNESS_MCP_HOST": worker_host,
        "HARNESS_MCP_PORT": str(20000 + int(key, 16) % 40000),
        "HARNESS_REGISTRY": REGISTRY,
        "HARNESS_TAG": key,
    }


def _images(
    compose: tuple[str, ...], env: dict[str, str], progress: Callable[[str], None]
) -> dict[str, str]:
    progress("Build Kiro and Codex images")
    _run(
        *compose,
        "build",
        "kiro-worker",
        "codex-worker",
        env=env,
        error="Could not build the worker images. Check Docker and base image access.",
    )
    images = {}
    for worker in ("kiro", "codex"):
        progress(f"Publish and verify {worker.title()} image")
        repository = f"{REGISTRY}/harness-{worker}-worker"
        pushed = _run(
            "docker",
            "push",
            f"{repository}:{env['HARNESS_TAG']}",
            error=f"Could not publish the {worker.title()} image to the local registry.",
        )
        manifest = re.search(r"\bdigest: (sha256:[0-9a-f]{64})\b", pushed)
        if not manifest:
            raise SetupError(
                f"Docker did not report a manifest digest for {worker.title()}."
            )
        image = f"{repository}@{manifest[1]}"
        _run(
            "docker",
            "pull",
            image,
            error=f"The local Docker Engine cannot pull the pinned {worker.title()} image.",
        )
        images[worker] = image
    return images


_PROBE = """
import os, sys, time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, build_opener
urlopen = build_opener(ProxyHandler({})).open
if not (os.access("/workspace", os.W_OK | os.X_OK) and os.access("/runtime", os.R_OK | os.X_OK)):
    raise SystemExit("Worker cannot access its workspace or runtime mount")
for _ in range(20):
    try:
        urlopen(sys.argv[1] + "/mcp", timeout=1).close()
    except HTTPError as error:
        with error:
            if error.code != 401 or error.headers["WWW-Authenticate"] != 'Bearer realm="harness-worker"':
                raise SystemExit("Worker MCP did not return the expected authentication challenge")
        break
    except (URLError, TimeoutError):
        time.sleep(0.25)
    else:
        raise SystemExit("Worker MCP did not require authentication")
else:
    raise SystemExit("Worker MCP is unreachable")
"""


def _mount(source: Path, target: str, *options: str) -> str:
    stream = io.StringIO()
    csv.writer(stream).writerow(
        ("type=bind", f"source={source}", f"target={target}", *options)
    )
    return stream.getvalue().removesuffix("\r\n")


def _config_conflict(
    path: Path, previous: object, expected: dict[str, str], *, complete: bool = False
) -> None:
    if not isinstance(previous, dict):
        detail = "invalid configuration"
    else:
        differences = [
            name for name, value in expected.items() if previous.get(name) != value
        ]
        if complete and previous.keys() - expected.keys():
            differences.append("unexpected fields")
        if not differences:
            return
        detail = ", ".join(differences)
    raise SetupError(
        f"Configuration differs at {path} ({detail}). Review it and rerun with --replace to update it."
    )


def setup_workspace(
    workspace: Path,
    worker: str,
    *,
    replace: bool,
    progress: Callable[[str], None],
    model: str | None = None,
    effort: str | None = None,
) -> tuple[WorkerRuntime, dict[str, str], Path, str, WorkerOptions]:
    checkout = Path(__file__).resolve().parents[1]
    workspace = workspace.resolve(strict=True)
    if (model is None) != (effort is None):
        raise SetupError("Supply --model and --effort together.")
    keys = {
        name: os.environ.get(variable, "").strip()
        for name, variable in PROVIDERS.items()
    }
    if not keys[worker]:
        raise SetupError(
            f"Set {PROVIDERS[worker]} before preparing a {worker.title()} workspace."
        )
    progress("Check host and workspace")
    worker_host = _preflight(checkout)
    import fcntl

    area = workspace / DATABASE_PATH.parent
    _directory(area, private=False)
    # Lock the directory inode so an interrupted run leaves no lockfile to replace.
    descriptor = os.open(area, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        credentials, scratch, private = (
            area / name for name in ("credentials", "scratch", "worker-runtime")
        )
        for directory in (credentials, scratch, private):
            _directory(directory)
        config = area / "worker-runtime.json"
        previous = _regular(config)
        compose, compose_env = worker_compose(workspace, worker_host)
        project = compose[3]
        base = f"http://{worker_host}:{compose_env['HARNESS_MCP_PORT']}"
        provider = credentials / f"{worker}.key"
        user = f"{os.getuid()}:{os.getgid()}"
        fixed = {
            "nomad_address": NOMAD_ADDRESS,
            "worker": worker,
            "user": user,
            "mcp_url": base + "/mcp",
            "auth": "api-key",
            "provider_file": str(provider),
            "scratch_root": str(scratch),
            "runtime_root": str(private),
        }
        old = None
        if previous and not replace:
            try:
                old = json.loads(config.read_bytes())
            except ValueError, UnicodeError:
                pass
            _config_conflict(config, old, fixed)
        changes = {}
        for name, value in keys.items():
            target = credentials / f"{name}.key"
            if value:
                contents = value.encode()
                if _regular(target, private=True):
                    if target.read_bytes() == contents:
                        continue
                    if not replace:
                        raise SetupError(
                            f"The supplied {name.title()} key differs from the saved key. Rerun with --replace to rotate it."
                        )
                changes[target] = contents
        for suffix in ("", "-wal", "-shm", "-journal"):
            _regular(area / (DATABASE_PATH.name + suffix))

        progress("Start or reuse local Nomad and its image registry")
        launcher = str(checkout / "infra/nomad/cluster.sh")
        node_output = _run(
            launcher,
            "setup",
            error="Local Nomad is unavailable. Check the Docker-capable client and reserved ports 14646–14651.",
        )
        try:
            node = json.loads(node_output)["node"]
            if not isinstance(node, str) or not re.fullmatch(
                r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", node
            ):
                raise ValueError
        except ValueError, TypeError, KeyError:
            raise SetupError(
                "The local Nomad launcher did not return one full client ID."
            ) from None
        _run(
            launcher,
            "registry",
            error=f"Could not start the local image registry at {REGISTRY}. Check Docker and port 14652.",
        )
        images = _images(compose, compose_env, progress)
        runtime = WorkerRuntime(**fixed, node_id=node, image=images[worker])
        runtime.plan("setup-check", worker, "setup-check", "low")
        record = asdict(runtime)
        if old is not None:
            _config_conflict(config, old, record, complete=True)

        progress("Read models and effort from the pinned worker image")
        options_path = area / "worker-options.json"
        previous_options = None
        if _regular(options_path):
            try:
                previous_options = WorkerOptions.read(options_path, worker)
            except LaunchPreparationError as error:
                if not replace:
                    raise SetupError(
                        "Saved worker options are invalid or differ from the selected image. Review them and rerun with --replace."
                    ) from error
        try:
            catalog = json.loads(
                _run(
                    "docker",
                    "run",
                    "--rm",
                    "--pull=never",
                    "--network=none",
                    "--entrypoint",
                    "harness-worker",
                    runtime.image,
                    "options",
                    error="Could not read the pinned worker's model catalog. Check the worker image.",
                )
            )
            if (
                not isinstance(catalog, dict)
                or catalog.keys()
                != {
                    "worker",
                    "source",
                    "models",
                    "defaults",
                }
                or catalog["worker"] != worker
            ):
                raise ValueError
            options = WorkerOptions(
                image=runtime.image,
                observed_at=datetime.now(UTC).isoformat(),
                **catalog,
            )
            if model is None and previous_options is not None:
                model, effort = (
                    previous_options.defaults["model"],
                    previous_options.defaults["effort"],
                )
            selection = options.select(model=model, effort=effort)
            options = WorkerOptions(
                **dict(
                    asdict(options),
                    defaults={
                        "model": selection["model"],
                        "effort": selection["effort"],
                    },
                )
            )
        except (TypeError, ValueError, KeyError) as error:
            raise SetupError(
                "Invalid worker catalog or model/effort selection for the pinned image."
            ) from error
        if previous_options is not None:
            previous_record = asdict(previous_options)
            expected = dict(asdict(options), observed_at=previous_record["observed_at"])
            if not replace:
                _config_conflict(options_path, previous_record, expected, complete=True)
            if previous_record == expected:
                options = previous_options

        progress("Verify worker MCP from both worker images")
        WorkAPI(workspace / DATABASE_PATH)
        _run(
            *compose,
            "up",
            "--build",
            "--detach",
            "--wait",
            "mcp",
            env=compose_env,
            error=f"Could not start worker MCP project {project}. Check the port and `docker compose -p {project} logs mcp`.",
        )
        for name, image in images.items():
            _run(
                "docker",
                "run",
                "--rm",
                "--pull=never",
                "--network=host",
                "--user",
                user,
                "--mount",
                _mount(scratch, "/workspace"),
                "--mount",
                _mount(private, "/runtime", "readonly"),
                "--entrypoint",
                "python3",
                image,
                "-c",
                _PROBE,
                base,
                error=f"{name.title()} could not verify workspace mounts or reach worker MCP project {project} at {base}. Check Docker host networking and `docker compose -p {project} logs mcp`.",
            )

        progress("Save private credentials and worker runtime")
        for target, contents in changes.items():
            _publish(target, contents)
        if old != record:
            contents = (json.dumps(record, indent=2) + "\n").encode()
            if not previous or config.read_bytes() != contents:
                _publish(config, contents)
        options_contents = (json.dumps(asdict(options), indent=2) + "\n").encode()
        if not options_path.exists() or options_path.read_bytes() != options_contents:
            _publish(options_path, options_contents)
        progress("Register or reuse the planner operator")
        operators = OperatorAPI(workspace / DATABASE_PATH)
        mission = next(
            (
                operator["mission"]
                for operator in operators.list_operators(ADMIN_USER_ID)
                if operator["name"] == "planner"
            ),
            None,
        )
        operators.register_operator("planner", mission=mission)
        return runtime, images, config, project, options
    finally:
        os.close(descriptor)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--worker", choices=PROVIDERS, default="kiro")
    parser.add_argument("--model", help="Preferred worker model; use with --effort.")
    parser.add_argument("--effort", help="Preferred effort; use with --model.")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Allow replacing the saved runtime or supplied keys.",
    )
    args = parser.parse_args()

    def progress(message: str) -> None:
        print(f"  > {message}", file=sys.stderr)

    print(f"Harness worker setup\n  {args.workspace.resolve()}", file=sys.stderr)
    try:
        runtime, images, config, project, options = setup_workspace(
            args.workspace,
            args.worker,
            replace=args.replace,
            progress=progress,
            model=args.model,
            effort=args.effort,
        )
    except (SetupError, OSError, AccountConflictError, WorkspaceStorageError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print("\nReady to prepare and launch workers")
    for label, value in (
        ("Operator", "planner"),
        ("Worker", runtime.worker.title()),
        ("Model", options.defaults["model"]),
        ("Effort", options.defaults["effort"]),
        ("Runtime", config),
        ("Nomad", runtime.nomad_address),
        ("Node", runtime.node_id),
        ("Worker MCP", runtime.mcp_url),
        ("MCP project", project),
        *((f"{name.title()} image", image) for name, image in images.items()),
    ):
        print(f"  {label.ljust(12)} {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
