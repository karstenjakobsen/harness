# Harness terminology

These terms describe the same concepts across Python, HTTP, CLI and MCP. For
operations and their contracts, see the [catalog](CATALOG.md), [operator guide](docs/operator.md),
[HTTP guide](docs/http-api.md) and [worker handoff](docs/worker-handoff.md).

## People and interfaces

| Term | Meaning in Harness |
| --- | --- |
| User | A workspace account with a numeric ID, unique username and display name. `admin` (ID 1) is the protected system account. |
| Owner | The user identified by a resource's `owner_user_id`. |
| Registered operator | An owner-scoped workspace identity with a numeric ID and optional goal assignments. Identical active owner/name/mission registration returns the same ID; a different mission conflicts. Reusing an unregistered name creates a new identity. |
| Standing registration authority | An active registration bound by numeric ID at named local session startup. Local workspace access is the trust boundary: a person who can start Harness there can select an operator by name. Registration authorizes existing operator MCP tools and is rechecked on writes. Unregistration invalidates open sessions; re-registration cannot restore them. |
| Assignment | A relationship recording an operator's responsibility for a goal. It does not itself grant write authority. Unregistration releases open assignments and invalidates grants. |
| Delegation | An owner's explicit grant of an action and scope to a registered operator. A scoped session binds the exact grant; withdrawal invalidates it and a replacement requires a fresh session. See [operator authority](docs/operator.md). |
| Assistant | A Codex session that answers `operator ask` or drafts a goal definition. |
| Workspace | The context for accounts, goals, evidence, decisions, runs and worker handoffs. Local commands use the selected workspace database; HTTP uses the workspace served by the selected server. |
| Schema snapshot | The table definitions, constraints and initial system user used to initialize an empty database. [Schema](packages/harness_api/src/harness_api/schema.sql) |
| Harness API | The public Python models `UserAPI`, `OperatorAPI`, `GoalAPI`, `SkillAPI` and `WorkAPI`, called by the HTTP, CLI and MCP adapters. [Catalog](CATALOG.md#public-python-and-http-interfaces) |
| Worker | A separate Codex or Kiro session executing one attempt in an externally launched workload. It reads its assignment and submits a file through worker MCP. |
| Worker options | A non-secret capability snapshot observed from one pinned worker image: CLI source, observation time, model IDs, per-model effort levels and workspace defaults. CLI compatibility does not establish provider account access, quota or availability. |
| Workspace worker defaults | The owner's preferred model/effort pair for the configured worker. Omitted selections use this pair when reserving a new attempt; retries retain their original resolved selection. The operator client's model is independent of the worker's model. |

## Identity and attribution

A named local session binds a registered operator with standing authority; a
scoped session binds an operator and one exact grant. The **decision maker**
exercises authority; the **evidence submitter** supplied the cited record. For
example, an owner confirmation used by an operator to complete a subgoal keeps
the owner's user ID as evidence submitter and records the operator's ID as
decision maker. These IDs belong to different tables and may have the same value.

HTTP endpoints do not establish who initiated a request. A resource ID identifies
its target, `owner_user_id` its owner, and `ADMIN_USER_ID` the workspace account.
For evidence, record the established submitter's user ID or null when unknown;
keep the requester and observer separate when known. An owner-pasted app link
is an owner-supplied reference, not an observation by the app. Draft message roles
identify the speaker's role, not a verified identity.

`GoalAPI` defaults to the local workspace owner as caller. Owner confirmations
identify that owner as submitter and observer; owner-supplied references leave
the original observer unknown. Adapters without an established caller use
`local_owner=False`, as HTTP does, and record unattributed sources and null
identities. Owner-input reports have no check requester. Evidence retry keys are
scoped to the goal and submitting identity, with one scope for unattributed requests.

## Goals and decisions

| Term | Meaning in Harness |
| --- | --- |
| Goal | A desired outcome with a stable ID across revisions. |
| Subgoal | A goal with a parent, its own criteria, revision history and status. Completing it does not complete its parent. |
| Goal revision | A numbered snapshot of the goal's definition and requirements. |
| Success criteria | The conditions a revision must meet. |
| Measurement plan | How to check the success criteria. |
| Assessment type | How criteria are evaluated: `objective`, `judgment` or `mixed`. |
| Timing | `duration` distinguishes `one_time` outcomes from `standing` conditions; `duration_days` expresses a length in days. |
| Goal status | The stored lifecycle value: `draft`, `active`, `paused`, `completed` or `revoked`. |
| Operator judgment | Interpretation of evidence against the owner's criteria, including whether to act, ask or leave a goal open. A day pass can show a visit without proving membership. |
| Completion | A recorded decision that a specific revision met its criteria, with its decision time, decision maker when known and cited evidence. Owner and HTTP completions supply a confirmation or reference; delegated completions cite existing observations. |
| Rationale | The decision maker's explanation of why cited evidence satisfies the revision. Delegated completion saves it with the citations. |

## Evidence, assessment, and audit

| Term | Meaning in Harness |
| --- | --- |
| Observation | What a person or interface reported, and when. |
| Evidence | Information supporting a claim, including its source. Evidence retains its ID, original attribution and submission revision when reused. |
| Assessment | What evidence establishes against a revision's criteria; an assessment alone does not change lifecycle status. |
| Audit record | Who performed an action in Harness, and when. |
| Operator run | A recorded `ask`, `call` or named stdio session. Named runs bind an operator; scoped runs also bind an exact grant. Advisory runs bind neither. |
| Tool call | An MCP operation and its recorded target and outcome. A call can remain unfinished after its run ends. |
| Returned reference | A record of the revisions, evidence, runs or calls exposed in a tool response; receipt by the assistant may remain unknown. |
| Committing call | The call saved atomically with a revision, decision or delegated work item. A retry can retrieve the original result under a later call. |
| History read | A snapshot of the goal timeline or run exposed to an operator, including the outcomes known at that time. |
| Goal graph | A read-only projection of one goal, its visible descendants to depth 3, and every saved record and audited call linked to them, as typed nodes and edges. Node IDs are `<type>:<native id>`. A run is linked when one of its calls concerns an included goal; all its calls appear. Only `concerns` edges link a call to a goal, so calls without one only shared the run. Execution nodes are saved observations, never live scheduler state. |
| Skill revision | An immutable version of guidance identified by skill ID and revision. |
| Skill catalog | The currently discoverable skill revisions. Removed revisions remain available by exact ID and revision where authorized. |
| Listed skill / skill read | Discovery exposes a skill's name and description; a read exposes its exact revision's instructions. Neither proves the instructions were followed. |
| Work content read | Exposure of an exact saved artifact and its attribution, hash and representation. Listing metadata does not establish a content read. |
| Artifact review | A goal observation with `source=artifact_review` recording a named operator's assessment of an exact saved artifact for a one-time goal revision. It keeps the worker's submitting grant and attempt, the artifact ID and SHA-256, the reviewer's operator ID, and the qualifying content read. An assessment can report a shortfall. It adds no owner-confirmed dates and changes no goal status. |

In history, `created_at` dates a revision, `recorded_at` dates evidence
submission, `reported_date` is the calendar date a statement concerns, and
`occurred_at` dates the reporting action for owner input. Timestamps are UTC.
A successful HTTP response supports only the claim made by its endpoint.

**Count distinct reported dates** groups qualifying dated owner confirmations by
`reported_date` and retains their evidence IDs. It compares the count with
`target_distinct_dates`; `duration_days` can limit it to an inclusive window
starting at `window_start` or the goal's UTC creation date. Progress includes all
considered evidence, but only IDs grouped under `days` count. Future-dated reports
are rejected; older reports previously accepted in advance remain in history but
never count. Prose-only criteria return `unavailable` for this calculation.
Historical progress applies the selected revision's criteria to evidence available
at read time and reports the current lifecycle status.

## Worker handoffs

| Term | Meaning in Harness |
| --- | --- |
| Work item | An immutable assignment for a goal revision, with an operator, brief, skill pins and workspace input. A changed brief creates a new item. |
| Work attempt | One intended execution of a work item, identified by a string within the workspace. Operator preparation reserves the ID before provisioning. An intentional execution retry uses a fresh attempt ID. |
| Attempt preparation | A named operator’s reservation and readiness record for one work attempt. It links the calls that reserved it and marked its runtime ready. |
| Work delegation grant | An owner's permission for an operator to save work items for one exact goal. It is distinct from an assignment and other grants. |
| Attempt grant | Authority bound to one attempt and worker credential. Withdrawal or replacement invalidates the old credential. |
| Workspace input | An empty directory or an isolated checkout at a recorded base SHA. The trusted launcher prepares and binds the scratch directory. |
| Work artifact | An independent saved copy of a submitted file, with its ID, path, hash, size and worker attribution. |
| Worker call | An audited worker MCP operation with its attempt, grant, arguments and outcome. A successful submission links its artifact. |
| Launch grant | Authority for one operator to launch one prepared attempt under its work item and goal revision. Assignment and worker credentials do not grant launch authority. |
| Launch admission | The durable per-attempt record saved before scheduler mutation, retaining prepared references, destination and originating call. It does not reset when scheduler records disappear. |
| Original launch outcome | `confirmed`, `rejected` or `unknown` describes the original submission, separately from current scheduler state and MCP delivery. Replay does not rewrite it or register again. |
| Execution run ID | A caller-selected ID for a generic workload on a selected cluster. It differs from an operator run and from a work attempt ID. |
| Allocation | A scheduler placement with its own ID. Lost clients or conflicting placements can leave the execution outcome unknown. |
| Worker job handle | The prepared runtime binding's job ID on one selected Nomad cluster, distinct from the attempt ID and generic execution handle. The trusted caller keeps the binding stable across uncertain replies. |
| Worker job fingerprint | A fingerprint of the desired rendered job, allocation guard and scheduler bookkeeping, including credential references but not secret bytes. |

`NomadWorkerAttempt` and `NomadWorkerRuntimeBinding` are renderer inputs, not
database records. The renderer reads no database or secrets and grants no access.
Preparation, scheduler outcome and artifact submission are separate facts: neither
container exit nor artifact submission completes a goal. See the [worker handoff](docs/worker-handoff.md)
and [local Nomad guide](docs/local-nomad.md) for authority, retries and preparation.
