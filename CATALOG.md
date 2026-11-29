# CLI command catalog

Run `make setup` from the repository root, then activate the environment with
`source .venv/bin/activate`. This catalog uses `operator` throughout.
`harness-operator` is an equivalent executable. From the repository root you
can also run commands with `uv run --package harness-operator operator`.
Add `--help` to any command or group to see its options.

## Codex

| Command | What it does |
| --- | --- |
| `operator register` | Starts Codex device sign-in and displays the verification link and one-time code. |
| `operator ask --operator NAME [--workspace PATH] [--trace-file PATH] [MESSAGE]` | Starts one recorded local session with all existing operator MCP tools under the selected active registration. Registration supplies authority without issuing grants. |
| `operator ask [--trace-file PATH] [MESSAGE]` | Opens an advisory session and prints its reply. The optional flag saves the Codex event stream, including MCP calls, to a new file. |
| `operator ask --completion-grant GRANT_ID [--trace-file PATH] [MESSAGE]` | Opens a session that can complete the specific subgoal covered by the active grant. |
| `operator ask --workspace PATH --launch-grant GRANT_ID --launch-config PATH [MESSAGE]` | Opens a recorded session that may launch the single prepared attempt covered by that exact grant and owner runtime configuration. |
| `operator ask --definition-grant GRANT_ID [--trace-file PATH] [MESSAGE]` | Opens a session that can create top-level goals, create draft children under one parent, plan a goal tree, or revise one goal, according to its grant. |

