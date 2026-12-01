# Command catalog

Entry points: the [operator CLI](#operator-cli), the [MCP servers](#mcp-tools), the
[Python and HTTP interfaces](#public-python-and-http-interfaces), the
[Make targets](#make-targets) and the [Nomad launcher](#nomad-launcher).

## Quick start

Run `make install`, then activate `.venv` with `source .venv/bin/activate`.
`operator` and `harness-operator` are equivalent executables. From the repository
root, `uv run --locked --package harness-operator operator` also works.
`operator --help` is the public command inventory for `register`, `ask`, `call` and `setup`.

## Operator CLI

All commands accept `--workspace PATH`, defaulting to the caller's working
directory. The database is `.harness/goals.sqlite3` beneath that destination.
The CLI always uses the built-in owner `admin` and does not contact the HTTP API.

| Command | What it does |
| --- | --- |
| `operator setup [--workspace PATH] [--worker kiro\|codex] [--model MODEL --effort EFFORT] [--replace]` | Prepares local workers and registers `planner` if missing. Builds both images, captures the selected image's model catalog without credentials or networking, and saves validated defaults. Verifies Nomad and worker MCP. `--replace` permits changing saved runtime, defaults or supplied keys. Reruns preserve existing preferences and registration. |
| `operator register NAME [--workspace PATH] [--mission TEXT]` | Returns the active registration as JSON. An identical repeat returns the same numeric ID. A different mission for an active name conflicts. |
| `operator ask [--operator NAME] [--workspace PATH] [--trace-file PATH] [--launch-config PATH] [MESSAGE]` | Starts one recorded Codex conversation. A named session may use its operator MCP tools; plain ask remains advisory. Accepts a quoted message, piped input or a prompted message. |
| `operator call --operator NAME [--workspace PATH] --list` | Discovers tools from the shipped named stdio server and prints JSON with tool names, input schemas and metadata. Starts no AI session. Cannot be combined with a tool or `--json`. |
| `operator call --operator NAME [--workspace PATH] [--launch-config PATH] TOOL [--json OBJECT]` | Invokes one operator MCP tool with the supplied JSON object, defaulting to `{}`. Prints its structured result as JSON, or the MCP result envelope when there is no structured result. |

```sh
operator register planner
operator call --operator planner --list
operator call --operator planner create_goal --json '{"title":"Write hello.py","retry_key":"hello"}'
operator call --operator planner get_goal_tree --json '{"goal_id":1}'
operator call --operator planner delegate_work --json '{"goal_id":1,"expected_revision":1,"brief":"Write hello.py and submit it.","workspace_input":{"source_path":null,"base_sha":null},"retry_key":"hello-brief"}'
operator call --operator planner get_goal_work --json '{"goal_id":1}'
operator ask --operator planner "Review my saved goal and suggest the next step."
```

Use IDs returned by tools in subsequent calls. Successful `register` and `call` stdout is
machine-readable JSON. `setup` prints progress on stderr and a human-readable
summary on stdout. `ask` prints the assistant reply. Invalid JSON, startup failures and tool errors return
nonzero with diagnostics on stderr.

### Behavior

- `call` uses the MCP client library and the same shipped server as external local
  clients. That server owns the recorded run and audits tool invocations. New
  operator tools require no Click changes.
- `ask` requires an installed, signed-in Codex CLI (`codex login --device-auth`);
  registration itself needs no Codex login. The resolved workspace is also the
  working directory for Codex and its operator MCP subprocess, so file reads use
  the selected project.
- A trace file is created exclusively with private permissions and records Codex
  events separately from the reply.
- `--launch-config` passes trusted prepared inputs at server startup; tool
  arguments remain exactly those advertised by MCP.

### Registration and authority

Named startup imports the committed skill catalog and binds the numeric
registration. Registration authorizes existing operator MCP tools, rechecked on
every write. Creation retry keys belong to that registration across runs.
Revocation remains available through `OperatorAPI.unregister_operator` and HTTP;
it invalidates open sessions. Registering the same name afterward creates a new
identity and does not revive old sessions. [Session and authority details](docs/operator.md)

### Out of scope

Owner administration, scoped-grant selection and direct goal/run/work commands are
outside this CLI. Public Python and HTTP operations retain their independent
contracts. [Worker preparation and its separate endpoint](docs/worker-handoff.md)

## MCP tools

Operator server: `uv run --package harness-mcp harness_mcp`. Worker server:
`python -P -m harness_mcp.worker --workspace PATH`; its Bearer credential fixes the
attempt and exact grant.

| Surface | Callable tools and authority |
| --- | --- |
| Operator reads | `list_goals`, `get_goal_tree`, `get_goal_progress`, `list_skills`, `read_skill` |
| Worker options | `get_worker_options()` returns availability, the configured worker/image, observed CLI catalog, model-specific effort levels and workspace defaults. Recorded owner-visible read, including advisory sessions; grants no preparation or launch authority. |
| Recorded work review reads | `get_goal_work(goal_id)`, `inspect_attempt_execution(attempt_id)`, `read_work_artifact(artifact_id)`, `list_worker_calls(attempt_id)`. Owner-visible reads requiring a recorded run, available in advisory sessions. Audit identifies exact saved artifacts and records the worker-call fields returned. |
| Artifact review observation | `record_artifact_review(goal_id, expected_revision, artifact_id, assessment)`. Requires active named registration and a successful content read by that registration. Returns an evidence ID for a one-time goal without changing its status. |
| Recorded-run history | `get_goal_activity`, `get_run`; require a recorded run and audit returned references |
| Goal graph | `get_goal_graph(goal_id)` returns the goal and its descendants to depth 3 as nodes and edges. It covers revisions, work, attempts, launches, saved execution observations, artifacts, evidence, decisions, worker calls, skills, and every call in each linked run. Requires a recorded run; the audit saves the returned node IDs. Also `GET /goals/{goal_id}/graph`. |
| Named registration | All operator tools above and below. `prepare_attempt(work_item_id, retry_key, worker?, model?, effort?)` uses workspace defaults when selection is omitted; model/effort overrides must be supplied together. Invalid pairs are rejected before reservation. Active registration is rechecked on writes. |
| Scoped definition grants | `create_goal`, `create_subgoal`, `revise_goal`; only the exact granted action/target. A planning grant exposes `create_goal` and `create_subgoal` under goals that grant saved. |
| Scoped delegation grants | `delegate_work(goal_id, expected_revision, brief, workspace_input, retry_key)`; recorded run and exact active delegation grant for that goal and current revision. Saves a brief without preparing an attempt. |
| Scoped launch grants | `launch_attempt(attempt_id)`; recorded run, exact active attempt grant and current goal revision. |
| Scoped completion grants | `complete_goal`; exact subgoal, current revision, citations and rationale. |
| Worker | `get_work_brief`, `list_skills`, `read_skill`, `submit_work_result`; credential-bound attempt authority. |

`delegate_work` saves a brief. A named operator can use `prepare_attempt` to
stage it with the workspace runtime and obtain an attempt ID and the resolved
worker/model/effort. Read `get_worker_options` instead of searching runtime files
or scripts for selections. A retry retains the saved selection after defaults change.
`launch_attempt`
takes only that ID and requires a recorded named run or exact scoped launch
grant. It uses saved ready inputs or trusted startup inputs supplied via
`--launch-config`. Launch admission prevents a second dispatch after a lost reply
or collection. [Runtime setup](docs/worker-handoff.md#prepare-and-launch-through-a-named-operator)

## Public Python and HTTP interfaces

Import public names from `harness_api`; models own authority, validation,
persistence and transactions. See [HTTP routes and activity](docs/http-api.md) for
the FastAPI contracts and [identity and attribution](TERMINOLOGY.md#identity-and-attribution).

| Interface | Purpose |
| --- | --- |
| `UserAPI`, `OperatorAPI` | Workspace accounts, registered operators, assignments and unregistration. |
| `GoalAPI` | Goals/revisions, observations, assessments, decisions, grants, operator runs and call history. |
| `SkillAPI`, `read_skill_catalog` | Committed catalog import, exact revision reads and their provenance. |
| `WorkAPI` | Immutable work items, delegated creation, attempts, scratch bindings, credential grants, worker calls and saved artifacts. |
| `WorkAPI.prepare_attempt` | Reserve, provision and record a ready attempt using the selected workspace runtime and a recorded named operator call. |
| `WorkAPI.grant_launch/withdraw_launch_grant/launch_attempt/get_attempt_launch` | Owner-managed launch authority, recorded-call admission with trusted `PreparedLaunch` inputs, and durable original outcome lookup. Replay never registers another job. [Launch walkthrough](docs/worker-handoff.md#launch-through-a-recorded-operator-session) |
| `WorkAPI.get_goal_work/review_attempt_execution/read_work_artifact` | Discover original briefs and exact deliveries by goal, inspect one attempt and read saved UTF-8 content after cleanup. [Review walkthrough](docs/worker-handoff.md#review-a-saved-delivery-from-its-goal) |
| `WorkAPI.bind_attempt_execution/inspect_attempt_execution` | Save an attempt's intended Nomad cluster/job before submission and inspect that destination after reopening the workspace. [Caller walkthrough](docs/worker-handoff.md#save-the-destination-before-submitting) |
| `NomadWorkerAttempt`, `NomadWorkerRuntimeBinding`, `render_nomad_worker_job` | Pure worker job rendering from explicit selection and prepared bindings; no database, credential lookup or dispatch. [Inputs](docs/worker-handoff.md#render-a-nomad-worker-job) |
| `NomadBackend.start_worker(attempt, runtime_binding)` | Submit the complete rendered worker job with the allocation guard; return the binding's job ID for `inspect`/`stop`. [Submission contract](docs/worker-handoff.md#submit-a-prepared-worker-job) |
| `NomadBackend.inspect_worker(attempt, runtime_binding)` | Read-only inspection against the full prepared-input fingerprint, checked on both the job and allocation's embedded job. Uses the shared inspector and never registers. |
| `WorkloadSpec`, `NomadBackend.start/inspect/stop` | Submit and observe the separate digest-pinned workload contract on a caller-selected cluster. [Local Nomad](docs/local-nomad.md) |

Nomad notes:

- The renderer stays pure; `start_worker` connects it to Nomad. Generic
  `WorkloadSpec` submission keeps its own contract, and raw backend submission
  remains a trusted-caller operation.
- The trusted caller assigns one cluster and job ID per attempt and reuses both
  after a timeout or lost reply.
- `stop` refuses jobs without recognized Harness bookkeeping.

## Make targets

Variables: `UV` (default `uv`), `WORKER_IMAGE` (default `harness-worker:slice10`),
`NOMAD_ADDR` (default `http://127.0.0.1:14646`).

| Target | Purpose |
| --- | --- |
| `make install` | Install locked workspace/development dependencies into `.venv`. |
| `make codebase-memory-setup` | Install the optional [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) developer tool into `.harness/codebase-memory`. Requires network access. |
| `make codebase-memory-run` | Run its local MCP server over stdio; configure a development MCP client to run `make -s -C /path/to/harness codebase-memory-run`. The tool keeps its index in its own user cache. It is separate from the operator. |
| `make api` | Run FastAPI on `127.0.0.1:8000`. |
| `make check`, `make format` | Check lint/formatting, or apply formatting. |
| `make reset-db` | Delete the dev database `.harness/goals.sqlite3`; the next start recreates it from `schema.sql`. Stop the API first. |
| `make test` | Run offline package tests, including the installed API wheel and worker entrypoints. |
| `make test-live` | Run signed-in operator acceptance separately, excluding Nomad worker cases. |
| `make test-live-extended` | Alias for `test-live`; retained contract. |
| `make test-nomad` | Start/reuse the local cluster and test deterministic workloads through `NomadBackend`. |
| `make worker-image [WORKER_IMAGE=TAG]` | Build the Codex image from `workers/Dockerfile`. [Both worker builds](docs/worker-handoff.md#build-worker-images) |
| `make nomad-server`, `make nomad-agent` | Start the local server, then the Docker-capable host client. |
| `make nomad-up` | Start both cluster components. [Prerequisites](docs/local-nomad.md) |
| `make nomad-down` | Stop this checkout's client and remove its Compose server **and data volume**, discarding local Nomad state. |

## Nomad launcher

`infra/nomad/cluster.sh` backs the `nomad-*` targets (`server`, `agent`, `down`)
and also supports `identity` for diagnostics and `assert-down` for
cold-start/teardown checks. Use a disposable checkout for acceptance, check the
reserved ports, and leave an existing developer cluster running.
[Transition and state-loss warning](docs/local-nomad.md#directory-transition-and-data-loss)
