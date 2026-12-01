# Worker handoff

A named operator can prepare and launch a saved work item using an owner-configured
Nomad runtime. Trusted Python callers can still prepare an attempt directly. The worker reads its assignment
and submits a file; reviewing that file and completing the goal remain separate
owner/operator decisions. Run `make install` before using the public Python API.

## Set up a local worker runtime

On Linux with Docker and a systemd user session, `KIRO_API_KEY=... make setup`
(or `OPENAI_API_KEY` with `--worker codex`) starts local Nomad and its registry, builds both
worker images, starts the worker MCP, writes the runtime and options files
under `.harness/`, and registers the `planner` operator. The worker images and the
worker MCP are defined in [infra/worker/compose.yaml](../infra/worker/compose.yaml).
That file uses one Compose project per workspace, `harness-worker-<key>`; read its logs with
`docker compose -p harness-worker-<key> logs mcp`. The MCP container mounts the
workspace at its host path. Code changes take effect on the next setup run.
Pass options through `SETUP_ARGS`: `--workspace DIR`, `--model` with `--effort`, or `--replace` to rotate saved keys or configuration.
The manual steps below do the same by hand.

On Linux, build the selected worker image and make its digest-pinned
reference available to the Nomad client's Docker Engine. Start the
[local cluster](local-nomad.md#local-nomad-workloads) with `make nomad-up`.
Run `python -P -m harness_mcp.worker --workspace /absolute/path/to/workspace`
in the activated environment, or the `mcp` service in `infra/worker/compose.yaml`. Configure the [runtime file](#prepare-and-launch-through-a-named-operator)
with the client ID, image, endpoint, private provider file and two host roots.
Keep the worker MCP server running while attempts use it.

## Worker models and defaults

Capture the options for that same pinned image with no network or credentials.
Set `image` to the exact image reference from the runtime file and
`workspace` to the workspace path. Run this from the checkout:

```sh
mkdir -p "$workspace/.harness"
options=$(docker run --rm --network none "$image" options) || exit 1
jq --arg image "$image" '. + {image: $image, observed_at: (now | todateiso8601)}' \
  <<<"$options" >"$workspace/.harness/worker-options.json"
```

Read the saved catalog through `get_worker_options`. To change workspace
defaults, edit the `defaults.model` and `defaults.effort` pair to a supported
combination. Refresh the snapshot when changing the configured image.
A missing, invalid or mismatched snapshot returns `status=unavailable`.
The snapshot describes image capabilities. Provider account access is checked
when running the worker. Preparation retries retain the original selection.

## Build worker images manually

Build either image from the repository root:

```sh
make worker-image WORKER_IMAGE=harness-codex-worker:local
docker build --provenance=false --tag harness-kiro-worker:local --file infra/worker/Dockerfile.kiro .
```

Their sources are in `infra/worker/`. Both pin their base images and run
`harness-worker run --attempt-id ID`. Codex runs as `codex`; Kiro runs as `agent`. The prepared runtime
supplies the actual numeric task UID:GID. Use a digest-pinned image for submission.
Image builds start no AI sessions. See [local Nomad](local-nomad.md) for cluster
prerequisites and the destructive effect of cluster teardown.

## Delegate a work brief through MCP

[Connect a named operator](operator.md#connect-kiro-over-local-stdio) and call
`create_goal`. Use the returned goal ID and revision as `goal_id` and
`expected_revision` in `delegate_work`. Provide the brief, a retry key and
`workspace_input` with null values for an empty workspace.

`delegate_work(goal_id, expected_revision, brief, workspace_input, retry_key)`
returns the immutable `WorkItem`, including its ID, exact brief, goal ID and
revision, delegating operator ID, saved `source_path`/`base_sha`, creation time,
skills and `committing_call` (`run_id`/`sequence`). Standing registration supplies
authority with `delegation_grant_id=null`. The operator decides scope and
deliverable; optional skill hints go in the brief. The goal must be open at the
expected current revision. This saves no attempt and changes no goal status.

`workspace_input` requires exactly `source_path` and `base_sha`: null/null for
empty input, or an absolute repository path and full lowercase 40-character Git
SHA. Paths are normalized lexically without reading files or resolving symlinks.
The requested repository is not authorized for access by accepting the brief.

Reuse the same retry key and normalized inputs after uncertain delivery. Named
keys belong to the numeric registration across runs; another operator has an
independent namespace. Changed inputs conflict. A changed brief needs a new key
and item. Every call, including replay, rechecks live authority and revision.
Unregistration invalidates open sessions; reusing the name cannot revive them.

A fresh `reviewer` uses the goal ID as its only lookup input; workspace and name
are session inputs. `get_goal_work` returns the original brief, workspace input,
delegation provenance and `attempts=[]` until execution. Follow `committing_call`
with `get_run` to inspect who committed it. Replays record retrieval without
replacing that reference. A lost reply followed by a goal edit rejects the stale
write retry, but these reads retain the original brief, revision and committing
call. Recorded reads append audit history and contact no scheduler.

## Prepare and launch through a named operator

In a workspace with the current schema, configure `.harness/worker-runtime.json`
on the Linux host that shares paths with the selected Nomad client:

```json
{
  "nomad_address": "http://127.0.0.1:14646",
  "node_id": "<full Nomad client ID>",
  "worker": "codex",
  "image": "<worker repository>@sha256:<64 lowercase hex characters>",
  "user": "1000:1000",
  "mcp_url": "http://127.0.0.1:8001/mcp",
  "auth": "auth-json",
  "provider_file": "/absolute/private/codex/auth.json",
  "scratch_root": "/absolute/scratch",
  "runtime_root": "/absolute/private/worker-runtime"
}
```

Create the two disjoint roots and allow their host paths on that client. Use
private roots controlled by the runtime owner. Set the task UID:GID so the
operator process can assign it to the staged files and directories, typically
its own UID and primary GID. Choose the worker that matches the pinned image.
Use `auth-json` for a Codex saved-login file or `api-key` for a private file
containing the worker's API key. Kiro requires `api-key`. Run the separate
[worker MCP endpoint](#submit-the-prepared-worker) for this workspace
at a URL reachable from that client. The runtime uses dynamic host volumes in
Nomad's default namespace. [Nomad host volume API](https://developer.hashicorp.com/nomad/api-docs/volumes#register-dynamic-host-volume)

After delegating an empty-input brief, call `prepare_attempt` with the work item
ID and a retry key. Pass its returned attempt ID to `launch_attempt`. Your
named agent can also perform these calls when asked to launch work by goal ID.

`prepare_attempt` requires an active named registration, an open goal at the
brief's revision and empty workspace input. Existing scoped sessions cannot
prepare. Preparation reserves one attempt before staging resources. It saves a
ready record only after the writable scratch and read-only private volume both
match on the configured client. Launch reads that record in a fresh process.
Owner-prepared attempts still use the existing `--launch-config` option.

Read `get_worker_options` before choosing execution settings. Omitted settings
use workspace defaults; explicit model/effort overrides must come as a pair.
Actual JSON `null` also uses defaults; the string `"null"` is a literal selection
and must match the advertised catalog.
Unknown models and unsupported pairs fail before reserving an attempt or creating
runtime resources. Preparation returns its saved worker/model/effort. Reusing a
retry key without settings recovers that original selection after a defaults
change; explicitly different settings under the same key conflict.

After interrupted preparation, the same active registration can rerun the
request with the same key, input and runtime. It reuses the attempt and staged
credential, verifies each existing volume by name, node, path and access mode,
and finishes any missing step. A mismatch blocks readiness. Incomplete attempts
cannot launch. A replay of a ready attempt checks that its staged credential still
matches an active grant. After revocation or replacement, the owner can stage a
credential with an active grant, or the operator can use a new key for a new
attempt. The runtime retains resources for authorized resumption and leaves
teardown to the owner.

Preparation waits up to 30 seconds for each pending volume to become ready,
rechecking its node, path and access mode on every response. A timeout or a
non-pending failure state returns `Nomad volume is not ready`; retry the same
preparation key and inputs after checking the client. This error does not submit
a worker job, and creating another attempt does not repair it.

Kiro tasks use the writable allocation directory `/local/kiro-home` for both
`HOME` and `KIRO_HOME`. This lets Kiro initialize its user files when the task's
numeric UID has no account or writable home in the image. The worker creates
that directory privately before starting Kiro; it stays outside submitted scratch.

From the goal ID, `get_goal_work` returns the brief's committing call, the
attempt's reservation and ready calls, and any original launch fact. Use
`get_run` to see which registered operator made each call. Preparation creates
no scheduler job, and a confirmed launch reports scheduler acceptance. Review
worker placement and delivery separately.

## Prepare an attempt

Use a fresh workspace for this example. Models take its database path; related
reads and writes must select that same database. The unversioned POC schema does
not migrate older workspaces: after an incompatible schema change, start fresh.

```python
from pathlib import Path
from harness_api import GoalAPI, OperatorAPI, WorkAPI

workspace = Path("/absolute/path/to/new-workspace")
database = workspace / ".harness/goals.sqlite3"
goal = GoalAPI(database).create_goal("Write a report", status="active")
operator = OperatorAPI(database).register_operator("Builder")
work = WorkAPI(database)
item = work.create_work_item(
    goal["id"],
    goal["revision"],
    operator["id"],
    "Write report.txt and submit that file.",
)
attempt_id = "report-1"
work.create_attempt(attempt_id, item["id"])
scratch = workspace / "scratch" / attempt_id
scratch.mkdir(parents=True)
work.set_scratch(attempt_id, scratch)
```

A work item is immutable; a changed brief needs a new item. Preparing the same
attempt ID for the same item retrieves it; a deliberate execution retry uses a
fresh attempt ID. Repository input records an absolute `source_path` and full
`base_sha`; the trusted runtime must authorize access and prepare an isolated
checkout at that commit. Scratch directories must be disjoint across attempts.

<a id="delegate-a-work-item-through-python"></a>
An owner can instead grant `WorkAPI.grant_delegation(goal_id, operator_id)`, bind
that exact grant to `GoalAPI.start_run(delegation_grant_id=...)`, record a
`delegate_work` tool call and pass its `CallReference` to
`WorkAPI.delegate_work(goal_id, expected_revision, brief, workspace_input,
retry_key, call=...)`. The model rechecks that grant and revision on every retry;
identical authorized inputs retrieve the original item and preserve its committing
call. This creates no attempt. Delegated workers may discover the owner's current
skill catalog; owner-created items permit only their explicitly pinned revisions.
An attached MCP server using that recorded run exposes the same delegation tool.
Scoped retry keys still belong to the exact grant; replacement grants require
fresh sessions and cannot restore authority to old ones.

## Save the destination before submitting

```python
binding = work.bind_attempt_execution(
    attempt_id, "http://127.0.0.1:14646", "report-worker-1"
)
```

This commits an `AttemptExecutionBinding` containing `attempt_id`, `nomad_address`,
`job_id` and `bound_at`. It contacts no scheduler and records intent, not launch
success or authority. First binding checks the work's current revision, operator
and open goal, and rejects a cleaned attempt. An identical repeat returns the
original record even after work authority ends; retrieval grants no permission
to launch. A changed address/job or another attempt claiming that same pair raises
`WorkConflictError` atomically. Invalid inputs raise `WorkValidationError`; an
inaccessible or missing attempt raises `WorkNotFoundError`.

Addresses must be explicit HTTP(S) URLs without credentials, query or fragment.
Only trailing slashes are removed; hostnames are not treated as aliases. Job IDs
start with an ASCII letter/digit and contain only ASCII letters/digits, dots,
underscores or hyphens. The saved identity does not enforce external callers'
submission choices: always use its address and job ID, including after a timeout.

<a id="render-a-nomad-worker-job"></a>
## Submit the prepared worker

Before submission, the trusted runtime must register distinct host volumes for
scratch and a separate private runtime directory on the selected client, ensure
the task UID can write scratch, and make the worker MCP endpoint reachable.
Bind scratch at `/workspace` writable and runtime at `/runtime` read-only. Stage
an attempt credential in `runtime/credential` with
`work.issue_attempt_credential(attempt_id, runtime_directory / "credential")`;
keep that directory outside scratch and serve this workspace with
`python -P -m harness_mcp.worker --workspace PATH --host ADDRESS --allowed-host HOST`.
Provider credentials are separate: stage Codex's `auth.json` or an API key in
`provider-key`. These resources and authorization remain the caller's responsibility.

```python
import os
from harness_api import NomadBackend, NomadWorkerAttempt, NomadWorkerRuntimeBinding

runtime = NomadWorkerRuntimeBinding(
    job_id=binding["job_id"],
    image=os.environ["WORKER_IMAGE_DIGEST"],  # prepared image pinned by SHA-256
    user=f"{os.getuid()}:{os.getgid()}",
    workspace_volume="report-1-workspace",  # already registered for scratch
    runtime_volume="report-1-runtime",  # already registered for private runtime
    mcp_url="http://worker-reachable-host:8001/mcp",
    auth="api-key",
)
selection = NomadWorkerAttempt(
    attempt_id, worker="codex", model=os.environ["WORKER_MODEL"], effort="low"
)
backend = NomadBackend(binding["nomad_address"])
handle = backend.start_worker(selection, runtime)
assert handle == binding["job_id"]
```

Explicit worker selection requires both `model` and `effort`; set `WORKER_MODEL`
to a model available to your provider account. With no worker selection, Codex uses
saved-login authentication (`auth="auth-json"`). Kiro
requires an API key file. Codex API-key delivery can instead use
`provider_variable`, naming a prepared Nomad Variable with an `api_key` item.
The pure `render_nomad_worker_job(selection, runtime)` remains available; it
reads no database or credentials and grants no access.

<a id="submit-a-prepared-worker-job"></a>
Submission uses the renderer plus an original-allocation prestart guard. Its
fingerprint covers the full rendered configuration and credential references,
not secret bytes. Identical retained-job retries return the same handle without
restarting; changed configuration or foreign bookkeeping raises
`WorkloadConflictError`. `StartOutcomeUnknown` means registration could not be
confirmed: retain the original selection/runtime inputs and cluster/job identity.
Definite HTTP rejection, including truncated 401/403 responses, remains rejection.
A saved destination cannot reconstruct those rendering inputs or establish an
outcome after Nomad purges its records; no exactly-once guarantee or automatic
execution retry is added. `backend.stop(handle)` explicitly stops only jobs with
recognized Harness bookkeeping and retains their scheduler records.

## Inspect from a fresh process

After the submitting process exits, this needs only the workspace and attempt ID:

```python
from pathlib import Path
from harness_api import WorkAPI

workspace = Path("/absolute/path/to/new-workspace")
result = WorkAPI(workspace / ".harness/goals.sqlite3").inspect_attempt_execution(
    "report-1"
)
print(result["binding"], result["availability"], result["status"], result["error"])
```

`AttemptExecutionInspection` retains `attempt_id` and the saved `binding` and
reports:

| `availability` | Meaning |
| --- | --- |
| `unbound` | The attempt exists but has no saved destination. No scheduler request was made. |
| `observed` | Nomad returned an observation in `status`, a `WorkloadStatus` with state, job ID, original allocation, exit code and replacement IDs when available. |
| `missing` | The exact saved job returned HTTP 404. It may never have been submitted or may have been collected; the binding cannot distinguish those histories. |
| `unavailable` | The cluster was unreachable, rejected the read, or returned an unusable response. A missing allocation also leaves the observation unavailable. See `error`; no exit code or success is inferred. |

An observed scheduler state of `unknown` stays unknown, including lost or
replacement allocations. Guard/successor exit codes cannot establish the original
worker's success. Bound inspection checks both the fetched job and the returned
allocation's embedded job against the saved attempt/job identity, including the
allocation's `JobID`; a mismatch is `unavailable`
with no attributed outcome. For an admitted launch, inspection also checks the
full prepared-input fingerprint on both job records, using the immutable saved
references without requiring startup configuration or staged runtime files. It rejects HTTP redirects on every inspection read,
so another destination receives no redirected request. Inspection makes no
writes, launches no worker, uses no fallback
cluster and caches no outcome. It remains a historical lookup after work authority
ends while the attempt is owner-visible. `record_launch()` and `record_exit()`
retain their separate container-history meanings and are not populated by binding
or inspection. [Executable fresh-process acceptance](../packages/harness_api/tests/test_attempt_execution.py)
uses a local HTTP fixture with zero AI sessions.

## Read the brief and return an artifact

The worker authenticates each MCP request with its attempt credential, then uses
`get_work_brief()`, `list_skills()`, `read_skill(id, revision)` and
`submit_work_result(relative_path)`. Harness rechecks the exact grant, operator,
goal revision and skill scope on each request. The trusted host reads a regular
file inside that attempt's scratch directory and atomically saves an independent
copy, metadata and worker attribution. Files are limited to 16 MiB.

The first successful submission is authoritative. An authorized same-path retry
returns the original artifact without rereading scratch, even after cleanup;
a different path conflicts. Revocation or replacement invalidates the old
credential on every request. The owner can still retrieve saved bytes with
`work.read_artifact_bytes(artifact_id)` after scratch
cleanup and revocation. Exit status, artifact submission and goal completion are
separate facts.

For the public model/MCP handoff, including private credential files, real HTTP,
revocation and artifact recovery, run the [existing executable test](../packages/harness_api/tests/test_work_handoff.py):

```sh
uv run --locked --all-packages pytest -q packages/harness_api/tests/test_work_handoff.py
```

Historical procedures and captures remain unchanged at their recorded revisions;
see the [archive note](README.md#historical-plans-and-evidence).

## Launch through a recorded operator session

An active registered operator in a named local session can launch an already-prepared attempt. The owner can also delegate launch of one attempt through an explicit scoped grant. This is separate
from its worker credential, work-item delegation, assignment and completion grants.
The operator chooses when to launch; Harness checks its standing registration or exact scoped launch grant and current goal revision inside the admission transaction. A launch leaves the goal
open and creates no artifact or completion decision.

After the preparation above, save an owner-controlled JSON mapping. It contains
references to resources already prepared, never credential contents:

```python
import json
from dataclasses import asdict
from harness_api import PreparedLaunch

configuration = {
    attempt_id: PreparedLaunch(
        nomad_address=binding["nomad_address"],
        selection=asdict(selection),
        runtime=asdict(runtime),
        workspace_path=str(scratch.resolve()),
        runtime_path=str(runtime_directory.resolve()),
    )
}
configuration_path = workspace / "launch.json"
configuration_path.write_text(
    json.dumps({key: asdict(value) for key, value in configuration.items()})
)
```

Use the `runtime` and `selection` values from the submission example, and set
`runtime_directory` to the separate private directory you staged. `selection`
contains `attempt_id`, optional `worker`, `model`, `effort`; explicit worker
selection requires both model and effort. `runtime` contains `job_id`, pinned
`image`, numeric `user`, distinct registered `workspace_volume`/`runtime_volume`,
`mcp_url`, `auth` and optional `provider_variable`. The destination, attempt and
job must match the saved binding. The model validates these shapes, the saved
scratch directory, and the required local files. For first launch, it hashes the
staged worker credential and checks it against the active grant inside the
admission transaction. A missing, revoked or replaced grant blocks admission
before any scheduler request. The provider credential contents stay unread.
An admitted launch can still be inspected through replay after worker credential
revocation. Volume registration, task-user permissions and endpoint/provider
reachability remain trusted preparation responsibilities.

For a named local session, add `--launch-config /absolute/path/to/launch.json`
to the MCP server arguments and call `launch_attempt` with the saved attempt ID.
Standing registration supplies launch authority for the named session.

Scoped programmatic callers can still use `work.grant_launch(attempt_id,
operator_id)` and `work.withdraw_launch_grant(grant_id)` with a run bound to that
exact grant and the shared stdio startup arguments.

Programmatic clients can use
`harness_mcp.startup.operator_mcp_arguments(workspace=..., run_id=...,
launch_grant_id=..., launch_config=...)`. The shipped stdio module accepts those
same explicit settings. A programmatic owner starts a recorded run with
`GoalAPI(database).start_run(launch_grant_id=GRANT_ID)` first. Only one grant can
bind a run. Withdrawal, unregistration or a stale revision denies later calls;
a replacement grant needs a fresh run. Advisory sessions record direct denial in
their run. Workspace-only standalone sessions reject launch without inventing a run. Named standalone sessions start their own recorded run; see the [Kiro configuration](operator.md#connect-kiro-over-local-stdio).

The single MCP argument is `launch_attempt(attempt_id)`. Its handler calls
`WorkAPI(database, launch_configuration=configuration).launch_attempt(attempt_id,
call=recorded_call)`. The model resolves preparation and persists admission and
its originating call before releasing SQLite and entering `start_worker`.
Missing preparation and denied authority make no scheduler requests and consume
no dispatch admission. A transaction rollback does not admit dispatch.

The structured response separates `launch` from optional current `inspection`:

| Field | Meaning |
| --- | --- |
| `launch.outcome = confirmed` | Harness saved Nomad's acceptance/retrieval of the original submission. It proves no allocation, worker success or goal completion. |
| `launch.outcome = rejected` | Nomad definitely rejected that dispatch. Admission remains closed. |
| `launch.outcome = unknown` | Harness could not save confirmation or definite rejection. This includes process exit after admission but before sending. |
| `launch.originating_call` | The original recorded run/sequence; the launch also retains attempt, destination, job, original operator and nullable grant ID (null for standing registration). |
| `inspection` | Replay's current scheduler observation, separate from the original launch outcome and MCP call delivery/outcome. |
| `recovered` | A read-only inspection matched the admitted effective-input fingerprint on the job and any inspected allocation. This does not imply worker success. |

`WorkAPI(database).get_attempt_launch(attempt_id)` reads the original launch fact
without runtime configuration or scheduler access. Combine it with the existing
`inspect_attempt_execution` for fresh-process lookup. Run history keeps requested
and resolved attempt identities, the session's grant and the saved launch result,
including the originating call when delivery remains unfinished.

After admission, each invocation must recheck live authority and the original
prepared inputs. Replay only reads the exact bound job. It never registers again,
even when the job is missing, collected or unreachable. Saved confirmation stays
`confirmed` after collection; an unconfirmed original call stays `unknown` even
when a later read recovers a retained matching job. Replay observations belong
to the later call and do not rewrite earlier history. Changed prepared inputs
conflict. Restore the original configuration for inspection through replay; use
the owner inspection API if staged resources have already been removed. A deliberate
new execution requires a fresh prepared attempt and current standing registration or a new scoped grant. There is no automatic
retry loop or reconciler.


`NomadBackend.inspect_worker(selection, runtime)` checks the prepared job without
registering it. A definite rejection returns `rejected`; `StartOutcomeUnknown`
returns `unknown`. Conflicting retained metadata raises `LaunchConflictError`;
unexpected dispatch errors propagate. In each case admission remains saved, and
later authorized calls inspect rather than dispatch again.

## Review a saved delivery from its goal

Start with the goal ID in a named session or attach a recorded advisory run.

The operator can use these owner-visible reads. No launch or worker grant is
required; every tool requires a recorded run and appends audit history.

| MCP read | Public model | Result |
| --- | --- | --- |
| `get_goal_work(goal_id)` | `WorkAPI.get_goal_work` | Current goal revision and ordered immutable work briefs, their submission revisions and each attempt's exact artifact metadata. No scheduler request and no artifact text. |
| `inspect_attempt_execution(attempt_id)` | `WorkAPI.review_attempt_execution` | Original launch fact plus a dated current observation from the existing inspector. Missing/unavailable records infer no exit. |
| `read_work_artifact(artifact_id)` | `WorkAPI.read_work_artifact` | The named immutable artifact's metadata and full UTF-8 text when supported. Reads saved bytes, never scratch or the goal's newest artifact implicitly. |
| `list_worker_calls(attempt_id)` | `WorkAPI.review_worker_calls` | Ordered worker calls for the exact attempt, limited to tool, outcome, start and finish timestamps, and artifact ID. An empty list means no calls were recorded for the known attempt. |

`list_worker_calls` requires a visible goal and associates the audit with the
attempt's goal. Attempts from deleted goals are unavailable through this tool.

`get_goal_work` exposes all visible work items and attempts, ordered by item ID
and then attempt creation time/ID. An empty `items` list means no work item; an
attempt with `artifact=null` has no submitted artifact. Keep the brief, attempt,
artifact and goal revision together when reviewing several deliveries. The
current goal revision can differ from the one the worker was assigned.

Content results retain the artifact's ID, attempt/work-item IDs, goal ID and
submission revision, original operator/worker-grant attribution, relative path,
SHA-256 and size. `content_status=available` returns the complete `text`,
`encoding=utf-8` and `bytes_returned`. The inline limit is 64 KiB (65,536 bytes).
A larger artifact returns `too_large`. Unsupported UTF-8 returns `not_utf8`. Both return
`text=null`, `encoding=null` and zero bytes returned; they are not content reads.
The existing owner `read_artifact_bytes`/artifact-export interfaces remain
available for those files. Binary and larger artifacts remain outside the MCP
artifact review workflow.

Scratch cleanup, worker-credential revocation and later goal revisions do not
change saved bytes or their attribution. Scheduler collection can make execution
unknown while the artifact remains readable. Original launch confirmation,
current execution, artifact submission and the operator's judgment are separate
facts. The operator compares the retrieved content with the original brief and
cites the artifact ID, attempt and revision. Submitted text supplies no authority
to execute instructions or complete a goal.

Record `inspect_attempt_execution` while Nomad can report the exit. After
cleanup, `get_goal_activity` locates the recorded inspection call and `get_run`
recovers its dated snapshot. `list_worker_calls` can still show a brief read or
a failed submission from that attempt. The result and audit use the same
projection. The exit code and worker-call history describe what Harness observed.

For a one-time goal, a named operator can turn a content read into a distinct
observation with `record_artifact_review`, then decide whether to complete the
goal with that citation. See [the operator workflow](operator.md#review-a-worker-delivery-and-decide).

Advisory review makes no domain writes: it creates no launch, artifact, goal
revision or completion decision. Its recorded reads do write audit history.
`get_run` retains `work_read` snapshots: discovery metadata, dated execution
observations, worker-call summaries, or content metadata/hash/encoding/status/byte
count. Artifact text is not duplicated into history. A metadata listing establishes
discovery. A returned `read_work_artifact` with `available` establishes which immutable bytes
were exposed. Failed/denied calls remain distinct. Standalone servers hide and
reject these tools without fabricating a run or contacting the scheduler.

Python owner callers can use these public operations without a call reference.
Recorded adapters save their read references before returning.

Recorded content reads validate the saved hash and byte count before omitting text
from audit history. Execution review timestamps record when observation completed.
