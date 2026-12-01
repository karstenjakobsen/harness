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
| `GET` | `/goals/{goal_id}/graph` | Read the goal, descendants to depth 3 and every linked record and run call as nodes and edges |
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

`GET /goals/{goal_id}/history?view=activity` returns a timeline of revisions,
observations, decisions and related calls ordered by timestamp and stable IDs.
Follow a call's `run_id` to `GET /runs/{run_id}` for its ordered calls, outcomes,
and saved commit, retrieval and read references. Denied calls appear in the run;
they also appear on the goal timeline when the target resolved at call start.
The ordinary history endpoint retains the revision list.

Runs distinguish advisory sessions, named operators and exact scoped grants.
Standing registration leaves grant IDs null. Decisions retain the decision maker,
rationale and evidence citations; observations retain their original attribution.
A committing call remains linked even if delivery is interrupted. Authorized
retries reference the original result. Returned read references record what was
exposed to the transport, not whether the assistant received it.

Recorded MCP calls capture typed references and outcomes, not prompts, raw
arguments, results or credentials. Direct model and HTTP reads are not captured.
`get_goal_activity` and `get_run` expose snapshots through recorded MCP sessions
and audit those reads; standalone sessions without a run hide and reject them.
Skill listings record discovery, while exact skill reads link to the saved revision
and its `/reads` reverse lookup. Work review references retain metadata and read
status without duplicating artifact text. See the [worker review guide](worker-handoff.md#review-a-saved-delivery-from-its-goal)
and [launch guide](worker-handoff.md#launch-through-a-recorded-operator-session).

### Goal graph

`GET /goals/{goal_id}/graph` and the MCP tool `get_goal_graph(goal_id)` return the
same model result: `{goal_id, current_revision, status, depth_limit, nodes, edges}`.
Each node has `{id, type, label, at, data}`, where `data` is the existing record
with its field names unchanged. Each edge has `{from, to, type}` and optional
`data`. Node IDs such as `goal:1`, `revision:1:2`, `attempt:<id>`, `call:<run>:<sequence>`
and `skill:<id>:<revision>` are stable, so a UI can merge repeated reads. Output
is ordered by `at` and ID, and contains no layout.

| Node types | Edge types |
| --- | --- |
| `goal`, `revision`, `work_item`, `attempt`, `launch`, `execution`, `artifact`, `evidence`, `decision`, `run`, `call`, `operator`, `grant`, `skill`, `worker_call` | `child_of`, `has_revision`, `has_evidence`, `delegated_as`, `attempted_by`, `launched_as`, `observed_as`, `produced`, `reviewed_in`, `cites`, `completes`, `contains`, `next`, `made`, `authorized`, `concerns`, `committed`, `read`, `returned_skill`, `worker_called`, `submitted` |

Descendants come from the same visible subtree as `get_goal_tree`, to depth 3.
A depth-3 goal with saved children reports `children_truncated: true`. Request it
as a new root to see more. A run is linked when any of its calls concerns an
included goal. Every call in that run then appears with `data` equal to the
`get_run` entry, including `list_skills`, `read_skill`, `list_goals` and
`get_worker_options`. A `concerns` edge carries the activity `relationship`.
Calls without one shared the run but targeted no included goal. Call edges
follow the references in the call's audit. Goal and work reads link to the
records saved in their results. An artifact read can return metadata even when
its content is unavailable. The artifact node and read edge identify the
record, and the call's `work_read.content_status` identifies what was exposed.

`execution` nodes come from saved `inspect_attempt_execution` observations only.
The graph never contacts Nomad and implies no worker exit when none was saved.
An observation links to its attempt when the saved read contains no launch.
Launches appear even when an attempt has no preparation record. A recorded MCP
read saves `{goal_id, node_ids}` as its history reference and excludes its own
call. HTTP reads are not audited.
