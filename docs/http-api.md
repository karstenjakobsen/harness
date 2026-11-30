# HTTP API and activity

## FastAPI

Run `make api` from the workspace root to serve the workspace API. Open
[the API docs](http://127.0.0.1:8000/docs) to try the endpoints.

Use `operator call --operator NAME list_goals` to list the current workspace’s goals. To list goals
from a running HTTP server, request its `/goals` endpoint directly.

```sh
curl --fail --silent --show-error http://127.0.0.1:8000/goals
```

| Method | Path | Operation |
| --- | --- | --- |
| `GET`, `POST` | `/users` | List users or create one with `username` and optional `display_name`. Creation returns the generated numeric `id` |
| `GET`, `PATCH`, `DELETE` | `/users/{user_id}` | Read a user, update their `display_name`, or soft-delete them. Deleting `admin` or a registered operator’s owner returns HTTP 409 |
| `GET`, `POST` | `/operators` | List registered operators, optionally filtered by `owner_user_id`, or register one with `name`, optional `owner_user_id`, and optional `mission` |
| `GET`, `DELETE` | `/operators/{operator_id}` | Read a registered operator or unregister it and release its open assignments |
| `GET` | `/goals` | List goals, optionally filtered by `status` |
| `POST` | `/goals` | Create revision 1 with `status` set to `draft` (default) or `active` |
| `GET` | `/goals/{goal_id}` | Read the latest definition |
| `PATCH` | `/goals/{goal_id}` | Revise the title, outcome, timing, success criteria, or verification method |
| `POST` | `/goals/{goal_id}/observations` | Record a confirmation or reference with a retry key and optional reported date. The HTTP caller is unattributed |
| `GET` | `/goals/{goal_id}/progress` | Assess the optional `revision` with evidence available now |
| `GET` | `/goals/{goal_id}/history` | Read revision timestamps, submissions and saved completions |
| `GET` | `/goals/{goal_id}/history?view=activity` | Read the goal timeline and discover related operator runs |
| `GET` | `/runs/{run_id}` | Read the run identity, timing, outcome and ordered tool calls |
| `GET` | `/skills` | List skills and revisions in the workspace owner’s current catalog |
| `GET` | `/skills/{skill_id}/revisions/{revision}` | Read the exact saved manifest, instructions and source provenance |
| `GET` | `/skills/{skill_id}/revisions/{revision}/reads` | List owner-visible `{run_id, sequence}` pairs for calls that returned the full revision |
| `POST` | `/goals/{goal_id}/completion` | Complete the current `revision` with a confirmation or reference and optional `evidence_ids` |
| `DELETE` | `/goals/{goal_id}` | Soft-delete a leaf and close its assignment. A parent with visible children returns HTTP 409 |

Operator registration is idempotent for the same active owner/name and identical
mission: repeated `POST /operators` returns HTTP 201, the same record and Location.
A different mission for an active name returns 409. Unregistration stays a soft
delete; reusing the name creates a new numeric identity and never revives old sessions.

An identical observation retry returns HTTP 200 with the original evidence ID.
Reusing a saved report’s key with different content returns 409. Submitting a new
observation dated after today in UTC returns 422 and leaves its retry key available.
A stale completion revision, conflicting completion retry, or citation from
another goal returns 422. A cited artifact review must match the completion
revision.

Progress and history can include an operator's `source=artifact_review`
observation. Its `artifact_review` object records the exact artifact and SHA-256,
attempt, submitting worker grant, reviewer operator ID, and content-read reference.
The user ID in `submitted_by` is null for this evidence type. It contributes no
owner-confirmed dates. See [the operator workflow](operator.md#review-a-worker-delivery-and-decide).

### Operator activity

Start with `GET /goals/{goal_id}/history?view=activity`. Its `timeline` contains
`revision`, `observation`, `decision` and `call` entries ordered by UTC `at`.
Calls use their start time. Timestamps can include fractional seconds. Entries
with equal timestamps sort by revision, observation, call, and decision, then
by their stable IDs. Each call gives its
`run_id`, `sequence`, `tool`, `outcome` and `relationship` to the goal. The
relationship is `listed`, `descendant`, `requested`, `completion_target`,
`creation_result`, or `revision_target`.
Requested targets contribute to the timeline when they resolved to an
owner-visible goal at call start. Returned goals and committed or retrieved
revision references also contribute to the timeline. A denied attempt appears
in run history, and appears on the goal timeline if the target resolved at
call start. The goal's definition, status, and decisions are preserved.
The revision list remains available at `/goals/{goal_id}/history`.

Follow a `run_id` to `GET /runs/{run_id}`. An advisory run has null operator and
grant fields. A named local run uses mode `delegated` with a stable `operator_id` and null grant fields; a scoped delegated run identifies the operator and exact grant. Operator completion records retain `recorded_by_operator_id` and have `completion_grant_id: null` when registration supplied authority. Original launches likewise retain their operator and originating call with `grant_id: null` for standing authority.
Work delegation runs retain their exact scoped `delegation_grant_id` in Python,
HTTP and MCP; named sessions retain null even when delegating work. Completion runs retain `completion_grant_id` and `granted_goal_id`. A run with
a creation or revision grant includes `definition_grant` with `id`, `operator_id`,
`action`, and `goal_id`. The action is `create_goal` for top-level creation with
`goal_id: null`, `create_subgoal` with the parent’s ID, or `revise_goal` for a single goal. The run outcome is
`succeeded`, `failed`, or `unfinished`.
A launch error, such as an existing trace file, marks the run `failed`.
Calls are ordered by `sequence` and retain the requested goal ID and revision
or the requested run ID (`target_run_id`), including on denial. The call outcome
is `returned`, `denied`, `failed`, or `unfinished`. A successful empty goal
result has `returned_goals: []`. History reads use `returned_history`. Skill calls
use `returned_skills`, an ordered list of `{id, revision}` references. A
successful empty catalog listing returns `[]`. A call without a returned
result has all three fields set to `null`.

For `create_subgoal`, the parent’s activity lists the call as `requested`.
Follow its run ID and sequence to see `target_goal_id` and `target_revision`
for the parent and `committed_revision` for the new child. An identical retry
has a `retrieved_revision`. Open `GET /goals/{child_id}/history?view=activity`
to find the `creation_result` and follow revision 1’s `committing_call` back
to the original call. This link survives an interruption before reply delivery.
A denied call has no saved result. Once a call commits or retrieves a child,
its audit record preserves that fact even if delivery fails.

For a `list_skills` call, these references identify the descriptions made
available for discovery. For a `read_skill` call, `target_skill_id` and
`target_revision` identify the requested revision. An invalid skill ID yields
a denied attempt with a null `target_skill_id`. A returned reference
identifies the instructions Harness handed to the transport. To inspect them,
follow the reference to `GET /skills/{skill_id}/revisions/{revision}`. Append
`/reads` to find the calls that returned those instructions. A listing alone
contributes zero entries to that reverse lookup.

Each result reference retains its goal ID, revision and any returned status. `observation_ids`
identifies observation records returned by a progress or review call. An artifact
review call uses `committed_observation_id` for the original write or
`retrieved_observation_id` for a retry. A result's `decision`
identifies the event and its citations, including the statement evidence ID when
present. For completion, follow `committed_event_id` from the call to the timeline's
decision and its `committing_call`. An identical authorized retry uses
`retrieved_event_id`. The decision records the rationale, operator, and grant.
The observation entries resolve each evidence ID to its submitter and timestamp.

For goal definitions, a revision entry's `committing_call` identifies its run
and sequence. Follow it to the call's `committed_revision`, which carries
`goal_id` and `revision`. An identical authorized creation retry has its own call
with `retrieved_revision` pointing to revision 1. A revision call with a stale
`expected_revision` conflicts. A patch that leaves the definition unchanged can
return the current revision without a commit. Direct owner and HTTP revisions
have `committing_call: null`, as do revisions saved before definition auditing.

`operator call --operator NAME get_goal_activity --json '{"goal_id":1}'` and
`operator call --operator NAME get_run --json '{"run_id":1}'` read these records
through MCP and append their own audit history. Advisory and
delegated `operator ask` sessions can use these queries through the read-only
MCP tools `get_goal_activity` and `get_run`, including for other operators'
runs in the same workspace. A standalone MCP server without a recorded run
omits both tools from discovery and rejects direct calls to them.

For `get_goal_activity`, `returned_history` contains the goal ID and ordered
timeline references, including revision numbers and their committing calls,
observation IDs, decision IDs and citations, and related call entries. For
`get_run`, it contains the inspected run ID and its outcome, plus each call's
run ID, sequence, outcome, and commit or retrieval references as returned at
read time. For example, a saved read can show an `unfinished` call with a
committed revision after the call itself becomes `returned`. The snapshot
excludes the executing call. Inspecting an earlier history read exposes its
saved references one level deep.

Audit capture covers Harness MCP calls in recorded runs. It stores typed references and
outcomes. Prompt text, raw tool arguments and results, and credentials are
excluded. Direct model and HTTP reads fall outside capture. `call` uses recorded
MCP, so its reads are captured. Owner reports entered through the model appear
in the timeline with their original attribution.

A read reference is saved before MCP hands the response to the transport.
Receipt by the assistant can remain unknown if the connection drops. A revision
or completion transaction saves its committing call even if the call remains
`unfinished` after an interruption. Direct owner completions
have `committing_call: null`. All MCP goal writes require a recorded run.

The `harness_api` package follows MVC. `GoalAPI`, `SkillAPI`, `UserAPI`, and `OperatorAPI`
own persistence and business rules. The FastAPI controllers call those models,
and Pydantic views define the HTTP request and response bodies. Registration calls its public model; CLI tool invocations use MCP, whose handlers
call the public models. Start FastAPI and run the CLI from the
same workspace to use the same SQLite database.

Run `make test` for the offline suite and `make check` for lint and formatting.
Run `make test-live` separately with Codex signed in. It populates temporary workspaces through
registration and MCP CLI for operator actions, uses public models for owner-only
fixture setup, verifies MCP reads and writes, and checks the replies. The
shared history test follows a revision to its committing call and a separate
operator's history read over HTTP.
Test teardown removes the workspace and its database even if an assertion fails.


A recorded `prepare_attempt` call exposes `target_work_item_id` and its linked
`prepared_attempt_id` once reserved. Goal work discovery references the attempt’s
reservation and readiness calls.

Recorded launch runs also expose nullable `launch_grant_id`. A `launch_attempt`
call retains `target_attempt_id`, owner-visible `resolved_attempt_id`, the exact
session launch grant and `launch` result. The latter separates the original
submission outcome and originating call from replay's current inspection. These
fields survive interrupted delivery and scheduler collection; launch does not
change a goal's lifecycle status. HTTP offers history reads for this audit, while
launch admission is the public Python/recorded MCP operation described in the
[worker guide](worker-handoff.md#launch-through-a-recorded-operator-session).

Recorded work-review calls expose requested/resolved artifact IDs and attempt
identities plus a nullable `work_read` result reference. Discovery references keep
immutable briefs, saved workspace inputs, delegation grant/committing-call
provenance where present, and exact attempt/artifact associations; execution references
keep the observation made by that call; content references keep the exact saved
artifact metadata, representation status, encoding and byte count without
repeating the text. Later run reads retain those snapshots. Only a returned
available content read establishes exposure of the artifact bytes. These fields
appear consistently in public run reads, HTTP run responses and recorded MCP
history. Review adds audit records without domain writes; HTTP adds no new work
write or review-decision endpoint. See [reviewing a saved delivery](worker-handoff.md#review-a-saved-delivery-from-its-goal).


Content-read finalization validates the actual UTF-8 payload against its saved
artifact hash and byte count before omitting text from the audit reference.
Changed/missing text or unreported content is rejected without rewriting history.
Execution review timestamps are captured after the observation completes.
