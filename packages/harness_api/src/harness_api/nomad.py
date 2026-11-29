"""Execute one Docker batch task on a caller-selected Nomad cluster."""

import hashlib
import json
import re
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from .execution import ExecutionState, WorkloadSpec, WorkloadStatus
from .models.work import validate_attempt_id
from .nomad_identity import nomad_job_path
from .nomad_worker import (
    NomadWorkerAttempt,
    NomadWorkerRuntimeBinding,
    render_nomad_worker_job,
)


def _allocation_guard() -> dict:
    """Check Nomad's placement records before the workload is allowed to start."""
    script = """\
set -eu
export NOMAD_ADDR=unix:///secrets/api.sock
original=$(nomad alloc status -t '{{if not (or .PreviousAllocation .NextAllocation)}}{{.ID}}{{end}}' "$NOMAD_ALLOC_ID")
placements=$(nomad job allocs -t '{{range .}}{{println .ID}}{{end}}' "$NOMAD_JOB_ID")
if [ "$original" != "$NOMAD_ALLOC_ID" ] || [ "$placements" != "$NOMAD_ALLOC_ID" ]; then
    echo "Refusing to launch the workload in a replacement or ambiguous allocation." >&2
    exit 1
fi
"""
    return {
        "Name": "guard",
        "Driver": "docker",
        "Lifecycle": {"Hook": "prestart", "Sidecar": False},
        "Identity": {"Env": True},
        "Config": {
            "image": "hashicorp/nomad@sha256:1a9a0a9ab149a6dd05fd5219e11273a20507a108ab191db26360f0843359ddf7",
            "entrypoint": ["sh"],
            "args": ["-c", script],
        },
    }


class WorkloadConflictError(ValueError):
    """A retained job has different specifications or unrecognized ownership."""


class StartOutcomeUnknown(RuntimeError):
    """Registration may have committed. Retry with the original ID and spec."""


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class NomadRegistrationRejected(RuntimeError):
    """Nomad definitely rejected the create request before accepting this job."""


