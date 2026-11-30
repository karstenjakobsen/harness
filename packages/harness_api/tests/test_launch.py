"""Public launch admission, authority and recovery against the local Nomad HTTP fixture."""

import json
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict, replace
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Barrier, Thread

import pytest

from harness_api import (
    GoalValidationError,
    LaunchPreparationError,
    OperatorAPI,
    PreparedLaunch,
    WorkAPI,
    WorkAuthorizationError,
    WorkConflictError,
    WorkNotFoundError,
    WorkStorageError,
)

pytest_plugins = ("test_nomad", "test_work")


@pytest.fixture
def ready_launch(workspace, cluster, worker_inputs, tmp_path, request):
    path, goals, work, item, attempt, scratch = workspace
    backend, _, _, _, _ = cluster
    selection, runtime = worker_inputs
    runtime_dir = tmp_path / "private"
    runtime_dir.mkdir()
    for name in ("credential", "provider-key"):
        (runtime_dir / name).write_text("secret-not-a-reference")
    work.grant_attempt(attempt["id"], "secret-not-a-reference")
    selection = replace(selection, attempt_id=attempt["id"])
    work.bind_attempt_execution(attempt["id"], backend.address, runtime.job_id)
    config = {
        attempt["id"]: PreparedLaunch(
            backend.address,
            asdict(selection),
            asdict(runtime),
            str(scratch),
            str(runtime_dir),
        )
    }
    work = WorkAPI(path, launch_configuration=config)
    grant = None
    if getattr(request, "param", None) == "registered":
        name = OperatorAPI(path).get_operator(item["operator_id"])["name"]
        run = goals.start_run(operator_name=name)
    else:
        grant = work.grant_launch(attempt["id"], item["operator_id"])
        run = goals.start_run(launch_grant_id=grant["id"])
    return path, goals, work, item, attempt["id"], config, grant, run


def call_for(goals, run, attempt_id):
    return goals.start_tool_call(
        run["id"], "launch_attempt", target_attempt_id=attempt_id
    )


