"""Launch authority and secret-free trusted preparation references."""

import json
import os
import sqlite3
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal, TypedDict
from urllib.parse import urlsplit

from ..nomad_identity import normalize_nomad_address
from .activity import CallReference


class LaunchPreparationError(ValueError):
    """The trusted preparer must supply or repair runtime configuration."""


class LaunchGrant(TypedDict):
    id: int
    attempt_id: str
    operator_id: int
    work_item_id: int
    goal_id: int
    goal_revision: int
    granted_at: str
    withdrawn_at: str | None


class AttemptLaunch(TypedDict):
    attempt_id: str
    nomad_address: str
    job_id: str
    grant_id: int | None
    operator_id: int
    originating_call: CallReference
    admitted_at: str
    outcome: Literal["confirmed", "rejected", "unknown"]
    finalized_at: str | None


class AttemptPreparation(TypedDict):
    attempt_id: str
    work_item_id: int
    operator_id: int
    worker: Literal["kiro", "codex"]
    model: str
    effort: str
    originating_call: CallReference
    ready_at: str | None
    ready_call: CallReference | None


class LaunchResult(TypedDict):
    launch: AttemptLaunch
    inspection: dict | None
    recovered: bool


def active_launch_grant(db: sqlite3.Connection, grant_id: int | None, owner: int):
    return db.execute(
        """SELECT grant.id, attempt.attempt_key AS attempt_id, grant.operator_id,
                  item.id AS work_item_id, item.goal_id, item.goal_revision,
                  grant.granted_at, grant.withdrawn_at
           FROM attempt_launch_grants AS grant
           JOIN work_attempts AS attempt ON attempt.id = grant.attempt_id
           JOIN work_items AS item ON item.id = attempt.work_item_id
           JOIN goals AS goal ON goal.id = item.goal_id
           JOIN operators AS operator ON operator.id = grant.operator_id
           JOIN operators AS responsible ON responsible.id = item.operator_id
           WHERE grant.id = ? AND grant.withdrawn_at IS NULL
             AND item.owner_user_id = ? AND goal.owner_user_id = ?
             AND operator.owner_user_id = ? AND operator.deleted_at IS NULL
             AND responsible.owner_user_id = item.owner_user_id AND responsible.deleted_at IS NULL
             AND goal.deleted_at IS NULL AND goal.status IN ('draft','active','paused')
             AND item.goal_revision = (SELECT max(revision) FROM goal_revisions WHERE goal_id = goal.id)""",
        (grant_id, owner, owner, owner),
    ).fetchone()


@dataclass(frozen=True)
class PreparedLaunch:
    """Owner-controlled references; paths describe resources already staged locally.

    No credential bytes are accepted. Volume registration and remote reachability
    are preparer assertions; local paths/files are checked without reading bytes.
    """

    nomad_address: str
    selection: dict
    runtime: dict
    workspace_path: str
    runtime_path: str

    def effective(self, attempt: Mapping[str, Any], binding: Mapping[str, Any]) -> str:
        from ..nomad_worker import (
            NomadWorkerAttempt,
            NomadWorkerRuntimeBinding,
            render_nomad_worker_job,
        )

        try:
            snapshot = asdict(self)
            selection = NomadWorkerAttempt(**snapshot["selection"])
            runtime = NomadWorkerRuntimeBinding(**snapshot["runtime"])
            if (
                selection.attempt_id != attempt["id"]
                or runtime.job_id != binding["job_id"]
                or normalize_nomad_address(self.nomad_address)
                != binding["nomad_address"]
            ):
                raise ValueError(
                    "Prepared attempt, job and destination must match the saved binding."
                )
            endpoint = urlsplit(runtime.mcp_url)
            if endpoint.query or endpoint.fragment or endpoint.password:
                raise ValueError(
                    "MCP endpoint must contain no credentials, query or fragment."
                )
            render_nomad_worker_job(selection, runtime)
            scratch, private = Path(self.workspace_path), Path(self.runtime_path)
            if not scratch.is_absolute() or not private.is_absolute():
                raise ValueError("Preparation paths must be absolute.")
            if (
                not scratch.is_dir()
                or not private.is_dir()
                or attempt["scratch_cleaned_at"] is not None
                or attempt["scratch_path"] != str(scratch.resolve())
                or scratch.resolve() == private.resolve()
                or scratch.resolve() in private.resolve().parents
                or private.resolve() in scratch.resolve().parents
                or not os.access(scratch, os.W_OK)
            ):
                raise ValueError(
                    "Prepare the saved scratch and a separate private runtime directory."
                )
            required = ["credential"]
            if runtime.auth == "auth-json":
                required.append("auth.json")
            elif runtime.provider_variable is None:
                required.append("provider-key")
            if any(
                not (private / name).is_file() or not os.access(private / name, os.R_OK)
                for name in required
            ):
                raise ValueError(
                    "Stage the runtime credential and provider delivery files before launch."
                )
            runtime_fields = asdict(runtime)
            if runtime.node_id is None:
                runtime_fields.pop("node_id")
            snapshot.update(
                nomad_address=binding["nomad_address"],
                selection=asdict(selection),
                runtime=runtime_fields,
                workspace_path=str(scratch.resolve()),
                runtime_path=str(private.resolve()),
            )
            return json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
        except TypeError as error:
            raise LaunchPreparationError(
                "Use only supported selection/runtime fields and string preparation paths."
            ) from error
        except OSError as error:
            raise LaunchPreparationError(
                "Prepared local scratch/runtime resources are unavailable; stage them before launch."
            ) from error
        except ValueError as error:
            # Validators generate these messages without echoing input values.
            raise LaunchPreparationError(f"Invalid prepared launch: {error}") from error


def read_launch_configuration(path: Path | str) -> dict[str, PreparedLaunch]:
    """Read only explicit owner configuration; no discovery or fallback."""
    try:
        values = json.loads(Path(path).read_text())
        if not isinstance(values, dict):
            raise TypeError
        return {key: PreparedLaunch(**value) for key, value in values.items()}
    except (OSError, ValueError, TypeError) as error:
        raise LaunchPreparationError(
            "Supply a launch configuration mapping attempt IDs to complete prepared references."
        ) from error
