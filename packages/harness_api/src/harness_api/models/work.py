"""Immutable assignments, one-shot attempts and authenticated artifact handoff."""

import json
import os
import re
import secrets
import sqlite3
import stat
from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager, nullcontext
from copy import deepcopy
from dataclasses import asdict, dataclass
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path, PurePosixPath
from typing import Any, Literal, NotRequired, TypedDict, cast
from urllib.error import HTTPError
from uuid import uuid4

from ..database import (
    ADMIN_USER_ID,
    DATABASE_PATH,
    WorkspaceDatabase,
    WorkspaceStorageError,
    utc_timestamp,
)
from ..execution import WorkloadStatus
from ..nomad_identity import nomad_job_path, normalize_nomad_address
from ..worker_options import WorkerOptions, WorkerOptionsResult
from .accounts import active_registration
from .activity import (
    CallReference,
    SkillReference,
    work_read_reference,
)
from .goals import Goal, GoalAPI
from .graph import GoalGraph, goal_graph
from .launch import (
    AttemptLaunch,
    AttemptPreparation,
    LaunchGrant,
    LaunchPreparationError,
    LaunchResult,
    PreparedLaunch,
    active_launch_grant,
)
from .skills import SkillRevision, SkillSummary, is_skill_id
from .work_delegation import WorkDelegationGrant, active_delegation_grant

MAX_ARTIFACT_BYTES = 16 * 1024 * 1024
MAX_INLINE_ARTIFACT_BYTES = 64 * 1024

# Matches worker_calls.reason in schema.sql. Add a code only for a reproduced case.
type DenialReason = Literal["skill_not_in_catalog", "path_already_submitted"]

# A delegated worker chooses from the owner's current catalog. Explicit owner
# assignments retain their pinned revisions, including historical revisions.
WORKER_SKILL_SCOPE = """
FROM skill_revisions AS snapshot
LEFT JOIN work_item_skills AS assigned
    ON assigned.snapshot_id = snapshot.id AND assigned.work_item_id = :work_item_id
WHERE snapshot.owner_user_id = :owner AND (
    assigned.work_item_id IS NOT NULL OR (
        snapshot.discoverable = 1 AND EXISTS (
            SELECT 1 FROM work_delegations WHERE work_item_id = :work_item_id
        )
    )
)
"""


class WorkspaceInput(TypedDict):
    """Requested input only; accepting it authorizes no repository access."""

    source_path: str | None
    base_sha: str | None


class WorkItem(TypedDict):
    id: int
    owner_user_id: int
    goal_id: int
    goal_revision: int
    operator_id: int
    brief: str
    skills: list[SkillReference]
    source_path: str | None
    base_sha: str | None
    created_at: str
    delegation_grant_id: NotRequired[int | None]
    committing_call: NotRequired[CallReference]


class WorkAttempt(TypedDict):
    id: str
    work_item_id: int
    created_at: str
    scratch_path: str | None
    scratch_cleaned_at: str | None
    container_id: str | None
    image_digest: str | None
    launched_at: str | None
    exit_code: int | None
    exited_at: str | None
    artifact_id: int | None
    grant_id: int | None


class AttemptGrant(TypedDict):
    id: int
    attempt_id: str
    granted_at: str
    revoked_at: str | None


class AttemptExecutionBinding(TypedDict):
    attempt_id: str
    nomad_address: str
    job_id: str
    bound_at: str


class AttemptExecutionInspection(TypedDict):
    attempt_id: str
    binding: AttemptExecutionBinding | None
    availability: Literal["unbound", "observed", "missing", "unavailable"]
    status: WorkloadStatus | None
    error: str | None


class WorkArtifact(TypedDict):
    id: int
    attempt_id: str
    work_item_id: int
    goal_id: int
    goal_revision: int
    operator_id: int
    grant_id: int
    relative_path: str
    sha256: str
    size_bytes: int
    base_sha: str | None
    created_at: str


class WorkReviewAttempt(TypedDict):
    id: str
    work_item_id: int
    created_at: str
    artifact: WorkArtifact | None
    preparation: NotRequired[AttemptPreparation]
    launch: NotRequired[AttemptLaunch]


class WorkReviewItem(TypedDict):
    id: int
    goal_id: int
    goal_revision: int
    operator_id: int
    brief: str
    skills: list[SkillReference]
    created_at: str
    source_path: str | None
    base_sha: str | None
    delegation_grant_id: NotRequired[int | None]
    committing_call: NotRequired[CallReference]
    attempts: list[WorkReviewAttempt]


class GoalWork(TypedDict):
    goal_id: int
    current_revision: int
    items: list[WorkReviewItem]


class WorkArtifactContent(TypedDict):
    artifact: WorkArtifact
    content_status: Literal["available", "too_large", "not_utf8"]
    encoding: Literal["utf-8"] | None
    text: str | None
    bytes_returned: int


class WorkExecutionReview(TypedDict):
    attempt_id: str
    observed_at: str
    launch: AttemptLaunch | None
    inspection: AttemptExecutionInspection


class WorkBrief(TypedDict):
    attempt_id: str
    work_item: WorkItem
    goal: Goal


class WorkerCallSummary(TypedDict):
    tool: str
    outcome: Literal["returned", "denied", "failed"]
    started_at: str
    finished_at: str
    artifact_id: int | None
    reason: DenialReason | None
    returned_skills: list[SkillReference] | None


class WorkerCall(WorkerCallSummary):
    id: int
    attempt_id: str
    grant_id: int | None
    arguments: dict
    error: str | None


class WorkerCallHistory(TypedDict):
    attempt_id: str
    calls: list[WorkerCallSummary]


class WorkAttemptDetails(TypedDict):
    attempt: WorkAttempt
    work_item: WorkItem
    calls: list[WorkerCall]
    artifact: WorkArtifact | None
    trace_path: None


class WorkValidationError(ValueError):
    """A work operation received invalid input."""


class WorkNotFoundError(LookupError):
    """The requested owner-scoped work record is missing."""


class _Denial:
    """Carries a fixed reason code into the worker call audit."""

    def __init__(self, *args: object, reason: DenialReason | None = None) -> None:
        super().__init__(*args)
        self.reason = reason


class WorkConflictError(_Denial, RuntimeError):
    """An immutable identity or saved outcome conflicts with the request."""


class LaunchConflictError(WorkConflictError):
    """An admitted dispatch found a retained job with conflicting ownership or inputs."""


class WorkAuthorizationError(_Denial, RuntimeError):
    """The exact grant or credential does not authorize this operation."""


class WorkStorageError(WorkspaceStorageError):
    pass


def _positive(value: int, label: str) -> int:
    if type(value) is not int or not 0 < value < 2**63:
        raise WorkValidationError(f"{label} must be a positive 64-bit integer.")
    return value


def _text(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise WorkValidationError(f"{label} must contain text.")
    return value.strip()


def _workspace_input(
    source_path: Path | str | None, base_sha: str | None
) -> WorkspaceInput:
    if source_path is None and base_sha is not None:
        raise WorkValidationError("A base SHA requires a source path.")
    if source_path is not None:
        if not isinstance(source_path, (str, Path)) or not str(source_path).strip():
            raise WorkValidationError("A source path is required.")
        if (
            not isinstance(base_sha, str)
            or re.fullmatch(r"[0-9a-f]{40}", base_sha) is None
        ):
            raise WorkValidationError(
                "A source checkout requires a full Git commit SHA."
            )
        source_path = os.path.abspath(source_path)
    return WorkspaceInput(source_path=source_path, base_sha=base_sha)


def validate_attempt_id(value: str) -> str:
    """Require the workspace's canonical work-attempt identifier."""
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value
    ):
        raise WorkValidationError("Attempt ID must be 1–128 URL-safe characters.")
    return value


def _credential_hash(credential: str) -> str:
    if not isinstance(credential, str) or not credential or len(credential) > 4096:
        raise WorkAuthorizationError("A valid attempt credential is required.")
    return sha256(credential.encode("utf-8")).hexdigest()


def _staged_credential_digest(runtime_path: str) -> str | None:
    path = Path(runtime_path) / "credential"
    try:
        if path.is_file():
            with path.open("rb") as stream:
                contents = stream.read(4098)
            if len(contents) < 4098:
                # The worker bootstrap reads this file through shell command substitution.
                return _credential_hash(contents.rstrip(b"\n").decode("utf-8"))
    except OSError, UnicodeError, WorkAuthorizationError:
        pass
    return None


def _relative_path(value: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 4096
        or "\x00" in value
        or "\\" in value
    ):
        raise WorkValidationError("A relative workspace file path is required.")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or ".." in path.parts
        or not path.parts
        or path.as_posix() != value
    ):
        raise WorkValidationError("A canonical path inside the workspace is required.")
    return value


def _read_workspace_file(root: str | None, relative_path: str) -> bytes:
    """Anchor every component to an open directory; never follow worker symlinks."""
    if root is None:
        raise WorkValidationError("The attempt has no registered workspace.")
    descriptors: list[int] = []
    try:
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        descriptors.append(directory)
        parts = PurePosixPath(relative_path).parts
        for component in parts[:-1]:
            directory = os.open(
                component,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                dir_fd=directory,
            )
            descriptors.append(directory)
        descriptor = os.open(
            parts[-1],
            os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
            dir_fd=directory,
        )
        descriptors.append(descriptor)
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise WorkValidationError("The submitted path must be a regular file.")
        if info.st_size > MAX_ARTIFACT_BYTES:
            raise WorkValidationError(
                "The submitted file exceeds the artifact size limit."
            )
        chunks: list[bytes] = []
        remaining = MAX_ARTIFACT_BYTES + 1
        while remaining:
            chunk = os.read(descriptor, min(remaining, 1024 * 1024))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        content = b"".join(chunks)
        if len(content) > MAX_ARTIFACT_BYTES:
            raise WorkValidationError(
                "The submitted file exceeds the artifact size limit."
            )
        return content
    except OSError as error:
        raise WorkValidationError(
            "The submitted file is unavailable or unsafe."
        ) from error
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


