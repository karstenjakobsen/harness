"""Real placement of a fresh deterministic worker, without model or MCP sessions."""

import json
import os
import shutil
import socket
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier
from time import monotonic, sleep
from urllib.error import HTTPError
from uuid import uuid4

import pytest
from test_nomad_live import api as nomad_api
from test_nomad_live import wait_for

from harness_api import (
    NomadBackend,
    NomadWorkerAttempt,
    NomadWorkerRuntimeBinding,
    WorkloadConflictError,
)

pytestmark = pytest.mark.nomad


def api(*args, **kwargs):
    try:
        return nomad_api(*args, **kwargs)
    except HTTPError as error:
        # Preserve status handling while closing failed setup/cleanup responses.
        with error:
            error.add_note(error.read().decode(errors="replace"))
        raise


def read_optional(address, path):
    try:
        return json.loads(api(address, path))
    except HTTPError as error:
        if error.code == 404:
            return None
        raise


def ready_client(address):
    assert json.loads(api(address, "status/leader")), "Nomad has no leader."
    nodes = [
        node
        for node in json.loads(api(address, "nodes"))
        if node["Status"] == "ready"
        and node.get("SchedulingEligibility") == "eligible"
        and not node.get("Drain")
        and node.get("Drivers", {}).get("docker", {}).get("Healthy")
    ]
    assert len(nodes) == 1, "Acceptance requires one ready Docker-capable local client."
    node = json.loads(api(address, f"node/{nodes[0]['ID']}"))
    assert node["Name"].startswith("harness-nomad-")
    assert node["Attributes"]["unique.hostname"] == socket.gethostname(), (
        "Host-volume acceptance must run on the selected client's host."
    )
    print(
        f"Ready cluster={address} client={node['ID']} name={node['Name']} "
        f"host={socket.gethostname()} task_uid_gid={os.getuid()}:{os.getgid()}"
    )
    return node


@pytest.fixture
def prepared_worker(tmp_path):
    if not any(
        os.environ.get(key) == "1"
        for key in ("HARNESS_SLICE19_DISPOSABLE", "HARNESS_SLICE19_EXISTING_CLUSTER")
    ):
        pytest.skip(
            "worker acceptance requires explicit disposable or existing-cluster opt-in"
        )
    image = os.environ.get("HARNESS_NOMAD_WORKER_IMAGE")
    address = os.environ.get("HARNESS_NOMAD_ADDR")
    if not image or not address:
        pytest.skip("build the fixture and run Slice 19 evidence")
    node = ready_client(address)
    key = "slice19-" + uuid4().hex
    directory = tmp_path / "prepared"
    workspace, runtime = directory / "workspace", directory / "runtime"
    workspace.mkdir(parents=True, mode=0o700)
    runtime.mkdir(mode=0o700)
    # The selected task UID owns this writable directory. The container must
    # fail specifically because the mount is read-only, not because of DAC.
    (runtime / "writable-on-host").write_text("host write works")
    (runtime / "writable-on-host").unlink()
    for name, value in {
        "credential": "slice19-mcp-dummy",
        "provider-key": "slice19-provider-dummy",
        "sentinel": "slice19-runtime",
    }.items():
        path = runtime / name
        path.write_text(value + "\n")
        path.chmod(0o600)
    before = {path.name: path.read_bytes() for path in runtime.iterdir()}
    names = {
        f"{key}-{name}": path
        for name, path in (("workspace", workspace), ("runtime", runtime))
    }
    volume_ids = {}
    attempt = NomadWorkerAttempt(key, "codex", "fixture-model", "low")
    binding = NomadWorkerRuntimeBinding(
        job_id=key,
        image=image,
        user=f"{os.getuid()}:{os.getgid()}",
        workspace_volume=f"{key}-workspace",
        runtime_volume=f"{key}-runtime",
        mcp_url="http://127.0.0.1:18919/mcp",
        auth="api-key",
    )
    backend = NomadBackend(address)
    print(
        f"Planned fixture job={key} attempt={attempt.attempt_id} "
        f"uid_gid={binding.user} image={image} directory={directory}"
    )
    for name, path in names.items():
        print(
            f"Planned volume: name={name} (server assigns ID) "
            f"node={node['ID']} host_path={path}"
        )
    try:
        # https://developer.hashicorp.com/nomad/api-docs/volumes
        for name, path in names.items():
            registered = json.loads(
                api(
                    address,
                    "volume/host/register",
                    method="PUT",
                    body={
                        "Volume": {
                            "Name": name,
                            "Namespace": "default",
                            "NodeID": node["ID"],
                            "HostPath": str(path),
                            "RequestedCapabilities": [
                                {
                                    "AttachmentMode": "file-system",
                                    "AccessMode": "single-node-reader-only"
                                    if path == runtime
                                    else "single-node-writer",
                                }
                            ],
                        },
                    },
                )
            )["Volume"]
            volume_ids[name] = registered["ID"]
            print(f"Prepared volume: {registered['ID']} name={name} node={node['ID']}")
        yield address, backend, attempt, binding, workspace, runtime, before
    finally:
        # On any cleanup error, retain directories and print exact recovery scope.
        print(f"Cleanup scope job={key} volumes={volume_ids} paths={names}")
        job = read_optional(address, f"job/{key}")
        if job is not None:
            assert job["ID"] == key
            assert (job.get("Meta") or {}).get("harness_worker_job_id") == key
            assert job["Meta"].get("harness_worker_attempt_id") == attempt.attempt_id
            backend.stop(key)
            deadline = monotonic() + 45
            while True:
                allocations = json.loads(api(address, f"job/{key}/allocations")) or []
                if all(
                    a["ClientStatus"] in ("complete", "failed") for a in allocations
                ):
                    break
                if monotonic() >= deadline:
                    pytest.fail(
                        f"Cleanup could not confirm worker termination: {key}; resources retained."
                    )
                sleep(0.3)
            retained = json.loads(api(address, f"job/{key}"))
            assert retained["ID"] == key and retained["Meta"] == job["Meta"]
            api(address, f"job/{key}?purge=true", method="DELETE")
            assert read_optional(address, f"job/{key}") is None
        # Discover by the unique names as well as returned IDs, so a lost volume
        # registration reply cannot hide resources created during partial setup.
        volumes = json.loads(api(address, "volumes?type=host")) or []
        for volume in volumes:
            if volume["Name"] not in names:
                continue
            identifier = volume["ID"]
            assert identifier == volume_ids.get(volume["Name"], identifier)
            owned = json.loads(api(address, f"volume/host/{identifier}"))
            assert owned["ID"] == identifier and owned["Name"] == volume["Name"]
            assert owned["NodeID"] == node["ID"]
            assert owned["HostPath"] == str(names[volume["Name"]])
            api(address, f"volume/host/{identifier}/delete", method="DELETE")
            assert read_optional(address, f"volume/host/{identifier}") is None
        remaining = json.loads(api(address, "volumes?type=host")) or []
        assert not any(
            v["Name"] in names or v["ID"] in volume_ids.values() for v in remaining
        )
        shutil.rmtree(directory)
        assert not directory.exists()
        assert ready_client(address)["ID"] == node["ID"]
        print(f"Cleaned fixture job/volumes/directories: {key}")


