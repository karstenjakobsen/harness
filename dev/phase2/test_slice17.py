"""Fresh full-command references and the standalone, non-editable API wheel."""

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

import pytest

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parents[1]
REFERENCES = DIRECTORY / "slice17"
INPUTS = json.loads((REFERENCES / "inputs.json").read_text())


def execute(argv, *, cwd, env=None, input=None):
    result = subprocess.run(
        list(map(str, argv)),
        cwd=cwd,
        env=env,
        input=input,
        text=True,
        capture_output=True,
        check=False,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


@pytest.fixture(scope="session")
def installed_renderer(tmp_path_factory):
    directory = tmp_path_factory.mktemp("slice17-wheel")
    dist = directory / "dist"
    execute(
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
        cwd=ROOT,
        # make setup installs the locked build backend; no hidden warmed cache.
        env=os.environ | {"UV_CACHE_DIR": str(directory / "empty-build-cache")},
    )
    (wheel,) = dist.glob("*.whl")
    constraints = directory / "constraints.txt"
    execute(
        [
            "uv",
            "export",
            "--locked",
            "--all-packages",
            "--no-emit-workspace",
            "--no-hashes",
            "--output-file",
            constraints,
        ],
        cwd=ROOT,
    )
    environment = directory / "installed"
    execute(
        ["uv", "venv", "--offline", "--python", sys.executable, environment],
        cwd=directory,
    )
    python = environment / "bin/python"
    # httpx belongs to the development command, not the production renderer.
    execute(
        [
            "uv",
            "pip",
            "install",
            "--offline",
            "--python",
            python,
            "--constraint",
            constraints,
            wheel,
            "httpx",
        ],
        cwd=directory,
    )
    command = directory / "command"
    command.mkdir()
    for name in ("experiment.py", "job.json.j2"):
        shutil.copyfile(DIRECTORY / name, command / name)
    fixture = directory / "assignment.json"
    shutil.copyfile(REFERENCES / "assignment.json", fixture)
    binaries = directory / "bin"
    binaries.mkdir()
    (binaries / "git").symlink_to(shutil.which("git"))
    env = dict(os.environ)
    for name in (
        "PYTHONPATH",
        "CODEX_HOME",
        "CODEX_API_KEY",
        "OPENAI_API_KEY",
        "KIRO_API_KEY",
        "HARNESS_WORKER_TOKEN",
    ):
        env.pop(name, None)
    env["PATH"] = str(binaries)
    return directory, python, command / "experiment.py", fixture, env


def command(installed, *args):
    directory, python, script, _, env = installed
    # The development caller must use the wheel, not the checkout's API package.
    wrapper = """
import pathlib, runpy, sys
import harness_api
assert pathlib.Path(harness_api.__file__).is_relative_to(sys.prefix), harness_api.__file__
assert pathlib.Path(harness_api.nomad_worker.__file__).is_relative_to(sys.prefix)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
    return json.loads(
        execute(
            [python, "-I", "-B", "-c", wrapper, script, *args], cwd=directory, env=env
        )
    )


def prepare_caller(installed_renderer, tmp_path, case_name, assignment=None):
    case = INPUTS[case_name]
    fixture = installed_renderer[3]
    if assignment is not None:
        fixture = tmp_path / "assignment.json"
        fixture.write_text(json.dumps(assignment))
    workspace = tmp_path / "workspace"
    seeded = command(
        installed_renderer,
        "seed",
        "--workspace",
        workspace,
        "--fixture",
        fixture,
        "--attempt-id",
        case["attempt"]["attempt_id"],
        "--operator",
        Path(sysconfig.get_path("scripts")) / "operator",
    )
    assert seeded["work_item_id"] == case["caller"]["work_item_id"]
    seeded["job_id"] = case["runtime"]["job_id"]
    path = workspace / "phase2/receipt.json"
    path.write_text(json.dumps(seeded))

    def render(*, flags=True, brief_only=False):
        runtime = case["runtime"]
        args = [
            "render",
            "--receipt",
            path,
            "--image",
            runtime["image"],
            "--task-user",
            runtime["user"],
            "--mcp-url",
            runtime["mcp_url"],
        ]
        selection = case["attempt"]
        if flags and selection["worker"] is not None:
            args += [
                "--worker",
                selection["worker"],
                "--model",
                selection["model"],
                "--effort",
                selection["effort"],
                "--auth",
                runtime["auth"],
            ]
            if runtime["provider_variable"] is not None:
                args += ["--nomad-variable"]
        if brief_only:
            args += ["--brief-only"]
        receipt = command(installed_renderer, *args)
        job_path = Path(receipt["job_path"])
        assert (
            hashlib.sha256(job_path.read_bytes()).hexdigest() == receipt["job_sha256"]
        )
        assert receipt["execution"] is None
        inspection = json.loads((job_path.parent / "prepared.json").read_text())
        assert inspection["calls"] == [] and inspection["artifact"] is None
        assert inspection["attempt"]["launched_at"] is None
        return json.loads(job_path.read_text()), receipt

    return render


@pytest.fixture
def caller(installed_renderer, tmp_path):
    return lambda case_name, assignment=None: prepare_caller(
        installed_renderer, tmp_path, case_name, assignment
    )


@pytest.mark.parametrize("case", ["A", "B", "C"])
def test_fresh_full_command_matches_frozen_job_from_wheel(caller, case):
    render = caller(case)
    job, receipt = render()
    assert job == json.loads((REFERENCES / f"{case}.json").read_text())
    print(
        f"Case {case}: wheel-backed development command matched the complete frozen job; zero masked fields."
    )
    repeated, again = render(flags=False)
    assert repeated == job
    assert again["job_sha256"] == receipt["job_sha256"]
    assert again["launch"] == receipt["launch"] == INPUTS[case]["caller"]["launch"]


@pytest.mark.parametrize("case", ["default", "saved-login"])
def test_no_flags_and_explicit_saved_login_keep_distinct_environments(caller, case):
    job, receipt = caller(case)()
    task = job["Job"]["TaskGroups"][0]["Tasks"][0]
    capture = json.loads((REFERENCES / "compatibility.json").read_text())[case]
    assert {
        "bootstrap": task["Config"]["args"][1],
        "environment": task["Env"],
    } == capture
    if case == "default":
        assert "launch" not in receipt
        assert set(task["Env"]) == {
            "HARNESS_WORKER_ATTEMPT_ID",
            "HARNESS_WORKER_MCP_URL",
        }
    else:
        assert task["Env"]["HARNESS_WORKER_AUTH"] == "auth-json"


def test_kiro_probe_flag_is_added_only_by_development_caller(caller):
    render = caller("B")
    normal, _ = render()
    probe, _ = render(brief_only=True)
    expected = copy.deepcopy(normal)
    expected["Job"]["TaskGroups"][0]["Tasks"][0]["Env"]["HARNESS_WORKER_BRIEF_ONLY"] = (
        "1"
    )
    assert probe == expected
    assert render(flags=False)[0] == probe


def test_worker_caller_does_not_leak_changed_assignment(installed_renderer, tmp_path):
    assignment = json.loads(installed_renderer[3].read_text())
    jobs = []
    for index, (brief, filename) in enumerate(
        (
            ("Index fixture-specific instruments.", "first-instrument-index.txt"),
            (
                "Document fixture-specific spare parts; optional skill hint: handoff.",
                "second-parts-index.txt",
            ),
        )
    ):
        case_dir = tmp_path / str(index)
        case_dir.mkdir()
        # Reuse the real caller setup with a separate new workspace each time.
        job, _ = prepare_caller(
            installed_renderer,
            case_dir,
            "A",
            assignment | {"brief": brief, "filename": filename},
        )()
        assert brief not in json.dumps(job) and filename not in json.dumps(job)
        assert "OUTPUT_FILE" not in job["Job"]["TaskGroups"][0]["Tasks"][0]["Env"]
        jobs.append(job)
    assert jobs[0] == jobs[1]


def test_standalone_wheel_renders_without_checkout_or_runtime_services(
    installed_renderer,
):
    directory, python, _, _, env = installed_renderer
    cases = copy.deepcopy(INPUTS)
    expected = {}
    for name in cases:
        cases[name].pop("caller")
        if name in ("A", "B", "C"):
            expected[name] = json.loads((REFERENCES / f"{name}.json").read_text())[
                "Job"
            ]["TaskGroups"][0]["Tasks"][0]
    compatibility = json.loads((REFERENCES / "compatibility.json").read_text())
    code = """
import json, os, pathlib, sys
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
payload = json.load(sys.stdin)
for name, case in payload["cases"].items():
    job = render_nomad_worker_job(NomadWorkerAttempt(**case["attempt"]), NomadWorkerRuntimeBinding(**case["runtime"]))
    assert "Meta" not in job["Job"]
    task = job["Job"]["TaskGroups"][0]["Tasks"][0]
    assert "HARNESS_WORKER_BRIEF_ONLY" not in task["Env"]
    if name in payload["expected"]:
        assert task == payload["expected"][name]
    else:
        assert {"bootstrap": task["Config"]["args"][1], "environment": task["Env"]} == payload["compatibility"][name]
print("Standalone wheel: five worker configurations matched; checkout, database, network, subprocess and login reads unavailable.")
"""
    standalone = directory / "standalone"
    standalone.mkdir()
    result = execute(
        [python, "-I", "-B", "-c", code],
        cwd=standalone,
        env=env | {"PATH": str(standalone)},
        input=json.dumps(
            {"cases": cases, "expected": expected, "compatibility": compatibility}
        ),
    )
    assert "five worker configurations matched" in result
    print(result.strip())


def test_development_smoke_keeps_its_output_file_and_literal_arguments(
    installed_renderer, tmp_path
):
    assignment = json.loads(installed_renderer[3].read_text()) | {
        "smoke_argv": ["sh", "-c", 'printf "%s" "${INPUT}"; echo "%{literal}"'],
        "smoke_image": "smoke@sha256:" + "d" * 64,
        "smoke_expected_exit_code": 0,
    }
    fixture = tmp_path / "new-smoke.json"
    fixture.write_text(json.dumps(assignment))
    workspace = tmp_path / "workspace"
    command(
        installed_renderer,
        "seed",
        "--workspace",
        workspace,
        "--fixture",
        fixture,
        "--attempt-id",
        "slice17-smoke-only",
        "--operator",
        Path(sysconfig.get_path("scripts")) / "operator",
        "--smoke",
    )
    receipt = command(
        installed_renderer, "render", "--receipt", workspace / "phase2/receipt.json"
    )
    job = json.loads(Path(receipt["job_path"]).read_text())
    task = job["Job"]["TaskGroups"][0]["Tasks"][0]
    assert task["Env"] == {"OUTPUT_FILE": "equipment-index.txt"}
    assert task["Config"]["entrypoint"] == ["sh"]
    assert task["Config"]["args"] == [
        "-c",
        'printf "%s" "$${INPUT}"; echo "%%{literal}"',
    ]
    assert receipt["execution"] is None


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        (["--brief-only"], "brief-only probe requires Kiro"),
        (["--task-user", ""], "task user as numeric UID:GID"),
        (["--mcp-url", ""], "MCP endpoint must contain text"),
    ],
)
def test_development_caller_rejects_invalid_options_without_changing_job(
    caller, installed_renderer, extra, message
):
    job, receipt = caller("A")()
    directory, python, script, _, env = installed_renderer
    args = [
        python,
        "-I",
        "-B",
        script,
        "render",
        "--receipt",
        Path(receipt["job_path"]).with_name("receipt.json"),
        "--image",
        receipt["image"],
        "--worker",
        "codex",
        "--model",
        "model",
        "--effort",
        "low",
        "--auth",
        "api-key",
    ] + extra
    result = subprocess.run(
        list(map(str, args)),
        cwd=directory,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 1 and message in result.stderr
    assert json.loads(Path(receipt["job_path"]).read_text()) == job