ATTEMPT_SELECT = """
SELECT attempt.*, (SELECT id FROM work_attempt_grants
    WHERE attempt_id = attempt.id AND revoked_at IS NULL) AS grant_id
FROM work_attempts AS attempt JOIN work_items AS item ON item.id = attempt.work_item_id
WHERE item.owner_user_id = :owner
"""

ARTIFACT_SELECT = """
SELECT artifact.id, attempt.attempt_key AS attempt_id, artifact.work_item_id, item.goal_id,
       item.goal_revision, item.operator_id, artifact.grant_id, artifact.relative_path,
       artifact.sha256, artifact.size_bytes, item.base_sha, artifact.created_at
FROM work_artifacts AS artifact JOIN work_items AS item ON item.id = artifact.work_item_id
JOIN work_attempts AS attempt ON attempt.id = artifact.attempt_id
JOIN goals AS goal ON goal.id = item.goal_id
WHERE item.owner_user_id = :owner AND goal.owner_user_id = :owner AND goal.deleted_at IS NULL
"""


@dataclass
class _WorkerOperation:
    db: sqlite3.Connection
    attempt: WorkAttempt
    grant_id: int
    artifact_id: int | None = None
    outcome: Literal["returned", "denied", "failed"] = "returned"
    error: str | None = None
    skill_snapshots: list[int] | None = None


