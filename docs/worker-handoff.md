# Worker handoff

## Build worker images

Run these commands from the repository root:

```sh
make worker-image WORKER_IMAGE=harness-codex-worker:local
docker build --provenance=false --tag harness-kiro-worker:local --file workers/Dockerfile.Kiro .
```

The two Dockerfiles pin their base images by digest. Both install
`harness-worker run --attempt-id ID` and the shared runtime from `workers/`.
Codex runs as `codex`; Kiro runs as `agent`. The runtime supplies the explicit
UID:GID, prepared writable workspace and private read-only runtime resources.
Provider authentication and the worker MCP credential are separate authorities.
The Codex worker uses `danger-full-access`, with isolation supplied by the
container user, mounts and Docker security profiles. Image builds start no AI
session and do not require provider credentials.

Codex supports saved login (`auth-json`) and API-key authentication. Kiro supports
API keys and explicit model/effort selection. Existing worker entrypoint behavior,
including Kiro's brief-only probe option, is retained; that probe is not an input
to the production renderer. Worker image builds do not establish a live handoff.

## Render a Nomad worker job

`render_nomad_worker_job(attempt, runtime_binding)` is a pure public Python
function in `harness_api`. It returns a Nomad job envelope; it does not submit
the job, open a workspace database, inspect an image, read credentials or start
a worker. Its Jinja template is included in the API wheel, with Jinja declared
as a runtime dependency. It works without this checkout.

| Input | Fields and meaning |
| --- | --- |
| `NomadWorkerAttempt` | `attempt_id` and an optional explicit `worker`, `model`, `effort` selection. An absent selection preserves Codex saved-login behavior without inventing model or effort defaults or emitting launch-selection environment variables. |
| `NomadWorkerRuntimeBinding` | `job_id`, digest-pinned `image`, numeric `user` as UID:GID, prepared `workspace_volume` and `runtime_volume`, worker-reachable `mcp_url`, provider `auth`, and optional `provider_variable`. All host-dependent values are supplied explicitly. |

The runtime binding supplies job ID/name, image, task user, volume sources,
MCP endpoint and provider auth. Attempt selection supplies the attempt ID
and explicit worker/model/effort environment. The adapter derives the
worker bootstrap and provider template from that selection and delivery binding.
The packaged Jinja owns the batch task/group layout, resource defaults, disconnect,
restart and reschedule policies. Host networking, literal shell arguments and
the writable workspace/read-only runtime mounts are fixed worker configuration.

Both input types and the function are exported from `harness_api`. Provider
`auth` is `auth-json` or `api-key`. A file delivery uses `/runtime/auth.json` or
`/runtime/provider-key`; a Codex API key can instead come from the named Nomad
Variable's `api_key` item, rendered once with mode `0600`. Worker MCP uses its
separate `/runtime/credential`. References describe already prepared runtime
resources. The runtime resolves owner credential identity; selecting two owner
accounts staged at the same file path need not change the job. Changing file
delivery to a Nomad Variable changes the bootstrap and template; changing the
variable path changes the template reference.

Attempt IDs use the same rule as `WorkAPI`: 1–128 ASCII letters, digits, dots,
underscores or hyphens, starting with a letter or digit. Workspace and runtime
volume references must differ. Runtime preparation must also ensure that distinct
references resolve to separate host directories.

MCP endpoints require HTTP(S), a host and a valid nonzero port when supplied,
with no embedded credentials or whitespace. Host-dependent bindings are explicit;
the renderer does not select a default endpoint.

The renderer omits experiment metadata and probe flags. The brief and skill hints
stay in Harness and are fetched through MCP. Trusted Python submission is available
through `NomadBackend.start_worker`; generic `start(run_id, WorkloadSpec)` is
unchanged. There is no operator launch tool that prepares resources and decides
when an attempt should run.

