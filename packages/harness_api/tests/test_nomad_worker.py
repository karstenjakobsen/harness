from dataclasses import asdict, replace

import pytest

from harness_api import (
    NomadWorkerAttempt,
    NomadWorkerRuntimeBinding,
    render_nomad_worker_job,
)


@pytest.fixture
def attempt():
    return NomadWorkerAttempt("standalone-attempt", "codex", "render-model", "low")


@pytest.fixture
def binding():
    return NomadWorkerRuntimeBinding(
        job_id="standalone-job",
        image="worker@sha256:" + "a" * 64,
        user="37:43",
        workspace_volume="prepared-workspace",
        runtime_volume="prepared-runtime",
        mcp_url="http://127.0.0.1:18173/mcp",
        auth="api-key",
    )


def task(job):
    return job["Job"]["TaskGroups"][0]["Tasks"][0]


def test_render_is_deterministic_and_uses_only_prepared_resources(
    attempt, binding, tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CODEX_API_KEY", "unrelated-provider-secret")
    monkeypatch.setenv("HARNESS_WORKER_TOKEN", "unrelated-attempt-secret")
    before = asdict(attempt), asdict(binding)
    job = render_nomad_worker_job(attempt, binding)
    assert job == render_nomad_worker_job(attempt, binding)
    assert (asdict(attempt), asdict(binding)) == before
    assert job["EnforceIndex"] is True and job["JobModifyIndex"] == 0
    assert job["Job"]["ID"] == job["Job"]["Name"] == binding.job_id
    assert "Meta" not in job["Job"]
    (group,) = job["Job"]["TaskGroups"]
    assert group["Count"] == 1
    assert group["RestartPolicy"] == {"Attempts": 0, "Mode": "fail"}
    assert group["ReschedulePolicy"] == {"Attempts": 0, "Unlimited": False}
    assert group["Volumes"]["scratch"]["Source"] == binding.workspace_volume
    assert group["Volumes"]["runtime"]["Source"] == binding.runtime_volume
    assert len(group["Tasks"]) == 1
    worker = task(job)
    assert worker["User"] == "37:43"
    assert worker["Env"]["HARNESS_WORKER_ATTEMPT_ID"] == attempt.attempt_id
    assert worker["Config"]["image"] == binding.image
    assert worker["Config"]["entrypoint"] == ["sh"]
    assert "HARNESS_WORKER_BRIEF_ONLY" not in worker["Env"]
    assert worker["VolumeMounts"] == [
        {"Volume": "scratch", "Destination": "/workspace", "ReadOnly": False},
        {"Volume": "runtime", "Destination": "/runtime", "ReadOnly": True},
    ]
    assert "unrelated-provider-secret" not in str(job)
    assert "unrelated-attempt-secret" not in str(job)
    assert list(tmp_path.iterdir()) == []
    worker["Env"]["mutation"] = "not shared"
    assert "mutation" not in task(render_nomad_worker_job(attempt, binding))["Env"]


def test_credential_identity_is_resolved_before_rendering_and_delivery_is_observable(
    attempt, binding
):
    # Two owner accounts can resolve to the same prepared file delivery binding.
    deliveries = {
        "owner-credential-one": binding,
        "owner-credential-two": replace(binding),
    }
    file_job = render_nomad_worker_job(attempt, deliveries["owner-credential-one"])
    assert file_job == render_nomad_worker_job(
        attempt, deliveries["owner-credential-two"]
    )
    variable_job = render_nomad_worker_job(
        attempt, replace(binding, provider_variable="owner/render-17/key")
    )
    file_task, variable_task = task(file_job), task(variable_job)
    assert file_task["Env"] == variable_task["Env"]
    assert "Templates" not in file_task
    assert "/runtime/provider-key" in file_task["Config"]["args"][1]
    assert "$NOMAD_SECRETS_DIR/provider-key" in variable_task["Config"]["args"][1]
    (template,) = variable_task["Templates"]
    assert template == {
        "DestPath": "secrets/provider-key",
        "EmbeddedTmpl": '{{ with nomadVar "owner/render-17/key" }}{{ .api_key }}{{ end }}',
        "Perms": "0600",
        "Once": True,
        "ErrMissingKey": True,
    }
    changed = task(
        render_nomad_worker_job(
            attempt, replace(binding, provider_variable='owner/render-17/"other"')
        )
    )
    assert changed["Config"] == variable_task["Config"]
    assert changed["Env"] == variable_task["Env"]
    assert changed["Templates"][0] == template | {
        "EmbeddedTmpl": '{{ with nomadVar "owner/render-17/\\"other\\"" }}{{ .api_key }}{{ end }}'
    }
    assert "owner-credential" not in str(file_job)


def test_workspace_and_runtime_volumes_must_differ(binding):
    with pytest.raises(ValueError, match="different"):
        replace(binding, runtime_volume=binding.workspace_volume)


@pytest.mark.parametrize("attempt_id", ["A9._-", "a" * 128])
def test_valid_attempt_id_boundaries_are_preserved(attempt, binding, attempt_id):
    job = render_nomad_worker_job(replace(attempt, attempt_id=attempt_id), binding)
    assert task(job)["Env"]["HARNESS_WORKER_ATTEMPT_ID"] == attempt_id


@pytest.mark.parametrize("worker", [None, "codex", "kiro"])
def test_launch_selection_preserves_worker_environment(worker, binding):
    selection = (
        NomadWorkerAttempt("attempt")
        if worker is None
        else NomadWorkerAttempt("attempt", worker, "model", "low")
    )
    runtime = replace(binding, auth="auth-json") if worker is None else binding
    job_task = task(render_nomad_worker_job(selection, runtime))
    if worker is None:
        assert set(job_task["Env"]) == {
            "HARNESS_WORKER_ATTEMPT_ID",
            "HARNESS_WORKER_MCP_URL",
        }
        assert "/runtime/auth.json" in job_task["Config"]["args"][1]
    else:
        assert job_task["Env"]["HARNESS_WORKER_ENGINE"] == worker
        assert job_task["Env"]["HARNESS_WORKER_MODEL"] == "model"
        assert job_task["Env"]["HARNESS_WORKER_EFFORT"] == "low"
        assert job_task["Env"]["HARNESS_WORKER_AUTH"] == "api-key"
        assert ("KIRO_HOME" in job_task["Env"]) == (worker == "kiro")
        if worker == "kiro":
            assert job_task["Env"]["HOME"] == job_task["Env"]["KIRO_HOME"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("job_id", "another-job"),
        ("image", "worker@sha256:" + "b" * 64),
        ("user", "101:102"),
        ("workspace_volume", "other-workspace"),
        ("runtime_volume", "other-runtime"),
        ("mcp_url", "https://worker.example/mcp?label=%22%5C"),
    ],
)
def test_prepared_binding_changes_are_reflected(attempt, binding, field, value):
    original = render_nomad_worker_job(attempt, binding)
    changed = render_nomad_worker_job(attempt, replace(binding, **{field: value}))
    assert changed != original
    if field == "job_id":
        assert changed["Job"]["ID"] == changed["Job"]["Name"] == value
    elif field == "image":
        assert task(changed)["Config"]["image"] == value
    elif field == "user":
        assert task(changed)["User"] == value
    elif field == "mcp_url":
        assert task(changed)["Env"]["HARNESS_WORKER_MCP_URL"] == value
    else:
        name = "scratch" if field == "workspace_volume" else "runtime"
        assert changed["Job"]["TaskGroups"][0]["Volumes"][name]["Source"] == value