def verify_worker(
    address, backend, handle, attempt, binding, workspace, runtime, before, state
):
    status = wait_for(backend, handle, state)
    allocations = json.loads(api(address, f"job/{handle}/allocations?all=true"))
    assert [a["ID"] for a in allocations] == [status.allocation_id]
    allocation = json.loads(api(address, f"allocation/{status.allocation_id}"))
    assert not allocation.get("PreviousAllocation") and not allocation.get(
        "NextAllocation"
    )
    assert allocation["TaskStates"]["workload"]["Restarts"] == 0
    assert (workspace / "marker").read_bytes() == (attempt.attempt_id + "\n").encode()
    assert {path.name: path.read_bytes() for path in runtime.iterdir()} == before
    # Running-task logs can lag the workspace write while the client relays
    # stdout. Bound that observation separately from placement and exit.
    deadline = monotonic() + 10
    while True:
        output = api(
            address,
            f"client/fs/logs/{status.allocation_id}?task=workload&type=stdout&plain=true",
        )
        if output.strip():
            break
        if monotonic() >= deadline:
            pytest.fail(f"Worker stdout did not arrive for {status.allocation_id}")
        sleep(0.1)
    assert json.loads(output) == {
        "attempt_id": attempt.attempt_id,
        "runtime_read_only": True,
    }
    job = json.loads(api(address, f"job/{handle}"))
    assert job["ID"] == binding.job_id
    assert "slice19-mcp-dummy" not in json.dumps(job)
    assert "slice19-provider-dummy" not in json.dumps(job)
    assert job["TaskGroups"][0]["Tasks"][0]["Name"] == "guard"
    print(
        f"Worker result: {status} marker={attempt.attempt_id} runtime_read_only=true image={binding.image}"
    )
    return status, allocation


def test_concurrent_worker_start_retained_retry_and_conflicts(prepared_worker):
    address, backend, attempt, binding, workspace, runtime, before = prepared_worker
    barrier = Barrier(2, timeout=10)

    def start():
        barrier.wait()
        return backend.start_worker(attempt, binding)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(start) for _ in range(2)]
        handles = [future.result() for future in futures]
    assert handles == [binding.job_id, binding.job_id]
    print(f"Concurrent worker handles: {handles}")
    status, allocation = verify_worker(
        address,
        backend,
        handles[0],
        attempt,
        binding,
        workspace,
        runtime,
        before,
        "succeeded",
    )
    assert status.exit_code == 0
    assert backend.start_worker(attempt, binding) == binding.job_id
    for changed_attempt, changed_binding in (
        (replace(attempt, model="another-model"), binding),
        (attempt, replace(binding, workspace_volume="unprepared-volume")),
        (attempt, replace(binding, provider_variable="owner/unused-variable")),
    ):
        with pytest.raises(WorkloadConflictError):
            backend.start_worker(changed_attempt, changed_binding)
    again, _ = verify_worker(
        address,
        backend,
        binding.job_id,
        attempt,
        binding,
        workspace,
        runtime,
        before,
        "succeeded",
    )
    assert again.allocation_id == allocation["ID"]
    print(
        "Retained retry and changed model/volume/delivery conflicts preserved one allocation and marker."
    )


def test_running_worker_stop(prepared_worker):
    address, backend, attempt, binding, workspace, runtime, before = prepared_worker
    (workspace / "hold").touch()
    handle = backend.start_worker(attempt, binding)
    # Wait until the fixture has written its marker, not merely until placement.
    deadline = monotonic() + 90
    while not (workspace / "marker").exists():
        if monotonic() >= deadline:
            pytest.fail(
                f"Worker did not reach its hold point: {backend.inspect(handle)}"
            )
        sleep(0.3)
    running, _ = verify_worker(
        address,
        backend,
        handle,
        attempt,
        binding,
        workspace,
        runtime,
        before,
        "running",
    )
    backend.stop(handle)
    backend.stop(handle)
    stopped = wait_for(backend, handle, "stopped")
    assert stopped.allocation_id == running.allocation_id
    print(f"Explicit worker stop: {stopped}")
