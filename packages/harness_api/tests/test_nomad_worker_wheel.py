"""The installed renderer loads its template without checkout or runtime access."""

import os
import subprocess
import sys
from pathlib import Path


def run(argv, *, cwd, env=None):
    result = subprocess.run(
        list(map(str, argv)),
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def test_installed_wheel_renders_without_checkout_or_runtime_services(tmp_path):
    root = Path(__file__).resolve().parents[3]
    dist = tmp_path / "dist"
    run(
        [
            "uv",
            "build",
            "--offline",
            "--wheel",
            "--force-pep517",
            "--no-build-isolation",
            "--python",
            sys.executable,
            "--package",
            "harness-api",
            "--out-dir",
            dist,
        ],
        cwd=root,
        env=os.environ | {"UV_CACHE_DIR": str(tmp_path / "empty-build-cache")},
    )
    (wheel,) = dist.glob("*.whl")
    installed = tmp_path / "installed"
    run(
        [
            "uv",
            "sync",
            "--locked",
            "--offline",
            "--all-packages",
            "--no-default-groups",
            "--no-install-workspace",
            "--python",
            sys.executable,
        ],
        cwd=root,
        env=os.environ | {"UV_PROJECT_ENVIRONMENT": str(installed)},
    )
    python = installed / "bin/python"
    run(
        ["uv", "pip", "install", "--offline", "--no-deps", "--python", python, wheel],
        cwd=tmp_path,
    )
    standalone = tmp_path / "standalone"
    standalone.mkdir()
    environment = dict(os.environ)
    for name in (
        "PYTHONPATH",
        "CODEX_HOME",
        "CODEX_API_KEY",
        "OPENAI_API_KEY",
        "KIRO_API_KEY",
        "HARNESS_WORKER_TOKEN",
    ):
        environment.pop(name, None)
    environment["PATH"] = str(standalone)
    code = """
import os, pathlib, sys
allowed = (pathlib.Path(sys.prefix).resolve(), pathlib.Path(sys.base_prefix).resolve())
def boundary(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        path = pathlib.Path(os.fsdecode(args[0])).resolve()
        if not any(path.is_relative_to(root) for root in allowed):
            raise AssertionError("Only installed code and standard-library files are available: " + str(path))
    if event.startswith(("socket.", "subprocess.", "sqlite3.connect")) or event in ("os.system", "os.exec", "os.posix_spawn", "os.fork"):
        raise AssertionError("Rendering cannot use runtime services: " + event)
sys.addaudithook(boundary)
from harness_api import NomadWorkerAttempt, NomadWorkerRuntimeBinding, render_nomad_worker_job
import harness_api
assert pathlib.Path(harness_api.__file__).is_relative_to(sys.prefix)
attempt = NomadWorkerAttempt("wheel-package-check", "codex", "package-model", "low")
binding = NomadWorkerRuntimeBinding(
    job_id="wheel-package-job", image="worker@sha256:" + "b" * 64,
    user="37:43", workspace_volume="package-workspace", runtime_volume="package-runtime",
    mcp_url="http://127.0.0.1:18183/mcp", auth="api-key", provider_variable="owner/package-check/key",
)
job = render_nomad_worker_job(attempt, binding)
assert job["Job"]["ID"] == job["Job"]["Name"] == binding.job_id
assert "Meta" not in job["Job"]
group, = job["Job"]["TaskGroups"]
task, = group["Tasks"]
assert task["User"] == binding.user
assert task["Config"]["image"] == binding.image
assert task["Config"]["entrypoint"] == ["sh"]
assert task["Config"]["network_mode"] == "host"
assert 'exec harness-worker run --attempt-id "$HARNESS_WORKER_ATTEMPT_ID"' in task["Config"]["args"][1]
assert task["Env"] == {
    "HARNESS_WORKER_ATTEMPT_ID": attempt.attempt_id,
    "HARNESS_WORKER_MCP_URL": binding.mcp_url,
    "HARNESS_WORKER_ENGINE": "codex", "HARNESS_WORKER_MODEL": "package-model",
    "HARNESS_WORKER_EFFORT": "low", "HARNESS_WORKER_AUTH": "api-key",
}
assert group["Volumes"]["scratch"]["Source"] == binding.workspace_volume
assert group["Volumes"]["runtime"]["Source"] == binding.runtime_volume
assert task["VolumeMounts"] == [
    {"Volume": "scratch", "Destination": "/workspace", "ReadOnly": False},
    {"Volume": "runtime", "Destination": "/runtime", "ReadOnly": True},
]
assert task["Templates"][0]["EmbeddedTmpl"] == '{{ with nomadVar "owner/package-check/key" }}{{ .api_key }}{{ end }}'
assert task["Templates"][0]["Perms"] == "0600"
print("Installed API wheel rendered its packaged template without checkout or runtime access.")
"""
    output = run([python, "-I", "-B", "-c", code], cwd=standalone, env=environment)
    assert "Installed API wheel rendered" in output
    print(output.strip())
