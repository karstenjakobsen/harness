"""Owner-scoped immutable execution intent and read-only Nomad observations."""

import copy
import json
import os
import socket
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Barrier, Thread

import pytest

from harness_api import (
    OperatorAPI,
    UserAPI,
    WorkAPI,
    WorkAuthorizationError,
    WorkConflictError,
    WorkNotFoundError,
    WorkStorageError,
    WorkValidationError,
)

pytest_plugins = ("test_nomad", "test_work")


def test_binding_is_durable_intent_and_identical_retry_preserves_record(
    workspace, cluster
):
    path, _, work, _, attempt, _ = workspace
    backend, _, requests, _, state = cluster
    before = work.get_attempt_details(attempt["id"])
    saved = work.bind_attempt_execution(
        attempt["id"], backend.address + "/", "worker.job-1"
    )
    assert saved == {
        "attempt_id": attempt["id"],
        "nomad_address": backend.address,
        "job_id": "worker.job-1",
        "bound_at": saved["bound_at"],
    }
    assert saved["bound_at"]
    assert work.get_attempt_details(attempt["id"]) == before
    assert (
        WorkAPI(path).bind_attempt_execution(
            attempt["id"], backend.address, "worker.job-1"
        )
        == saved
    )
    assert not requests and not state["reads"] and not state["deletes"]


@pytest.mark.parametrize("changed", ["address", "job", "other-attempt"])
def test_binding_conflicts_preserve_history(workspace, changed):
    path, _, work, item, attempt, _ = workspace
    saved = work.bind_attempt_execution(attempt["id"], "http://127.0.0.1:1", "one")
    other = work.create_attempt("other", item["id"])
    before = work.get_attempt_details(attempt["id"])
    inputs = {
        "address": (attempt["id"], "http://localhost:1", "one"),
        "job": (attempt["id"], "http://127.0.0.1:1", "two"),
        "other-attempt": (other["id"], "http://127.0.0.1:1", "one"),
    }[changed]
    with pytest.raises(WorkConflictError):
        work.bind_attempt_execution(*inputs)
    assert (
        WorkAPI(path).bind_attempt_execution(
            attempt["id"], saved["nomad_address"], "one"
        )
        == saved
    )
    assert work.get_attempt_details(attempt["id"]) == before
    assert work.inspect_attempt_execution(other["id"])["availability"] == "unbound"


@pytest.mark.parametrize(
    "address",
    [
        None,
        17,
        "",
        "localhost:4646",
        "ftp://host",
        "http://",
        "http://host:bad",
        "http://host:65536",
        "http://host:0",
        "http://user:secret@host",
        "http://host?token=secret",
        "http://host#fragment",
        "http://ho st",
        "http://host\n",
        "http://host/\x00",
    ],
)
def test_invalid_addresses_leave_attempt_unbound(workspace, address):
    _, _, work, _, attempt, _ = workspace
    with pytest.raises(WorkValidationError):
        work.bind_attempt_execution(attempt["id"], address, "valid")
    assert work.inspect_attempt_execution(attempt["id"])["availability"] == "unbound"


@pytest.mark.parametrize(
    "job_id",
    [
        None,
        "",
        "../other",
        "has/slash",
        "job?purge=true",
        "job#fragment",
        "two words",
        "bad\nname",
    ],
)
def test_invalid_handles_leave_attempt_unbound(workspace, job_id):
    _, _, work, _, attempt, _ = workspace
    with pytest.raises(WorkValidationError):
        work.bind_attempt_execution(attempt["id"], "http://host", job_id)
    assert work.inspect_attempt_execution(attempt["id"])["availability"] == "unbound"


def test_missing_foreign_and_invalid_attempts_are_not_bound_or_inspected(
    workspace, cluster
):
    path, _, work, item, attempt, _ = workspace
    backend, _, requests, _, state = cluster
    foreign = UserAPI(path).create_user("foreign")
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute(
            "UPDATE goals SET owner_user_id = ? WHERE id = ?",
            (foreign["id"], item["goal_id"]),
        )
    for identifier, error in [
        (attempt["id"], WorkNotFoundError),
        ("missing", WorkNotFoundError),
        ("bad/id", WorkValidationError),
    ]:
        with pytest.raises(error):
            work.bind_attempt_execution(identifier, backend.address, "job")
        with pytest.raises(error):
            work.inspect_attempt_execution(identifier)
    assert not requests and not state["reads"] and not state["deletes"]


