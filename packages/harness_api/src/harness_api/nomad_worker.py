"""Pure Nomad worker rendering from an attempt and prepared runtime references."""

import json
import re
from dataclasses import dataclass
from importlib.resources import files
from typing import Literal
from urllib.parse import urlsplit

from jinja2 import Environment, StrictUndefined

from .models.work import validate_attempt_id


def _text(value: str, label: str) -> None:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{label} must contain text without NUL characters.")


@dataclass(frozen=True)
class NomadWorkerAttempt:
    """Absent selection retains the saved-login worker's own model defaults."""

    attempt_id: str
    worker: Literal["codex", "kiro"] | None = None
    model: str | None = None
    effort: str | None = None

    def __post_init__(self) -> None:
        validate_attempt_id(self.attempt_id)
        if self.worker is None:
            if self.model is not None or self.effort is not None:
                raise ValueError(
                    "Model and effort require an explicit worker selection."
                )
        elif self.worker not in ("codex", "kiro"):
            raise ValueError("Select a codex or kiro worker.")
        elif not all(
            isinstance(value, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", value)
            for value in (self.model, self.effort)
        ):
            raise ValueError("Supply an explicit model and reasoning effort.")


@dataclass(frozen=True)
class NomadWorkerRuntimeBinding:
    """Prepared resources and delivery references, never credential contents.

    The runtime volume supplies /runtime/credential for worker MCP, and either
    /runtime/auth.json or /runtime/provider-key for provider authentication.
    A provider_variable instead names a Nomad Variable containing an api_key item.
    The owner resolves credential identity before constructing this binding.
    """

    job_id: str
    image: str
    user: str
    workspace_volume: str
    runtime_volume: str
    mcp_url: str
    auth: Literal["api-key", "auth-json"] = "auth-json"
    provider_variable: str | None = None
    node_id: str | None = None

    def __post_init__(self) -> None:
        for label, value in (
            ("Job ID", self.job_id),
            ("Workspace volume", self.workspace_volume),
            ("Runtime volume", self.runtime_volume),
            ("MCP endpoint", self.mcp_url),
        ):
            _text(value, label)
        if self.node_id is not None:
            _text(self.node_id, "Nomad client ID")
        if self.workspace_volume == self.runtime_volume:
            raise ValueError("Workspace and runtime volumes must be different.")
        if (
            not isinstance(self.image, str)
            or re.fullmatch(r"(?:[^\s]+@)?sha256:[0-9a-f]{64}", self.image) is None
        ):
            raise ValueError("Supply a digest-pinned image.")
        if (
            not isinstance(self.user, str)
            or re.fullmatch(r"[0-9]+:[0-9]+", self.user) is None
        ):
            raise ValueError("Supply the task user as numeric UID:GID.")
        try:
            endpoint = urlsplit(self.mcp_url)
            valid_endpoint = (
                endpoint.scheme in ("http", "https")
                and bool(endpoint.hostname)
                and endpoint.username is None
                and endpoint.port != 0
                and not any(character.isspace() for character in self.mcp_url)
            )
        except ValueError:
            valid_endpoint = False
        if not valid_endpoint:
            raise ValueError("Supply a worker-reachable HTTP MCP endpoint.")
        if self.auth not in ("api-key", "auth-json"):
            raise ValueError("Select api-key or auth-json provider authentication.")
        if self.provider_variable is not None:
            _text(self.provider_variable, "Provider variable reference")
            if self.auth != "api-key":
                raise ValueError("A provider variable requires API-key authentication.")


def render_nomad_worker_job(
    attempt: NomadWorkerAttempt, runtime_binding: NomadWorkerRuntimeBinding
) -> dict:
    """Return a fresh job envelope without dispatch, persistence or secret reads.

    This validates configuration shape, not provider model availability, image
    existence or runtime authorization. Development metadata and probe flags are
    deliberately absent from both the inputs and result.
    """
    binding = runtime_binding
    if attempt.worker is None and binding.auth != "auth-json":
        raise ValueError(
            "An absent launch selection requires Codex saved-login authentication."
        )
    if attempt.worker == "kiro" and (
        binding.auth != "api-key" or binding.provider_variable is not None
    ):
        raise ValueError("Kiro requires a runtime-file API key.")
    volumes = {}
    mounts = []
    for name, source, destination, read_only in (
        ("scratch", binding.workspace_volume, "/workspace", False),
        ("runtime", binding.runtime_volume, "/runtime", True),
    ):
        volumes[name] = {
            "Type": "host",
            "AttachmentMode": "file-system",
            "AccessMode": "single-node-reader-only"
            if read_only
            else "single-node-writer",
            "Source": source,
            "ReadOnly": read_only,
        }
        mounts.append(
            {"Volume": name, "Destination": destination, "ReadOnly": read_only}
        )
    templates = []
    bootstrap = 'set -eu\nexport HARNESS_WORKER_TOKEN="$(cat /runtime/credential)"\n'
    if attempt.worker in (None, "codex"):
        bootstrap += 'export CODEX_HOME=/local/codex-home\nmkdir -p "$CODEX_HOME"\n'
    if binding.auth == "auth-json":
        bootstrap += 'cp /runtime/auth.json "$CODEX_HOME/auth.json"\nchmod 0600 "$CODEX_HOME/auth.json"\n'
    elif binding.provider_variable is not None:
        templates.append(
            {
                "DestPath": "secrets/provider-key",
                "EmbeddedTmpl": "{{ with nomadVar "
                + json.dumps(binding.provider_variable)
                + " }}{{ .api_key }}{{ end }}",
                "Perms": "0600",
                "Once": True,
                "ErrMissingKey": True,
            }
        )
        bootstrap += 'CODEX_API_KEY="$(cat "$NOMAD_SECRETS_DIR/provider-key")"\nexport CODEX_API_KEY\n'
    else:
        key_name = "CODEX_API_KEY" if attempt.worker == "codex" else "KIRO_API_KEY"
        bootstrap += f'export {key_name}="$(cat /runtime/provider-key)"\n'
    bootstrap += 'exec harness-worker run --attempt-id "$HARNESS_WORKER_ATTEMPT_ID"\n'
    task_environment = {
        "HARNESS_WORKER_ATTEMPT_ID": attempt.attempt_id,
        "HARNESS_WORKER_MCP_URL": binding.mcp_url,
    }
    if attempt.worker is not None:
        task_environment.update(
            HARNESS_WORKER_ENGINE=attempt.worker,
            HARNESS_WORKER_MODEL=attempt.model,
            HARNESS_WORKER_EFFORT=attempt.effort,
            HARNESS_WORKER_AUTH=binding.auth,
        )
        if attempt.worker == "kiro":
            task_environment["KIRO_HOME"] = "/local/kiro-home"
            task_environment["HOME"] = "/local/kiro-home"
    template = Environment(undefined=StrictUndefined).from_string(
        files("harness_api")
        .joinpath("templates/nomad_worker_job.json.j2")
        .read_text(encoding="utf-8")
    )
    return json.loads(
        template.render(
            job_id=binding.job_id,
            node_id=binding.node_id,
            user=binding.user,
            task_environment=task_environment,
            config={
                "image": binding.image,
                "entrypoint": ["sh"],
                "args": ["-c", bootstrap],
                "network_mode": "host",
                "work_dir": "/workspace",
            },
            volumes=volumes,
            mounts=mounts,
            templates=templates,
        )
    )
