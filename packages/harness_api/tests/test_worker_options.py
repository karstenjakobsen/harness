import json
import os
from dataclasses import asdict

import pytest

from harness_api import (
    DATABASE_PATH,
    GoalAPI,
    GoalValidationError,
    LaunchPreparationError,
    WorkAPI,
    WorkAuthorizationError,
    WorkerOptions,
    WorkerRuntime,
)


def test_missing_worker_options_are_an_audited_read_not_a_launch(tmp_path):
    goals = GoalAPI(tmp_path / DATABASE_PATH)
    work = WorkAPI(tmp_path / DATABASE_PATH)
    run = goals.start_run()
    call = goals.start_tool_call(run["id"], "get_worker_options")
    result = work.get_worker_options(call=call)
    assert result["status"] == "unavailable"
    assert result["options"] is None
    assert "worker-options.json" in result["message"]
    goals.finish_tool_call(call, "returned", returned_work_read=result)
    assert goals.get_run(run["id"])["calls"][0]["work_read"] == result
    assert not (tmp_path / ".harness/worker-runtime.json").exists()
    assert goals.list_goals() == []


def test_worker_options_validate_pairs_and_image_identity(tmp_path):
    options = WorkerOptions(
        worker="kiro",
        image="worker@sha256:" + "a" * 64,
        source="kiro-cli/fixture",
        observed_at="2026-11-30 10:00:00",
        models=[
            {"id": "model-one", "efforts": ["low", "high"]},
            {"id": "model-two", "efforts": ["medium"]},
        ],
        defaults={"model": "model-one", "effort": "low"},
    )
    assert options.select() == {"worker": "kiro", "model": "model-one", "effort": "low"}
    assert options.select(model="model-two", effort="medium")["model"] == "model-two"
    for selection in (
        {"worker": "codex"},
        {"model": "model-two"},
        {"effort": "high"},
        {"model": "unknown", "effort": "low"},
        {"model": "model-two", "effort": "low"},
    ):
        with pytest.raises(LaunchPreparationError):
            options.select(**selection)
    path = tmp_path / "options.json"
    path.write_text(json.dumps(asdict(options)))
    assert WorkerOptions.read(path, "kiro", options.image) == options
    with pytest.raises(LaunchPreparationError, match=r"worker-options\.json"):
        WorkerOptions.read(path, "kiro", "worker@sha256:" + "b" * 64)


@pytest.fixture
def configured(tmp_path):
    area = tmp_path / ".harness"
    area.mkdir()
    for name in ("scratch", "private"):
        (area / name).mkdir()
    (area / "provider").write_text("private-provider-fixture")
    image = "fixture@sha256:" + "a" * 64
    runtime = {
        "nomad_address": "http://127.0.0.1:1",
        "node_id": "fixture-client",
        "worker": "kiro",
        "image": image,
        "user": f"{os.getuid()}:{os.getgid()}",
        "mcp_url": "http://127.0.0.1:2/mcp",
        "auth": "api-key",
        "provider_file": str(area / "provider"),
        "scratch_root": str(area / "scratch"),
        "runtime_root": str(area / "private"),
    }
    (area / "worker-runtime.json").write_text(json.dumps(runtime))
    snapshot = {
        "worker": "kiro",
        "image": image,
        "source": "worker-cli/fixture",
        "observed_at": "2026-11-30 10:00:00",
        "models": [{"id": "model", "efforts": ["low", "high"]}],
        "defaults": {"model": "model", "effort": "low"},
    }
    path = area / "worker-options.json"
    path.write_text(json.dumps(snapshot))
    return (
        WorkAPI(tmp_path / DATABASE_PATH),
        GoalAPI(tmp_path / DATABASE_PATH),
        path,
        snapshot,
    )


def test_worker_options_support_the_runtimes_bare_image_digest(configured):
    work, _, path, snapshot = configured
    runtime_path = path.with_name("worker-runtime.json")
    runtime = json.loads(runtime_path.read_text())
    runtime["image"] = snapshot["image"] = "sha256:" + "a" * 64
    runtime_path.write_text(json.dumps(runtime))
    path.write_text(json.dumps(snapshot))
    planned = WorkerRuntime.read(runtime_path).plan(
        "bare-image", "kiro", "model", "low"
    )
    assert planned.runtime["image"] == snapshot["image"]
    result = work.get_worker_options()
    assert result["status"] == "available"
    assert result["options"].image == snapshot["image"]


@pytest.mark.parametrize(
    "change",
    [
        {"worker": "codex"},
        {"image": "other@sha256:" + "b" * 64},
        {"source": "secret\ncredential"},
        {"observed_at": "not-a-date"},
        {"models": []},
        {"models": [{"id": "model", "efforts": ["low", "low"]}]},
        {"defaults": {"model": "model", "effort": "ultra"}},
        {"provider_file": "/private/secret"},
        {"models": "not-a-catalog"},
    ],
)
def test_malformed_or_mismatched_options_are_unavailable(configured, change):
    work, _, path, snapshot = configured
    path.write_text(json.dumps(snapshot | change))
    result = work.get_worker_options()
    assert result["status"] == "unavailable" and result["options"] is None
    assert "secret" not in json.dumps(result)


def test_options_audit_retains_exact_snapshot_after_preferences_change(configured):
    work, goals, path, snapshot = configured
    run = goals.start_run()
    call = goals.start_tool_call(run["id"], "get_worker_options")
    result = work.get_worker_options(call=call)
    normalized = result | {"options": asdict(result["options"])}
    path.write_text(
        json.dumps(snapshot | {"defaults": {"model": "model", "effort": "high"}})
    )
    with pytest.raises(GoalValidationError):
        goals.finish_tool_call(
            call, "returned", returned_work_read=work.get_worker_options()
        )
    goals.finish_tool_call(call, "returned", returned_work_read=result)
    assert goals.get_run(run["id"])["calls"][0]["work_read"] == normalized
    reopened = WorkAPI(path.parent / "goals.sqlite3")
    assert reopened.get_worker_options()["options"].defaults["effort"] == "high"
    wrong_call = goals.start_tool_call(run["id"], "list_goals")
    with pytest.raises(WorkAuthorizationError):
        work.get_worker_options(call=wrong_call)
    with pytest.raises(GoalValidationError):
        goals.start_tool_call(run["id"], "get_worker_options", target_goal_id=1)