@pytest.mark.parametrize("change", ["revision", "operator", "cleaned"])
def test_first_binding_checks_current_work_but_saved_retry_is_only_retrieval(
    workspace, change
):
    path, goals, work, item, attempt, _ = workspace
    work.create_attempt("unbound", item["id"])
    saved = work.bind_attempt_execution(attempt["id"], "http://127.0.0.1:1", "job")
    if change == "revision":
        goals.update_goal(item["goal_id"], title="Changed requirements")
    elif change == "operator":
        OperatorAPI(path).unregister_operator(item["operator_id"])
    else:
        work.set_scratch("unbound", path.parent / "other-scratch")
        work.mark_scratch_cleaned("unbound")
        work.mark_scratch_cleaned(attempt["id"])
    with pytest.raises(
        WorkConflictError if change == "cleaned" else WorkAuthorizationError
    ):
        work.bind_attempt_execution("unbound", "http://127.0.0.1:1", "another")
    assert (
        work.bind_attempt_execution(
            attempt["id"], saved["nomad_address"], saved["job_id"]
        )
        == saved
    )


def test_failed_binding_rolls_back_without_changing_artifact_or_audit(workspace):
    path, _, work, _, attempt, scratch = workspace
    (scratch / "result").write_text("retained result")
    work.submit_work_result(attempt["id"], "first-credential", "result")
    before = work.get_attempt_details(attempt["id"])
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute(
            "CREATE TRIGGER fail_execution AFTER INSERT ON work_attempt_executions BEGIN SELECT RAISE(ABORT, 'failed binding'); END"
        )
    with pytest.raises(WorkStorageError):
        work.bind_attempt_execution(attempt["id"], "http://host", "job")
    assert work.get_attempt_details(attempt["id"]) == before
    assert (
        WorkAPI(path).inspect_attempt_execution(attempt["id"])["availability"]
        == "unbound"
    )


@pytest.mark.parametrize("competition", ["identical", "same-attempt", "same-job"])
def test_concurrent_binding_has_one_immutable_winner(workspace, competition):
    path, _, work, item, attempt, _ = workspace
    work.create_attempt("another", item["id"])
    barrier = Barrier(2, timeout=10)
    inputs = [
        (attempt["id"], "job"),
        (
            "another" if competition == "same-job" else attempt["id"],
            "different" if competition == "same-attempt" else "job",
        ),
    ]

    def bind(values):
        model = WorkAPI(path)
        barrier.wait()
        try:
            return model.bind_attempt_execution(values[0], "http://host", values[1])
        except WorkConflictError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(bind, inputs))
    winners = [r for r in results if r is not None]
    if competition == "identical":
        assert len(winners) == 2 and winners[0] == winners[1]
    else:
        assert len(winners) == 1
    winner = winners[0]
    assert (
        work.bind_attempt_execution(
            winner["attempt_id"], winner["nomad_address"], winner["job_id"]
        )
        == winner
    )


def test_inspection_releases_sqlite_snapshot_and_preserves_backend_observation(
    workspace, cluster, worker_inputs
):
    path, _, work, _, attempt, _ = workspace
    backend, jobs, requests, allocations, state = cluster
    selection, runtime = worker_inputs
    handle = backend.start_worker(replace(selection, attempt_id=attempt["id"]), runtime)
    work.bind_attempt_execution(attempt["id"], backend.address, handle)
    allocations.extend(
        [
            {
                "ID": "original",
                "JobID": handle,
                "Job": copy.deepcopy(jobs[handle]),
                "CreateIndex": 1,
                "ClientStatus": "lost",
                "NextAllocation": "replacement",
            },
            {"ID": "replacement", "CreateIndex": 2, "PreviousAllocation": "original"},
        ]
    )
    before = copy.deepcopy(jobs), work.get_attempt_details(attempt["id"])
    state["reads"].clear()

    def lock_database():
        with closing(sqlite3.connect(path, timeout=0, autocommit=True)) as db:
            db.execute("BEGIN EXCLUSIVE")
            db.execute("ROLLBACK")

    state["on_read"] = lock_database
    result = work.inspect_attempt_execution(attempt["id"])
    assert result["availability"] == "observed" and result["error"] is None
    assert asdict(result["status"]) == {
        "state": "unknown",
        "job_id": handle,
        "allocation_id": "original",
        "exit_code": None,
        "replacement_allocation_ids": ("replacement",),
    }
    assert state["reads"] == [
        f"/v1/job/{handle}",
        f"/v1/job/{handle}/allocations",
        "/v1/allocation/original",
    ]
    assert len(requests) == 1 and not state["deletes"]
    assert (jobs, work.get_attempt_details(attempt["id"])) == before