The package tests cover rendering behavior. One installed-wheel test loads the
packaged Jinja outside the checkout, with database, network, subprocess and
credential reads unavailable. Ordinary `make setup` prepares its locked build
backend and runtime dependency artifacts; the isolated wheel environment is
populated directly from `uv.lock` and contains no editable workspace packages.

## Submit a prepared worker job

After the trusted caller has prepared and authorized resources, use the exported
API types and selected cluster:

```python
from harness_api import NomadBackend

backend = NomadBackend("http://127.0.0.1:14646")
handle = backend.start_worker(attempt, runtime_binding)
status = backend.inspect(handle)
backend.stop(handle)
```

`attempt` is a `NomadWorkerAttempt`; `runtime_binding` is a
`NomadWorkerRuntimeBinding` as described above. The backend performs no resource,
repository, credential or model discovery, opens no workspace database and grants
no domain authority. The caller supplies already-prepared volume references,
private bootstrap files and any Nomad Variable delivery. Work-item, attempt/grant
persistence and the decision to launch remain outside the scheduler adapter.

**The trusted caller assigns one cluster and job ID per attempt and reuses both
after a timeout or lost reply.** The returned handle equals
`runtime_binding.job_id`, unchanged. Supported IDs start with an ASCII letter or
digit and contain only ASCII letters/digits, dots, underscores or hyphens;
invalid IDs fail before registration. Using the same attempt ID with a different
job ID or cluster can start another worker. Persisting that binding belongs to a
future domain launch operation.

Submission retains the renderer's task and adds the original-allocation prestart
guard plus scheduler metadata. Worker bookkeeping records the attempt ID, job ID,
`harness_execution_version: worker-1` and `harness_spec_sha256`. The fingerprint
covers the complete desired job, guard and version using canonical JSON, excluding
only its own field. It reads no credential contents. Two owner credentials staged
at the same file reference can produce identical jobs; changing delivery, a
variable path, model, mounts or other effective configuration changes identity.
These scheduler records are not new Harness domain audit events.

Registration is create-only. An identical request retrieves the retained job
without restarting it, including after completion or stop. A changed request,
foreign job or incompatible bookkeeping raises `WorkloadConflictError` and leaves
the retained job untouched. A definite HTTP rejection such as 401 or 403 remains
a rejection when its response body is truncated; it triggers no recovery read.
For an interrupted reply eligible for recovery, the backend checks the same job
ID. `StartOutcomeUnknown` means it could not confirm the outcome: retry
the original attempt/binding against the same cluster, rather than changing the
job ID. No automatic execution retry or fallback cluster is used. Recovery is
limited to retained Nomad records; there is no durable execution ledger or
exactly-once guarantee after purge/garbage collection.

`inspect` reports the original allocation's `workload` outcome. Guard-task or
replacement exit codes cannot establish success. Lost or replacement allocations
remain uncertain. `stop` uses the fetched job's recognized Harness bookkeeping
before any delete request, rejecting foreign jobs with `WorkloadConflictError`.
It supports recognized legacy generic Harness jobs as well as worker jobs and is
repeatable; stopping does not purge retained scheduler records.

## Delegate a work item through Python

`WorkAPI.delegate_work(goal_id, expected_revision, brief,
workspace_input, retry_key, *, call)`. The trusted owner uses
`WorkAPI.grant_delegation(goal_id, operator_id)` and binds a recorded run through
`GoalAPI.start_run(delegation_grant_id=grant["id"])`. Record its `delegate_work`
call with `GoalAPI.start_tool_call`, supplying the target goal and revision.
Pass that trusted `CallReference` to the work operation; the operator and grant
come from the recorded run. Select the same database path for both models.

`WorkspaceInput(source_path=None, base_sha=None)` requests an empty workspace.
A repository request requires an absolute source path and full commit SHA.
Saving it reads no repository and authorizes no access; launch must establish
that authorization separately. Delegation saves an immutable assignment and
creates zero attempts. There is no delegation CLI command or MCP tool yet.

