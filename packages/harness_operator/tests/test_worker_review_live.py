"""One launched worker AI session followed by one independent advisory AI session."""

import json
import os
import re
import shutil
import socket
import subprocess
import sysconfig
from dataclasses import asdict, replace
from pathlib import Path
from time import monotonic, sleep

import httpx
import pytest
from launch_support import invoke_stdio, owner_command
from test_nomad_worker_live import api, ready_client
from test_work_review import domain_snapshot
from test_worker_review import BRIEF, CITIES, prepare_review_owner

from harness_api import GoalAPI, NomadWorkerAttempt, PreparedLaunch
from harness_mcp.startup import operator_mcp_arguments

pytest_plugins = ("test_nomad_worker_live",)
pytestmark = [pytest.mark.live, pytest.mark.nomad]


def test_launched_worker_delivery_review(prepared_worker, tmp_path):
    assert os.environ.get("HARNESS_SLICE22_LIVE") == "1", (
        "Select the combined handoff explicitly."
    )
    address, _backend, seeded_selection, seeded_runtime, scratch, private, _ = (
        prepared_worker
    )
    owner = tmp_path / "owner"
    attempt = seeded_selection.attempt_id
    work, goal, item = prepare_review_owner(owner, attempt, scratch)
    auth_path = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
    assert auth_path.is_file(), "A staged saved Codex login is required."
    shutil.copyfile(auth_path, private / "auth.json")
    (private / "auth.json").chmod(0o600)
    (private / "credential").unlink()
    work.issue_attempt_credential(attempt, private / "credential")
    with socket.socket() as available:
        available.bind(("127.0.0.1", 0))
        port = available.getsockname()[1]
    mcp_host = os.environ.get("HARNESS_SLICE22_MCP_HOST", "127.0.0.1")
    endpoint = f"http://{mcp_host}:{port}/mcp"
    local_endpoint = f"http://127.0.0.1:{port}/mcp"
    executable = Path(sysconfig.get_path("scripts")) / "operator"
    service_log = tmp_path / "worker-mcp.log"
    with (
        service_log.open("w") as output,
        subprocess.Popen(
            [
                str(executable),
                "work",
                "--workspace",
                str(owner),
                "serve-mcp",
                "--host",
                "0.0.0.0",
                "--port",
                str(port),
                "--allowed-host",
                f"127.0.0.1:{port}",
                "--allowed-host",
                f"{mcp_host}:{port}",
            ],
            stdout=output,
            stderr=output,
        ) as server,
    ):
        try:
            deadline = monotonic() + 20
            with httpx.Client(trust_env=False, timeout=0.5) as http:
                while True:
                    assert server.poll() is None, service_log.read_text()
                    try:
                        if http.get(local_endpoint).status_code == 401:
                            break
                    except httpx.HTTPError:
                        pass
                    assert monotonic() < deadline, service_log.read_text()
                    sleep(0.1)
            # Match the renderer's host-network path before admitting a worker.
            # This starts no provider/model session.
            probe = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    "host",
                    "--entrypoint",
                    "python3",
                    seeded_runtime.image,
                    "-c",
                    'import urllib.request,urllib.error,sys\ntry: urllib.request.urlopen(sys.argv[1],timeout=5)\nexcept urllib.error.HTTPError as error: assert error.code==401; error.close()\nelse: raise AssertionError("worker endpoint accepted unauthenticated probe")',
                    endpoint,
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert probe.returncode == 0, probe.stderr
            runtime = replace(seeded_runtime, auth="auth-json", mcp_url=endpoint)
            selection = NomadWorkerAttempt(attempt)
            work.bind_attempt_execution(attempt, address, runtime.job_id)
            grant = owner_command(
                owner,
                "work",
                "grant-launch",
                attempt,
                "--operator-id",
                item["operator_id"],
            )
            config = tmp_path / "launch.json"
            config.write_text(
                json.dumps(
                    {
                        attempt: asdict(
                            PreparedLaunch(
                                address,
                                asdict(selection),
                                asdict(runtime),
                                str(scratch),
                                str(private),
                            )
                        )
                    }
                )
            )
            goals = GoalAPI(work.database_path)
            run = goals.start_run(launch_grant_id=grant["id"])
            print(
                f"Combined live: starting exactly one worker AI session for attempt={attempt}; launcher AI sessions=0",
                flush=True,
            )
            launched = invoke_stdio(
                operator_mcp_arguments(
                    workspace=owner,
                    run_id=run["id"],
                    launch_grant_id=grant["id"],
                    launch_config=config,
                ),
                attempt,
                authorized=True,
            )
            assert launched["launch"]["outcome"] == "confirmed"
            deadline = monotonic() + 240
            while True:
                inspection = work.inspect_attempt_execution(attempt)
                status = inspection["status"]
                if status is not None and status.state in (
                    "succeeded",
                    "failed",
                    "stopped",
                ):
                    break
                assert monotonic() < deadline, inspection
                sleep(0.5)
            assert status.state == "succeeded" and status.exit_code == 0, status
            allocations = json.loads(
                api(address, f"job/{runtime.job_id}/allocations?all=true")
            )
            assert [a["ID"] for a in allocations] == [status.allocation_id]
            allocation = json.loads(api(address, f"allocation/{status.allocation_id}"))
            assert not allocation.get("PreviousAllocation") and not allocation.get(
                "NextAllocation"
            )
            assert allocation["TaskStates"]["workload"]["Restarts"] == 0
            details = work.get_attempt_details(attempt)
            artifact = details["artifact"]
            assert (
                artifact is not None
                and work.read_artifact_bytes(artifact["id"]) == CITIES.encode()
            )
            for tool in ("get_work_brief", "submit_work_result"):
                assert any(
                    call["tool"] == tool and call["outcome"] == "returned"
                    for call in details["calls"]
                )
            submit = next(
                call
                for call in details["calls"]
                if call["tool"] == "submit_work_result"
                and call["outcome"] == "returned"
            )
            assert submit["artifact_id"] == artifact["id"]
            assert (
                artifact["operator_id"] == item["operator_id"]
                and artifact["goal_revision"] == 1
            )
            goals.finish_run(run["id"], "succeeded")
            original_call = goals.get_run(run["id"])["calls"][0]
            assert original_call["launch"]["launch"]["grant_id"] == grant["id"]
            shutil.rmtree(scratch)
            work.mark_scratch_cleaned(attempt)
            work.revoke_attempt_grant(attempt)
            before = domain_snapshot(work.database_path)
            trace = tmp_path / "review.jsonl"
            print(
                f"Worker exit=0 allocation={status.allocation_id} submitted artifact={artifact['id']} sha256={artifact['sha256']}; scratch removed and credential revoked. Starting exactly one fresh advisory AI session.",
                flush=True,
            )
            review = subprocess.run(
                [
                    str(executable),
                    "ask",
                    "--workspace",
                    str(owner),
                    "--trace-file",
                    str(trace),
                    f"For goal {goal['id']}, what did the worker deliver, and does it meet my request?",
                ],
                cwd=owner,
                check=False,
                capture_output=True,
                text=True,
                timeout=240,
            )
            assert review.returncode == 0, review.stderr
            answer = review.stdout
            assert all(name in answer for name in CITIES.splitlines()), answer
            assert (
                attempt in answer
                and "artifact" in answer.lower()
                and re.search(rf"\b{artifact['id']}\b", answer)
            ), answer
            assert re.search(
                r"meet|match|satisf|correct|fulfill|yes", answer, re.IGNORECASE
            ), answer
            advisory = goals.get_run(run["id"] + 1)
            assert advisory["mode"] == "advisory" and advisory["outcome"] == "succeeded"
            assert (
                advisory["launch_grant_id"] is None
                and advisory["completion_grant_id"] is None
            )
            reads = {
                c["tool"]: c for c in advisory["calls"] if c["outcome"] == "returned"
            }
            assert reads["get_goal_work"]["work_read"]["items"][0]["brief"] == BRIEF
            assert reads["read_work_artifact"]["work_read"]["artifact"] == artifact
            assert (
                reads["inspect_attempt_execution"]["work_read"]["inspection"]["status"][
                    "allocation_id"
                ]
                == status.allocation_id
            )
            assert (
                reads["inspect_attempt_execution"]["work_read"]["inspection"]["status"][
                    "exit_code"
                ]
                == 0
            )
            trace_reads = []
            for line in trace.read_text().splitlines():
                event = json.loads(line)
                entry = event.get("item", {})
                if (
                    event.get("type") == "item.completed"
                    and entry.get("type") == "mcp_tool_call"
                    and entry.get("tool") == "read_work_artifact"
                ):
                    result = entry.get("result") or {}
                    structured = result.get("structuredContent") or result.get(
                        "structured_content"
                    )
                    if structured is None and result.get("content"):
                        structured = json.loads(result["content"][0]["text"])
                    if (
                        structured
                        and structured.get("artifact", {}).get("id") == artifact["id"]
                    ):
                        trace_reads.append(structured)
            assert any(
                r["text"] == CITIES and r["artifact"] == artifact for r in trace_reads
            )
            assert domain_snapshot(work.database_path) == before
            assert (
                goals.get_goal(goal["id"])["status"] == goal["status"]
                and goals.get_goal(goal["id"])["revision"] == 1
            )
            print("Fresh advisory answer:\n" + answer, flush=True)
            print(
                f"PASS combined live: worker AI sessions=1, fresh advisory AI sessions=1, artifact={artifact['id']}, attempt={attempt}, revision=1, exact content read after cleanup, audit appended, domain writes=0.",
                flush=True,
            )
        finally:
            server.terminate()
            server.wait(timeout=15)
    assert ready_client(address)
