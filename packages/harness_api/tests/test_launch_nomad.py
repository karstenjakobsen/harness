"""One real allocation through shipped operator stdio, zero AI sessions."""

import json
from contextlib import contextmanager
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from launch_support import capture_ask_startup, invoke_stdio, prepare_owner
from test_launch import fresh_launch
from test_nomad_worker_live import verify_worker

from harness_api import PreparedLaunch, WorkAPI
from harness_mcp.startup import operator_mcp_arguments

pytest_plugins = ("test_nomad_worker_live",)
pytestmark = pytest.mark.nomad


@contextmanager
def counted_nomad_endpoint(address):
    """Count the subprocess's exact HTTP boundary, forwarding to the real cluster."""
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def forward(self):
            requests.append((self.command, self.path))
            body = (
                self.rfile.read(int(self.headers["Content-Length"]))
                if "Content-Length" in self.headers
                else None
            )
            request = Request(
                address + self.path,
                data=body,
                method=self.command,
                headers={"Content-Type": "application/json"},
            )
            try:
                response = urlopen(request, timeout=10)
            except HTTPError as error:
                response = error
            with response:
                content = response.read()
                self.send_response(response.code)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(content)

        do_POST = forward
        do_GET = forward
        do_DELETE = forward

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests
        finally:
            server.shutdown()
            thread.join()


def test_recorded_stdio_launch_one_real_worker(prepared_worker, tmp_path, monkeypatch):
    address, backend, selection, runtime, scratch, private, before = prepared_worker
    owner = tmp_path / "owner"
    attempt = selection.attempt_id
    with counted_nomad_endpoint(address) as (destination, requests):
        work, goal, item, grant = prepare_owner(owner, attempt, scratch)
        work.grant_attempt(attempt, (private / "credential").read_text().rstrip("\n"))
        binding = work.bind_attempt_execution(attempt, destination, runtime.job_id)
        preparation = PreparedLaunch(
            destination, asdict(selection), asdict(runtime), str(scratch), str(private)
        )
        config = tmp_path / "launch.json"
        config.write_text(json.dumps({attempt: asdict(preparation)}))
        goals, run, args = capture_ask_startup(monkeypatch, owner, grant["id"], config)
        result = invoke_stdio(args, attempt, authorized=True)
        assert result["launch"]["outcome"] == "confirmed"
        assert result["launch"]["job_id"] == runtime.job_id
        assert result["launch"]["nomad_address"] == binding["nomad_address"]
        assert requests == [("POST", "/v1/jobs")]
        status, allocation = verify_worker(
            address,
            backend,
            runtime.job_id,
            selection,
            runtime,
            scratch,
            private,
            before,
            "succeeded",
        )
        assert status.exit_code == 0
        call = goals.get_run(run["id"])["calls"][0]
        assert call["launch"] == result and call["outcome"] == "returned"
        assert call["target_attempt_id"] == call["resolved_attempt_id"] == attempt
        assert call["launch_grant_id"] == grant["id"]
        assert result["launch"]["operator_id"] == item["operator_id"]
        assert result["launch"]["originating_call"] == {
            "run_id": run["id"],
            "sequence": call["sequence"],
        }
        found = fresh_launch(work.database_path, attempt)
        assert found["launch"] == result["launch"]
        assert found["inspection"]["status"]["allocation_id"] == allocation["ID"]
        assert found["inspection"]["status"]["exit_code"] == 0
        print(
            f"Recorded shipped stdio: one authorized call run={run['id']} sequence={call['sequence']} attempt={attempt} grant={grant['id']} operator={item['operator_id']} outcome=confirmed; one allocation={allocation['ID']}; fresh-process lookup matched; AI sessions=0"
        )
        # Separate denial cases against this same prepared real attempt. Counting
        # the subprocess HTTP boundary proves absence of all scheduler requests.
        requests.clear()
        advisory = goals.start_run()
        invoke_stdio(
            operator_mcp_arguments(
                workspace=owner, run_id=advisory["id"], launch_config=config
            ),
            attempt,
            authorized=False,
        )
        denied = goals.get_run(advisory["id"])
        assert denied["calls"][0]["outcome"] == "denied"
        assert not requests
        invoke_stdio(
            operator_mcp_arguments(workspace=owner, launch_config=config),
            attempt,
            authorized=False,
        )
        assert goals.get_run(advisory["id"]) == denied and not requests
        assert goals.start_run()["id"] == advisory["id"] + 1
        assert goals.get_goal(goal["id"])["status"] == goal["status"]
        assert goals.get_goal(goal["id"])["revision"] == 1
        assert WorkAPI(work.database_path).list_artifacts(goal["id"]) == []
        print(
            "Separate recorded advisory and standalone denials: scheduler GET/POST/DELETE requests=0; denied audit retained, standalone fabricated runs=0; goal remains open."
        )
    # prepared_worker owns all job/volume/directory cleanup, including partial setup.
