"""Provision an attempt on one owner-selected Nomad client."""

import json
import os
import re
import secrets
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic, sleep
from urllib.parse import quote, urlsplit

from .models.launch import LaunchPreparationError, PreparedLaunch
from .nomad_identity import normalize_nomad_address
from .nomad_worker import (
    NomadWorkerAttempt,
    NomadWorkerRuntimeBinding,
    render_nomad_worker_job,
)

VOLUME_READY_TIMEOUT = 30


@dataclass(frozen=True)
class WorkerRuntime:
    nomad_address: str
    node_id: str
    worker: str
    image: str
    user: str
    mcp_url: str
    auth: str
    provider_file: str
    scratch_root: str
    runtime_root: str

    @classmethod
    def read(cls, path: Path) -> WorkerRuntime:
        try:
            runtime = cls(**json.loads(path.read_text()))
            if not all(
                isinstance(value, str) and value for value in asdict(runtime).values()
            ):
                raise ValueError
            if not re.fullmatch(r"[A-Za-z0-9-]+", runtime.node_id):
                raise ValueError
            scratch, private, provider = map(
                Path,
                (runtime.scratch_root, runtime.runtime_root, runtime.provider_file),
            )
            if (
                not all(p.is_absolute() for p in (scratch, private, provider))
                or not scratch.is_dir()
                or not private.is_dir()
                or not provider.is_file()
            ):
                raise ValueError
            scratch, private, provider = (
                p.resolve() for p in (scratch, private, provider)
            )
            if (
                scratch.is_relative_to(private)
                or private.is_relative_to(scratch)
                or provider.is_relative_to(scratch)
            ):
                raise ValueError
            return cls(
                **dict(
                    asdict(runtime),
                    nomad_address=normalize_nomad_address(runtime.nomad_address),
                    scratch_root=str(scratch),
                    runtime_root=str(private),
                    provider_file=str(provider),
                )
            )
        except (TypeError, ValueError, OSError) as error:
            raise LaunchPreparationError(
                "Configure a usable .harness/worker-runtime.json for this workspace."
            ) from error

    def plan(
        self, attempt_id: str, worker: str, model: str, effort: str
    ) -> PreparedLaunch:
        if worker != self.worker:
            raise LaunchPreparationError(
                "The configured worker image does not support that worker."
            )
        try:
            selection = NomadWorkerAttempt(attempt_id, worker, model, effort)
            binding = NomadWorkerRuntimeBinding(
                job_id=attempt_id,
                image=self.image,
                user=self.user,
                workspace_volume=f"{attempt_id}-scratch",
                runtime_volume=f"{attempt_id}-runtime",
                mcp_url=self.mcp_url,
                auth=self.auth,
                node_id=self.node_id,
            )
            endpoint = urlsplit(self.mcp_url)
            if endpoint.query or endpoint.fragment:
                raise ValueError
            uid, gid = map(int, self.user.split(":"))
            if not (0 <= uid < 2**32 - 1 and 0 <= gid < 2**32 - 1):
                raise ValueError
            if os.geteuid() != 0 and (
                uid != os.geteuid() or gid not in {os.getegid(), *os.getgroups()}
            ):
                raise ValueError
            render_nomad_worker_job(selection, binding)
        except (TypeError, ValueError) as error:
            raise LaunchPreparationError(
                "Invalid worker selection or configured runtime."
            ) from error
        return PreparedLaunch(
            self.nomad_address,
            asdict(selection),
            asdict(binding),
            str(Path(self.scratch_root) / attempt_id),
            str(Path(self.runtime_root) / attempt_id),
        )

    @contextmanager
    def lock(self, preparation: PreparedLaunch) -> Iterator[None]:
        import fcntl

        # The directory inode survives an interrupted process and is never removed here.
        private = Path(preparation.runtime_path)
        try:
            private.mkdir(mode=0o700, exist_ok=True)
            descriptor = os.open(private, os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX)
                yield
            finally:
                os.close(descriptor)
        except OSError as error:
            raise LaunchPreparationError(
                "Could not access the private preparation directory."
            ) from error

    def provision(self, preparation: PreparedLaunch) -> str:
        from .nomad import NomadBackend

        scratch, private = map(
            Path, (preparation.workspace_path, preparation.runtime_path)
        )
        uid, gid = map(int, self.user.split(":"))
        try:
            scratch.mkdir(mode=0o700, exist_ok=True)
            for directory in (scratch, private):
                if directory.resolve() != directory or directory.stat().st_mode & 0o077:
                    raise LaunchPreparationError(
                        "Attempt directories must be private and cannot be symlinks."
                    )
                os.chown(directory, uid, gid)
            credential = private / "credential"
            if not credential.exists():
                _stage(credential, secrets.token_urlsafe(32).encode(), uid, gid)
            if (
                not stat.S_ISREG(credential.lstat().st_mode)
                or credential.stat().st_mode & 0o077
            ):
                raise LaunchPreparationError(
                    "The staged attempt credential must be a private regular file."
                )
            token = credential.read_text()
            provider = private / (
                "auth.json" if self.auth == "auth-json" else "provider-key"
            )
            _stage(provider, Path(self.provider_file).read_bytes(), uid, gid)
            backend = NomadBackend(self.nomad_address)
            for name, path, mode in (
                (
                    preparation.runtime["workspace_volume"],
                    scratch,
                    "single-node-writer",
                ),
                (
                    preparation.runtime["runtime_volume"],
                    private,
                    "single-node-reader-only",
                ),
            ):
                _ensure_volume(backend, name, self.node_id, path, mode)
            return token
        except (OSError, HTTPException, UnicodeError) as error:
            raise RuntimeError(
                "Runtime provisioning was interrupted. Retry the same preparation."
            ) from error


def _stage(path: Path, contents: bytes, uid: int, gid: int) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(contents)
            stream.flush()
            os.fchown(stream.fileno(), uid, gid)
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def _ensure_volume(backend, name: str, node_id: str, path: Path, mode: str) -> None:
    request = {
        "Name": name,
        "NodeID": node_id,
        "Namespace": "default",
        "HostPath": str(path),
        "RequestedCapabilities": [
            {"AttachmentMode": "file-system", "AccessMode": mode}
        ],
    }
    matches = [
        volume
        for volume in backend._request(
            "GET", "volumes?type=host", follow_redirects=False
        )
        if volume["Name"] == name
    ]
    if len(matches) > 1:
        raise LaunchPreparationError("Multiple Nomad volumes match the saved attempt.")
    if matches:
        volume = backend._request(
            "GET",
            "volume/host/" + quote(matches[0]["ID"], safe=""),
            follow_redirects=False,
        )
    else:
        volume = backend._request(
            "PUT", "volume/host/register", {"Volume": request}, follow_redirects=False
        )["Volume"]
    deadline = monotonic() + VOLUME_READY_TIMEOUT
    while True:
        if any(volume.get(key) != value for key, value in request.items()):
            raise LaunchPreparationError(
                "A Nomad volume does not match the saved node, path or access mode."
            )
        if volume.get("State") == "ready":
            return
        if volume.get("State") != "pending" or monotonic() >= deadline:
            raise LaunchPreparationError(
                "Nomad volume is not ready. Retry the same preparation."
            )
        sleep(min(0.5, max(0, deadline - monotonic())))
        volume = backend._request(
            "GET",
            "volume/host/" + quote(volume["ID"], safe=""),
            follow_redirects=False,
        )
