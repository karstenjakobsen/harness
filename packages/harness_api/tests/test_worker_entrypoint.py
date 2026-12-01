import json
import runpy
from pathlib import Path

import pytest

ENTRYPOINT = Path(__file__).resolve().parents[3] / "infra/worker/codex_worker.py"


@pytest.fixture
def codex_worker(monkeypatch):
    monkeypatch.syspath_prepend(str(ENTRYPOINT.parent))
    return runpy.run_path(str(ENTRYPOINT))


def test_entrypoint_uses_one_generic_codex_workspace_session(codex_worker):
    environment = {
        "HARNESS_WORKER_ATTEMPT_ID": "selected-attempt",
        "HARNESS_WORKER_TOKEN": "runtime-only-credential",
        "HARNESS_WORKER_MCP_URL": "http://127.0.0.1:8001/mcp",
    }
    arguments = codex_worker["command"]("selected-attempt", environment)
    assert arguments[:4] == ["codex", "--ask-for-approval", "never", "exec"]
    assert "--json" in arguments and "--skip-git-repo-check" in arguments
    assert arguments[arguments.index("--sandbox") + 1] == "danger-full-access"
    assert arguments[arguments.index("-C") + 1] == "/workspace"
    assert 'mcp_servers.worker.bearer_token_env_var="HARNESS_WORKER_TOKEN"' in arguments
    assert "runtime-only-credential" not in " ".join(arguments)
    instruction = arguments[-1]
    assert instruction == codex_worker["INSTRUCTION"]
    assert all(
        value not in instruction
        for value in ("cities.txt", "changes.patch", "selected-attempt", "handoff")
    )


@pytest.mark.parametrize(
    "updates",
    [
        {"HARNESS_WORKER_ATTEMPT_ID": "other-attempt"},
        {"HARNESS_WORKER_TOKEN": ""},
        {"HARNESS_WORKER_MCP_URL": ""},
        {"HARNESS_WORKER_MCP_URL": "file:///workspace"},
        {"HARNESS_WORKER_MCP_URL": "https://credential@example.invalid/mcp"},
    ],
)
def test_entrypoint_rejects_invalid_runtime_assignment(codex_worker, updates):
    environment = {
        "HARNESS_WORKER_ATTEMPT_ID": "selected-attempt",
        "HARNESS_WORKER_TOKEN": "runtime-only-credential",
        "HARNESS_WORKER_MCP_URL": "http://127.0.0.1:8001/mcp",
    }
    with pytest.raises(ValueError):
        codex_worker["command"]("selected-attempt", environment | updates)


@pytest.fixture
def runtime_environment():
    return {
        "HARNESS_WORKER_ATTEMPT_ID": "selected-attempt",
        "HARNESS_WORKER_TOKEN": "runtime-only-credential",
        "HARNESS_WORKER_MCP_URL": "http://127.0.0.1:8001/mcp",
    }