class WorkAPI(WorkspaceDatabase):
    """Owner-scoped work management and credential-scoped worker operations.

    Worker methods require both the session's attempt ID and its exact credential.
    Each call checks live authority inside its transaction, including saved retries.
    Credentials are represented only by their SHA-256 digest in persistent storage.
    """

    storage_error = WorkStorageError

    def __init__(
        self,
        path: Path | str = DATABASE_PATH,
        *,
        launch_configuration: Mapping[str, PreparedLaunch] | None = None,
    ) -> None:
        super().__init__(path)
        self._launch_configuration = deepcopy(dict(launch_configuration or {}))

    @contextmanager
    def _review_transaction(
        self, call: CallReference | None
    ) -> Generator[sqlite3.Connection]:
        """Only recorded reads reserve a writer for their immutable audit reference."""
        if call is not None:
            with self._write() as db:
                yield db
        else:
            with self._connection("ro") as db:
                db.execute("BEGIN")
                yield db

    @staticmethod
    def _review_call(
        db: sqlite3.Connection,
        call: CallReference | None,
        tool: str,
        target: int | str | None,
    ) -> None:
        if call is None:
            return
        context = GoalAPI._open_tool_call(db, call)
        field = {
            "get_goal_work": "target_goal_id",
            "inspect_attempt_execution": "target_attempt_id",
            "read_work_artifact": "target_artifact_id",
            "get_worker_options": None,
            "list_worker_calls": "target_attempt_id",
            "get_goal_graph": "target_goal_id",
        }[tool]
        if (
            context["run_outcome"] != "unfinished"
            or context["tool"] != tool
            or (field is not None and context[field] != target)
        ):
            raise WorkAuthorizationError(
                "The recorded review call does not match this action and target."
            )

    @staticmethod
    def _save_review(
        db: sqlite3.Connection,
        call: CallReference | None,
        goal_id: int | None,
        result: Mapping[str, Any],
    ) -> None:
        if call is None:
            return
        value = json.dumps(work_read_reference(result), sort_keys=True)
        previous = db.execute(
            "SELECT result FROM run_call_work_reads WHERE run_id = ? AND sequence = ?",
            (call["run_id"], call["sequence"]),
        ).fetchone()
        if previous is not None:
            raise WorkConflictError(
                "A recorded read already exposed its result; use a new invocation."
            )
        db.execute(
            "INSERT INTO run_call_work_reads(run_id,sequence,goal_id,result) VALUES (?,?,?,?)",
            (call["run_id"], call["sequence"], goal_id, value),
        )

    def get_goal_work(
        self, goal_id: int, *, call: CallReference | None = None
    ) -> GoalWork:
        """Discover immutable briefs and exact attempt/artifact identities, without scheduler I/O."""
        with self._review_transaction(call) as db:
            self._review_call(db, call, "get_goal_work", goal_id)
            result = self._goal_work(db, goal_id)
            self._save_review(db, call, goal_id, result)
            return result

    def get_goal_graph(
        self, goal_id: int, *, call: CallReference | None = None
    ) -> GoalGraph:
        """Read a goal, its descendants to depth 3 and every linked record in one snapshot.

        Lives here because it needs both work and goal readers; WorkAPI already
        depends on GoalAPI. The audit reference is saved when the call finishes.
        """
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._review_call(db, call, "get_goal_graph", goal_id)
            return goal_graph(
                db,
                goal_id,
                goal_work=lambda child: self._goal_work(
                    db, child, include_unprepared_launches=True
                ),
                worker_calls=lambda attempt: self._worker_call_summaries(db, attempt),
                exclude_call=call,
            )

    def _goal_work(
        self,
        db: sqlite3.Connection,
        goal_id: int,
        *,
        include_unprepared_launches: bool = False,
    ) -> GoalWork:
        self._owner_goal(db, goal_id)
        revision = db.execute(
            "SELECT max(revision) FROM goal_revisions WHERE goal_id = ?", (goal_id,)
        ).fetchone()[0]
        items = []
        for row in db.execute(
            "SELECT id FROM work_items WHERE goal_id = ? AND owner_user_id = ? ORDER BY id",
            (goal_id, ADMIN_USER_ID),
        ):
            item = self._item(db, row["id"])
            attempts = []
            for attempt in db.execute(
                "SELECT attempt_key FROM work_attempts WHERE work_item_id = ? ORDER BY created_at,id",
                (item["id"],),
            ):
                record = self._attempt(db, attempt["attempt_key"])
                row_id = self._attempt_row_id(db, record["id"])
                preparation = self._preparation(db, row_id)
                launch = (
                    self._launch_record(db, record["id"])
                    if preparation is not None or include_unprepared_launches
                    else None
                )
                attempts.append(
                    WorkReviewAttempt(
                        id=record["id"],
                        work_item_id=item["id"],
                        created_at=record["created_at"],
                        artifact=self._artifact(db, record["artifact_id"])
                        if record["artifact_id"] is not None
                        else None,
                        **(
                            {
                                "preparation": self._preparation_result(
                                    preparation, record
                                )
                            }
                            if preparation is not None
                            else {}
                        ),
                        **({"launch": launch} if launch is not None else {}),
                    )
                )
            items.append(
                WorkReviewItem(
                    id=item["id"],
                    goal_id=item["goal_id"],
                    goal_revision=item["goal_revision"],
                    operator_id=item["operator_id"],
                    brief=item["brief"],
                    skills=item["skills"],
                    created_at=item["created_at"],
                    source_path=item["source_path"],
                    base_sha=item["base_sha"],
                    attempts=attempts,
                )
            )
            if "committing_call" in item:
                items[-1]["committing_call"] = item["committing_call"]
                items[-1]["delegation_grant_id"] = item["delegation_grant_id"]
        return GoalWork(goal_id=goal_id, current_revision=revision, items=items)

    def read_work_artifact(
        self, artifact_id: int, *, call: CallReference | None = None
    ) -> WorkArtifactContent:
        """Read immutable saved UTF-8 content; never reopen worker scratch or silently truncate."""
        with self._review_transaction(call) as db:
            self._review_call(db, call, "read_work_artifact", artifact_id)
            artifact = self._artifact(db, artifact_id)
            text = None
            status = "too_large"
            if artifact["size_bytes"] <= MAX_INLINE_ARTIFACT_BYTES:
                content = bytes(
                    db.execute(
                        "SELECT content FROM work_artifacts WHERE id = ?",
                        (artifact_id,),
                    ).fetchone()[0]
                )
                try:
                    text = content.decode("utf-8")
                except UnicodeDecodeError:
                    status = "not_utf8"
                else:
                    status = "available"
            result = WorkArtifactContent(
                artifact=artifact,
                content_status=status,
                encoding="utf-8" if text is not None else None,
                text=text,
                bytes_returned=artifact["size_bytes"] if text is not None else 0,
            )
            self._save_review(db, call, artifact["goal_id"], result)
            return result

    def review_attempt_execution(
        self, attempt_id: str, *, call: CallReference | None = None
    ) -> WorkExecutionReview:
        """Observe the exact owner-visible attempt; audit the observation separately from launch."""
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._review_call(db, call, "inspect_attempt_execution", attempt_id)
            attempt = self._attempt(db, attempt_id)
            item = self._item(db, attempt["work_item_id"])
        launch = self.get_attempt_launch(attempt_id)
        inspection = self.inspect_attempt_execution(attempt_id)
        result = WorkExecutionReview(
            attempt_id=attempt_id,
            observed_at=utc_timestamp(),
            launch=launch,
            inspection=inspection,
        )
        with self._review_transaction(call) as db:
            self._review_call(db, call, "inspect_attempt_execution", attempt_id)
            self._item(db, item["id"])
            self._save_review(db, call, item["goal_id"], result)
        return result

    def grant_launch(self, attempt_id: str, operator_id: int) -> LaunchGrant:
        with self._write() as db:
            attempt = self._attempt(db, attempt_id)
            item = self._item(db, attempt["work_item_id"])
            self._valid_binding(db, item)
            self._validate_work_target(
                db,
                item["goal_id"],
                item["goal_revision"],
                _positive(operator_id, "Operator ID"),
            )
            identifier = db.execute(
                "INSERT INTO attempt_launch_grants(attempt_id,operator_id,granted_at) VALUES (?,?,?) RETURNING id",
                (self._attempt_row_id(db, attempt_id), operator_id, utc_timestamp()),
            ).fetchone()[0]
            return cast(
                LaunchGrant, dict(active_launch_grant(db, identifier, ADMIN_USER_ID))
            )

    def get_launch_grant(self, grant_id: int) -> LaunchGrant:
        with self._connection("ro") as db:
            grant = active_launch_grant(
                db, _positive(grant_id, "Launch grant ID"), ADMIN_USER_ID
            )
            if grant is None:
                raise WorkAuthorizationError(
                    "The launch grant is inactive or unavailable."
                )
            return cast(LaunchGrant, dict(grant))

    def withdraw_launch_grant(self, grant_id: int) -> LaunchGrant:
        with self._write() as db:
            grant = active_launch_grant(
                db, _positive(grant_id, "Launch grant ID"), ADMIN_USER_ID
            )
            if grant is None:
                raise WorkAuthorizationError(
                    "The launch grant is inactive or unavailable."
                )
            withdrawn = utc_timestamp()
            db.execute(
                "UPDATE attempt_launch_grants SET withdrawn_at = ? WHERE id = ?",
                (withdrawn, grant_id),
            )
            return cast(LaunchGrant, dict(grant) | {"withdrawn_at": withdrawn})

    def _launch_record(
        self, db: sqlite3.Connection, attempt_id: str
    ) -> AttemptLaunch | None:
        row = db.execute(
            """SELECT launch.*, coalesce(run.standing_operator_id, grant.operator_id) AS operator_id FROM attempt_launches AS launch
               JOIN operator_runs AS run ON run.id = launch.run_id
               LEFT JOIN attempt_launch_grants AS grant ON grant.id = launch.grant_id
               WHERE launch.attempt_id = ?""",
            (self._attempt_row_id(db, attempt_id),),
        ).fetchone()
        if row is None:
            return None
        binding = self._execution_binding(db, attempt_id)
        assert (
            binding is not None
        )  # Admission references an immutable execution binding.
        return AttemptLaunch(
            attempt_id=attempt_id,
            nomad_address=binding["nomad_address"],
            job_id=binding["job_id"],
            grant_id=row["grant_id"],
            operator_id=row["operator_id"],
            originating_call=CallReference(
                run_id=row["run_id"], sequence=row["sequence"]
            ),
            admitted_at=row["admitted_at"],
            outcome=row["outcome"],
            finalized_at=row["finalized_at"],
        )

    def get_attempt_launch(self, attempt_id: str) -> AttemptLaunch | None:
        """Read the original launch outcome independently of current scheduler state."""
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._attempt(db, attempt_id)
            return self._launch_record(db, attempt_id)

    @staticmethod
    def _preparation(db: sqlite3.Connection, row_id: int) -> sqlite3.Row | None:
        return db.execute(
            "SELECT * FROM attempt_preparations WHERE attempt_id = ?", (row_id,)
        ).fetchone()

    @staticmethod
    def _preparation_result(
        row: sqlite3.Row, attempt: WorkAttempt
    ) -> AttemptPreparation:
        selection = json.loads(row["prepared"])["selection"]
        return AttemptPreparation(
            attempt_id=attempt["id"],
            work_item_id=attempt["work_item_id"],
            operator_id=row["operator_id"],
            worker=selection["worker"],
            model=selection["model"],
            effort=selection["effort"],
            originating_call=CallReference(
                run_id=row["run_id"], sequence=row["sequence"]
            ),
            ready_at=row["ready_at"],
            ready_call=CallReference(
                run_id=row["ready_run_id"], sequence=row["ready_sequence"]
            )
            if row["ready_at"] is not None
            else None,
        )

    def get_worker_options(
        self, *, call: CallReference | None = None
    ) -> WorkerOptionsResult:
        """Read the selected workspace's observed catalog; record no execution resources."""
        from ..worker_runtime import WorkerRuntime

        with self._review_transaction(call) as db:
            self._review_call(db, call, "get_worker_options", None)
            try:
                runtime = WorkerRuntime.read(self._path.parent / "worker-runtime.json")
                options = WorkerOptions.read(
                    self._path.parent / "worker-options.json",
                    runtime.worker,
                    runtime.image,
                )
            except LaunchPreparationError:
                result = WorkerOptionsResult(
                    status="unavailable",
                    options=None,
                    message="Worker options are unavailable or invalid for this workspace. Check .harness/worker-options.json or rerun make setup.",
                )
            else:
                result = WorkerOptionsResult(
                    status="available", options=options, message=None
                )
            self._save_review(db, call, None, result)
        return result

    def configured_worker(self) -> Literal["codex", "kiro"] | None:
        """Expose just the configured worker kind for operator tool discovery."""
        from ..worker_runtime import WorkerRuntime

        try:
            worker = WorkerRuntime.read(
                self._path.parent / "worker-runtime.json"
            ).worker
        except LaunchPreparationError:
            return None
        return worker if worker in ("codex", "kiro") else None

    def _preparation_authority(
        self, db: sqlite3.Connection, call: CallReference, work_item_id: int
    ) -> int:
        context = GoalAPI._open_tool_call(db, call)
        operator_id = context["standing_operator_id"]
        if (
            context["tool"] != "prepare_attempt"
            or context["target_work_item_id"] != work_item_id
            or context["run_outcome"] != "unfinished"
            or not active_registration(db, operator_id, ADMIN_USER_ID)
        ):
            raise WorkAuthorizationError(
                "Preparation requires an active named registration and matching call."
            )
        item = self._item(db, work_item_id)
        self._valid_binding(db, item)
        if item["source_path"] is not None:
            raise WorkValidationError(
                "Repository workspace input is unsupported for operator preparation."
            )
        return cast(int, operator_id)

    def prepare_attempt(
        self,
        work_item_id: int,
        worker: str | None = None,
        model: str | None = None,
        effort: str | None = None,
        retry_key: str = "",
        *,
        call: CallReference,
    ) -> AttemptPreparation:
        """Reserve, provision and publish one ready attempt under standing authority."""
        from ..worker_runtime import WorkerRuntime

        if type(work_item_id) is not int or not 0 < work_item_id < 2**63:
            raise WorkValidationError("A positive work item ID is required.")
        if (
            not isinstance(retry_key, str)
            or not retry_key.strip()
            or len(retry_key) > 256
        ):
            raise WorkValidationError(
                "A nonempty preparation retry key of at most 256 characters is required."
            )
        if (model is None) != (effort is None):
            raise WorkValidationError(
                "Supply model and effort together, or omit both to use workspace defaults."
            )
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._preparation_authority(db, call, work_item_id)
        runtime = WorkerRuntime.read(self._path.parent / "worker-runtime.json")
        configuration = json.dumps(asdict(runtime), sort_keys=True)
        with self._write() as db:
            operator_id = self._preparation_authority(db, call, work_item_id)
            row = db.execute(
                """SELECT prep.*, attempt.attempt_key, attempt.work_item_id
                   FROM attempt_preparations AS prep JOIN work_attempts AS attempt
                     ON attempt.id = prep.attempt_id
                   WHERE prep.operator_id = ? AND prep.retry_key = ?""",
                (operator_id, retry_key),
            ).fetchone()
            if row is None:
                options = WorkerOptions.read(
                    self._path.parent / "worker-options.json",
                    runtime.worker,
                    runtime.image,
                )
                selection = options.select(worker, model, effort)
                planned = runtime.plan(f"harness-{uuid4().hex}", **selection)
                if db.execute(
                    "SELECT 1 FROM attempt_preparations WHERE run_id = ? AND sequence = ?",
                    (call["run_id"], call["sequence"]),
                ).fetchone():
                    raise WorkConflictError(
                        "This call already reserved a different attempt."
                    )
                attempt_id = planned.selection["attempt_id"]
                for existing in db.execute(
                    "SELECT scratch_path FROM work_attempts WHERE scratch_path IS NOT NULL"
                ):
                    scratch = Path(planned.workspace_path)
                    other = Path(existing["scratch_path"])
                    if scratch.is_relative_to(other) or other.is_relative_to(scratch):
                        raise WorkConflictError("Attempt scratch paths cannot overlap.")
                row_id = db.execute(
                    """INSERT INTO work_attempts(attempt_key,work_item_id,created_at,scratch_path)
                       VALUES (?,?,?,?) RETURNING id""",
                    (attempt_id, work_item_id, utc_timestamp(), planned.workspace_path),
                ).fetchone()[0]
                db.execute(
                    """INSERT INTO attempt_preparations
                       (attempt_id,operator_id,retry_key,configuration,prepared,run_id,sequence)
                       VALUES (?,?,?,?,?,?,?)""",
                    (
                        row_id,
                        operator_id,
                        retry_key,
                        configuration,
                        json.dumps(asdict(planned)),
                        call["run_id"],
                        call["sequence"],
                    ),
                )
                db.execute(
                    """INSERT INTO work_attempt_executions(attempt_id,nomad_address,job_key,bound_at)
                       VALUES (?,?,?,?)""",
                    (
                        row_id,
                        runtime.nomad_address,
                        planned.runtime["job_id"],
                        utc_timestamp(),
                    ),
                )
                preparation = planned
            else:
                row_id, attempt_id = row["attempt_id"], row["attempt_key"]
                preparation = PreparedLaunch(**json.loads(row["prepared"]))
                if row["configuration"] != configuration:
                    raise WorkConflictError(
                        "Configured runtime or Nomad destination differs from the reserved preparation."
                    )
                if row["work_item_id"] != work_item_id or any(
                    value is not None and preparation.selection[key] != value
                    for key, value in (
                        ("worker", worker),
                        ("model", model),
                        ("effort", effort),
                    )
                ):
                    raise WorkConflictError(
                        "Retry key already belongs to a different preparation request."
                    )
            db.execute(
                """INSERT INTO run_call_preparations(run_id,sequence,attempt_id)
                   VALUES (?,?,?) ON CONFLICT DO NOTHING""",
                (call["run_id"], call["sequence"], row_id),
            )
            if (
                db.execute(
                    "SELECT attempt_id FROM run_call_preparations WHERE run_id = ? AND sequence = ?",
                    (call["run_id"], call["sequence"]),
                ).fetchone()[0]
                != row_id
            ):
                raise WorkConflictError(
                    "This call already links a different preparation."
                )

        provision_lock = (
            runtime.lock(preparation)
            if row is None or row["ready_at"] is None
            else nullcontext()
        )
        with provision_lock:
            with self._connection("ro") as db:
                db.execute("BEGIN")
                self._preparation_authority(db, call, work_item_id)
                row = self._preparation(db, row_id)
                attempt = self._attempt(db, attempt_id)
                if attempt["scratch_cleaned_at"] is not None:
                    raise WorkConflictError("A cleaned attempt cannot be prepared.")
                binding = self._execution_binding(db, attempt_id)
            if row["ready_at"] is not None:
                digest = _staged_credential_digest(preparation.runtime_path)
                with self._write() as db:
                    self._preparation_authority(db, call, work_item_id)
                    self._require_credential_grant(db, row_id, digest)
                    return self._preparation_result(row, attempt)

            credential = runtime.provision(preparation)
            preparation.effective(attempt, binding)
            with self._write() as db:
                self._preparation_authority(db, call, work_item_id)
                attempt = self._attempt(db, attempt_id)
                if attempt["scratch_cleaned_at"] is not None:
                    raise WorkConflictError("A cleaned attempt cannot be prepared.")
                self._grant_credential(
                    db, attempt_id, row_id, _credential_hash(credential)
                )
                row = db.execute(
                    """UPDATE attempt_preparations SET ready_at = ?, ready_run_id = ?, ready_sequence = ?
                       WHERE attempt_id = ? RETURNING *""",
                    (utc_timestamp(), call["run_id"], call["sequence"], row_id),
                ).fetchone()
                return self._preparation_result(row, attempt)

    @staticmethod
    def _launch_authority(
        db: sqlite3.Connection, call: CallReference, attempt_id: str
    ) -> int | None:
        context = GoalAPI._open_tool_call(db, call)
        standing = active_registration(
            db, context["standing_operator_id"], ADMIN_USER_ID
        )
        grant = active_launch_grant(db, context["launch_grant_id"], ADMIN_USER_ID)
        if (
            context["tool"] != "launch_attempt"
            or context["target_attempt_id"] != attempt_id
            or context["run_outcome"] != "unfinished"
            or (not standing and (grant is None or grant["attempt_id"] != attempt_id))
        ):
            raise WorkAuthorizationError(
                "This recorded call requires active registration or the exact active attempt launch grant."
            )
        return grant["id"] if grant is not None else None

    def launch_attempt(self, attempt_id: str, *, call: CallReference) -> LaunchResult:
        """Admit at most one dispatch; authorized replay is strictly read-only at Nomad.

        The admission transaction ends before network I/O. An interrupted process
        leaves unknown admission permanently closed to further dispatch.
        """
        from ..nomad import (
            NomadBackend,
            NomadRegistrationRejected,
            StartOutcomeUnknown,
            WorkloadConflictError,
        )
        from ..nomad_worker import NomadWorkerAttempt, NomadWorkerRuntimeBinding

        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._launch_authority(db, call, attempt_id)
            attempt = self._attempt(db, attempt_id)
            self._valid_binding(db, self._item(db, attempt["work_item_id"]))
            row_id = self._attempt_row_id(db, attempt_id)
            managed = self._preparation(db, row_id)
            binding = self._execution_binding(db, attempt_id)
            admitted = db.execute(
                "SELECT 1 FROM attempt_launches WHERE attempt_id = ?", (row_id,)
            ).fetchone()
        preparation = self._launch_configuration.get(attempt_id)
        if managed is not None:
            if managed["ready_at"] is None:
                raise LaunchPreparationError(
                    "This attempt has not finished preparation."
                )
            from ..worker_runtime import WorkerRuntime

            runtime = WorkerRuntime.read(self._path.parent / "worker-runtime.json")
            if json.loads(managed["configuration"]) != asdict(runtime):
                raise WorkConflictError(
                    "Configured runtime or Nomad destination differs from the saved preparation."
                )
            preparation = PreparedLaunch(**json.loads(managed["prepared"]))
        if binding is None or not isinstance(preparation, PreparedLaunch):
            raise LaunchPreparationError(
                "Save an execution binding and configure complete prepared inputs for this attempt."
            )
        effective = preparation.effective(attempt, binding)
        frozen = json.loads(effective)
        digest = (
            _staged_credential_digest(frozen["runtime_path"])
            if admitted is None
            else None
        )
        with self._write() as db:
            grant_id = self._launch_authority(db, call, attempt_id)
            current = self._attempt(db, attempt_id)
            self._valid_binding(db, self._item(db, current["work_item_id"]))
            if (
                current["scratch_cleaned_at"] is not None
                or current["scratch_path"] != attempt["scratch_path"]
            ):
                raise LaunchPreparationError(
                    "The prepared scratch directory is unavailable."
                )
            previous = db.execute(
                "SELECT * FROM attempt_launches WHERE attempt_id = ?", (row_id,)
            ).fetchone()
            if previous is not None and previous["prepared"] != effective:
                raise WorkConflictError(
                    "Prepared inputs conflict with the admitted launch; restore the original configuration."
                )
            dispatch = previous is None
            if dispatch:
                self._require_credential_grant(db, row_id, digest)
                db.execute(
                    "INSERT INTO attempt_launches(attempt_id,grant_id,run_id,sequence,prepared,admitted_at) VALUES (?,?,?,?,?,?)",
                    (
                        row_id,
                        grant_id,
                        call["run_id"],
                        call["sequence"],
                        effective,
                        utc_timestamp(),
                    ),
                )
            linked = db.execute(
                "SELECT * FROM run_call_launches WHERE run_id = ? AND sequence = ?",
                (call["run_id"], call["sequence"]),
            ).fetchone()
            if linked is not None:
                if linked["attempt_id"] != row_id:
                    raise WorkConflictError("Call already links a different attempt.")
                if linked["result"] is not None:
                    return cast(LaunchResult, json.loads(linked["result"]))
                if previous is not None and (
                    previous["run_id"],
                    previous["sequence"],
                ) == (call["run_id"], call["sequence"]):
                    raise WorkConflictError(
                        "This call already admitted dispatch; use a new recorded invocation for read-only recovery."
                    )
            else:
                db.execute(
                    "INSERT INTO run_call_launches(run_id,sequence,attempt_id,grant_id) VALUES (?,?,?,?)",
                    (call["run_id"], call["sequence"], row_id, grant_id),
                )
        # SQLite and Nomad cannot commit atomically. Only this admission's winner
        # may enter the create-capable backend, even after a crash or collection.
        # Use the committed snapshot, never mutable caller-owned dictionaries.
        selection = NomadWorkerAttempt(**frozen["selection"])
        runtime = NomadWorkerRuntimeBinding(**frozen["runtime"])
        backend = NomadBackend(binding["nomad_address"])
        inspection = None
        recovered = False
        if dispatch:
            outcome = "unknown"
            try:
                backend.start_worker(selection, runtime)
            except NomadRegistrationRejected:
                outcome = "rejected"
            except WorkloadConflictError as error:
                # Admission stays closed. Give callers the conflict instead of
                # disguising a known mismatch as submission uncertainty.
                raise LaunchConflictError(str(error)) from error
            except StartOutcomeUnknown:
                # The backend alone classifies transport/submission uncertainty.
                pass
            else:
                outcome = "confirmed"
            with self._write() as db:
                db.execute(
                    "UPDATE attempt_launches SET outcome = ?, finalized_at = ? WHERE attempt_id = ? AND finalized_at IS NULL",
                    (outcome, utc_timestamp(), row_id),
                )
        else:
            # One inspection checks admitted inputs on both the job and the
            # allocation's embedded job; no create-capable backend is called.
            observed = self.inspect_attempt_execution(attempt_id)
            recovered = observed["availability"] == "observed"
            inspection = dict(observed)
            if observed["status"] is not None:
                inspection["status"] = asdict(observed["status"])
        with self._write() as db:
            launch = self._launch_record(db, attempt_id)
            assert launch is not None
            result = LaunchResult(
                launch=launch,
                inspection=inspection,
                recovered=recovered,
            )
            # A concurrently repeated invocation cannot replace its saved result.
            db.execute(
                "UPDATE run_call_launches SET result = ? WHERE run_id = ? AND sequence = ? AND result IS NULL",
                (json.dumps(result), call["run_id"], call["sequence"]),
            )
            saved = db.execute(
                "SELECT result FROM run_call_launches WHERE run_id = ? AND sequence = ?",
                (call["run_id"], call["sequence"]),
            ).fetchone()[0]
            return cast(LaunchResult, json.loads(saved))

    @property
    def database_path(self) -> Path:
        """The selected workspace database, shared by its trusted adapters."""
        return self._path

    def _item(self, db: sqlite3.Connection, work_item_id: int) -> WorkItem:
        row = db.execute(
            """SELECT item.* FROM work_items AS item JOIN goals AS goal ON goal.id = item.goal_id
               WHERE item.id = ? AND item.owner_user_id = ? AND goal.owner_user_id = ?
                 AND (goal.deleted_at IS NULL OR EXISTS (
                     SELECT 1 FROM work_delegations WHERE work_item_id = item.id))""",
            (_positive(work_item_id, "Work item ID"), ADMIN_USER_ID, ADMIN_USER_ID),
        ).fetchone()
        if row is None:
            raise WorkNotFoundError("Work item was not found.")
        item = dict(row)
        item["skills"] = [
            SkillReference(id=skill["skill_key"], revision=skill["revision"])
            for skill in db.execute(
                """SELECT snapshot.skill_key, snapshot.revision FROM work_item_skills AS assigned
                   JOIN skill_revisions AS snapshot ON snapshot.id = assigned.snapshot_id
                   WHERE assigned.work_item_id = ? ORDER BY assigned.position""",
                (work_item_id,),
            )
        ]
        delegation = db.execute(
            """SELECT delegation.grant_id, call.run_id, call.sequence
               FROM work_delegations AS delegation JOIN run_call_work_items AS call
                 ON call.work_item_id = delegation.work_item_id AND call.kind = 'committed'
               WHERE delegation.work_item_id = ?""",
            (work_item_id,),
        ).fetchone()
        if delegation is not None:
            item["delegation_grant_id"] = delegation["grant_id"]
            item["committing_call"] = CallReference(
                run_id=delegation["run_id"], sequence=delegation["sequence"]
            )
        return cast(WorkItem, item)

    def _attempt(self, db: sqlite3.Connection, attempt_id: str) -> WorkAttempt:
        row = db.execute(
            ATTEMPT_SELECT + " AND attempt.attempt_key = :id",
            {"owner": ADMIN_USER_ID, "id": validate_attempt_id(attempt_id)},
        ).fetchone()
        if row is None:
            raise WorkNotFoundError("Work attempt was not found.")
        self._item(db, row["work_item_id"])
        result = dict(row)
        result["id"] = result.pop("attempt_key")
        result["container_id"] = result.pop("container_key")
        return cast(WorkAttempt, result)

    @staticmethod
    def _attempt_row_id(db: sqlite3.Connection, attempt_id: str) -> int:
        row = db.execute(
            "SELECT id FROM work_attempts WHERE attempt_key = ?", (attempt_id,)
        ).fetchone()
        if row is None:
            raise WorkNotFoundError("Work attempt was not found.")
        return row["id"]

    def _valid_binding(self, db: sqlite3.Connection, item: WorkItem) -> None:
        row = db.execute(
            """SELECT goal.owner_user_id, goal.deleted_at, goal.status,
                      (SELECT max(revision) FROM goal_revisions WHERE goal_id = goal.id) AS revision,
                      operator.deleted_at AS operator_deleted,
                      operator.owner_user_id AS operator_owner
               FROM goals AS goal JOIN operators AS operator ON operator.id = ?
               WHERE goal.id = ?""",
            (item["operator_id"], item["goal_id"]),
        ).fetchone()
        if (
            row is None
            or row["deleted_at"] is not None
            or row["operator_deleted"] is not None
            or row["owner_user_id"] != ADMIN_USER_ID
            or row["operator_owner"] != ADMIN_USER_ID
        ):
            raise WorkAuthorizationError(
                "The assigned operator or goal is no longer authorized."
            )
        if row["revision"] != item["goal_revision"]:
            raise WorkAuthorizationError(
                "The assignment is bound to a stale goal revision."
            )
        if row["status"] not in ("draft", "active", "paused"):
            raise WorkAuthorizationError(
                "The assigned goal is no longer open for work."
            )

    def create_work_item(
        self,
        goal_id: int,
        expected_revision: int,
        operator_id: int,
        brief: str,
        *,
        skills: Sequence[SkillReference] = (),
        source_path: Path | str | None = None,
        base_sha: str | None = None,
    ) -> WorkItem:
        with self._write() as db:
            return self._create_work_item(
                db,
                goal_id,
                expected_revision,
                operator_id,
                brief,
                skills=skills,
                source_path=source_path,
                base_sha=base_sha,
            )

    @staticmethod
    def _validate_work_target(
        db: sqlite3.Connection, goal_id: int, expected_revision: int, operator_id: int
    ) -> None:
        goal = db.execute(
            """SELECT goal.status, max(revision.revision) AS revision
               FROM goals AS goal JOIN goal_revisions AS revision ON revision.goal_id = goal.id
               WHERE goal.id = ? AND goal.owner_user_id = ? AND goal.deleted_at IS NULL
               GROUP BY goal.id""",
            (goal_id, ADMIN_USER_ID),
        ).fetchone()
        if goal is None:
            raise WorkNotFoundError("Goal was not found.")
        if goal["revision"] != expected_revision:
            raise WorkConflictError("The work item requires the current goal revision.")
        if goal["status"] not in ("draft", "active", "paused"):
            raise WorkConflictError("The goal must be open for work.")
        operator = db.execute(
            "SELECT 1 FROM operators WHERE id = ? AND owner_user_id = ? AND deleted_at IS NULL",
            (operator_id, ADMIN_USER_ID),
        ).fetchone()
        if operator is None:
            raise WorkValidationError(
                "A registered operator owned by this workspace is required."
            )

    def _create_work_item(
        self,
        db: sqlite3.Connection,
        goal_id: int,
        expected_revision: int,
        operator_id: int,
        brief: str,
        *,
        skills: Sequence[SkillReference] = (),
        source_path: Path | str | None = None,
        base_sha: str | None = None,
    ) -> WorkItem:
        goal_id = _positive(goal_id, "Goal ID")
        expected_revision = _positive(expected_revision, "Goal revision")
        operator_id = _positive(operator_id, "Operator ID")
        brief = _text(brief, "Work brief")
        source = _workspace_input(source_path, base_sha)
        source_path, base_sha = source["source_path"], source["base_sha"]
        if isinstance(skills, (str, bytes)) or not isinstance(skills, Sequence):
            raise WorkValidationError(
                "Assigned skills must be exact revision references."
            )
        self._validate_work_target(db, goal_id, expected_revision, operator_id)
        snapshots = []
        for reference in skills:
            if (
                not isinstance(reference, dict)
                or set(reference) != {"id", "revision"}
                or not is_skill_id(reference.get("id"))
            ):
                raise WorkValidationError(
                    "Assigned skills require an ID and exact revision."
                )
            _positive(reference["revision"], "Skill revision")
            snapshot = db.execute(
                "SELECT id FROM skill_revisions WHERE owner_user_id = ? AND skill_key = ? AND revision = ?",
                (ADMIN_USER_ID, reference["id"], reference["revision"]),
            ).fetchone()
            if snapshot is None or snapshot["id"] in snapshots:
                raise WorkValidationError(
                    "Assigned skill revisions must exist and be unique."
                )
            snapshots.append(snapshot["id"])
        row = db.execute(
            """INSERT INTO work_items
               (owner_user_id,goal_id,goal_revision,operator_id,brief,source_path,base_sha,created_at)
               VALUES (?,?,?,?,?,?,?,?) RETURNING id""",
            (
                ADMIN_USER_ID,
                goal_id,
                expected_revision,
                operator_id,
                brief,
                source_path,
                base_sha,
                utc_timestamp(),
            ),
        ).fetchone()
        db.executemany(
            "INSERT INTO work_item_skills(work_item_id,position,snapshot_id) VALUES (?,?,?)",
            [
                (row["id"], position, snapshot)
                for position, snapshot in enumerate(snapshots)
            ],
        )
        return self._item(db, row["id"])

    def get_work_item(self, work_item_id: int) -> WorkItem:
        with self._connection("ro") as db:
            db.execute("BEGIN")
            return self._item(db, work_item_id)

    def grant_delegation(self, goal_id: int, operator_id: int) -> WorkDelegationGrant:
        """Trusted owner grants delegation of work for this exact goal."""
        goal_id = _positive(goal_id, "Goal ID")
        operator_id = _positive(operator_id, "Operator ID")
        with self._write() as db:
            self._owner_goal(db, goal_id)
            if (
                db.execute(
                    "SELECT 1 FROM operators WHERE id = ? AND owner_user_id = ? AND deleted_at IS NULL",
                    (operator_id, ADMIN_USER_ID),
                ).fetchone()
                is None
            ):
                raise WorkValidationError(
                    "A registered workspace operator is required."
                )
            row = db.execute(
                """INSERT INTO work_delegation_grants(goal_id,operator_id,granted_at)
                   VALUES (?,?,?) RETURNING *""",
                (goal_id, operator_id, utc_timestamp()),
            ).fetchone()
            return cast(WorkDelegationGrant, dict(row))

    @staticmethod
    def _delegation_grant(db: sqlite3.Connection, grant_id: int) -> WorkDelegationGrant:
        grant = active_delegation_grant(
            db, _positive(grant_id, "Delegation grant ID"), ADMIN_USER_ID
        )
        if grant is None:
            raise WorkAuthorizationError(
                "The delegation grant is inactive or unavailable."
            )
        return grant

    def get_delegation_grant(self, grant_id: int) -> WorkDelegationGrant:
        """Resolve the exact active grant for a trusted session binding."""
        with self._connection("ro") as db:
            return self._delegation_grant(db, grant_id)

    def withdraw_delegation(self, grant_id: int) -> WorkDelegationGrant:
        """Trusted owner withdraws authority, retaining historical grant identity."""
        with self._write() as db:
            self._delegation_grant(db, grant_id)
            row = db.execute(
                "UPDATE work_delegation_grants SET withdrawn_at = ? WHERE id = ? RETURNING *",
                (utc_timestamp(), grant_id),
            ).fetchone()
            return cast(WorkDelegationGrant, dict(row))

    def delegate_work(
        self,
        goal_id: int,
        expected_revision: int,
        brief: str,
        workspace_input: WorkspaceInput,
        retry_key: str,
        *,
        call: CallReference,
    ) -> WorkItem:
        """Save one assignment under the recorded call's exact live authority.

        Repository input is a request, never an authorization to access that path.
        Every replay rechecks the current revision and requires a new call.
        """
        goal_id = _positive(goal_id, "Goal ID")
        expected_revision = _positive(expected_revision, "Goal revision")
        brief = _text(brief, "Work brief")
        retry_key = _text(retry_key, "Retry key")
        if not isinstance(workspace_input, dict) or set(workspace_input) != {
            "source_path",
            "base_sha",
        }:
            raise WorkValidationError(
                "Workspace input requires source_path and base_sha."
            )
        source_path, base_sha = (
            workspace_input["source_path"],
            workspace_input["base_sha"],
        )
        if source_path is not None and (
            not isinstance(source_path, str)
            or "\x00" in source_path
            or not os.path.isabs(source_path)
        ):
            raise WorkValidationError("Requested source path must be absolute.")
        # Lexical normalization only; accepting an input grants no repository access.
        source = _workspace_input(source_path, base_sha)
        source_path, base_sha = source["source_path"], source["base_sha"]
        if not isinstance(call, dict) or set(call) != {"run_id", "sequence"}:
            raise WorkAuthorizationError("A recorded delegation call is required.")
        _positive(call["run_id"], "Run ID")
        _positive(call["sequence"], "Call sequence")
        fingerprint = sha256(
            json.dumps(
                [goal_id, expected_revision, brief, source_path, base_sha],
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self._write() as db:
            attempt = db.execute(
                """SELECT call.*, run.delegation_grant_id, run.standing_operator_id, run.outcome AS run_outcome
                   FROM run_calls AS call JOIN operator_runs AS run ON run.id = call.run_id
                   WHERE call.run_id = ? AND call.sequence = ? AND run.owner_user_id = ?""",
                (call["run_id"], call["sequence"], ADMIN_USER_ID),
            ).fetchone()
            if (
                attempt is None
                or attempt["outcome"] != "unfinished"
                or attempt["run_outcome"] != "unfinished"
                or attempt["tool"] != "delegate_work"
                or attempt["target_goal_id"] != goal_id
                or attempt["target_revision"] != expected_revision
                or attempt["target_run_id"] is not None
            ):
                raise WorkAuthorizationError(
                    "The recorded call does not authorize this delegation."
                )
            grant_id = attempt["delegation_grant_id"]
            standing_operator_id = attempt["standing_operator_id"]
            if standing_operator_id is not None:
                if not active_registration(db, standing_operator_id, ADMIN_USER_ID):
                    raise WorkAuthorizationError(
                        "The operator registration is inactive."
                    )
                operator_id = standing_operator_id
            elif grant_id is not None:
                grant = self._delegation_grant(db, grant_id)
                if grant["goal_id"] != goal_id:
                    raise WorkAuthorizationError(
                        "The delegation grant does not cover this goal."
                    )
                operator_id = grant["operator_id"]
            else:
                raise WorkAuthorizationError("Delegation authority is required.")
            if (
                db.execute(
                    "SELECT 1 FROM run_call_work_items WHERE run_id = ? AND sequence = ?",
                    (call["run_id"], call["sequence"]),
                ).fetchone()
                is not None
            ):
                raise WorkConflictError(
                    "This call already saved a work result. Use a new call to retry."
                )
            prior = db.execute(
                """SELECT work_item_id, fingerprint FROM work_delegations
                   WHERE grant_id IS ? AND operator_id IS ? AND retry_key = ?""",
                (grant_id, standing_operator_id, retry_key),
            ).fetchone()
            if prior is not None:
                self._validate_work_target(db, goal_id, expected_revision, operator_id)
                if prior["fingerprint"] != fingerprint:
                    raise WorkConflictError(
                        "This retry key identifies different work inputs."
                    )
                item_id, kind = prior["work_item_id"], "retrieved"
            else:
                item = self._create_work_item(
                    db,
                    goal_id,
                    expected_revision,
                    operator_id,
                    brief,
                    source_path=source_path,
                    base_sha=base_sha,
                )
                item_id, kind = item["id"], "committed"
                db.execute(
                    "INSERT INTO work_delegations(work_item_id,grant_id,operator_id,retry_key,fingerprint) VALUES (?,?,?,?,?)",
                    (item_id, grant_id, standing_operator_id, retry_key, fingerprint),
                )
            db.execute(
                "INSERT INTO run_call_work_items(run_id,sequence,work_item_id,kind) VALUES (?,?,?,?)",
                (call["run_id"], call["sequence"], item_id, kind),
            )
            return self._item(db, item_id)

    def list_work_items(self, goal_id: int) -> list[WorkItem]:
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._owner_goal(db, goal_id)
            return [
                self._item(db, row["id"])
                for row in db.execute(
                    "SELECT id FROM work_items WHERE goal_id = ? AND owner_user_id = ? ORDER BY id",
                    (goal_id, ADMIN_USER_ID),
                )
            ]

    def create_attempt(self, attempt_id: str, work_item_id: int) -> WorkAttempt:
        attempt_id = validate_attempt_id(attempt_id)
        with self._write() as db:
            item = self._item(db, work_item_id)
            row = db.execute(
                "SELECT work_item_id FROM work_attempts WHERE attempt_key = ?",
                (attempt_id,),
            ).fetchone()
            if row is not None:
                if row["work_item_id"] != work_item_id:
                    raise WorkConflictError(
                        "Attempt ID is already bound to a different work item."
                    )
                return self._attempt(db, attempt_id)
            self._valid_binding(db, item)
            db.execute(
                "INSERT INTO work_attempts(attempt_key,work_item_id,created_at) VALUES (?,?,?)",
                (attempt_id, work_item_id, utc_timestamp()),
            )
            return self._attempt(db, attempt_id)

    def get_attempt(self, attempt_id: str) -> WorkAttempt:
        with self._connection("ro") as db:
            db.execute("BEGIN")
            return self._attempt(db, attempt_id)

    def _execution_binding(
        self, db: sqlite3.Connection, attempt_id: str
    ) -> AttemptExecutionBinding | None:
        row = db.execute(
            "SELECT nomad_address,job_key AS job_id,bound_at FROM work_attempt_executions WHERE attempt_id = ?",
            (self._attempt_row_id(db, attempt_id),),
        ).fetchone()
        if row is None:
            return None
        return AttemptExecutionBinding(
            attempt_id=attempt_id,
            nomad_address=row["nomad_address"],
            job_id=row["job_id"],
            bound_at=row["bound_at"],
        )

    def bind_attempt_execution(
        self, attempt_id: str, nomad_address: str, job_id: str
    ) -> AttemptExecutionBinding:
        """Save immutable submission intent; this neither submits nor grants launch authority."""
        attempt_id = validate_attempt_id(attempt_id)
        try:
            address = normalize_nomad_address(nomad_address)
            nomad_job_path(job_id)
        except ValueError as error:
            raise WorkValidationError(str(error)) from error
        with self._write() as db:
            attempt = self._attempt(db, attempt_id)
            saved = self._execution_binding(db, attempt_id)
            if saved is not None:
                if (saved["nomad_address"], saved["job_id"]) != (address, job_id):
                    raise WorkConflictError(
                        "Attempt already has a different execution binding."
                    )
                return saved
            self._valid_binding(db, self._item(db, attempt["work_item_id"]))
            if attempt["scratch_cleaned_at"] is not None:
                raise WorkConflictError(
                    "A cleaned attempt cannot bind a new execution."
                )
            if db.execute(
                "SELECT 1 FROM work_attempt_executions WHERE nomad_address = ? AND job_key = ?",
                (address, job_id),
            ).fetchone():
                raise WorkConflictError(
                    "The Nomad job already belongs to another attempt."
                )
            db.execute(
                "INSERT INTO work_attempt_executions(attempt_id,nomad_address,job_key,bound_at) VALUES (?,?,?,?)",
                (
                    self._attempt_row_id(db, attempt_id),
                    address,
                    job_id,
                    utc_timestamp(),
                ),
            )
            return cast(
                AttemptExecutionBinding, self._execution_binding(db, attempt_id)
            )

    def inspect_attempt_execution(self, attempt_id: str) -> AttemptExecutionInspection:
        """Observe the saved destination without changing workspace or scheduler state."""
        # The backend imports the shared attempt validator from this module.
        from ..nomad import NomadBackend
        from ..nomad_worker import NomadWorkerAttempt, NomadWorkerRuntimeBinding

        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._attempt(db, attempt_id)
            binding = self._execution_binding(db, attempt_id)
            launch = db.execute(
                "SELECT prepared FROM attempt_launches WHERE attempt_id = ?",
                (self._attempt_row_id(db, attempt_id),),
            ).fetchone()
            prepared = json.loads(launch["prepared"]) if launch is not None else None
        result = AttemptExecutionInspection(
            attempt_id=attempt_id,
            binding=binding,
            availability="unbound",
            status=None,
            error=None,
        )
        if binding is None:
            return result
        backend = NomadBackend(binding["nomad_address"])
        try:
            if prepared is not None:
                result["status"] = backend.inspect_worker(
                    NomadWorkerAttempt(**prepared["selection"]),
                    NomadWorkerRuntimeBinding(**prepared["runtime"]),
                )
            else:
                result["status"] = backend.inspect(
                    binding["job_id"], expected_attempt_id=binding["attempt_id"]
                )
        except HTTPError as error:
            error.close()
            job_url = f"{backend.address}/v1/{nomad_job_path(binding['job_id'])}"
            result["availability"] = (
                "missing"
                if error.code == 404 and error.url == job_url
                else "unavailable"
            )
            result["error"] = (
                f"Nomad returned HTTP {error.code} while inspecting the bound execution."
            )
        except (
            OSError,
            HTTPException,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
        ) as error:
            result["availability"] = "unavailable"
            result["error"] = f"Could not inspect the bound execution: {error}"
        else:
            result["availability"] = "observed"
        return result

    def list_attempts(self, work_item_id: int) -> list[WorkAttempt]:
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._item(db, work_item_id)
            return [
                self._attempt(db, row["attempt_key"])
                for row in db.execute(
                    "SELECT attempt_key FROM work_attempts WHERE work_item_id = ? ORDER BY created_at,id",
                    (work_item_id,),
                )
            ]

    def grant_attempt(self, attempt_id: str, credential: str) -> AttemptGrant:
        digest = _credential_hash(credential)
        with self._write() as db:
            attempt = self._attempt(db, attempt_id)
            self._valid_binding(db, self._item(db, attempt["work_item_id"]))
            row_id = self._attempt_row_id(db, attempt_id)
            return self._grant_credential(db, attempt_id, row_id, digest)

    def _grant_credential(
        self, db, attempt_id: str, row_id: int, digest: str
    ) -> AttemptGrant:
        prior = db.execute(
            "SELECT * FROM work_attempt_grants WHERE credential_hash = ?", (digest,)
        ).fetchone()
        if prior is not None:
            if prior["attempt_id"] == row_id and prior["revoked_at"] is None:
                return self._grant(prior, attempt_id)
            raise WorkConflictError(
                "The credential was already used; use a fresh credential."
            )
        now = utc_timestamp()
        db.execute(
            "UPDATE work_attempt_grants SET revoked_at = ? WHERE attempt_id = ? AND revoked_at IS NULL",
            (now, row_id),
        )
        row = db.execute(
            "INSERT INTO work_attempt_grants(attempt_id,credential_hash,granted_at) VALUES (?,?,?) RETURNING *",
            (row_id, digest, now),
        ).fetchone()
        return self._grant(row, attempt_id)

    def issue_attempt_credential(
        self, attempt_id: str, output: Path | str
    ) -> AttemptGrant:
        """Save a fresh credential privately before activating its grant.

        Existing files are preserved. A failed grant removes the newly created
        file and leaves the previous grant intact. After a lost response, the
        owner can use the file or issue a replacement into another new file.
        """
        path = Path(output)
        credential = secrets.token_urlsafe(32)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(credential)
                stream.flush()
                os.fsync(stream.fileno())
            return self.grant_attempt(attempt_id, credential)
        except BaseException:
            path.unlink()
            raise

    @staticmethod
    def _grant(row: sqlite3.Row, attempt_id: str) -> AttemptGrant:
        return AttemptGrant(
            id=row["id"],
            attempt_id=attempt_id,
            granted_at=row["granted_at"],
            revoked_at=row["revoked_at"],
        )

    def revoke_attempt_grant(self, attempt_id: str) -> AttemptGrant:
        with self._write() as db:
            self._attempt(db, attempt_id)
            row = db.execute(
                "UPDATE work_attempt_grants SET revoked_at = ? WHERE attempt_id = ? AND revoked_at IS NULL RETURNING *",
                (utc_timestamp(), self._attempt_row_id(db, attempt_id)),
            ).fetchone()
            if row is None:
                raise WorkConflictError("The attempt has no active grant.")
            return self._grant(row, attempt_id)

    def _authorize(
        self, db: sqlite3.Connection, attempt_id: str, credential: str
    ) -> tuple[WorkAttempt, int]:
        try:
            attempt = self._attempt(db, attempt_id)
        except (WorkNotFoundError, WorkValidationError) as error:
            raise WorkAuthorizationError("The attempt is not authorized.") from error
        grant_id = self._require_credential_grant(
            db, self._attempt_row_id(db, attempt_id), _credential_hash(credential)
        )
        self._valid_binding(db, self._item(db, attempt["work_item_id"]))
        return attempt, grant_id

    @staticmethod
    def _require_credential_grant(
        db: sqlite3.Connection, row_id: int, digest: str | None
    ) -> int:
        grant = db.execute(
            "SELECT id FROM work_attempt_grants WHERE attempt_id = ? AND credential_hash = ? AND revoked_at IS NULL",
            (row_id, digest),
        ).fetchone()
        if grant is None:
            raise WorkAuthorizationError(
                "The attempt credential does not match an active grant."
            )
        return grant["id"]

    def _audit(
        self,
        db: sqlite3.Connection,
        attempt_id: str,
        credential: str,
        tool: str,
        arguments: dict,
        started_at: str,
        outcome: str,
        error: str | None,
        artifact_id: int | None = None,
        reason: DenialReason | None = None,
        skill_snapshots: list[int] | None = None,
    ) -> None:
        if not isinstance(attempt_id, str):
            return
        known = db.execute(
            "SELECT id FROM work_attempts WHERE attempt_key = ?", (attempt_id,)
        ).fetchone()
        if known is None:
            return
        try:
            digest = _credential_hash(credential)
        except WorkAuthorizationError:
            digest = ""
        grant = db.execute(
            "SELECT id FROM work_attempt_grants WHERE attempt_id = ? AND credential_hash = ?",
            (known["id"], digest),
        ).fetchone()
        call_id = db.execute(
            """INSERT INTO worker_calls
               (attempt_id,grant_id,tool,started_at,finished_at,outcome,arguments,artifact_id,error,reason)
               VALUES (?,?,?,?,?,?,?,?,?,?) RETURNING id""",
            (
                known["id"],
                None if grant is None else grant["id"],
                tool,
                started_at,
                utc_timestamp(),
                outcome,
                json.dumps(
                    {
                        key: value
                        if type(value) in (str, int, bool, type(None))
                        else None
                        for key, value in arguments.items()
                    },
                    sort_keys=True,
                ),
                artifact_id,
                error,
                reason,
            ),
        ).fetchone()[0]
        db.executemany(
            "INSERT INTO worker_call_skills(call_id,position,snapshot_id) VALUES (?,?,?)",
            [(call_id, i, s) for i, s in enumerate(skill_snapshots or [], start=1)],
        )

    @contextmanager
    def _worker_call(
        self,
        attempt_id: str,
        credential: str,
        tool: str,
        arguments: dict | None = None,
    ) -> Generator[_WorkerOperation]:
        """Commit a safe audit even when the operation itself must roll back."""
        started = utc_timestamp()
        caught: Exception | None = None
        with self._write() as db:
            db.execute("SAVEPOINT worker_operation")
            try:
                attempt, grant_id = self._authorize(db, attempt_id, credential)
                operation = _WorkerOperation(db, attempt, grant_id)
                yield operation
            except (
                WorkAuthorizationError,
                WorkValidationError,
                WorkNotFoundError,
                WorkConflictError,
                WorkStorageError,
                sqlite3.Error,
                OSError,
            ) as error:
                db.execute("ROLLBACK TO worker_operation")
                db.execute("RELEASE worker_operation")
                denied = isinstance(
                    error,
                    (
                        WorkAuthorizationError,
                        WorkValidationError,
                        WorkNotFoundError,
                        WorkConflictError,
                    ),
                )
                self._audit(
                    db,
                    attempt_id,
                    credential,
                    tool,
                    arguments or {},
                    started,
                    "denied" if denied else "failed",
                    type(error).__name__,
                    reason=getattr(error, "reason", None),
                )
                caught = (
                    WorkStorageError() if isinstance(error, sqlite3.Error) else error
                )
            else:
                db.execute("RELEASE worker_operation")
                self._audit(
                    db,
                    attempt_id,
                    credential,
                    tool,
                    arguments or {},
                    started,
                    operation.outcome,
                    operation.error,
                    operation.artifact_id,
                    skill_snapshots=operation.skill_snapshots,
                )
        if caught is not None:
            raise caught

    def authorize_attempt(
        self, attempt_id: str, credential: str, *, tool: str = "authorize_attempt"
    ) -> WorkAttempt:
        with self._worker_call(attempt_id, credential, tool) as call:
            return call.attempt

    def resolve_attempt(self, credential: str) -> WorkAttempt:
        digest = _credential_hash(credential)
        with self._connection("ro") as db:
            row = db.execute(
                """SELECT attempt.attempt_key AS attempt_id FROM work_attempt_grants AS grant
                   JOIN work_attempts AS attempt ON attempt.id = grant.attempt_id
                   WHERE grant.credential_hash = ?""",
                (digest,),
            ).fetchone()
        if row is None:
            raise WorkAuthorizationError("The worker credential is unknown.")
        # Successful authentication is not a tool call; each dispatched operation
        # performs its own transactional authorization and audit.
        error: WorkAuthorizationError | None = None
        with self._write() as db:
            try:
                attempt, _ = self._authorize(db, row["attempt_id"], credential)
            except WorkAuthorizationError as denied:
                self._audit(
                    db,
                    row["attempt_id"],
                    credential,
                    "authenticate_worker",
                    {},
                    utc_timestamp(),
                    "denied",
                    "WorkAuthorizationError",
                )
                error = denied
        if error is not None:
            raise error
        return attempt

    def record_worker_failure(
        self, attempt_id: str, credential: str, tool: str
    ) -> None:
        with self._worker_call(attempt_id, credential, tool) as call:
            call.outcome = "denied"
            # Adapter errors are deliberately fixed: never store supplied payloads.
            call.error = "Invalid worker tool request."

    def get_work_brief(self, attempt_id: str, credential: str) -> WorkBrief:
        with self._worker_call(attempt_id, credential, "get_work_brief") as call:
            item = self._item(call.db, call.attempt["work_item_id"])
            return WorkBrief(
                attempt_id=attempt_id,
                work_item=item,
                goal=GoalAPI(self._path).get_goal(item["goal_id"]),
            )

    def list_skills(self, attempt_id: str, credential: str) -> list[SkillSummary]:
        with self._worker_call(attempt_id, credential, "list_skills") as call:
            rows = call.db.execute(
                "SELECT snapshot.id AS snapshot_id,snapshot.skill_key AS id,snapshot.revision,"
                "snapshot.name,snapshot.description "
                + WORKER_SKILL_SCOPE
                + " ORDER BY assigned.position,snapshot.skill_key,snapshot.revision",
                {
                    "work_item_id": call.attempt["work_item_id"],
                    "owner": ADMIN_USER_ID,
                },
            ).fetchall()
            call.skill_snapshots = [row["snapshot_id"] for row in rows]
            return [
                SkillSummary(
                    id=row["id"],
                    revision=row["revision"],
                    name=row["name"],
                    description=row["description"],
                )
                for row in rows
            ]

    def read_skill(
        self, attempt_id: str, credential: str, skill_id: str, revision: int
    ) -> SkillRevision:
        arguments = {"id": skill_id, "revision": revision}
        with self._worker_call(attempt_id, credential, "read_skill", arguments) as call:
            if not is_skill_id(skill_id):
                raise WorkValidationError("A valid skill ID is required.")
            _positive(revision, "Skill revision")
            row = call.db.execute(
                """SELECT snapshot.id AS snapshot_id,snapshot.skill_key AS id,snapshot.revision,snapshot.name,snapshot.description,
                          snapshot.manifest,snapshot.instructions,snapshot.source_path,snapshot.commit_sha,snapshot.content_hash """
                + WORKER_SKILL_SCOPE
                + " AND snapshot.skill_key = :skill_id AND snapshot.revision = :revision",
                {
                    "work_item_id": call.attempt["work_item_id"],
                    "owner": ADMIN_USER_ID,
                    "skill_id": skill_id,
                    "revision": revision,
                },
            ).fetchone()
            if row is None:
                raise WorkAuthorizationError(
                    "Only assigned or permitted catalog skill revisions may be read.",
                    reason="skill_not_in_catalog",
                )
            skill = dict(row)
            call.skill_snapshots = [skill.pop("snapshot_id")]
            return cast(SkillRevision, skill)

    def submit_work_result(
        self, attempt_id: str, credential: str, relative_path: str
    ) -> WorkArtifact:
        with self._worker_call(
            attempt_id,
            credential,
            "submit_work_result",
            {"relative_path": relative_path},
        ) as call:
            relative_path = _relative_path(relative_path)
            if call.attempt["artifact_id"] is not None:
                saved = self._artifact(call.db, call.attempt["artifact_id"])
                if saved["relative_path"] != relative_path:
                    raise WorkConflictError(
                        "The attempt already submitted a different path.",
                        reason="path_already_submitted",
                    )
                call.artifact_id = saved["id"]
                return saved
            if call.attempt["scratch_cleaned_at"] is not None:
                raise WorkValidationError("The attempt workspace was already cleaned.")
            content = _read_workspace_file(call.attempt["scratch_path"], relative_path)
            row = call.db.execute(
                """INSERT INTO work_artifacts
                   (attempt_id,work_item_id,grant_id,relative_path,sha256,size_bytes,content,created_at)
                   VALUES (?,?,?,?,?,?,?,?) RETURNING id""",
                (
                    self._attempt_row_id(call.db, attempt_id),
                    call.attempt["work_item_id"],
                    call.grant_id,
                    relative_path,
                    sha256(content).hexdigest(),
                    len(content),
                    content,
                    utc_timestamp(),
                ),
            ).fetchone()
            call.db.execute(
                "UPDATE work_attempts SET artifact_id = ? WHERE attempt_key = ?",
                (row["id"], attempt_id),
            )
            call.artifact_id = row["id"]
            return self._artifact(call.db, row["id"])

    def _artifact(self, db: sqlite3.Connection, artifact_id: int) -> WorkArtifact:
        row = db.execute(
            ARTIFACT_SELECT + " AND artifact.id = :id",
            {"owner": ADMIN_USER_ID, "id": _positive(artifact_id, "Artifact ID")},
        ).fetchone()
        if row is None:
            raise WorkNotFoundError("Saved work artifact was not found.")
        return cast(WorkArtifact, dict(row))

    def get_artifact(self, artifact_id: int) -> WorkArtifact:
        with self._connection("ro") as db:
            return self._artifact(db, artifact_id)

    def read_artifact_bytes(self, artifact_id: int) -> bytes:
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._artifact(db, artifact_id)
            return bytes(
                db.execute(
                    "SELECT content FROM work_artifacts WHERE id = ?", (artifact_id,)
                ).fetchone()["content"]
            )

    @staticmethod
    def _owner_goal(db: sqlite3.Connection, goal_id: int) -> None:
        if (
            db.execute(
                "SELECT 1 FROM goals WHERE id = ? AND owner_user_id = ? AND deleted_at IS NULL",
                (_positive(goal_id, "Goal ID"), ADMIN_USER_ID),
            ).fetchone()
            is None
        ):
            raise WorkNotFoundError("Goal was not found.")

    def list_artifacts(self, goal_id: int) -> list[WorkArtifact]:
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._owner_goal(db, goal_id)
            return [
                cast(WorkArtifact, dict(row))
                for row in db.execute(
                    ARTIFACT_SELECT + " AND item.goal_id = :goal ORDER BY artifact.id",
                    {"owner": ADMIN_USER_ID, "goal": goal_id},
                )
            ]

    def get_attempt_details(self, attempt_id: str) -> WorkAttemptDetails:
        """Read an attempt and its handoff audit from one database snapshot."""
        with self._connection("ro") as db:
            db.execute("BEGIN")
            attempt = self._attempt(db, attempt_id)
            return WorkAttemptDetails(
                attempt=attempt,
                work_item=self._item(db, attempt["work_item_id"]),
                calls=self._worker_calls(db, attempt_id),
                artifact=(
                    self._artifact(db, attempt["artifact_id"])
                    if attempt["artifact_id"] is not None
                    else None
                ),
                trace_path=None,
            )

    def list_worker_calls(self, attempt_id: str) -> list[WorkerCall]:
        with self._connection("ro") as db:
            db.execute("BEGIN")
            self._attempt(db, attempt_id)
            return self._worker_calls(db, attempt_id)

    def review_worker_calls(
        self, attempt_id: str, *, call: CallReference | None = None
    ) -> WorkerCallHistory:
        """Expose the worker's recorded actions without its arguments or errors."""
        with self._review_transaction(call) as db:
            self._review_call(db, call, "list_worker_calls", attempt_id)
            attempt = self._attempt(db, attempt_id)
            item = self._item(db, attempt["work_item_id"])
            self._owner_goal(db, item["goal_id"])
            result = WorkerCallHistory(
                attempt_id=attempt_id,
                calls=self._worker_call_summaries(db, attempt_id),
            )
            self._save_review(db, call, item["goal_id"], result)
            return result

    def _worker_call_summaries(
        self, db: sqlite3.Connection, attempt_id: str
    ) -> list[WorkerCallSummary]:
        return [
            WorkerCallSummary(
                tool=record["tool"],
                outcome=record["outcome"],
                started_at=record["started_at"],
                finished_at=record["finished_at"],
                artifact_id=record["artifact_id"],
                reason=record["reason"],
                returned_skills=record["returned_skills"],
            )
            for record in self._worker_calls(db, attempt_id)
        ]

    def _worker_calls(
        self, db: sqlite3.Connection, attempt_id: str
    ) -> list[WorkerCall]:
        row_id = self._attempt_row_id(db, attempt_id)
        skills: dict[int, list[SkillReference]] = {}
        for row in db.execute(
            """SELECT ref.call_id, skill.skill_key, skill.revision FROM worker_call_skills AS ref
               JOIN worker_calls AS call ON call.id = ref.call_id
               JOIN skill_revisions AS skill ON skill.id = ref.snapshot_id
               WHERE call.attempt_id = ? ORDER BY ref.call_id, ref.position""",
            (row_id,),
        ):
            skills.setdefault(row["call_id"], []).append(
                SkillReference(id=row["skill_key"], revision=row["revision"])
            )
        calls = []
        for row in db.execute(
            "SELECT * FROM worker_calls WHERE attempt_id = ? ORDER BY id", (row_id,)
        ):
            call = dict(row)
            call["attempt_id"] = attempt_id
            call["arguments"] = json.loads(call["arguments"])
            # Same rule as operator calls: only returned skill reads name skills.
            call["returned_skills"] = (
                skills.get(call["id"], [])
                if call["outcome"] == "returned"
                and call["tool"] in ("list_skills", "read_skill")
                else None
            )
            calls.append(cast(WorkerCall, call))
        return calls

    def set_scratch(self, attempt_id: str, path: Path | str) -> WorkAttempt:
        if not isinstance(path, (str, Path)) or not str(path).strip():
            raise WorkValidationError("A scratch directory path is required.")
        absolute = Path(path).resolve()
        with self._write() as db:
            attempt = self._attempt(db, attempt_id)
            if (
                attempt["scratch_path"] is not None
                and Path(attempt["scratch_path"]).resolve() != absolute
            ):
                raise WorkConflictError(
                    "Attempt already has a different scratch directory."
                )
            for row in db.execute(
                "SELECT scratch_path FROM work_attempts WHERE scratch_path IS NOT NULL AND attempt_key != ?",
                (attempt_id,),
            ):
                registered = Path(row["scratch_path"]).resolve()
                if absolute.is_relative_to(registered) or registered.is_relative_to(
                    absolute
                ):
                    raise WorkConflictError(
                        "Scratch directories cannot be shared or overlap across attempts."
                    )
            if attempt["scratch_path"] is not None:
                return attempt
            db.execute(
                "UPDATE work_attempts SET scratch_path = ? WHERE attempt_key = ?",
                (str(absolute), attempt_id),
            )
            return self._attempt(db, attempt_id)

    def record_launch(
        self, attempt_id: str, container_id: str, image_digest: str
    ) -> WorkAttempt:
        container_id = _text(container_id, "Container ID")
        if (
            not isinstance(image_digest, str)
            or re.fullmatch(r"sha256:[0-9a-f]{64}", image_digest) is None
        ):
            raise WorkValidationError("A pinned Docker image digest is required.")
        with self._write() as db:
            attempt = self._attempt(db, attempt_id)
            if attempt["container_id"] is not None:
                if (attempt["container_id"], attempt["image_digest"]) != (
                    container_id,
                    image_digest,
                ):
                    raise WorkConflictError(
                        "Attempt already has a different container or image."
                    )
                return attempt
            self._valid_binding(db, self._item(db, attempt["work_item_id"]))
            if attempt["scratch_cleaned_at"] is not None:
                raise WorkConflictError(
                    "A cleaned attempt cannot launch a new container."
                )
            existing = db.execute(
                "SELECT 1 FROM work_attempts WHERE container_key = ?", (container_id,)
            ).fetchone()
            if existing is not None:
                raise WorkConflictError(
                    "The container already belongs to another attempt."
                )
            db.execute(
                "UPDATE work_attempts SET container_key = ?,image_digest = ?,launched_at = ? WHERE attempt_key = ?",
                (container_id, image_digest, utc_timestamp(), attempt_id),
            )
            return self._attempt(db, attempt_id)

    def record_exit(self, attempt_id: str, exit_code: int) -> WorkAttempt:
        if type(exit_code) is not int or not 0 <= exit_code <= 255:
            raise WorkValidationError(
                "Container exit code must be an integer from 0 to 255."
            )
        with self._write() as db:
            attempt = self._attempt(db, attempt_id)
            if attempt["container_id"] is None:
                raise WorkConflictError("The attempt has not launched a container.")
            if attempt["exit_code"] is not None:
                if attempt["exit_code"] != exit_code:
                    raise WorkConflictError(
                        "The attempt already has a different exit code."
                    )
                return attempt
            db.execute(
                "UPDATE work_attempts SET exit_code = ?,exited_at = ? WHERE attempt_key = ?",
                (exit_code, utc_timestamp(), attempt_id),
            )
            return self._attempt(db, attempt_id)

    def mark_scratch_cleaned(self, attempt_id: str) -> WorkAttempt:
        with self._write() as db:
            attempt = self._attempt(db, attempt_id)
            if attempt["scratch_path"] is None:
                raise WorkConflictError("The attempt has no scratch directory.")
            if attempt["scratch_cleaned_at"] is None:
                db.execute(
                    "UPDATE work_attempts SET scratch_cleaned_at = ? WHERE attempt_key = ?",
                    (utc_timestamp(), attempt_id),
                )
            return self._attempt(db, attempt_id)