@pytest.mark.parametrize(
    ("field", "value", "environment"),
    [
        ("attempt_id", "new-attempt", "HARNESS_WORKER_ATTEMPT_ID"),
        ("model", "another-model", "HARNESS_WORKER_MODEL"),
        ("effort", "high", "HARNESS_WORKER_EFFORT"),
    ],
)
def test_attempt_changes_are_reflected(attempt, binding, field, value, environment):
    assert (
        task(render_nomad_worker_job(replace(attempt, **{field: value}), binding))[
            "Env"
        ][environment]
        == value
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"attempt_id": ""},
        {"worker": "other"},
        {"worker": None, "model": "model"},
        {"model": None},
        {"effort": ""},
        {"model": "not a model"},
        {"attempt_id": "bad\x00id"},
        {"attempt_id": "two words"},
        {"attempt_id": "a" * 129},
        {"attempt_id": "_invalid-start"},
    ],
)
def test_invalid_attempt_selection_is_rejected(attempt, changes):
    with pytest.raises(ValueError):
        replace(attempt, **changes)


@pytest.mark.parametrize(
    "changes",
    [
        {"job_id": ""},
        {"image": "worker:latest"},
        {"user": ""},
        {"workspace_volume": ""},
        {"runtime_volume": ""},
        {"mcp_url": "file:///mcp"},
        {"mcp_url": "http://user:secret@host/mcp"},
        {"mcp_url": "http://host:invalid/mcp"},
        {"mcp_url": "http://host:65536/mcp"},
        {"mcp_url": "http://host:0/mcp"},
        {"mcp_url": "http://not a host/mcp"},
        {"mcp_url": "http://host/\nmcp"},
        {"auth": "unknown"},
        {"auth": "auth-json", "provider_variable": "owner/key"},
        {"provider_variable": ""},
    ],
)
def test_invalid_runtime_binding_is_rejected(binding, changes):
    with pytest.raises(ValueError):
        replace(binding, **changes)


def test_incompatible_worker_and_delivery_are_rejected(binding):
    for attempt, runtime in (
        (NomadWorkerAttempt("default"), binding),
        (
            NomadWorkerAttempt("kiro", "kiro", "model", "low"),
            replace(binding, auth="auth-json"),
        ),
        (
            NomadWorkerAttempt("kiro", "kiro", "model", "low"),
            replace(binding, provider_variable="owner/key"),
        ),
    ):
        with pytest.raises(ValueError):
            render_nomad_worker_job(attempt, runtime)
