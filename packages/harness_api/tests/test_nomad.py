import copy
import json
import socket
from dataclasses import asdict, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from harness_api import (
    NomadBackend,
    NomadWorkerAttempt,
    NomadWorkerRuntimeBinding,
    StartOutcomeUnknown,
    WorkloadConflictError,
    WorkloadSpec,
    render_nomad_worker_job,
)

IMAGE = "busybox@sha256:" + "a" * 64
SPEC = WorkloadSpec(IMAGE, ("true",))


@pytest.fixture
def cluster():
    jobs = {}
    requests = []
    allocations = []
    state = {
        "reads": [],
        "volumes": {},
        "volume_registrations": [],
        "deletes": [],
        "get_status": None,
        "post_status": None,
        "truncated_status": None,
    }

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body):
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_POST(self):
            assert self.path == "/v1/jobs"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(body)
            if location := state.get("post_redirect"):
                self.send_response(307)
                self.send_header("Location", location)
                self.end_headers()
                return
            if state["truncated_status"] is not None:
                self.send_response(state["truncated_status"])
                self.send_header("Content-Length", "1000")
                self.end_headers()
                self.wfile.write(b"job already exists")
                self.close_connection = True
                return
            if state["post_status"] is not None:
                self.reply(state["post_status"], "rejected")
                return
            job = body["Job"]
            if job["ID"] in jobs:
                self.reply(500, "job already exists")
                return
            jobs[job["ID"]] = dict(job, Stop=False)
            # Drop the first response after accepting registration.
            self.close_connection = True

        def do_PUT(self):
            assert self.path == "/v1/volume/host/register"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            volume = body["Volume"]
            state["volume_registrations"].append(volume)
            if any(v["Name"] == volume["Name"] for v in state["volumes"].values()):
                self.reply(409, "volume already registered")
                return
            volume_id = f"volume-{len(state['volumes']) + 1}"
            saved = volume | {
                "ID": volume_id,
                "State": "pending"
                if state.get("volume_ready_after_reads")
                else "ready",
            }
            state["volumes"][volume_id] = saved
            if state.pop("lose_volume_reply", False):
                self.close_connection = True
                return
            self.reply(200, {"Volume": saved})

        def do_GET(self):
            state["reads"].append(self.path)
            if callback := state.get("on_read"):
                callback()
            if state.get("invalid_json"):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"{")
                return
            if state["get_status"] is not None:
                self.reply(state["get_status"], "unavailable")
                return
            path = self.path.removeprefix("/v1/")
            if path == "volumes?type=host":
                self.reply(
                    200,
                    [
                        {"ID": v["ID"], "Name": v["Name"]}
                        for v in state["volumes"].values()
                    ],
                )
            elif path.startswith("volume/host/"):
                volume = state["volumes"].get(path.removeprefix("volume/host/"))
                if volume and volume["State"] == "pending":
                    reads = state.setdefault("volume_reads", {})
                    reads[volume["ID"]] = reads.get(volume["ID"], 0) + 1
                    if reads[volume["ID"]] >= state.get("volume_ready_after_reads", 0):
                        volume["State"] = "ready"
                self.reply(200 if volume else 404, volume)
            elif path.startswith("allocation/"):
                if state.get("allocation_status"):
                    self.reply(state["allocation_status"], "allocation unavailable")
                    return
                self.reply(
                    200, next(a for a in allocations if a["ID"] == path.split("/")[1])
                )
            elif path.partition("?")[0].endswith("/allocations"):
                self.reply(200, allocations)
            else:
                job = jobs.get(path.removeprefix("job/"))
                self.reply(200 if job else 404, job)

        def do_DELETE(self):
            state["deletes"].append(self.path)
            job_id = self.path.removeprefix("/v1/job/").removesuffix("?purge=false")
            jobs[job_id]["Stop"] = True
            self.reply(200, {})

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield (
                NomadBackend(f"http://127.0.0.1:{server.server_port}"),
                jobs,
                requests,
                allocations,
                state,
            )
        finally:
            server.shutdown()
            thread.join()


def test_start_recovers_committed_job_and_rejects_changed_spec(cluster):
    backend, jobs, requests, _, _ = cluster
    handle = backend.start("one", SPEC)
    assert backend.start("one", SPEC) == handle
    with pytest.raises(WorkloadConflictError):
        backend.start("one", WorkloadSpec(IMAGE, ("false",)))
    assert list(jobs) == [handle]
    for request in requests:
        assert request["EnforceIndex"] is True
        assert request["JobModifyIndex"] == 0
    (group,) = jobs[handle]["TaskGroups"]
    assert group["Disconnect"]["Replace"] is False
    assert group["Disconnect"]["LostAfter"] > 0
    assert group["Count"] == 1
    assert group["RestartPolicy"] == {"Attempts": 0, "Mode": "fail"}
    assert group["ReschedulePolicy"] == {"Attempts": 0, "Unlimited": False}
    assert backend.inspect(handle).state == "pending"
    assert backend.inspect(handle).allocation_id is None