@pytest.mark.parametrize(
    "failure",
    [
        "missing",
        "forbidden",
        "unreadable",
        "malformed",
        "allocation-missing",
        "allocation-malformed",
    ],
)
def test_unavailable_observations_never_become_execution_or_container_outcomes(
    workspace, cluster, worker_inputs, failure
):
    _, _, work, _, attempt, _ = workspace
    backend, jobs, requests, allocations, state = cluster
    selection, runtime = worker_inputs
    handle = backend.start_worker(replace(selection, attempt_id=attempt["id"]), runtime)
    saved = work.bind_attempt_execution(attempt["id"], backend.address, handle)
    work.record_launch(attempt["id"], "old-container", "sha256:" + "c" * 64)
    work.record_exit(attempt["id"], 0)
    before = work.get_attempt_details(attempt["id"])
    if failure == "missing":
        jobs.clear()
    elif failure == "forbidden":
        state["get_status"] = 403
    elif failure == "unreadable":
        state["invalid_json"] = True
    elif failure == "malformed":
        state["get_status"] = 200
    elif failure == "allocation-malformed":
        allocations.append(
            {
                "ID": "malformed",
                "JobID": handle,
                "Job": copy.deepcopy(jobs[handle]),
                "CreateIndex": 1,
                "ClientStatus": "complete",
                "TaskStates": ["not a task-state mapping"],
            }
        )
    else:
        allocations.append({"ID": "gone", "CreateIndex": 1})
        state["allocation_status"] = 404
    result = work.inspect_attempt_execution(attempt["id"])
    assert result["availability"] == (
        "missing" if failure == "missing" else "unavailable"
    )
    assert result["binding"] == saved and result["status"] is None and result["error"]
    assert work.get_attempt_details(attempt["id"]) == before
    assert len(requests) == 1 and not state["deletes"]


@pytest.mark.parametrize(
    "mismatch", ["attempt", "job", "record-id", "missing-metadata"]
)
def test_bound_inspection_never_attributes_another_execution(
    workspace, cluster, worker_inputs, mismatch
):
    _, _, work, _, attempt, _ = workspace
    backend, jobs, requests, allocations, state = cluster
    selection, runtime = worker_inputs
    handle = backend.start_worker(replace(selection, attempt_id=attempt["id"]), runtime)
    saved = work.bind_attempt_execution(attempt["id"], backend.address, handle)
    allocations.append(
        {
            "ID": "another-workers-success",
            "CreateIndex": 1,
            "ClientStatus": "complete",
            "DesiredStatus": "run",
            "TaskStates": {
                "workload": {"Events": [{"Type": "Terminated", "ExitCode": 0}]}
            },
        }
    )
    if mismatch == "attempt":
        jobs[handle]["Meta"]["harness_worker_attempt_id"] = "another-attempt"
    elif mismatch == "job":
        jobs[handle]["Meta"]["harness_worker_job_id"] = "another-job"
    elif mismatch == "record-id":
        jobs[handle]["ID"] = "another-job"
    else:
        jobs[handle]["Meta"] = None
    before = copy.deepcopy(jobs), work.get_attempt_details(attempt["id"])
    state["reads"].clear()
    result = work.inspect_attempt_execution(attempt["id"])
    assert result["availability"] == "unavailable"
    assert result["binding"] == saved and result["status"] is None and result["error"]
    assert state["reads"] == [f"/v1/job/{handle}"]
    assert len(requests) == 1 and not state["deletes"]
    assert (jobs, work.get_attempt_details(attempt["id"])) == before