@pytest.mark.parametrize(
    ("engine", "auth", "model", "effort"),
    [
        ("codex", "api-key", "gpt-5.6-luna", "low"),
        ("codex", "auth-json", "gpt-5.5", "medium"),
        ("kiro", "api-key", "claude-sonnet-4.6", "low"),
        ("kiro", "api-key", "claude-opus-4.8", "xhigh"),
    ],
)
def test_worker_selection_and_provider_environment(
    monkeypatch, tmp_path, runtime_environment, engine, auth, model, effort
):
    monkeypatch.syspath_prepend(str(ENTRYPOINT.parent))
    worker = runpy.run_path(str(ENTRYPOINT.parent / f"{engine}_worker.py"))
    environment = runtime_environment | {
        "HARNESS_WORKER_ENGINE": engine,
        "HARNESS_WORKER_AUTH": auth,
        "HARNESS_WORKER_MODEL": model,
        "HARNESS_WORKER_EFFORT": effort,
    }
    keys = {
        "CODEX_API_KEY": "codex-fixture",
        "OPENAI_API_KEY": "unused-fixture",
        "KIRO_API_KEY": "kiro-fixture",
    }
    selected = worker["cli_environment"](environment | keys)
    key = "CODEX_API_KEY" if engine == "codex" else "KIRO_API_KEY"
    assert set(keys) & selected.keys() == ({key} if auth == "api-key" else set())
    if auth == "api-key":
        with pytest.raises(ValueError, match=key):
            worker["cli_environment"](environment)
    with pytest.raises(ValueError, match=f"This worker image runs {engine}"):
        worker["cli_environment"](
            environment | keys | {"HARNESS_WORKER_ENGINE": "other"}
        )
    argv = worker["command"]("selected-attempt", environment)
    assert argv[argv.index("--model") + 1] == model
    assert "runtime-only-credential" not in " ".join(argv)
    if engine == "codex":
        assert f'model_reasoning_effort="{effort}"' in argv
    else:
        assert argv[argv.index("--effort") + 1] == effort
        assert "--require-mcp-startup" in argv
        with pytest.raises(ValueError, match="effort"):
            worker["command"](
                "selected-attempt", environment | {"HARNESS_WORKER_EFFORT": "ultra"}
            )
        environment["HOME"] = str(tmp_path / "kiro")
        worker["prepare_kiro"](environment)
        config = tmp_path / "kiro/.kiro/settings/mcp.json"
        assert config.stat().st_mode & 0o777 == 0o600
        assert json.loads(config.read_text())["mcpServers"]["worker"] == {
            "url": environment["HARNESS_WORKER_MCP_URL"],
            "headers": {"Authorization": "Bearer runtime-only-credential"},
        }


def test_kiro_saved_login_rejection_and_brief_probe(monkeypatch, runtime_environment):
    monkeypatch.syspath_prepend(str(ENTRYPOINT.parent))
    worker = runpy.run_path(str(ENTRYPOINT.parent / "kiro_worker.py"))
    with pytest.raises(ValueError, match="auth modes"):
        worker["cli_environment"](
            runtime_environment | {"HARNESS_WORKER_AUTH": "auth-json"}
        )
    argv = worker["command"](
        "selected-attempt",
        runtime_environment
        | {
            "HARNESS_WORKER_MODEL": "claude-sonnet-4.6",
            "HARNESS_WORKER_EFFORT": "low",
            "HARNESS_WORKER_BRIEF_ONLY": "1",
        },
    )
    assert argv[argv.index("--trust-tools") + 1] == "@worker/get_work_brief"
    assert argv[-1] == worker["BRIEF_INSTRUCTION"]


@pytest.mark.parametrize("engine", ["kiro", "codex"])
def test_worker_options_need_no_auth_and_share_the_worker_validation(
    monkeypatch, engine
):
    monkeypatch.syspath_prepend(str(ENTRYPOINT.parent))
    worker = runpy.run_path(str(ENTRYPOINT.parent / f"{engine}_worker.py"))
    calls = []

    def output(argv, environment):
        calls.append(argv)
        if "--bundled" in argv:
            return json.dumps(
                {
                    "models": [
                        {
                            "slug": "bundled-model",
                            "supported_reasoning_levels": [
                                {"effort": "low"},
                                {"effort": "medium"},
                            ],
                        }
                    ]
                }
            )
        return f"{engine}-cli fixture"

    monkeypatch.setitem(worker["options"].__globals__, "cli_output", output)
    options = worker["options"]({})
    assert options["worker"] == engine
    assert options["source"].startswith(f"{engine}-cli fixture")
    assert options["defaults"]["model"] in {model["id"] for model in options["models"]}
    if engine == "kiro":
        assert {
            model["id"]: set(model["efforts"]) for model in options["models"]
        } == worker["KIRO_EFFORTS"]
    else:
        worker["prepare_codex"](
            {"HARNESS_WORKER_MODEL": "bundled-model", "HARNESS_WORKER_EFFORT": "medium"}
        )
        with pytest.raises(ValueError, match="does not support"):
            worker["prepare_codex"](
                {
                    "HARNESS_WORKER_MODEL": "bundled-model",
                    "HARNESS_WORKER_EFFORT": "high",
                }
            )
        assert ["codex", "debug", "models", "--bundled"] in calls