Today, `operator ask` can read goals with `list_goals`, `get_goal_tree` and
`get_goal_progress`. Advisory and delegated sessions can inspect goal timelines
and earlier runs with `get_goal_activity` and `get_run`. Both tools require a
recorded run and save references to the records they expose.
The assistant can weigh the evidence, suggest completion or ask what
is missing. To act on its advice, the local owner uses `operator goal complete`.
Named registration approves all existing operator MCP tools for named local sessions. Select it with `operator ask --operator NAME`; plain ask sessions remain advisory. `operator ask --workspace PATH` selects
the same explicit destination for call history, launch authority and work. A run
binds either one operator registration or one completion, definition, delegation or launch grant. Names must identify exactly one active operator in the selected owner scope. Local workspace access is the trust boundary; unregistering denies later writes from open named sessions. [Named sessions and Kiro configuration](docs/operator.md#register-once-and-save-goals)

Before starting each run, `operator ask` imports the committed Harness skill
catalog into the selected workspace. A recorded session can discover descriptions
with `list_skills()` and choose exact instructions with `read_skill(id, revision)`.
An invalid catalog stops startup before a run is created. Inspect
`operator run show RUN_ID` for the skill revisions each call listed or read. [Skill catalog and provenance](docs/operator.md#plan-with-versioned-skills)

The delegated session exposes
`complete_goal(goal_id, expected_revision, evidence_ids, rationale)`.
Harness derives the actor from the registration or grant bound at startup and returns the saved
decision with its citations. The operator decides when the evidence is sufficient.
The session's registration or exact scoped grant is checked again on every completion call.

Scoped-grant callers select one definition action per session; named local sessions can use all existing operator writes. MCP discovery reflects the
session’s current registration or scoped authority. The model rechecks it inside every write transaction.

- `create_goal` saves a top-level goal and defaults to `draft`.
- `create_subgoal` takes a parent ID, expected parent revision, retry key, title
  and success criteria. Each new key can save one direct draft child.
- `revise_goal` takes the current `expected_revision` of the granted goal.
- A planning grant exposes both `create_goal` and `create_subgoal`. Its
  `create_subgoal` accepts any parent saved under that same grant, at any depth
  and in any later session bound to it. The operator decides whether to add children.

Creation retry keys belong to the numeric operator registration across its named runs, or to the exact grant for scoped sessions. Both creation tools return the original revision 1 result on an identical
authorized retry. On conflict, read the current definition and activity before
deciding how to proceed.

`operator ask` records Harness MCP activity in the workspace database. The
two history commands read its typed references and outcomes without requiring
`--trace-file`. [HTTP and CLI activity contract](docs/http-api.md#operator-activity)

## Workspace users and operators

These commands use the current workspace database and print JSON. Every operator
record has one owner. The default owner is the protected system user `admin` (ID 1). Use the numeric IDs returned by creation commands for subsequent operations.
See how each entry point determines the target, owner and caller in [Identity and attribution](TERMINOLOGY.md#identity-and-attribution).

| Command | What it does |
| --- | --- |
| `operator user create USERNAME [--name DISPLAY_NAME]` | Creates a user and returns the generated ID. The display name defaults to the username. |
| `operator user get USER_ID` | Gets a current user by ID. |
| `operator user list` | Lists current users. |
| `operator user update USER_ID --name DISPLAY_NAME` | Updates the display name and preserves the user ID. |
| `operator user delete USER_ID` | Marks the user as deleted. The command rejects `admin` and users who still own a registered operator. |
| `operator register NAME [--user USER_ID] [--mission TEXT]` | Registers a named operator and returns its numeric ID. |
| `operator get OPERATOR_ID` | Gets a registered operator and its owner. |
| `operator list [--user USER_ID]` | Lists registered operators, optionally filtered by owner. |
| `operator unregister OPERATOR_ID` | Marks the operator as deleted and releases its open goal assignments. |

Both deletion commands return the record with its `deleted_at` timestamp.
Get and list show active records. The database retains deleted user IDs,
operator ownership, and assignment history.

## Workspace goals

`operator goal` and `operator run show` call `GoalAPI` for the current workspace,
which uses `.harness/goals.sqlite3` in the current working directory. Message-based
creation uses Codex to draft the goal before the CLI saves it through `GoalAPI`.
Explicit creation and the other workspace commands print JSON.

| Command | What it does |
| --- | --- |
| `operator goal create [MESSAGE]` | Saves a Codex-generated draft and prints its ID, goal kind, assessment type, and any clarification question. |
| `operator goal create --title TITLE [--parent GOAL_ID] [FIELDS]` | Creates an active goal. Supply a parent ID to create a subgoal. |
| `operator goal list` | Lists saved goals in this workspace. |
| `operator goal show GOAL_ID` | Shows the current goal. Add `--tree` for its descendants and current completion decisions, or `--history` for revision creation times, evidence recorded under each revision, and saved decisions. |
| `operator goal history GOAL_ID` | Shows revisions, observations, decisions and run calls linked by a resolved target or returned goal. |
| `operator run show RUN_ID` | Shows one operator run with its identity, timing, outcome, ordered calls, returned references and revision or decision links. |
| `operator goal revise GOAL_ID FIELDS` | Updates the supplied fields and appends a revision when the definition changes. Use `--title TITLE` to rename the goal. |
| `operator goal observe GOAL_ID --retry-key KEY [--reported-date YYYY-MM-DD] EVIDENCE` | Records an owner confirmation or owner-supplied reference. Reuse the key for an identical retry. Use separate keys for intentional reports about the same day. |
| `operator goal progress GOAL_ID [--revision N]` | Assesses the current or selected revision. `evidence` contains every record considered. `days` lists each qualifying date and its supporting IDs. |
| `operator goal complete GOAL_ID --revision N EVIDENCE [--evidence-id ID]...` | Completes the current revision and cites the supplied records from this goal. Returns the saved decision on an identical retry. |
| `operator goal grant-completion GOAL_ID OPERATOR_ID` | Assigns the subgoal with explicit completion authority. Returns a fresh grant `id`, the goal ID and operator ID. |
| `operator goal withdraw-completion GRANT_ID` | Closes that assignment and invalidates sessions bound to the grant. |
| `operator goal grant-create OPERATOR_ID` | This operator may create top-level goals in this workspace until you withdraw the grant. Returns the grant ID and operator ID. |
| `operator goal grant-subgoals PARENT_ID OPERATOR_ID` | Grants repeated creation of direct draft children under the specified parent. Returns the grant ID for `operator ask --definition-grant`. |
| `operator goal grant-planning OPERATOR_ID` | This operator may create top-level goals and draft children under goals it saved with this grant, until you withdraw it. Returns the grant ID (action `plan_goals`) for `operator ask --definition-grant`. |
| `operator goal grant-revision GOAL_ID OPERATOR_ID` | Grants revision of the specified goal. Returns the grant ID, goal ID and operator ID. |
| `operator goal withdraw-definition-grant GRANT_ID` | Withdraws the definition grant and invalidates sessions bound to it. |

For `FIELDS`, use `--desired-outcome`, `--success-criteria`, `--measurement-plan`,
`--assessment-type` (`objective`, `judgment`, or `mixed`), `--duration` (`one_time`
or `standing`), or `--duration-days` (a positive whole number). A revision
requires at least one field or a new title.

Use `--target-distinct-dates N` to count distinct dates confirmed by the owner.
With `--duration-days D`, the inclusive window begins on `--window-start YYYY-MM-DD`
or the goal’s UTC creation date and lasts D calendar days. Without a duration, the rule has no time window. A new report can concern
today in UTC or an earlier date. Future dates are rejected.

For `EVIDENCE`, supply exactly one of `--confirmation TEXT` or `--reference REF`.
A reference keeps its owner-supplied provenance. `complete` returns the statement’s
own evidence ID and the exact set of additional IDs supplied with `--evidence-id`.

Both `operator ask` and message-based `operator goal create` accept a quoted
message, piped input, or a message typed at the prompt.

```sh
operator ask "Which goals are still open?"
operator goal create "Help me track food for seven days."
operator goal create --title "Track food" --duration-days 7
```

## Worker assignments

`WorkAPI.delegate_work` is available through the public Python model only.
The trusted owner grants delegation for one goal with `grant_delegation`;
`GoalAPI.start_run(delegation_grant_id=...)` binds that exact authority. There is
no delegation CLI command or operator MCP tool yet. Existing commands below
retain their command arguments. Run inspection now includes the exact
`delegation_grant_id`, null on other run types, consistently through Python,
HTTP and MCP. [Model delegation](docs/worker-handoff.md#delegate-a-work-item-through-python)

These owner commands use `WorkAPI` and print JSON, except `serve-mcp`, which
runs until interrupted. All accept `operator work --workspace PATH COMMAND`.
The default workspace is the current directory. Related preparation, scratch,
credential, server and artifact operations must select the same workspace.
Create a goal and named operator first. Work creation imports the committed
skill catalog and records exact revisions.

| Command | What it does |
| --- | --- |
| `operator work create --goal-id ID --revision N --operator-id ID --brief TEXT [--skill ID@REVISION]... [--source PATH --base-sha SHA]` | Saves an immutable work item. Supply both source options to record a local Git repository and its exact base commit SHA. Returns the work item ID. |
| `operator work prepare WORK_ITEM_ID --attempt-id ID` | Persists an attempt and returns its `id` and `work_item_id`, plus saved attempt metadata. An identical retry returns the same attempt. Reusing the ID for another work item conflicts. Works offline. |
| `operator work bind-scratch ATTEMPT_ID PATH` | Binds an existing directory to the attempt for MCP file submissions. Resolved directories must be disjoint across attempts. Equal, ancestor and descendant paths conflict. A repeated binding to the same resolved path returns the attempt after checking for overlaps. Another path conflicts. |
| `operator work issue-credential ATTEMPT_ID --output NEW_PATH` | Writes a fresh credential to a new mode-0600 file and returns grant metadata. Preserves existing files. Replaces any active grant with the new grant. |
| `operator work grant-launch ATTEMPT_ID --operator-id ID` | Issues a distinct attempt-scoped launch grant to a registered operator, tied to its work item and goal revision. |
| `operator work withdraw-launch GRANT_ID` | Withdraws the exact launch grant. Regranting requires a fresh session. |
| `operator work revoke-credential ATTEMPT_ID` | Revokes the active grant. Existing connections and saved-result retries recheck authority. |
| `operator work serve-mcp [--host ADDRESS] [--port PORT] [--allowed-host HOST]...` | Serves authenticated worker MCP at `/mcp`. Defaults to `127.0.0.1:8001`. Use Ctrl-C or SIGTERM to stop. |
| `operator work show ATTEMPT_ID` | Calls `WorkAPI.get_attempt_details` to read persisted `attempt`, `work_item`, worker MCP `calls` and saved `artifact` metadata in one SQLite read snapshot. Runtime fields may be null. `trace_path` is null. |
| `operator work artifact GOAL_ID --output NEW_PATH` | Copies the latest saved artifact for the goal into a new file and returns metadata. Preserves existing output files. Works after scratch cleanup and credential revocation. |

See the [worker handoff guide](docs/worker-handoff.md) for preparation, credentials, rendering and artifact recovery.

Worker MCP exposes `get_work_brief()`, `list_skills()`,
`read_skill(id, revision)` and `submit_work_result(relative_path)`. Each request
uses its Bearer credential to establish the attempt and exact grant. Delegated
workers can discover the owner's current skill catalog and choose which exact
revisions to read; brief hints remain optional. Owner-created work items retain
their explicit revision restrictions. Every skill read is scoped and audited
with its ID and revision. The first successful submission saves independent
bytes with the attempt, goal revision, operator and grant. An authorized retry
of that path returns the original artifact after scratch changes or cleanup.
Another path conflicts. Goal completion remains a separate decision.

## Public Python and HTTP interfaces

Import public names from `harness_api`; models own authority, validation,
persistence and transactions. See [HTTP routes and activity](docs/http-api.md)
for the FastAPI contracts and [identity and attribution](TERMINOLOGY.md#identity-and-attribution).

| Interface | Purpose |
| --- | --- |
| `UserAPI`, `OperatorAPI` | Workspace accounts, registered operators, assignments and unregistration. |
| `GoalAPI` | Goals/revisions, observations, assessments, decisions, grants, operator runs and call history. |
| `SkillAPI`, `read_skill_catalog` | Committed catalog import, exact revision reads and their provenance. |
| `WorkAPI` | Immutable work items, delegated creation, attempts, scratch bindings, credential grants, worker calls and saved artifacts. |
| `WorkAPI.grant_launch/withdraw_launch_grant/launch_attempt/get_attempt_launch` | Owner-managed launch authority, recorded-call admission with trusted `PreparedLaunch` inputs, and durable original outcome lookup. Replay never registers another job. [Launch walkthrough](docs/worker-handoff.md#launch-through-a-recorded-operator-session) |
| `WorkAPI.get_goal_work/review_attempt_execution/read_work_artifact` | Discover original briefs and exact deliveries by goal, inspect one attempt and read saved UTF-8 content after cleanup. [Review walkthrough](docs/worker-handoff.md#review-a-saved-delivery-from-its-goal) |
| `WorkAPI.bind_attempt_execution/inspect_attempt_execution` | Save an attempt's intended Nomad cluster/job before submission and inspect that destination after reopening the workspace. [Caller walkthrough](docs/worker-handoff.md#save-the-destination-before-submitting) |
| `NomadWorkerAttempt`, `NomadWorkerRuntimeBinding`, `render_nomad_worker_job` | Pure worker job rendering from explicit selection and prepared bindings; no database, credential lookup or dispatch. [Inputs](docs/worker-handoff.md#render-a-nomad-worker-job) |
| `NomadBackend.start_worker(attempt, runtime_binding)` | Submit the complete rendered worker job with the allocation guard; return the binding's job ID for `inspect`/`stop`. [Submission contract](docs/worker-handoff.md#submit-a-prepared-worker-job) |
| `NomadBackend.inspect_worker(attempt, runtime_binding)` | Read-only inspection against the full prepared-input fingerprint, checked on both the job and allocation's embedded job. Uses the shared inspector and never registers. |
| `WorkloadSpec`, `NomadBackend.start/inspect/stop` | Submit and observe the separate digest-pinned workload contract on a caller-selected cluster. [Local Nomad](docs/local-nomad.md) |

The renderer remains pure. Trusted Python worker submission now connects it to
Nomad; generic `WorkloadSpec` submission retains its existing contract. The trusted
caller assigns one cluster and job ID per attempt and reuses both after a timeout
or lost reply. `stop` refuses jobs without recognized Harness bookkeeping.
Recorded operator MCP now exposes `launch_attempt(attempt_id)` for one prepared
attempt under an exact launch grant. It requires an explicit workspace, recorded
run and trusted runtime configuration; advisory and standalone invocation is
denied before any scheduler request. There is no operator work-delegation MCP
tool yet. Launch admission prevents a second dispatch after collection or a lost
reply, while raw backend submission retains its separate trusted-caller contract.

## MCP tools

The standalone operator server runs with
`uv run --package harness-mcp harness_mcp`. Worker MCP is served separately by
`operator work --workspace PATH serve-mcp`; its Bearer credential fixes the
attempt and exact grant.

| Surface | Callable tools and authority |
| --- | --- |
| Operator reads | `list_goals`, `get_goal_tree`, `get_goal_progress`, `list_skills`, `read_skill` |
| Recorded work review | `get_goal_work(goal_id)`, `inspect_attempt_execution(attempt_id)`, `read_work_artifact(artifact_id)`; owner-visible reads requiring a recorded run, available in advisory sessions without write grants. Audit identifies exact saved artifacts; review makes no domain writes. |
| Recorded-run history | `get_goal_activity`, `get_run`; require a recorded run and audit returned references |
| Definition grants | `create_goal`, `create_subgoal`, `revise_goal`; only the exact granted action/target. A planning grant exposes `create_goal` and `create_subgoal` under goals that grant saved |
| Launch grants | `launch_attempt(attempt_id)`; recorded run, exact active attempt grant and current goal revision; trusted prepared inputs supplied at startup |
| Completion grants | `complete_goal`; exact subgoal, current revision, citations and rationale |
| Worker | `get_work_brief`, `list_skills`, `read_skill`, `submit_work_result`; credential-bound attempt authority |

## Make targets

| Target | Purpose |
| --- | --- |
| `make setup` | Install locked workspace/development dependencies, including wheel-test preparation. |
| `make api` | Run FastAPI on `127.0.0.1:8000`. |
| `make check`, `make format` | Check lint/formatting, or apply formatting. |
| `make test` | Run offline package tests, including the installed API wheel and worker entrypoints. |
| `make test-live` | Run signed-in operator acceptance separately. |
| `make test-live-extended` | Alias for `test-live`; retained contract. |
| `make worker-image [WORKER_IMAGE=TAG]` | Build the Codex image from `workers/Dockerfile`. [Both worker builds](docs/worker-handoff.md#build-worker-images) |
| `make nomad-server`, `make nomad-agent` | Start the local server, then the Docker-capable host client. |
| `make nomad-up` | Start both cluster components. [Prerequisites](docs/local-nomad.md) |
| `make test-nomad` | Start/reuse the local cluster and test deterministic workloads through `NomadBackend`. |
| `make nomad-down` | Stop this checkout's client and remove its Compose server **and data volume**, discarding local Nomad state. |

The launcher also supports `infra/nomad/cluster.sh identity` for diagnostics and
`assert-down` for cold-start/teardown checks. Use a disposable checkout for
acceptance, check the reserved ports, and leave an existing developer cluster
running. [Transition and state-loss warning](docs/local-nomad.md#directory-transition-and-data-loss)