def test_bound_inspection_rejects_redirect_without_contacting_another_cluster(
    workspace, cluster, worker_inputs
):
    _, _, work, _, attempt, _ = workspace
    destination, _, requests, allocations, state = cluster
    selection, runtime = worker_inputs
    handle = destination.start_worker(
        replace(selection, attempt_id=attempt["id"]), runtime
    )
    allocations.append(
        {
            "ID": "redirected-success",
            "CreateIndex": 1,
            "ClientStatus": "complete",
            "DesiredStatus": "run",
            "TaskStates": {
                "workload": {"Events": [{"Type": "Terminated", "ExitCode": 0}]}
            },
        }
    )
    source_reads = []

    class Redirect(BaseHTTPRequestHandler):
        def do_GET(self):
            source_reads.append(self.path)
            self.send_response(302)
            self.send_header("Location", destination.address + self.path)
            self.end_headers()

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Redirect) as source:
        thread = Thread(target=source.serve_forever, daemon=True)
        thread.start()
        try:
            saved = work.bind_attempt_execution(
                attempt["id"], f"http://127.0.0.1:{source.server_port}", handle
            )
            before = work.get_attempt_details(attempt["id"])
            state["reads"].clear()
            result = work.inspect_attempt_execution(attempt["id"])
            assert result["availability"] == "unavailable"
            assert (
                result["binding"] == saved
                and result["status"] is None
                and result["error"]
            )
            assert source_reads == [f"/v1/job/{handle}"]
            assert state["reads"] == []
            assert len(requests) == 1 and not state["deletes"]
            assert work.get_attempt_details(attempt["id"]) == before
        finally:
            source.shutdown()
            thread.join()


@pytest.mark.parametrize("mismatch", ["attempt", "job-id"])
def test_bound_inspection_rechecks_allocation_identity_between_reads(
    workspace, cluster, worker_inputs, mismatch
):
    _, _, work, _, attempt, _ = workspace
    backend, jobs, requests, allocations, state = cluster
    selection, runtime = worker_inputs
    handle = backend.start_worker(replace(selection, attempt_id=attempt["id"]), runtime)
    saved = work.bind_attempt_execution(attempt["id"], backend.address, handle)
    before = work.get_attempt_details(attempt["id"])
    state["reads"].clear()

    def replace_execution():
        if state["reads"][-1] != f"/v1/job/{handle}/allocations":
            return
        # The initial job read matched; Nomad then returns another execution.
        assert state["reads"] == [f"/v1/job/{handle}", f"/v1/job/{handle}/allocations"]
        if mismatch == "attempt":
            jobs[handle]["Meta"]["harness_worker_attempt_id"] = "another-attempt"
        allocations.append(
            {
                "ID": "another-workers-success",
                "CreateIndex": 1,
                "JobID": "another-job" if mismatch == "job-id" else handle,
                "Job": copy.deepcopy(jobs[handle]),
                "ClientStatus": "complete",
                "DesiredStatus": "run",
                "TaskStates": {
                    "workload": {"Events": [{"Type": "Terminated", "ExitCode": 0}]}
                },
            }
        )

    state["on_read"] = replace_execution
    result = work.inspect_attempt_execution(attempt["id"])
    assert result["availability"] == "unavailable"
    assert result["binding"] == saved and result["status"] is None and result["error"]
    assert state["reads"] == [
        f"/v1/job/{handle}",
        f"/v1/job/{handle}/allocations",
        "/v1/allocation/another-workers-success",
    ]
    assert len(requests) == 1 and not state["deletes"]
    assert work.get_attempt_details(attempt["id"]) == before


def test_unbound_and_unreachable_ignore_environment_destinations(
    workspace, cluster, monkeypatch
):
    _, _, work, _, attempt, _ = workspace
    backend, _, requests, _, state = cluster
    monkeypatch.setenv("HARNESS_NOMAD_ADDR", backend.address)
    assert work.inspect_attempt_execution(attempt["id"]) == {
        "attempt_id": attempt["id"],
        "binding": None,
        "availability": "unbound",
        "status": None,
        "error": None,
    }
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        saved = work.bind_attempt_execution(
            attempt["id"], f"http://127.0.0.1:{unused.getsockname()[1]}", "job"
        )
        result = work.inspect_attempt_execution(attempt["id"])
    assert result["availability"] == "unavailable" and result["binding"] == saved
    assert result["status"] is None and result["error"]
    assert not requests and not state["reads"] and not state["deletes"]


