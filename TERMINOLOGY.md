# Harness terminology

## People and interfaces

| Term | Meaning in Harness |
| --- | --- |
| User | A workspace account with a database-generated integer ID, a unique username and a display name. The protected system account is `admin` (ID 1). |
| Owner | The user related to a particular resource by its `owner_user_id`. |
| Registered operator | A workspace record with its own numeric ID, an owning user and optional goal assignments. Identical active owner/name/mission registration retrieves that ID; a different mission conflicts. Reusing an unregistered name creates a new identity. Active registration approves all existing operator MCP tools when selected at trusted local session startup. |
| Standing registration authority | The active owner-scoped registration bound by numeric ID to a named local session. Local workspace access is the trust boundary: anyone who can start Harness there can select an operator by name. Every write rechecks registration. Unregistration invalidates open sessions; registering the same name again cannot restore their authority. No scoped grants are generated. |
| Assignment | The recorded relationship between a goal and the registered operator responsible for it. Unregistering the operator releases its open assignments and invalidates its grants. An assignment alone supplies no write authority; writes require standing registration authority or an explicit scoped grant. |
| Delegation | The owner’s explicit grant of a specific action and scope to a registered operator. A top-level creation grant covers the owner’s workspace. A subgoal creation grant authorizes draft children of one parent, whose ID is the grant’s `goal_id`. A planning grant (`plan_goals`) has no `goal_id`: it authorizes top-level creation and draft children of goals saved under that same grant, in any session bound to it; a replacement grant cannot extend the old plan. A revision grant covers one goal. A completion grant uses the ID of the assignment created when the owner grants completion of one subgoal. |
| Assistant | The Codex session that answers `operator ask` or drafts a goal definition. The CLI executable is named `operator`. |
| Workspace | The context for users, registered operators, goals, evidence, decisions, operator run history and worker handoffs. Local commands use the current workspace database. HTTP requests use the workspace served by the selected API server. |
| Schema snapshot | The table definitions, constraints and initial system user used to initialize an empty local database. [Workspace schema](packages/harness_api/src/harness_api/schema.sql) |
| Harness API | The workspace operations provided by the `harness_api` package. Its public Python interfaces are `UserAPI`, `OperatorAPI`, `GoalAPI`, `SkillAPI` and `WorkAPI`. The HTTP, CLI and MCP adapters call the model operations they expose. |
| HTTP API | The FastAPI interface for working with workspace users, registered operators and goals, and reading goal activity and operator runs. [Endpoint catalog](docs/http-api.md#fastapi) |
| `UserAPI` | The public Python interface for creating, reading, updating and deleting workspace user accounts. |
| `OperatorAPI` | The public Python interface for registering, reading and unregistering operators. Unregistering also releases the operator’s open goal assignments. |
| `SkillAPI` | The public model for importing the workspace owner’s catalog, listing current skills, reading exact revisions and finding the run calls that read them. |
| `GoalAPI` | The public Python interface for goals and revisions, observations, progress assessments, completion decisions and grants. It also records operator runs and MCP tool calls and serves goal activity and run history. |
| `WorkAPI` | The public model for immutable work items, worker attempts and grants, scoped skill reads, saved artifacts and worker MCP audit calls. It checks the exact attempt authority and goal revision on worker operations. |
| Launch grant | Owner-issued authority for one registered operator to launch one prepared attempt under its work item and goal revision. A recorded run binds its exact ID. Worker credentials and assignments do not grant launch authority. |
| Launch admission | The durable per-attempt record committed before scheduler mutation. It preserves prepared references, destination and originating call. Admission never resets when scheduler records disappear. |
| Original launch outcome | `confirmed`, `rejected` or `unknown` describes what Harness saved about the original submission. It is separate from current scheduler state and MCP delivery. Replay never rewrites it or registers again. |
| Worker | One Codex or Kiro session executing one attempt in an externally launched workload. It uses workspace tools in `/workspace` and worker MCP to read its assignment and submit a file. A worker session is separate from an `operator ask` session. |

## Identity and attribution

At trusted local startup, a named session binds the assistant to a numeric registered operator ID with standing authority. A scoped delegated session binds a registered operator and one specific grant. A replacement grant requires a fresh session. The **decision maker** is the actor who exercises the delegated authority. The **evidence submitter** is the actor who supplied a cited record. If the owner confirms “My membership is active” and an operator uses that confirmation to complete the subgoal, the evidence keeps the owner’s user ID and the decision records the registered operator’s ID. These IDs refer to different tables and can have the same numeric value. [Delegated completion plan](docs/phase1/SLICE3_TODO.md#delegated-completion)

The current HTTP endpoints do not establish who initiated a request. A resource ID identifies its target, `owner_user_id` identifies its owner, and `ADMIN_USER_ID` identifies the workspace account. For evidence writes, store the established submitter’s integer user ID or null for unknown attribution. Draft message roles (`user` and `operator`) describe the speaker’s role. Record the requester of a check and the observer that produced the result separately when known. Leave unknown identities explicit. An owner pasting an app link supplies a reference. Attributing an observation to the app requires a report from the app itself.

## Goals and decisions

| Term | Meaning in Harness |
| --- | --- |
| Goal | A desired outcome with a stable ID. “Build a personal tracker” defines an outcome. Creating that goal records it for planning. |
| Subgoal | A goal with a parent goal ID. It has its own criteria, revision history, and status. Completing a subgoal leaves the parent open until the parent's own completion decision. |
| Goal revision | A numbered snapshot of one goal's definition. Changing seven days to fourteen creates a revision under the same goal ID. |
| Success criteria | The conditions that must hold for a revision to succeed. For example, the file at a specified path has mode `0600`. |
| Measurement plan | How to check the criteria. For the file example, read its mode through an interface that reports the mode for that path. |
| Assessment type | How the criteria are evaluated. The model uses `objective`, `judgment`, or `mixed`. |
| Timing | `duration` distinguishes a one-time outcome (`one_time`) from an ongoing condition (`standing`). `duration_days` expresses a length in days. |
| Goal status | A stored lifecycle value of `draft`, `active`, `paused`, `completed`, or `revoked`. Use the exact value in API contracts and test assertions. |
| Operator judgment | Interpreting the available evidence against the owner’s criteria and choosing to act, ask for clarification or leave the goal open. A day pass shows a gym visit. The operator can ask whether the member joined. |
| Completion | A recorded decision that a specific goal revision met its criteria. It identifies the revision, decision time, decision maker when known and exact evidence cited. Owner and HTTP completion calls supply a confirmation or reference with its own evidence ID. Delegated completions cite existing observations. |
| Rationale | The decision maker’s explanation of why the cited evidence satisfies the revision. A delegated completion stores it alongside the IDs of the existing observations. |

## Evidence, assessment, and audit

An owner can record evidence while a goal is open. The event ID identifies the evidence for its lifetime. A report retains its submission revision when later revisions reuse it. In history, `created_at` dates a revision and `recorded_at` dates an evidence submission. Both timestamps are UTC. The optional `reported_date` is the calendar date the statement concerns. For owner input, `occurred_at` dates the reporting action.

| Term | Question it answers | File-mode example |
| --- | --- | --- |
| Observation | What did a person or interface report, and when? | At 10:00 the file check reported mode `0600` for the specified path. |
| Evidence | What information supports a claim, and where did it come from? | The file check's response supports a claim about the mode at 10:00. A link pasted by the owner has owner-supplied provenance. |
| Assessment | What does the evidence establish against this revision's criteria? | The standing goal met its condition at 10:00. Its lifecycle status is still `active`. |
| Audit record | Who performed which action in Harness, and when? | At 10:05 the owner recorded an observation made at 10:00. |
| Operator run | Which recorded operator session contained the activity (`ask`, `call` or a named stdio client)? | A named run records its registered operator with null grant fields. A scoped delegated run records the registered operator and exact grant. Both use mode `delegated`. An advisory run has no bound operator or grant. |
| Tool call | What did MCP attempt, and what outcome did it record? | The run trace keeps the requested target ID. When the goal was visible to the workspace owner at call start, the resolved target also links the call to that goal's timeline. A call can remain unfinished after the run ends. |
| Work content read | Exposure of one exact immutable artifact, identified by artifact/attempt/work-item IDs, submission revision, original attribution, SHA-256 and representation/byte count. A listing exposes metadata; it does not establish a content read. Review makes no domain writes but recorded reads append audit history. |
| Returned reference | Which goal revisions, skill revisions, observations, decision citations, runs or calls did a tool response expose? | A progress response returned observations 31 and 32. MCP saved their IDs before handing off the response. Assistant receipt can remain unknown. |
| Skill revision | Which exact guidance could the operator open? | The pair `(chess-rules, 1)` resolves to its original manifest, instructions, repository path, SHA and hash after revision 2 is imported. |
| Skill catalog | Which skill revisions are discoverable now? | A skill removed by the last successful import disappears from the listing. Earlier revisions remain available by exact ID and revision. |
| Listed skill | Which revision’s name and description did a discovery call return? | `list_skills` recorded revision 1 of both chess and Go. |
| Skill read | Which revision’s instructions did the tool return? | `read_skill` returned chess revision 1. The call records exposure of the instructions. Evidence of following them would require a separate observation. |
| History read | What did an operator see when inspecting a goal timeline or run? | A run read exposed an unfinished call with revision 2 already committed. The read retains that outcome and commit reference after the call becomes returned. |
| Committing call | Which call saved the revision or decision? | The model saves the revision or decision and its call link in the same transaction. On subgoal creation the requested goal and revision identify the parent, and the committed revision identifies the child. An identical creation or completion retry can retrieve the original record under its own call sequence. |

A successful HTTP response supports only the claim defined by that endpoint. A health check can establish reachability. A file-mode check can establish the mode of the file it inspected.

An **execution run ID** identifies one attempt to execute a workload on a selected cluster. The workload spec names a digest-pinned image and its literal argument vector. `NomadBackend` maps the run ID to a batch job. An **allocation** is a scheduler placement, with its own ID. A prestart check permits the workload in its original placement. On client loss or conflicting placements the run outcome is `unknown`. Inspection reports the original allocation when identifiable and the observed replacement IDs separately. A fresh attempt requires a caller-selected run ID. An **operator run** records an assistant conversation or local MCP client session in the workspace. [Local Nomad workloads](docs/local-nomad.md#local-nomad-workloads)

`GoalAPI` with its default caller setting attribute observations to the workspace owner. A confirmation has source `owner_confirmation` and identifies that owner as submitter and observer. A pasted reference has source `owner_supplied_reference`, identifies its submitter and leaves the original observer unknown. An adapter without an established caller uses `GoalAPI(path, local_owner=False)`, as the HTTP service does. Its reports have source `unattributed_confirmation` or `unattributed_reference`. Unknown identities are null. Owner-input reports have no check requester. A retry key is scoped to the goal and submitting identity, with one scope for unattributed requests.

**Count distinct reported dates** groups dated owner confirmations by `reported_date` and retains each supporting evidence ID. The rule compares the number of qualifying dates with `target_distinct_dates`. `duration_days` optionally limits those dates to an inclusive window starting on `window_start` or the goal’s UTC creation date. A one-day window includes only its start date. The model returns `met` or `unmet` for this rule and `unavailable` for prose-only criteria.

Progress returns every record considered in `evidence`. Only the IDs grouped under `days` contribute to the distinct-date count. For example, a dated HTTP confirmation with an unknown submitter appears in `evidence` and contributes zero days.

An observation’s reported date may be at most the UTC calendar date when Harness records it. Earlier versions accepted advance reports. These retain their IDs, retry results and citations, and are excluded from the count even after the reported date passes.

Historical progress applies the selected revision’s criteria to the evidence available at read time and returns the goal’s current lifecycle status. A completion with a confirmation or reference keeps its original `statement_evidence_id` and the additional citations in `evidence_ids`. An operator completion stores `recorded_by_operator_id`, `completion_grant_id`, `rationale` and the exact cited IDs in `evidence_ids`. `completion_grant_id` is null when standing registration supplied authority, and retains the exact ID for a scoped completion. Original launch records follow the same convention for `grant_id` and retain their original operator, run and call on replay.

A **worker job handle** is the unchanged prepared runtime binding's job ID on
one selected Nomad cluster. The trusted caller keeps that cluster/job binding
stable for each attempt across uncertain replies. It is distinct from the
attempt's workspace database ID and from a generic execution run's hashed handle.
The adapter does not persist or enforce the attempt-to-cluster binding.

A **worker job fingerprint** covers its complete desired rendered configuration,
original-allocation guard and scheduler bookkeeping version, excluding the
fingerprint itself. Credential delivery references participate; secret bytes do
not. An identical retained-job retry retrieves the job; conflicting inputs do
not authorize replacement. Recognized Harness bookkeeping is required before
stop. These scheduler facts grant no domain authority and change no goal state.

## Worker handoffs

`NomadWorkerAttempt` is rendering input, not a new database attempt record. It
holds an attempt ID, validated by the same rule as work preparation, and optional
explicit worker/model/effort selection.
`NomadWorkerRuntimeBinding` holds the prepared image, job identity, task user,
distinct workspace/runtime volume references, MCP endpoint and provider delivery
configuration. Resolving distinct references to disjoint host directories belongs
to runtime preparation.
`render_nomad_worker_job` renders these into a fresh job envelope using its
packaged Jinja template. It reads no database or secrets and grants no resource
access. Provider credential identity is resolved by the trusted runtime before
rendering; delivery references can vary independently of worker selection.

| Term | Meaning in Harness |
| --- | --- |
| Work item | An immutable assignment with a generated integer ID: one goal ID and revision, registered operator, brief, explicit skill revision pins and workspace input. A changed brief creates a new work item. |
| Work attempt | A prepared execution of a work item, identified by a caller-selected string ID within its workspace database. Preparation persists the ID before any execution. Repeating preparation for that work item returns the same attempt. An intentional execution retry uses a fresh attempt ID under the same work item. |
| Attempt grant | Authority bound to one attempt and its credential. It permits the four worker MCP operations while the registered operator, open goal and bound revision remain valid. A withdrawn or replaced grant does not authorize an old credential. |
| Work delegation grant | The trusted owner's permission for one registered operator to save work items for one exact goal. It is distinct from an assignment, definition grant, completion grant and attempt grant. A recorded run binds the exact grant; withdrawal or unregistration invalidates that run's delegation authority. |
| Workspace input | Either an empty directory or an isolated checkout of a local source repository at the recorded base SHA. The person launching the workload prepares its scratch directory or isolated checkout and keeps the original checkout separate. The trusted owner binds that directory to the attempt for submissions. |
| Work artifact | An independent copy of the submitted file's bytes in the workspace database, with a generated ID, relative path, SHA-256, size and worker attribution. Its metadata retains the checkout base SHA when one was assigned. |
| Worker call | An audited worker MCP operation with its attempt, grant, arguments, timestamps and `returned`, `denied` or `failed` outcome. A successful submission links the saved artifact. |

Worker MCP exposes `get_work_brief()`, `list_skills()`,
`read_skill(id, revision)` and `submit_work_result(relative_path)`. Owner-created
work items permit their explicitly assigned revisions. Delegated work items
also permit the workspace owner's current discoverable catalog. The worker
chooses what to read; brief hints are optional. The item's `skills` field records
explicit pins, so an empty list on a delegated item does not restrict catalog
discovery. Each read rechecks scope and
records its exact skill ID and revision with the attempt and credential grant.
Catalog removal or replacement ends permission for that revision unless it is
explicitly assigned; earlier successful audit entries remain unchanged. The trusted host
reads a regular file inside that attempt's mounted workspace and commits its
independent copy before acknowledging a submission.

Scratch bindings reserve disjoint resolved directories within the workspace
database. Binding checks equal, ancestor and descendant paths in the write
transaction, including on retry. Symlink aliases resolve to the same directory.
`WorkAPI.get_attempt_details` reads the attempt, work item, worker calls and
artifact metadata from one SQLite read snapshot, so inspection remains coherent
when a submission commits concurrently.

The first successful save is authoritative. An authorized retry with the same
relative path returns the original artifact ID without rereading scratch, even
after cleanup or changes to the scratch file. A different path conflicts and
leaves the saved artifact intact. A source fix, ordinary patch and test report
use this same file handoff; the model does not infer test success from their
contents.

Preparation, execution outcome and artifact submission are separate facts. An externally run attempt may have no recorded container, image or exit code. The attempt ID is a lookup key. Its credential, saved in a private runtime file by the owner CLI, establishes worker authority. Revocation or replacement invalidates the old credential on every request.

`WorkAPI.delegate_work` saves an assignment under the standing registration or
exact scoped delegation grant bound to its recorded operator call. Delegated
work items add `delegation_grant_id` (null for standing authority) and
`committing_call`; owner-created items leave those fields absent. The item,
retry identity and committing-call link commit together. Each call can save one
result. A replay uses a new call and records retrieval while preserving the
original committing call. Run history distinguishes `committed_work_item_id`
from `retrieved_work_item_id`, including when reply delivery is unfinished.

A delegation retry key belongs to its stable numeric registration across runs,
or its exact scoped grant, in separate namespaces. Different registrations can
use the same key independently. The same key and normalized assignment inputs
recover the original item only while the operator, bound authority,
open goal and current revision remain valid. A changed revision rejects even an
identical replay; `get_goal_work` still returns the saved brief, submission
revision and original committing call. Delegation creates zero attempts and
changes no goal state.

For delegation, `WorkspaceInput` contains `source_path` and `base_sha`, both null
for an empty workspace or an absolute path and full commit SHA for a requested
repository. Paths are normalized lexically without reading the repository or
resolving symlinks. Accepting this requested input authorizes no repository
access. Access authorization belongs to trusted attempt preparation. Delegation
is available through public Python and recorded operator MCP, including `call`
and named `ask`. Run inspection uses the same
`OperatorRun` response through Python, HTTP and MCP, with a nullable
`delegation_grant_id`. `WorkDelegationRun` is a compatibility name for that type.

Container exit code and artifact submission are separate recorded outcomes.
Neither completes or revises the goal. The operator reviews the retained result
and makes any completion decision separately. [Worker commands](docs/worker-handoff.md)