The returned item adds `delegation_grant_id` and `committing_call`. Inspect it
with `WorkAPI.get_work_item` or `list_work_items`, and follow the call through
`GoalAPI.get_run`. Each call can commit at most one work item. To recover a lost
reply, record a new call and reuse the same retry key and assignment inputs.
History preserves the original committing call and identifies the retrieving
call. Authority and the current revision are checked again on every replay.
If the revision changed, replay is rejected; inspect history to find the saved
item. Withdraw the grant with `WorkAPI.withdraw_delegation`; a replacement
grant requires a new run.

Record a returned reply separately with `GoalAPI.finish_tool_call(call,
"returned", returned_work_item_id=item["id"])`. The work item's commit link
survives even if that step is interrupted. Python, HTTP and MCP run reads share
the `OperatorRun` response, including `delegation_grant_id` (null for other
runs). `WorkDelegationRun` remains a compatibility name for that shared type.

Delegated workers can discover the workspace owner's current skill catalog and
choose which exact revisions to read. Brief hints are optional; delegation takes
no skill-selection argument. Catalog imports update that permission, including
for items saved before import: a removed or superseded revision is no longer
readable unless explicitly assigned. Owner-created work items keep their pinned
skill restrictions. Successful worker reads record the skill ID and revision
with the attempt and credential grant, preserving earlier audit after updates.

`GoalAPI.get_run_write_action` reports `delegate_work` while the run's exact
grant remains active, and returns `None` after authority ends or the run finishes.

The POC schema is unversioned. After an incompatible schema change, use a fresh workspace.

## Prepare an attempt and hand off a file

Preparation persists an attempt ID and work item binding. The same ID and work
item return the original attempt. Another work item under that ID conflicts.
Preparation works offline with Python, the installed CLI and Git for skill
catalog import. The manual MCP handoff below uses zero model sessions.

Run this Bash sequence from the repository root after `make setup`. It uses a
new workspace, parses the returned IDs and keeps the credential outside scratch.
Choose an available loopback port for `serve-mcp`.

```sh
source .venv/bin/activate
operator_cli="$(command -v operator)"
workspace="$(mktemp -d)"
attempt_id=manual-1
json_field() { python -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }

cd "$workspace"
operator_id="$("$operator_cli" register Builder | json_field id)"
"$operator_cli" goal create --title "Prepare a real file" > goal.json
goal_id="$(json_field id < goal.json)"
revision="$(json_field revision < goal.json)"
work_id="$("$operator_cli" work --workspace "$workspace" create \
  --goal-id "$goal_id" --revision "$revision" --operator-id "$operator_id" \
  --skill worker-handoff@1 --brief "Write a real result.txt." | json_field id)"
"$operator_cli" work --workspace "$workspace" prepare "$work_id" --attempt-id "$attempt_id"
"$operator_cli" work --workspace "$workspace" prepare "$work_id" --attempt-id "$attempt_id"
"$operator_cli" work --workspace "$workspace" show "$attempt_id"

mkdir "$workspace/scratch"
"$operator_cli" work --workspace "$workspace" bind-scratch "$attempt_id" "$workspace/scratch"
"$operator_cli" work --workspace "$workspace" issue-credential "$attempt_id" \
  --output "$workspace/worker.credential"
# Issuance creates a new mode-0600 file and prints only grant metadata.
"$operator_cli" work --workspace "$workspace" serve-mcp --port 8001 > worker-mcp.log 2>&1 &
mcp_pid=$!
cleanup() {
  trap - EXIT
  "$operator_cli" work --workspace "$workspace" revoke-credential "$attempt_id"
  kill "$mcp_pid"
  wait "$mcp_pid" || [ "$?" -eq 143 ]
}
trap cleanup EXIT
```

With that server running, this protocol client reads the assignment, writes a
real file and submits it. It uses the MCP and HTTP clients installed by
`make setup`. The client waits for the server to become ready. The credential
stays in the private file and HTTP header.

