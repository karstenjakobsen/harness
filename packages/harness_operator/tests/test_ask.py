import json
import os
import stat
import subprocess
import sys
import sysconfig
import tomllib
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import pytest

from harness_api import (
    DATABASE_PATH,
    GoalAPI,
    OperatorAPI,
    RunNotFoundError,
    read_skill_catalog,
)
from harness_operator import ask_codex, main


def test_cold_ask_uses_selected_workspace_for_codex_and_mcp(tmp_path):
    caller = tmp_path / "caller"
    selected = tmp_path / 'selected "workspace" 🌱'
    binaries = tmp_path / "bin"
    for directory in (caller, selected, binaries):
        directory.mkdir()
    (caller / "README.md").write_text("Wrong project")
    (selected / "README.md").write_text("Selected project")
    codex = binaries / "codex"
    codex.write_text(
        f"#!{sys.executable}\n"
        "import json, sys, tomllib\n"
        "from itertools import pairwise\n"
        "from pathlib import Path\n"
        "config = tomllib.loads('\\n'.join(value for flag, value "
        "in pairwise(sys.argv) if flag == '-c'))\n"
        "print(json.dumps({'cwd': str(Path.cwd()), "
        "'readme': Path('README.md').read_text(), "
        "'mcp': config['mcp_servers']['harness_mcp']}))\n"
    )
    codex.chmod(0o700)
    result = subprocess.run(
        [
            str(Path(sysconfig.get_path("scripts")) / "operator"),
            "ask",
            "--workspace",
            str(Path("..") / selected.name),
            "Read the workspace README.",
        ],
        cwd=caller,
        env={**os.environ, "PATH": f"{binaries}{os.pathsep}{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    observed = json.loads(result.stdout)
    assert observed["cwd"] == str(selected)
    assert observed["readme"] == "Selected project"
    assert observed["mcp"]["cwd"] == str(selected)
    arguments = observed["mcp"]["args"]
    assert arguments[arguments.index("--workspace") + 1] == str(selected)
    assert GoalAPI(selected / DATABASE_PATH).get_run(1)["outcome"] == "succeeded"
    assert not (caller / DATABASE_PATH).exists()


def test_ask_connects_codex_to_workspace_mcp(monkeypatch, tmp_path):
    workspace = tmp_path / 'workspace "with quotes" 🌱'
    workspace.mkdir()
    monkeypatch.chdir(workspace)

    def run(command, **options):
        overrides = [value for flag, value in pairwise(command) if flag == "-c"]
        config = tomllib.loads("\n".join(overrides))
        assert config["mcp_servers"]["harness_mcp"] == {
            "command": sys.executable,
            "args": [
                "-P",
                "-m",
                "harness_mcp.server",
                "--workspace",
                str(workspace),
                "--run-id",
                "1",
            ],
            "cwd": str(workspace),
            "required": True,
        }
        assert "list_goals tool" in options["input"]
        assert options["input"].endswith("\nList active goals.")
        assert GoalAPI().get_run(1)["outcome"] == "unfinished"
        return subprocess.CompletedProcess(command, returncode=0)

    monkeypatch.setattr(subprocess, "run", run)
    assert ask_codex("List active goals.") == 0
    saved = GoalAPI().get_run(1)
    assert saved["mode"] == "advisory" and saved["outcome"] == "succeeded"
    assert saved["operator_id"] is None and saved["completion_grant_id"] is None
    assert saved["finished_at"] is not None
    assert saved["started_at"] <= saved["finished_at"] and saved["calls"] == []


def test_trace_is_private_exclusive_and_separate_from_reply(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.chdir(tmp_path)

    def run(command, **options):
        options["stdout"].write('{"type":"thread.started"}\n')
        reply = Path(command[command.index("--output-last-message") + 1])
        reply.write_text("Goal is open.\n", encoding="utf-8")
        return subprocess.CompletedProcess(command, returncode=0)

    monkeypatch.setattr(subprocess, "run", run)
    trace = tmp_path / "ask.jsonl"
    previous_umask = os.umask(0o022)
    try:
        assert ask_codex("List goals.", trace) == 0
    finally:
        os.umask(previous_umask)
    assert stat.S_IMODE(trace.stat().st_mode) == 0o600
    assert capsys.readouterr().out == "Goal is open.\n"
    with pytest.raises(FileExistsError):
        ask_codex("List goals.", trace)
    assert trace.read_text(encoding="utf-8") == '{"type":"thread.started"}\n'
    failed = GoalAPI().get_run(2)
    assert failed["outcome"] == "failed" and failed["calls"] == []


def test_launcher_records_nonzero_exit_and_start_failure(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    def run(command, **options):
        if options["input"].endswith("missing"):
            raise FileNotFoundError("codex")
        return subprocess.CompletedProcess(command, returncode=7)

    monkeypatch.setattr(subprocess, "run", run)
    assert ask_codex("Review") == 7
    with pytest.raises(FileNotFoundError):
        ask_codex("missing")
    for run_id in (1, 2):
        saved = GoalAPI().get_run(run_id)
        assert saved["outcome"] == "failed" and saved["finished_at"] is not None


def test_catalog_conflict_stops_ask_before_starting_a_run(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    catalog = read_skill_catalog()
    goals = GoalAPI()
    goals.skills.import_catalog(catalog)
    changed = replace(
        catalog.sources[0], instructions="Changed without a revision bump"
    )
    monkeypatch.setattr(
        "harness_operator.codex.read_skill_catalog",
        lambda: replace(catalog, sources=(changed, *catalog.sources[1:])),
    )
    monkeypatch.setattr(sys, "argv", ["operator", "ask", "Propose a plan"])
    assert main() == 1
    assert "Bump its revision" in capsys.readouterr().err
    with pytest.raises(RunNotFoundError):
        goals.get_run(1)


@pytest.mark.parametrize("returncode", [0, 7])
def test_named_ask_approves_discovered_tools_and_attaches_exactly_one_run(
    monkeypatch, tmp_path, returncode
):
    import asyncio

    from launch_support import stdio_session

    from harness_api import DATABASE_PATH, OPERATOR_WRITE_TOOLS

    selected = tmp_path / "selected"
    selected.mkdir()
    monkeypatch.chdir(tmp_path)
    api = GoalAPI(selected / DATABASE_PATH)
    operator = OperatorAPI(selected / DATABASE_PATH).register_operator("planner")
    launched = []

    def run(command, **options):
        overrides = [value for flag, value in pairwise(command) if flag == "-c"]
        server = tomllib.loads("\n".join(overrides))["mcp_servers"]["harness_mcp"]
        assert server["args"] == [
            "-P",
            "-m",
            "harness_mcp.server",
            "--workspace",
            str(selected),
            "--run-id",
            "1",
        ]
        assert server["tools"] == {
            tool: {"approval_mode": "approve"} for tool in OPERATOR_WRITE_TOOLS
        }
        assert server["tools"]["delegate_work"] == {"approval_mode": "approve"}
        assert api.get_run(1)["operator_id"] == operator["id"]
        assert api.get_run(1)["outcome"] == "unfinished"
        assert "Registration authorizes" in options["input"]

        async def attach():
            async with stdio_session(server["args"]) as session:
                tools = {t.name for t in (await session.list_tools()).tools}
                assert set(OPERATOR_WRITE_TOOLS) <= tools
                result = await session.call_tool("get_run", {"run_id": 1})
                assert (
                    not result.isError
                    and result.structuredContent["operator_id"] == operator["id"]
                )

        asyncio.run(attach())
        # The subprocess's clean disconnect must not finish the CLI's run.
        assert api.get_run(1)["outcome"] == "unfinished"
        with pytest.raises(RunNotFoundError):
            api.get_run(2)
        launched.append(command)
        return subprocess.CompletedProcess(command, returncode=returncode)

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "operator",
            "ask",
            "--workspace",
            str(selected),
            "--operator",
            "planner",
            "Save a goal.",
        ],
    )
    assert main() == returncode
    assert len(launched) == 1
    assert api.get_run(1)["outcome"] == ("succeeded" if returncode == 0 else "failed")
    assert api.get_run(1)["calls"][0]["tool"] == "get_run"
    with pytest.raises(RunNotFoundError):
        api.get_run(2)
    assert not (tmp_path / DATABASE_PATH).exists()