class NomadBackend:
    def __init__(self, address: str, *, timeout: float = 5):
        self.address = address.rstrip("/")
        url = urlsplit(self.address)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.query
            or url.fragment
        ):
            raise ValueError("Supply the HTTP API address of a running Nomad cluster.")
        self.timeout = timeout

    def _request(self, method, path, body=None, *, follow_redirects=True):
        data = None if body is None else json.dumps(body).encode()
        request = Request(
            f"{self.address}/v1/{path}",
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        open_request = (
            urlopen if follow_redirects else build_opener(_NoRedirects()).open
        )
        with open_request(request, timeout=self.timeout) as response:
            return json.load(response)

    @staticmethod
    def _job_path(handle: str) -> str:
        return nomad_job_path(handle)

    def start_worker(
        self, attempt: NomadWorkerAttempt, runtime_binding: NomadWorkerRuntimeBinding
    ) -> str:
        """Submit prepared resources; the trusted caller retains cluster/job identity.

        This grants no domain authority and provisions no resources. Retry the
        same attempt and binding on this cluster after an uncertain reply.
        Recovery requires the job to remain retained by Nomad.
        """
        return self._register(
            self._worker_request(attempt, runtime_binding), follow_redirects=False
        )

    def inspect_worker(
        self, attempt: NomadWorkerAttempt, runtime_binding: NomadWorkerRuntimeBinding
    ) -> WorkloadStatus:
        """Observe a prepared worker, checking its full metadata on every job read."""
        expected = self._worker_request(attempt, runtime_binding)["Job"]["Meta"]
        return self._inspect(
            runtime_binding.job_id,
            expected_attempt_id=attempt.attempt_id,
            expected_meta=expected,
        )

    def _worker_request(
        self, attempt: NomadWorkerAttempt, runtime_binding: NomadWorkerRuntimeBinding
    ) -> dict:
        self._job_path(runtime_binding.job_id)
        request = render_nomad_worker_job(attempt, runtime_binding)
        job = request["Job"]
        job["TaskGroups"][0]["Tasks"].insert(0, _allocation_guard())
        meta = {
            "harness_worker_attempt_id": attempt.attempt_id,
            "harness_worker_job_id": runtime_binding.job_id,
            "harness_execution_version": "worker-1",
        }
        job["Meta"] = meta
        # Hash the effective contract and its version before adding the hash
        # itself. No server defaults or credential bytes are read.
        meta["harness_spec_sha256"] = hashlib.sha256(
            json.dumps(job, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return request

    def start(self, run_id: str, spec: WorkloadSpec) -> str:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("Supply a nonempty execution run ID.")
        handle = "harness-" + hashlib.sha256(run_id.encode()).hexdigest()
        fingerprint = hashlib.sha256(
            json.dumps([spec.image, spec.argv]).encode()
        ).hexdigest()
        meta = {
            "harness_run_id": run_id,
            "harness_spec_sha256": fingerprint,
            "harness_execution_version": "2",
        }
        # The Docker driver's config is decoded as HCL templates even in JSON jobs.
        argv = [arg.replace("${", "$${").replace("%{", "%%{") for arg in spec.argv]
        job = {
            "ID": handle,
            "Name": handle,
            "Type": "batch",
            "Datacenters": ["*"],
            "Meta": meta,
            "TaskGroups": [
                {
                    "Name": "workload",
                    "Count": 1,
                    "RestartPolicy": {"Attempts": 0, "Mode": "fail"},
                    "ReschedulePolicy": {"Attempts": 0, "Unlimited": False},
                    "Disconnect": {
                        "Replace": False,
                        "LostAfter": 3_600_000_000_000,  # one hour, in nanoseconds
                        "Reconcile": "keep_original",
                    },
                    "Tasks": [
                        _allocation_guard(),
                        {
                            "Name": "workload",
                            "Driver": "docker",
                            "Config": {
                                "image": spec.image,
                                "entrypoint": argv[:1],
                                "args": argv[1:],
                            },
                        },
                    ],
                }
            ],
        }
        return self._register({"Job": job, "EnforceIndex": True, "JobModifyIndex": 0})

    def _register(self, request: dict, *, follow_redirects: bool = True) -> str:
        job = request["Job"]
        handle = job["ID"]
        path = self._job_path(handle)
        try:
            self._request("POST", "jobs", request, follow_redirects=follow_redirects)
            return handle
        except HTTPError as error:
            # Nomad reports a failed create-only check as an HTTP error.
            try:
                with error:
                    detail = error.read().decode(errors="replace")
            except (OSError, HTTPException, ValueError) as read_error:
                if error.code < 500 and error.code != 409:
                    raise NomadRegistrationRejected(
                        f"Nomad rejected registration ({error.code}); response body could not be read."
                    ) from read_error
                cause = f"HTTP {error.code}: {read_error}"
            else:
                if (
                    error.code < 500
                    and error.code != 409
                    and "job already exists" not in detail
                ):
                    raise NomadRegistrationRejected(
                        f"Nomad rejected registration ({error.code}): {detail}"
                    ) from error
                cause = f"HTTP {error.code}: {detail}"
        except (OSError, HTTPException, ValueError) as error:
            cause = str(error)

        try:
            existing = self._request("GET", path, follow_redirects=follow_redirects)
        except (OSError, HTTPException, ValueError) as error:
            if isinstance(error, HTTPError):
                error.close()
            raise StartOutcomeUnknown(
                f"Could not confirm registration of {handle} at {self.address} ({cause}). "
                "Retry with the same run ID and spec, or the original worker attempt and runtime binding."
            ) from error
        if existing.get("ID") != handle or existing.get("Meta") != job["Meta"]:
            raise WorkloadConflictError(
                f"Job {handle} already exists with different metadata."
            )
        return handle

    def _check_worker_identity(
        self,
        handle: str,
        job: object,
        attempt_id: str,
        expected_meta: dict | None = None,
    ) -> None:
        if (
            not isinstance(job, dict)
            or not self._owns_job(handle, job)
            or job["Meta"].get("harness_execution_version") != "worker-1"
            or job["Meta"].get("harness_worker_attempt_id") != attempt_id
            or (expected_meta is not None and job["Meta"] != expected_meta)
        ):
            raise WorkloadConflictError(
                f"Job {handle} does not match the bound worker attempt {attempt_id}."
            )

    def inspect(
        self, handle: str, *, expected_attempt_id: str | None = None
    ) -> WorkloadStatus:
        """Observe a job, optionally requiring its saved worker identity and destination."""
        return self._inspect(handle, expected_attempt_id=expected_attempt_id)

    def _inspect(
        self,
        handle: str,
        *,
        expected_attempt_id: str | None = None,
        expected_meta: dict | None = None,
    ) -> WorkloadStatus:
        path = self._job_path(handle)
        if expected_attempt_id is not None:
            validate_attempt_id(expected_attempt_id)

        def read(path):
            return self._request(
                "GET", path, follow_redirects=expected_attempt_id is None
            )

        job = read(path)
        if expected_attempt_id is not None:
            self._check_worker_identity(handle, job, expected_attempt_id, expected_meta)
        # The default includes replacements and excludes older, purged job instances.
        allocations = read(f"{path}/allocations") or []
        state: ExecutionState
        if not allocations:
            state = "stopped" if job["Stop"] else "pending"
            if job.get("Status") == "dead" and not job["Stop"]:
                state = "unknown"
            return WorkloadStatus(state, handle)
        ordered = sorted(allocations, key=lambda a: (a["CreateIndex"], a["ID"]))
        alloc = read(f"allocation/{ordered[0]['ID']}")
        if expected_attempt_id is not None:
            if alloc.get("JobID") != handle:
                raise WorkloadConflictError(
                    f"Allocation does not belong to the bound job {handle}."
                )
            self._check_worker_identity(
                handle, alloc.get("Job"), expected_attempt_id, expected_meta
            )
        replacements = [a["ID"] for a in ordered[1:]]
        original_id = alloc["ID"]
        if alloc.get("PreviousAllocation"):
            # GC may have removed one or more predecessors.
            original_id = None
            replacements.insert(0, alloc["ID"])
        successor = alloc.get("NextAllocation")
        if successor and successor not in replacements:
            replacements.append(successor)
        if replacements:
            return WorkloadStatus(
                "unknown", handle, original_id, None, tuple(replacements)
            )
        if alloc["ClientStatus"] in ("unknown", "lost"):
            return WorkloadStatus("unknown", handle, original_id)
        task = (alloc.get("TaskStates") or {}).get("workload") or {}
        events = task.get("Events") or []
        exit_code = next(
            (e.get("ExitCode") for e in reversed(events) if e["Type"] == "Terminated"),
            None,
        )
        client = alloc["ClientStatus"]
        if client in ("complete", "failed"):
            killed = any(e["Type"] in ("Killing", "Killed") for e in events)
            stopped_before_launch = (
                client == "complete" and exit_code is None and not task.get("Failed")
            )
            if (
                job["Stop"]
                and alloc["DesiredStatus"] == "stop"
                and (killed or stopped_before_launch)
            ):
                state = "stopped"
            elif client == "failed" or task.get("Failed") or exit_code not in (0, None):
                state = "failed"
            else:
                state = "succeeded" if exit_code == 0 else "unknown"
        elif client in ("pending", "running"):
            state = "running" if task.get("State") == "running" else "pending"
        else:
            state = "unknown"
        return WorkloadStatus(state, handle, alloc["ID"], exit_code)

    def stop(self, handle: str) -> None:
        path = self._job_path(handle)
        job = self._request("GET", path)
        if not self._owns_job(handle, job):
            raise WorkloadConflictError(
                f"Job {handle} has unrecognized Harness bookkeeping; refusing to stop it."
            )
        if not job["Stop"]:
            self._request("DELETE", f"{path}?purge=false")

    @staticmethod
    def _owns_job(handle: str, job: dict) -> bool:
        meta = job.get("Meta")
        if job.get("ID") != handle or not isinstance(meta, dict):
            return False
        fingerprint = meta.get("harness_spec_sha256")
        if not isinstance(fingerprint, str) or not re.fullmatch(
            r"[0-9a-f]{64}", fingerprint
        ):
            return False
        version = meta.get("harness_execution_version")
        if version == "worker-1":
            try:
                validate_attempt_id(meta.get("harness_worker_attempt_id"))
            except ValueError:
                return False
            return meta.get("harness_worker_job_id") == handle
        run_id = meta.get("harness_run_id")
        return (
            version in (None, "1", "2")
            and isinstance(run_id, str)
            and bool(run_id.strip())
            and handle == "harness-" + hashlib.sha256(run_id.encode()).hexdigest()
        )