@pytest.mark.parametrize("submission", ["submitted", "not-submitted", "uncertain"])
def test_fresh_process_finds_original_execution_and_missing_job_without_writes(
    tmp_path, cluster, submission
):
    backend, jobs, requests, allocations, state = cluster
    database = tmp_path / "owner" / ".harness" / "goals.sqlite3"
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("HARNESS_")
    }
    environment.update(PATH="", CODEX_HOME=str(tmp_path / "no-login"))
    if submission == "uncertain":
        state["get_status"] = 503
    process_a = subprocess.run(
        [
            sys.executable,
            "-c",
            """
import json, sys
from harness_api import GoalAPI, OperatorAPI, WorkAPI, NomadBackend, NomadWorkerAttempt, NomadWorkerRuntimeBinding, StartOutcomeUnknown
database, address, submission = sys.argv[1:]
goal = GoalAPI(database).create_goal("Write a file", status="active")
operator = OperatorAPI(database).register_operator("Builder")
work = WorkAPI(database)
item = work.create_work_item(goal["id"], 1, operator["id"], "Write a file")
work.create_attempt("process-attempt", item["id"])
binding = work.bind_attempt_execution("process-attempt", address, "process.worker-1")
if submission != "not-submitted":
    runtime = NomadWorkerRuntimeBinding(job_id=binding["job_id"], image="fixture@sha256:" + "a" * 64, user="1000:1000", workspace_volume="unused-workspace", runtime_volume="unused-runtime", mcp_url="http://127.0.0.1:1/mcp", auth="api-key")
    try:
        NomadBackend(binding["nomad_address"]).start_worker(NomadWorkerAttempt("process-attempt", "codex", "fixture-model", "low"), runtime)
    except StartOutcomeUnknown:
        assert submission == "uncertain"
print(json.dumps(binding))
""",
            str(database),
            backend.address,
            submission,
        ],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    assert process_a.returncode == 0, process_a.stderr
    saved = json.loads(process_a.stdout)
    print(f"Process A exited: submission={submission} binding={saved}")
    state["get_status"] = None
    if submission != "not-submitted":
        allocations.append(
            {
                "ID": "original-process-allocation",
                "JobID": saved["job_id"],
                "Job": copy.deepcopy(jobs[saved["job_id"]]),
                "CreateIndex": 1,
                "ClientStatus": "complete",
                "DesiredStatus": "run",
                "TaskStates": {
                    "workload": {"Events": [{"Type": "Terminated", "ExitCode": 0}]}
                },
            }
        )
    expected_posts = 0 if submission == "not-submitted" else 1
    assert len(requests) == expected_posts

    def inspect_in_new_process():
        response = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import json, sys
from dataclasses import asdict
from harness_api import WorkAPI
result = WorkAPI(sys.argv[1]).inspect_attempt_execution(sys.argv[2])
if result["status"] is not None:
    result["status"] = asdict(result["status"])
print(json.dumps(result))
""",
                str(database),
                "process-attempt",
            ],
            cwd=tmp_path,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
        assert response.returncode == 0, response.stderr
        return json.loads(response.stdout)

    state["reads"].clear()
    found = inspect_in_new_process()
    assert found["binding"] == saved
    assert found["availability"] == (
        "missing" if submission == "not-submitted" else "observed"
    )
    if submission != "not-submitted":
        assert found["status"] == {
            "state": "succeeded",
            "job_id": saved["job_id"],
            "allocation_id": "original-process-allocation",
            "exit_code": 0,
            "replacement_allocation_ids": [],
        }
    assert state["reads"][0] == "/v1/job/process.worker-1"
    print(f"Process B (workspace/attempt only): {found}")
    jobs.clear()
    missing = inspect_in_new_process()
    assert missing["availability"] == "missing" and missing["binding"] == saved
    assert missing["status"] is None
    assert len(requests) == expected_posts and not state["deletes"]
    print(f"Fresh process after job removal: {missing}; inspection POSTs=0 DELETEs=0")