@pytest.mark.parametrize("worker", [False, True])
def test_task_failure_and_retained_job_after_stop(cluster, worker_inputs, worker):
    backend, jobs, _, allocations, _ = cluster
    handle = (
        backend.start_worker(*worker_inputs)
        if worker
        else backend.start("failed", SPEC)
    )
    task = {
        "State": "dead",
        "Failed": True,
        "Events": [{"Type": "Terminated", "ExitCode": 7}],
    }
    allocations.append(
        {
            "CreateIndex": 10,
            "ID": "alloc",
            "DesiredStatus": "run",
            "ClientStatus": "failed",
            "TaskStates": {
                "workload": task,
                "guard": {"Events": [{"Type": "Terminated", "ExitCode": 0}]},
            },
        }
    )
    status = backend.inspect(handle)
    assert (status.state, status.allocation_id, status.exit_code) == (
        "failed",
        "alloc",
        7,
    )
    backend.stop(handle)
    backend.stop(handle)
    assert jobs[handle]["Stop"]
    assert (
        backend.start_worker(*worker_inputs)
        if worker
        else backend.start("failed", SPEC)
    ) == handle
    assert backend.inspect(handle).state == "failed"
    task["Events"] = [{"Type": "Driver Failure"}]
    assert backend.inspect(handle).exit_code is None


def test_unreachable_cluster_leaves_registration_uncertain():
    # Reserve a fresh local port without listening on it.
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        backend = NomadBackend(f"http://127.0.0.1:{unused.getsockname()[1]}")
        with pytest.raises(StartOutcomeUnknown, match="same run ID"):
            backend.start("one", SPEC)


def test_rejects_floating_image_and_empty_command():
    with pytest.raises(ValueError, match="digest"):
        WorkloadSpec("busybox:latest", ("true",))
    with pytest.raises(ValueError, match="executable"):
        WorkloadSpec(IMAGE, ())


@pytest.mark.parametrize("worker", [False, True])
def test_client_loss_and_successful_replacement_stay_uncertain(
    cluster, worker_inputs, worker
):
    backend, _, _, allocations, _ = cluster
    handle = (
        backend.start_worker(*worker_inputs) if worker else backend.start("lost", SPEC)
    )
    original = {"ID": "original", "CreateIndex": 2, "ClientStatus": "lost"}
    replacement = {
        "ID": "replacement",
        "CreateIndex": 3,
        "PreviousAllocation": "original",
        "ClientStatus": "complete",
        "DesiredStatus": "run",
        "TaskStates": {"workload": {"Events": [{"Type": "Terminated", "ExitCode": 0}]}},
    }
    allocations.append(original)
    status = backend.inspect(handle)
    assert (status.state, status.allocation_id, status.exit_code) == (
        "unknown",
        "original",
        None,
    )
    allocations.insert(0, replacement)
    status = backend.inspect(handle)
    assert (status.state, status.allocation_id, status.exit_code) == (
        "unknown",
        "original",
        None,
    )
    assert status.replacement_allocation_ids == ("replacement",)
    # Even if Nomad retains only the linked successor, its exit cannot settle the attempt.
    allocations.remove(original)
    status = backend.inspect(handle)
    assert status.state == "unknown" and status.exit_code is None
    assert status.allocation_id is None
    assert status.replacement_allocation_ids == ("replacement",)


def test_retry_cannot_adopt_a_retained_job_without_the_allocation_guard(cluster):
    backend, jobs, _, _, _ = cluster
    handle = backend.start("existing", SPEC)
    jobs[handle]["Meta"].pop("harness_execution_version")
    with pytest.raises(WorkloadConflictError):
        backend.start("existing", SPEC)
    assert backend.inspect(handle).state == "pending"
    backend.stop(handle)
    assert jobs[handle]["Stop"]


@pytest.fixture
def worker_inputs():
    return (
        NomadWorkerAttempt("worker-attempt", "codex", "test-model", "low"),
        NomadWorkerRuntimeBinding(
            job_id="worker.named-01",
            image="worker@sha256:" + "b" * 64,
            user="37:43",
            workspace_volume="worker-workspace",
            runtime_volume="worker-runtime",
            mcp_url="http://127.0.0.1:18193/mcp",
            auth="api-key",
        ),
    )