```sh
python - "$workspace" <<'PYCLIENT'
import asyncio
import sys
from pathlib import Path

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def handoff():
    endpoint = "http://127.0.0.1:8001/mcp"
    async with httpx.AsyncClient(trust_env=False, timeout=0.5) as probe:
        for _ in range(150):
            try:
                if (await probe.get(endpoint)).status_code == 401:
                    break
            except httpx.TransportError:
                pass
            await asyncio.sleep(0.1)
        else:
            raise RuntimeError("Worker MCP did not become ready")
    workspace = Path(sys.argv[1])
    credential = (workspace / "worker.credential").read_text()
    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {credential}"}, trust_env=False,
    ) as http:
        async with (
            streamable_http_client(endpoint, http_client=http) as (reader, writer, _),
            ClientSession(reader, writer) as session,
        ):
            await session.initialize()
            brief = await session.call_tool("get_work_brief", {})
            assert not brief.isError
            print(brief.structuredContent)
            (workspace / "scratch/result.txt").write_text("A real file.\n")
            saved = await session.call_tool("submit_work_result", {"relative_path": "result.txt"})
            assert not saved.isError
            print(saved.structuredContent)

asyncio.run(handoff())
PYCLIENT

rm -- "$workspace/scratch/result.txt"
rmdir "$workspace/scratch"
"$operator_cli" work --workspace "$workspace" artifact "$goal_id" --output "$workspace/recovered.txt"
cat "$workspace/recovered.txt"
"$operator_cli" work --workspace "$workspace" show "$attempt_id"
cleanup
trap - EXIT
```

Revocation takes effect on every request, including an existing MCP connection
and artifact submission retries. Issuing a replacement into a new private file
invalidates the previous credential. An existing output file is preserved.
After an interrupted issuance, use the saved file or issue a replacement to a
new file. The owner can retrieve saved artifacts after revocation and scratch
cleanup. `show` reads persisted work, attempt, call and artifact data. Runtime
fields can be null and `trace_path` is null.

Scratch directories must be disjoint across attempts. Binding resolves symlink
aliases and rejects equal, ancestor or descendant directories inside the write
transaction. `show` uses `WorkAPI.get_attempt_details` to read the complete
inspection result from one SQLite snapshot during concurrent submissions.

`work create --source /absolute/local/repository --base-sha FULL_COMMIT_SHA`
records checkout input. The person launching the workload prepares its isolated
checkout, mounts scratch at `/workspace` and provides model access when needed.
`serve-mcp --host ADDRESS --allowed-host HOST` supports an explicitly reachable
endpoint. Every worker request requires its attempt credential. Worker tools are
`get_work_brief`, `list_skills`, `read_skill` and `submit_work_result(relative_path)`.
The public model rechecks the exact grant, operator, goal revision and permitted
skill revisions. Artifact bytes, metadata and attribution are saved together. The first
successful save stays authoritative on an authorized same-path retry after
scratch changes or cleanup. Another path conflicts. Files are limited to 16 MiB,
and submission validates regular files and path containment.

The generic image remains buildable with `make worker-image`. It uses the pinned
`ghcr.io/icoretech/codex-docker:0.166.0@sha256:c0568397f66fb8cc22c541fbafe26948da5000d24770b0ac2e918517dfc02615`
base and `harness-worker run --attempt-id ID`. External execution supplies
`HARNESS_WORKER_ATTEMPT_ID`, `HARNESS_WORKER_MCP_URL`, `HARNESS_WORKER_TOKEN`,
the writable workspace and the worker's model access. The attempt ID identifies
the assignment, and the credential establishes authority. Goal review remains a
separate decision after submission.

`make test` includes the subprocess CLI and real HTTP handoff acceptance with
Docker, Nomad and Codex unavailable. `make test-live` runs the signed-in operator
scenarios for plans, progress, delegation, history, skills and HTTP attribution.
`make test-live-extended` invokes the same signed-in suite.