def fresh_launch(path, attempt_id, config=None, grant=None):
    code = """
import json,sys
from harness_api import WorkAPI,GoalAPI,read_launch_configuration
path, attempt, config, grant = sys.argv[1:]
work = WorkAPI(path, launch_configuration=read_launch_configuration(config) if config else None)
if grant:
    goals = GoalAPI(path)
    run = goals.start_run(launch_grant_id=int(grant))
    call = goals.start_tool_call(run['id'], 'launch_attempt', target_attempt_id=attempt)
    result = work.launch_attempt(attempt, call=call)
    goals.finish_tool_call(call, 'returned', returned_launch=result)
else:
    result = {'launch': work.get_attempt_launch(attempt)}
inspection = work.inspect_attempt_execution(attempt)
from dataclasses import asdict
if inspection['status'] is not None:
    inspection['status'] = asdict(inspection['status'])
result['inspection'] = inspection
print(json.dumps(result))
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(path),
            attempt_id,
            str(config) if config else "",
            str(grant) if grant else "",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_admitted_launch_replay_recovers_after_worker_credential_revocation(
    ready_launch, cluster
):
    _, goals, work, _, attempt, _, _, run = ready_launch
    original = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    work.revoke_attempt_grant(attempt)
    replay = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert replay["launch"] == original["launch"]
    assert replay["recovered"] and len(cluster[2]) == 1


def test_confirmed_collection_and_lost_mcp_reply_preserve_original(
    ready_launch, cluster, tmp_path
):
    path, goals, work, item, attempt, config, grant, run = ready_launch
    _, jobs, posts, _, state = cluster
    original = call_for(goals, run, attempt)
    result = work.launch_attempt(attempt, call=original)
    assert result["launch"]["outcome"] == "confirmed"
    assert result["launch"]["originating_call"] == original
    assert result["launch"]["operator_id"] == item["operator_id"]
    assert result["launch"]["grant_id"] == grant["id"]
    # The protocol reply may be lost. The saved outcome and audit survive.
    audit = goals.get_run(run["id"])["calls"][0]
    assert audit["outcome"] == "unfinished" and audit["launch"] == result
    jobs.clear()
    found = fresh_launch(path, attempt)
    assert found["launch"] == result["launch"]
    assert found["inspection"]["availability"] == "missing"
    config_path = tmp_path / "launch.json"
    config_path.write_text(
        json.dumps({key: asdict(value) for key, value in config.items()})
    )
    replay = fresh_launch(path, attempt, config_path, grant["id"])
    assert replay["launch"] == result["launch"]
    assert replay["inspection"]["availability"] == "missing"
    assert len(posts) == 1 and not state["deletes"]
    assert work.get_attempt(attempt)["container_id"] is None
    assert work.list_artifacts(item["goal_id"]) == []
    assert goals.get_goal(item["goal_id"])["status"] == "active"
    assert goals.get_goal(item["goal_id"])["revision"] == 1
    print(
        "confirmed launch + lost MCP reply + collection: original confirmed, current missing; registrations=1"
    )


@pytest.mark.parametrize("retained", [True, False])
def test_lost_registration_reply_fresh_replay_never_registers(
    ready_launch, cluster, tmp_path, retained
):
    path, goals, work, _, attempt, config, grant, run = ready_launch
    _, jobs, posts, _, state = cluster
    state["get_status"] = 503
    original = call_for(goals, run, attempt)
    result = work.launch_attempt(attempt, call=original)
    assert result["launch"]["outcome"] == "unknown" and len(posts) == 1
    goals.finish_tool_call(original, "returned", returned_launch=result)
    original_history = goals.get_run(run["id"])
    state["get_status"] = None
    if not retained:
        jobs.clear()
    config_path = tmp_path / "launch.json"
    config_path.write_text(
        json.dumps({key: asdict(value) for key, value in config.items()})
    )
    replay = fresh_launch(path, attempt, config_path, grant["id"])
    assert replay["launch"] == result["launch"]
    assert replay["recovered"] is retained
    assert replay["inspection"]["availability"] == (
        "observed" if retained else "missing"
    )
    assert len(posts) == 1 and not state["deletes"]
    assert goals.get_run(run["id"]) == original_history
    print(
        f"unknown launch retained={retained}: fresh-process replay registrations=0; original call unchanged"
    )


@pytest.mark.parametrize(
    "denial",
    [
        "advisory",
        "scope",
        "assignment",
        "withdraw",
        "regrant",
        "revision",
        "operator",
        "action",
        "target",
        "finished-run",
        "finished-call",
        "foreign",
    ],
)
def test_authority_denials_make_zero_scheduler_requests(ready_launch, cluster, denial):
    path, goals, work, item, attempt, _, grant, run = ready_launch
    _, _, posts, _, state = cluster
    if denial in ("advisory", "assignment"):
        if denial == "assignment":
            with closing(sqlite3.connect(path, autocommit=True)) as db:
                db.execute(
                    "INSERT INTO goal_assignments(goal_id,operator_id) VALUES (?,?)",
                    (item["goal_id"], item["operator_id"]),
                )
        run = goals.start_run()
    if denial == "scope":
        attempt = work.create_attempt("other-attempt", item["id"])["id"]
    call = call_for(goals, run, attempt)
    if denial in ("withdraw", "regrant"):
        work.withdraw_launch_grant(grant["id"])
        if denial == "regrant":
            replacement = work.grant_launch(attempt, item["operator_id"])
            assert replacement["id"] != grant["id"]
    elif denial == "revision":
        goals.update_goal(item["goal_id"], title="New revision")
    elif denial == "operator":
        OperatorAPI(path).unregister_operator(item["operator_id"])
    elif denial == "action":
        call = goals.start_tool_call(run["id"], "list_goals")
    elif denial == "target":
        attempt = "different"
    elif denial == "finished-run":
        goals.finish_run(run["id"], "succeeded")
    elif denial == "finished-call":
        goals.finish_tool_call(call, "denied")
    elif denial == "foreign":
        with closing(sqlite3.connect(path, autocommit=True)) as db:
            db.execute(
                "INSERT INTO users(username, display_name) VALUES ('foreign', 'Foreign')"
            )
            db.execute(
                "UPDATE operator_runs SET owner_user_id = 2 WHERE id = ?", (run["id"],)
            )
    before = work.get_attempt_details("first-attempt")
    with pytest.raises((WorkAuthorizationError, GoalValidationError)):
        work.launch_attempt(attempt, call=call)
    assert not posts and not state["reads"] and not state["deletes"]
    assert work.get_attempt_details("first-attempt") == before
    assert work.get_attempt_launch("first-attempt") is None


@pytest.mark.parametrize(
    "missing",
    [
        "config",
        "binding",
        "scratch",
        "credential",
        "provider",
        "job",
        "address",
        "attempt",
        "model",
        "volume",
        "image",
        "endpoint",
        "unknown-field",
    ],
)
def test_preparation_failures_do_not_consume_admission(ready_launch, cluster, missing):
    path, goals, work, item, attempt, config, _, run = ready_launch
    _, _, posts, _, state = cluster
    preparation = config[attempt]
    if missing == "config":
        config = {}
    elif missing == "binding":
        attempt = work.create_attempt("unbound", item["id"])["id"]
        grant = work.grant_launch(attempt, item["operator_id"])
        run = goals.start_run(launch_grant_id=grant["id"])
    elif missing == "scratch":
        preparation = replace(
            preparation, workspace_path="/nonexistent/prepared-workspace"
        )
    elif missing in ("credential", "provider"):
        from pathlib import Path

        (
            Path(preparation.runtime_path)
            / ("provider-key" if missing == "provider" else "credential")
        ).unlink()
    elif missing == "address":
        preparation = replace(preparation, nomad_address="http://127.0.0.1:1")
    elif missing in ("attempt", "model"):
        preparation = replace(
            preparation,
            selection=preparation.selection
            | {("attempt_id" if missing == "attempt" else "model"): None},
        )
    else:
        key, value = {
            "job": ("job_id", "other"),
            "volume": ("workspace_volume", preparation.runtime["runtime_volume"]),
            "image": ("image", "floating:latest"),
            "endpoint": ("mcp_url", "http://host?token=secret"),
            "unknown-field": ("credential", "secret"),
        }[missing]
        preparation = replace(preparation, runtime=preparation.runtime | {key: value})
    if config:
        config[attempt] = preparation
    work = WorkAPI(path, launch_configuration=config)
    with pytest.raises(LaunchPreparationError):
        work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert not posts and not state["reads"] and not state["deletes"]
    assert work.get_attempt_launch(attempt) is None


def test_concurrent_calls_admit_one_dispatch_and_release_sqlite(ready_launch, cluster):
    path, goals, work, _, attempt, _, _, run = ready_launch
    _, _, posts, _, state = cluster
    calls = [call_for(goals, run, attempt) for _ in range(2)]
    barrier = Barrier(2)

    def launch(call):
        barrier.wait()
        return work.launch_attempt(attempt, call=call)

    def lock_database():
        with closing(sqlite3.connect(path, timeout=2, autocommit=True)) as db:
            db.execute("BEGIN EXCLUSIVE")
            db.execute("ROLLBACK")

    state["on_read"] = lock_database
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(launch, calls))
    assert len(posts) == 1
    assert (
        results[0]["launch"]["originating_call"]
        == results[1]["launch"]["originating_call"]
    )
    assert WorkAPI(path).get_attempt_launch(attempt)["outcome"] == "confirmed"


def test_admission_rollback_does_not_dispatch_or_consume_attempt(ready_launch, cluster):
    path, goals, work, _, attempt, _, _, run = ready_launch
    _, _, posts, _, state = cluster
    call = call_for(goals, run, attempt)
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute(
            "CREATE TRIGGER fail_launch_link BEFORE INSERT ON run_call_launches BEGIN SELECT RAISE(ABORT, 'failed link'); END"
        )
    with pytest.raises(WorkStorageError):
        work.launch_attempt(attempt, call=call)
    assert work.get_attempt_launch(attempt) is None
    assert not posts and not state["reads"]
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute("DROP TRIGGER fail_launch_link")
    assert work.launch_attempt(attempt, call=call)["launch"]["outcome"] == "confirmed"


@pytest.mark.parametrize("interruption", ["before-send", "before-finalization"])
def test_interruption_never_reopens_dispatch(
    ready_launch, cluster, monkeypatch, interruption
):
    from harness_api import NomadBackend

    path, goals, work, _, attempt, _, _, run = ready_launch
    _, jobs, posts, _, state = cluster
    call = call_for(goals, run, attempt)
    original = NomadBackend.start_worker

    def interrupt(backend, selection, runtime):
        if interruption == "before-finalization":
            original(backend, selection, runtime)
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(NomadBackend, "start_worker", interrupt)
        with pytest.raises(KeyboardInterrupt):
            work.launch_attempt(attempt, call=call)
    saved = WorkAPI(path).get_attempt_launch(attempt)
    assert saved["outcome"] == "unknown" and saved["finalized_at"] is None
    assert saved["originating_call"] == call
    audit = goals.get_run(run["id"])["calls"][0]
    assert audit["outcome"] == "unfinished"
    assert audit["launch"]["launch"]["outcome"] == "unknown"
    count = len(posts)
    jobs.clear()
    replay = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert (
        replay["launch"] == saved and replay["inspection"]["availability"] == "missing"
    )
    assert len(posts) == count and not state["deletes"]


def test_replay_refuses_changed_preparation_and_foreign_retained_job(
    ready_launch, cluster
):
    path, goals, work, _, attempt, config, _, run = ready_launch
    _, jobs, posts, _, state = cluster
    state["get_status"] = 503
    saved = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    state["get_status"] = None
    preparation = config[attempt]
    changed = replace(
        preparation, selection=preparation.selection | {"model": "changed-model"}
    )
    changed_work = WorkAPI(path, launch_configuration={attempt: changed})
    reads = len(state["reads"])
    with pytest.raises(WorkConflictError):
        changed_work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert len(state["reads"]) == reads
    jobs[preparation.runtime["job_id"]]["Meta"]["harness_spec_sha256"] = "foreign"
    replay = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert replay["inspection"]["availability"] == "unavailable"
    assert replay["launch"] == saved["launch"]
    assert len(posts) == 1


def test_definite_rejection_is_saved_and_not_retried(ready_launch, cluster):
    _, goals, work, _, attempt, _, _, run = ready_launch
    _, _, posts, _, state = cluster
    state["post_status"] = 403
    result = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert result["launch"]["outcome"] == "rejected"
    replay = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert replay["launch"] == result["launch"]
    assert len(posts) == 1


def test_launch_grants_keep_one_grant_per_run_and_authorize_distinct_launcher(
    ready_launch, cluster
):
    path, goals, work, item, attempt, _, grant, _ = ready_launch
    other = OperatorAPI(path).register_operator("Launcher")
    other_grant = work.grant_launch(attempt, other["id"])
    with pytest.raises(GoalValidationError, match="one grant"):
        goals.start_run(launch_grant_id=grant["id"], delegation_grant_id=1)
    other_run = goals.start_run(launch_grant_id=other_grant["id"])
    assert goals.get_run_write_action(other_run["id"]) == "launch_attempt"
    OperatorAPI(path).unregister_operator(item["operator_id"])
    assert goals.get_run_write_action(other_run["id"]) is None
    with pytest.raises(WorkAuthorizationError):
        work.launch_attempt(attempt, call=call_for(goals, other_run, attempt))
    assert not cluster[2] and not cluster[4]["reads"]


def test_launch_history_roundtrips_http_and_audited_history_read(ready_launch, cluster):
    from fastapi.testclient import TestClient

    from harness_api.app import create_app

    path, goals, work, _, attempt, _, _, run = ready_launch
    original = call_for(goals, run, attempt)
    result = work.launch_attempt(attempt, call=original)
    with pytest.raises(GoalValidationError, match="saved result"):
        goals.finish_tool_call(original, "denied")
    goals.finish_tool_call(original, "returned", returned_launch=result)
    saved = goals.get_run(run["id"])
    reader = goals.start_run()
    history_call = goals.start_tool_call(
        reader["id"], "get_run", target_run_id=run["id"]
    )
    history = goals.get_run(run["id"], call=history_call)
    goals.finish_tool_call(history_call, "returned", history_result=history)
    snapshot = goals.get_run(reader["id"])["calls"][0]["returned_history"]
    assert snapshot["calls"][0]["launch"] == result
    assert snapshot["calls"][0]["target_attempt_id"] == attempt
    cluster[1].clear()
    with TestClient(create_app(path)) as http:
        assert http.get(f"/runs/{run['id']}").raise_for_status().json() == saved
    assert goals.get_run(reader["id"])["calls"][0]["returned_history"] == snapshot


def test_launch_does_not_follow_registration_redirect(ready_launch, cluster):
    _, goals, work, _, attempt, _, _, run = ready_launch
    received = []

    class Destination(BaseHTTPRequestHandler):
        def do_POST(self):
            received.append(self.path)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Destination) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            cluster[4]["post_redirect"] = (
                f"http://127.0.0.1:{server.server_port}/v1/jobs"
            )
            result = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
            assert result["launch"]["outcome"] == "rejected"
            assert not received and len(cluster[2]) == 1
            assert not cluster[4]["reads"] and not cluster[4]["deletes"]
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize(
    "address", ["http://host:private-config-value", "http://[private-config-value]"]
)
def test_invalid_destination_does_not_echo_configuration(
    ready_launch, cluster, address
):
    path, goals, _, _, attempt, config, _, run = ready_launch
    config[attempt] = replace(config[attempt], nomad_address=address)
    work = WorkAPI(path, launch_configuration=config)
    with pytest.raises(LaunchPreparationError) as caught:
        work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert "private-config-value" not in str(caught.value)
    assert not cluster[2] and not cluster[4]["reads"] and not cluster[4]["deletes"]
    assert work.get_attempt_launch(attempt) is None


@pytest.mark.parametrize("changed_at", ["inspection-job", "allocation"])
def test_replay_never_attributes_a_changed_prepared_spec_between_reads(
    ready_launch, cluster, changed_at
):
    import copy

    _, goals, work, _, attempt, config, _, run = ready_launch
    _, jobs, posts, allocations, state = cluster
    original = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    handle = config[attempt].runtime["job_id"]
    allocation = {
        "ID": "changed-prepared-spec",
        "JobID": handle,
        "Job": copy.deepcopy(jobs[handle]),
        "CreateIndex": 1,
        "ClientStatus": "complete",
        "DesiredStatus": "run",
        "TaskStates": {"workload": {"Events": [{"Type": "Terminated", "ExitCode": 0}]}},
    }
    allocations.append(allocation)
    state["reads"].clear()

    def change_spec():
        reads = state["reads"]
        if changed_at == "inspection-job" and reads == [
            f"/v1/job/{handle}",
            f"/v1/job/{handle}",
        ]:
            jobs[handle]["Meta"]["harness_spec_sha256"] = "b" * 64
            allocation["Job"] = copy.deepcopy(jobs[handle])
        elif (
            changed_at == "allocation"
            and reads[-1] == f"/v1/allocation/{allocation['ID']}"
        ):
            allocation["Job"]["Meta"]["harness_spec_sha256"] = "b" * 64

    state["on_read"] = change_spec
    replay = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    if changed_at == "inspection-job":
        # Recovery must not read and validate one job, then inspect a second
        # snapshot without the admitted fingerprint.
        assert state["reads"].count(f"/v1/job/{handle}") == 1
        assert replay["inspection"]["availability"] == "observed"
        assert replay["inspection"]["status"]["exit_code"] == 0
    else:
        assert replay["inspection"]["availability"] == "unavailable"
        assert replay["inspection"]["status"] is None
    assert replay["launch"] == original["launch"]
    assert len(posts) == 1 and not state["deletes"]


def test_owner_inspection_checks_durable_preparation_without_startup_config(
    ready_launch, cluster
):
    path, goals, work, _, attempt, config, _, run = ready_launch
    original = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    handle = config[attempt].runtime["job_id"]
    cluster[1][handle]["Meta"]["harness_spec_sha256"] = "b" * 64
    observed = WorkAPI(path).inspect_attempt_execution(attempt)
    assert observed["availability"] == "unavailable" and observed["status"] is None
    assert WorkAPI(path).get_attempt_launch(attempt) == original["launch"]
    assert len(cluster[2]) == 1 and not cluster[4]["deletes"]


@pytest.mark.parametrize(
    "error_type",
    [
        RuntimeError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        OSError,
        HTTPException,
    ],
)
def test_unexpected_dispatch_error_surfaces_with_admission_retained(
    ready_launch, cluster, monkeypatch, error_type
):
    from harness_api import NomadBackend

    _, goals, work, _, attempt, _, _, run = ready_launch
    call = call_for(goals, run, attempt)

    def fail(*args):
        raise error_type("Unexpected backend failure")

    with monkeypatch.context() as patch:
        patch.setattr(NomadBackend, "start_worker", fail)
        with pytest.raises(error_type, match="Unexpected backend"):
            work.launch_attempt(attempt, call=call)
    goals.finish_tool_call(call, "failed")
    saved = work.get_attempt_launch(attempt)
    assert saved["outcome"] == "unknown" and saved["finalized_at"] is None
    assert goals.get_run(run["id"])["calls"][0]["outcome"] == "failed"
    replay = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert replay["launch"] == saved
    assert replay["inspection"]["availability"] == "missing"
    assert not cluster[2] and not cluster[4]["deletes"]


def test_foreign_job_conflict_surfaces_and_admission_survives_collection(
    ready_launch, cluster, tmp_path
):
    from harness_api import NomadWorkerAttempt, NomadWorkerRuntimeBinding

    path, goals, work, _, attempt, config, grant, run = ready_launch
    backend, jobs, posts, _, state = cluster
    preparation = config[attempt]
    foreign = NomadWorkerAttempt(
        **(preparation.selection | {"attempt_id": "someone-elses-attempt"})
    )
    runtime = NomadWorkerRuntimeBinding(**preparation.runtime)
    backend.start_worker(foreign, runtime)
    foreign_job = json.dumps(jobs, sort_keys=True)
    call = call_for(goals, run, attempt)
    with pytest.raises(WorkConflictError, match="different metadata"):
        work.launch_attempt(attempt, call=call)
    saved = WorkAPI(path).get_attempt_launch(attempt)
    assert saved["originating_call"] == call and saved["grant_id"] == grant["id"]
    assert saved["outcome"] == "unknown" and saved["finalized_at"] is None
    goals.finish_tool_call(call, "failed")
    history = goals.get_run(run["id"])
    replay = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert replay["inspection"]["availability"] == "unavailable"
    assert replay["launch"] == saved
    assert json.dumps(jobs, sort_keys=True) == foreign_job
    jobs.clear()
    config_path = tmp_path / "launch.json"
    config_path.write_text(
        json.dumps({key: asdict(value) for key, value in config.items()})
    )
    found = fresh_launch(path, attempt, config_path, grant["id"])
    assert found["launch"] == saved and found["inspection"]["availability"] == "missing"
    assert goals.get_run(run["id"])["calls"][0] == history["calls"][0]
    assert len(posts) == 2 and not state["deletes"]


@pytest.mark.parametrize("ready_launch", ["registered"], indirect=True)
def test_registered_launch_replay_keeps_original_actor_without_grants(
    ready_launch, cluster
):
    path, goals, work, item, attempt, _, grant, run = ready_launch
    assert grant is None
    other = OperatorAPI(path).register_operator("Launcher")
    run = goals.start_run(operator_name="Launcher")
    original = call_for(goals, run, attempt)
    result = work.launch_attempt(attempt, call=original)
    saved = result["launch"]
    assert saved["grant_id"] is None and saved["operator_id"] == other["id"]
    assert saved["operator_id"] != item["operator_id"]
    assert saved["originating_call"] == original and saved["outcome"] == "confirmed"
    assert goals.get_run(run["id"])["calls"][0]["launch"] == result
    goals.finish_tool_call(original, "returned", returned_launch=result)
    cluster[1].clear()
    replay = work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert (
        replay["launch"] == saved and replay["inspection"]["availability"] == "missing"
    )
    assert len(cluster[2]) == 1
    before = (len(cluster[2]), len(cluster[4]["reads"]))
    OperatorAPI(path).unregister_operator(other["id"])
    OperatorAPI(path).register_operator("Launcher")
    with pytest.raises(WorkAuthorizationError):
        work.launch_attempt(attempt, call=call_for(goals, run, attempt))
    assert (len(cluster[2]), len(cluster[4]["reads"])) == before
    assert work.get_attempt_launch(attempt) == saved
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT count(*) FROM attempt_launch_grants").fetchone() == (
            0,
        )


@pytest.mark.parametrize("ready_launch", ["registered"], indirect=True)
@pytest.mark.parametrize(
    "invalid", ["missing-preparation", "revoked", "stale", "target", "foreign"]
)
def test_registered_launch_denials_contact_zero_scheduler_endpoints(
    ready_launch, cluster, invalid
):
    path, goals, work, item, attempt, _, _, run = ready_launch
    call = call_for(goals, run, attempt)
    if invalid == "missing-preparation":
        work = WorkAPI(path)
    elif invalid == "revoked":
        OperatorAPI(path).unregister_operator(item["operator_id"])
    elif invalid == "stale":
        goals.update_goal(item["goal_id"], title="Changed")
    elif invalid == "target":
        attempt = "other"
    elif invalid == "foreign":
        from harness_api import UserAPI

        foreign = UserAPI(path).create_user("foreign")["id"]
        with closing(sqlite3.connect(path, autocommit=True)) as db:
            db.execute(
                "UPDATE goals SET owner_user_id = ? WHERE id = ?",
                (foreign, item["goal_id"]),
            )
    with pytest.raises(
        (LaunchPreparationError, WorkAuthorizationError, WorkNotFoundError)
    ):
        work.launch_attempt(attempt, call=call)
    assert not cluster[2] and not cluster[4]["reads"] and not cluster[4]["deletes"]
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT count(*) FROM attempt_launches").fetchone() == (0,)