def test_worker_job_preserves_renderer_contract_and_recovers_lost_reply(
    cluster, worker_inputs
):
    backend, jobs, requests, _, state = cluster
    attempt, binding = worker_inputs
    binding = replace(binding, provider_variable="owner/providers/test")
    before = asdict(attempt), asdict(binding)
    rendered = render_nomad_worker_job(attempt, binding)
    handle = backend.start_worker(attempt, binding)
    assert handle == binding.job_id
    assert state["reads"] == [f"/v1/job/{handle}"]
    assert backend.start_worker(attempt, binding) == handle
    assert list(jobs) == [handle]
    assert before == (asdict(attempt), asdict(binding))
    assert rendered == render_nomad_worker_job(attempt, binding)
    for request in requests:
        assert request["EnforceIndex"] is True and request["JobModifyIndex"] == 0
        job = copy.deepcopy(request["Job"])
        metadata = job.pop("Meta")
        guard = job["TaskGroups"][0]["Tasks"].pop(0)
        assert guard["Name"] == "guard" and guard["Lifecycle"]["Hook"] == "prestart"
        assert "Refusing to launch" in guard["Config"]["args"][1]
        assert metadata["harness_worker_attempt_id"] == attempt.attempt_id
        assert metadata["harness_worker_job_id"] == handle
        assert len(metadata["harness_spec_sha256"]) == 64
        assert metadata["harness_execution_version"] == "worker-1"
        assert job == rendered["Job"]
    assert backend.inspect(handle).state == "pending"
    backend.stop(handle)
    backend.stop(handle)
    assert backend.inspect(handle).state == "stopped"
    assert state["deletes"] == [f"/v1/job/{handle}?purge=false"]


@pytest.mark.parametrize(
    ("record", "field", "value"),
    [
        ("attempt", "attempt_id", "other-attempt"),
        ("attempt", "worker", "kiro"),
        ("attempt", "model", "other-model"),
        ("attempt", "effort", "high"),
        ("binding", "image", "worker@sha256:" + "c" * 64),
        ("binding", "user", "44:55"),
        ("binding", "mcp_url", "https://worker.example/mcp"),
        ("binding", "workspace_volume", "other-workspace"),
        ("binding", "runtime_volume", "other-runtime"),
        ("binding", "auth", "auth-json"),
        ("binding", "provider_variable", "owner/provider/key"),
    ],
)
def test_worker_retry_conflicts_leave_retained_job_intact(
    cluster, worker_inputs, record, field, value
):
    backend, jobs, _, _, state = cluster
    attempt, binding = worker_inputs
    handle = backend.start_worker(attempt, binding)
    original = copy.deepcopy(jobs[handle])
    if record == "attempt":
        attempt = replace(attempt, **{field: value})
    else:
        binding = replace(binding, **{field: value})
    with pytest.raises(WorkloadConflictError):
        backend.start_worker(attempt, binding)
    assert jobs == {handle: original} and state["deletes"] == []


def test_changed_variable_reference_conflicts(cluster, worker_inputs):
    backend, jobs, _, _, _ = cluster
    attempt, binding = worker_inputs
    binding = replace(binding, provider_variable="owner/first")
    handle = backend.start_worker(attempt, binding)
    original = copy.deepcopy(jobs[handle])
    with pytest.raises(WorkloadConflictError):
        backend.start_worker(
            attempt, replace(binding, provider_variable="owner/second")
        )
    assert jobs[handle] == original


def test_worker_uncertain_registration_retries_original_identity(
    cluster, worker_inputs
):
    backend, jobs, _, _, state = cluster
    state["get_status"] = 503
    with pytest.raises(StartOutcomeUnknown):
        backend.start_worker(*worker_inputs)
    assert list(jobs) == [worker_inputs[1].job_id]
    state["get_status"] = None
    assert backend.start_worker(*worker_inputs) == worker_inputs[1].job_id
    assert len(jobs) == 1


def test_worker_registration_rejection_is_not_uncertain(cluster, worker_inputs):
    backend, jobs, _, _, state = cluster
    state["post_status"] = 400
    with pytest.raises(RuntimeError, match="Nomad rejected registration"):
        backend.start_worker(*worker_inputs)
    assert not jobs and state["reads"] == []


def test_truncated_forbidden_response_does_not_recover_retained_job(
    cluster, worker_inputs
):
    backend, jobs, _, _, state = cluster
    backend.start_worker(*worker_inputs)
    original = copy.deepcopy(jobs)
    state["truncated_status"] = 403
    state["reads"].clear()

    with pytest.raises(RuntimeError, match=r"Nomad rejected registration \(403\)"):
        backend.start_worker(*worker_inputs)

    assert state["reads"] == []
    assert jobs == original and state["deletes"] == []


