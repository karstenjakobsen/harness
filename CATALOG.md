# Command catalog

Entry points are the [MCP servers](#mcp-tools), the
[Python and HTTP interfaces](#public-python-and-http-interfaces), the
[Make targets](#make-targets) and the [Nomad launcher](#nomad-launcher).

Run `make install`, then activate `.venv` with `source .venv/bin/activate`.
[Register a workspace operator and connect your agent](docs/operator.md#connect-kiro-over-local-stdio).

## MCP tools

Operator server: `python -P -m harness_mcp.server --workspace PATH --operator NAME`.
Named startup imports the committed skill catalog and opens one recorded run.
Use `--launch-config PATH` for owner-prepared launch references or `--run-id ID`
to attach a caller-managed run. `--workspace` defaults to the current directory.

Worker server:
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
| `make setup` | Run `python infra/setup.py` after `make install`; pass options with `SETUP_ARGS`, e.g. `make setup SETUP_ARGS="--worker codex"`. Prepare local workers for a workspace: Nomad, worker images and worker MCP (via `infra/worker/compose.yaml`), runtime files and the `planner` operator. See [worker setup](docs/worker-handoff.md#set-up-a-local-worker-runtime). |
| `make reset-full-env` | Run `python infra/reset_env.py` (options via `RESET_ARGS`, e.g. `--workspace DIR`) to undo `make setup`: remove the worker MCP Compose project, run `make nomad-down` (deletes cluster and registry volumes) and delete workspace runtime state and the dev database. Keeps `.harness/credentials`. Then run `make setup SETUP_ARGS=--replace`. |
| `make codebase-memory-setup` | Install the optional [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) developer tool into `.harness/codebase-memory`. Requires network access. |
| `make codebase-memory-run` | Run its local MCP server over stdio; configure a development MCP client to run `make -s -C /path/to/harness codebase-memory-run`. The tool keeps its index in its own user cache. It is separate from the operator. |
| `make api` | Run FastAPI on `127.0.0.1:8000`. |
| `make check`, `make format` | Check lint/formatting, or apply formatting. |
| `make reset-db` | Delete the dev database `.harness/goals.sqlite3`; the next start recreates it from `schema.sql`. Stop the API first. |
| `make kiro-clean` | Install dependencies, delete the dev database, register `planner` in a fresh database and launch Kiro with the local MCP config. |
| `make test` | Run offline package tests, including the installed API wheel and worker entrypoints. |
| `make test-nomad` | Start/reuse the local cluster and test deterministic workloads through `NomadBackend`. |
| `make worker-image [WORKER_IMAGE=TAG]` | Build the Codex image from `infra/worker/Dockerfile.codex`. [Both worker builds](docs/worker-handoff.md#build-worker-images) |
| `make nomad-server`, `make nomad-agent` | Start the local server, then the Docker-capable host client. |
| `make nomad-up` | Start both cluster components. [Prerequisites](docs/local-nomad.md) |
| `make nomad-down` | Stop this checkout's client and remove its Compose server **and data volume**, discarding local Nomad state. |

## Nomad launcher

`infra/nomad/cluster.sh` backs the `nomad-*` targets (`server`, `agent`, `down`)
and also supports `identity` for diagnostics and `assert-down` for
cold-start/teardown checks. Use a disposable checkout for acceptance, check the
reserved ports, and leave an existing developer cluster running.
[Transition and state-loss warning](docs/local-nomad.md#directory-transition-and-data-loss)