@pytest.mark.parametrize("worker", [False, True])
@pytest.mark.parametrize("status", [409, 500])
@pytest.mark.parametrize("recovery", ["matching", "unavailable", "conflicting"])
def test_truncated_error_body_uses_registration_recovery(
    cluster, worker_inputs, worker, status, recovery
):
    backend, jobs, requests, _, state = cluster

    def start():
        return (
            backend.start_worker(*worker_inputs)
            if worker
            else backend.start("truncated", SPEC)
        )

    handle = start()
    if recovery == "conflicting":
        jobs[handle]["Meta"] = {"owner": "foreign"}
    original = copy.deepcopy(jobs)
    state["truncated_status"] = status
    state["reads"].clear()
    if recovery == "unavailable":
        state["get_status"] = 503
        with pytest.raises(StartOutcomeUnknown, match=handle):
            start()
    elif recovery == "conflicting":
        with pytest.raises(WorkloadConflictError):
            start()
    else:
        assert start() == handle
    assert state["reads"] == [f"/v1/job/{handle}"]
    assert jobs == original and state["deletes"] == []
    assert len(requests) == 2 and requests[0] == requests[1]


@pytest.mark.parametrize("job_id", ["foreign-job", "harness-" + "f" * 64])
def test_foreign_job_conflicts_and_cannot_be_stopped(cluster, worker_inputs, job_id):
    backend, jobs, _, _, state = cluster
    attempt, binding = worker_inputs
    binding = replace(binding, job_id=job_id)
    original = {"ID": job_id, "Meta": {"owner": "foreign"}, "Stop": False}
    jobs[job_id] = copy.deepcopy(original)
    with pytest.raises(WorkloadConflictError):
        backend.start_worker(attempt, binding)
    with pytest.raises(WorkloadConflictError):
        backend.stop(job_id)
    assert jobs == {job_id: original} and state["deletes"] == []


@pytest.mark.parametrize(
    "field",
    [
        "harness_spec_sha256",
        "harness_worker_job_id",
        "harness_worker_attempt_id",
        "harness_execution_version",
    ],
)
def test_missing_worker_bookkeeping_prevents_adoption_and_stop(
    cluster, worker_inputs, field
):
    backend, jobs, _, _, state = cluster
    handle = backend.start_worker(*worker_inputs)
    jobs[handle]["Meta"].pop(field)
    original = copy.deepcopy(jobs[handle])
    with pytest.raises(WorkloadConflictError):
        backend.start_worker(*worker_inputs)
    with pytest.raises(WorkloadConflictError):
        backend.stop(handle)
    assert jobs[handle] == original and state["deletes"] == []


@pytest.mark.parametrize(
    "job_id",
    [
        "",
        "../other",
        "has/slash",
        "job?purge=true",
        "job#fragment",
        "two words",
        "bad\nname",
    ],
)
def test_invalid_worker_job_id_is_rejected_before_post(cluster, worker_inputs, job_id):
    backend, jobs, requests, _, _ = cluster
    attempt, binding = worker_inputs
    with pytest.raises(ValueError):
        backend.start_worker(attempt, replace(binding, job_id=job_id))
    assert not jobs and requests == []


def test_worker_stop_and_missing_exit_code_use_original_workload(
    cluster, worker_inputs
):
    backend, _, _, allocations, state = cluster
    handle = backend.start_worker(*worker_inputs)
    allocations.append(
        {
            "ID": "worker-allocation",
            "CreateIndex": 1,
            "ClientStatus": "complete",
            "DesiredStatus": "run",
            "TaskStates": {
                "guard": {"Events": [{"Type": "Terminated", "ExitCode": 0}]},
                "workload": {"Events": []},
            },
        }
    )
    status = backend.inspect(handle)
    assert status.state == "unknown" and status.exit_code is None
    allocations[0].update(ClientStatus="running")
    allocations[0]["TaskStates"]["workload"]["State"] = "running"
    assert backend.inspect(handle).state == "running"
    backend.stop(handle)
    backend.stop(handle)
    allocations[0].update(ClientStatus="complete", DesiredStatus="stop")
    allocations[0]["TaskStates"]["workload"]["Events"] = [
        {"Type": "Killed"},
        {"Type": "Terminated", "ExitCode": 137},
    ]
    status = backend.inspect(handle)
    assert (status.state, status.exit_code, status.allocation_id) == (
        "stopped",
        137,
        "worker-allocation",
    )
    assert len(state["deletes"]) == 1
