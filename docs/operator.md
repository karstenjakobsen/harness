# Goals and operator sessions

## Sign in to Codex

To connect Harness to your ChatGPT account, enable device code login in your
ChatGPT security settings or workspace permissions. Then run

```sh
uv run --package harness-operator operator register
```

Open the link shown in the terminal and enter the one-time code. Keep the
terminal open until Codex confirms sign-in. `operator ask` uses that sign-in.
Use `codex login status` to check it. [Codex authentication guide](https://developers.openai.com/codex/auth#login-on-headless-devices)

## Workspace users and operators

`UserAPI` and `OperatorAPI` manage accounts in the same SQLite database as
`GoalAPI`. SQLite assigns integer IDs when it creates records. The protected system
user `admin` has ID 1. Use the ID returned by `operator user create` with
`--user`. Omitting the option registers the operator under `admin`.
In this fresh-workspace example, Sam receives user ID 2 and Planner receives operator ID 1.

```sh
operator user create sam --name "Sam Lee"
operator register Planner --user 2
operator list --user 2
operator unregister 1
operator user delete 2
```

Unregistering an operator timestamps its record and releases its open goal
assignments. After a user's last operator is unregistered, the user can be
soft-deleted. Ownership and assignment history survive both operations, and
deleted usernames and IDs stay reserved. See the [CLI command catalog](../CATALOG.md).

## Saved goals

`operator ask` starts the local `harness_mcp` server over stdio. The server
uses `harness_api` to open `.harness/goals.sqlite3` in the working directory.
Harness initializes an empty database from the current [schema.sql](../packages/harness_api/src/harness_api/schema.sql)
and reuses it on later runs. For local development, start in a fresh directory
after an incompatible schema change. Your previous database stays in its original directory.

The schema gives each goal a stable ID, an owner, and a status. Goal revisions
store titles and outcomes. Operator assignments have their own history, and
SQLite allows one open assignment per goal.

`harness_mcp` exposes the read-only `list_goals` tool. It returns the workspace
administrator's goal IDs, statuses, latest revision numbers and titles, and current
operators. The optional `status` argument accepts `draft`, `active`, `paused`,
`completed`, or `revoked`. Try `operator ask "List active goals."`
The Python API raises `GoalValidationError` for unknown status filters and for
non-text values in goal text fields. The corresponding HTTP requests return 422.
For questions about a plan, the operator calls `get_goal_tree` with the goal ID
to read each descendant’s current requirements, status, and completion evidence.
For progress it calls `get_goal_progress` and explains the model’s assessment
using the returned evidence IDs, dates and provenance.

### Plan with versioned skills

Before each `operator ask` session and standalone named stdio connection, Harness imports the committed `skills/` tree
from the Harness checkout used by `make setup`. The caller can start in an empty
workspace. Each skill directory contains a UTF-8 `operator.yaml` and `SKILL.md`.
The manifest declares `kind: skill`, a stable `id` matching
`[A-Za-z0-9][A-Za-z0-9_.-]*`, a positive 64-bit integer `revision`, and a
`name`, `description`, and `author`. A duplicate manifest field rejects the
catalog. The Git reader uses the original objects for its recorded commit SHA,
including in checkouts with local replacement refs.

Recorded sessions can use `list_skills()` to discover guidance and
`read_skill(id, revision)` to retrieve it. The operator chooses which revisions
to read and which subgoals to propose. An advisory plan stays in the reply.

Discovery reflects the last successful import into this workspace. Removing a
skill removes it from discovery. The saved revision retains its original files,
directory path, Git commit SHA and SHA-256 content hash. The hash covers the
manifest’s UTF-8 byte length as eight big-endian bytes, then the manifest and
Markdown bytes in order. An unrelated commit or folder move preserves the
original provenance. Changing either file under an existing ID and revision
rejects the entire import before the run starts. Bump the manifest revision to
publish changed content. Historical HTTP reads use SQLite even when the source
checkout is unavailable. The public skill queries raise `SkillValidationError`
for a malformed ID or revision (HTTP 422) and `SkillNotFoundError` for a valid
key absent from the owner’s catalog history (HTTP 404). [Seed catalog](../skills)

### Register once and save goals

In a local single-owner workspace, registration is the owner's approval to use
all existing operator MCP tools. Start in a fresh workspace after this schema
change, register once, then select the operator by name:

```sh
operator register planner
operator ask --operator planner "Save a goal for a Python hello-world script and break it down if useful."
```

Use `operator ask --workspace /absolute/path/to/workspace --operator planner`
when working from another directory. The name must identify exactly one active
operator owned by the workspace account (`admin`). Unknown, inactive and
ambiguous names reject startup. Each invocation starts one recorded run bound
to the numeric registration ID. The MCP subprocess attaches to it, and the CLI
finishes it with its outcome. Plain `operator ask` remains advisory.

The named session can call `create_goal`, `create_subgoal`, `revise_goal`,
`complete_goal` and `launch_attempt`, alongside the recorded read tools. Children
start as drafts. Completion still requires existing observations and a rationale;
launch still requires an owner-prepared attempt and runtime configuration. See
[worker preparation and launch](worker-handoff.md#launch-through-a-recorded-operator-session).
Harness creates no grants for these sessions. Each saved change retains its
operator, run and call; grant IDs are null when registration supplied authority.
Creation retry keys belong to that registration across its runs. Reuse a key and
identical inputs after uncertain delivery; use a new key for another intended goal.

Local workspace access is the trust boundary: anyone able to start Harness
against the workspace can select its operator by name. `operator unregister ID`
withdraws write authority on already-open named sessions. Discovery then hides
the writes and direct calls, including retries, are denied and audited. Registering
the same name again creates a different ID and requires a fresh session.

### Connect Kiro over local stdio

After `make setup`, add this entry to `.kiro/settings/mcp.json` in your Kiro
workspace, replacing both absolute paths. [Kiro configuration reference](https://kiro.dev/docs/mcp/configuration/)

```json
{
  "mcpServers": {
    "harness": {
      "command": "/absolute/path/to/harness/.venv/bin/python",
      "args": [
        "-P", "-m", "harness_mcp.server",
        "--workspace", "/absolute/path/to/workspace",
        "--operator", "planner"
      ],
      "disabled": false
    }
  }
}
```

Each connection starts a fresh recorded run and imports the committed skill
catalog. A clean disconnect finishes that server's run; an abrupt process exit
can leave it `unfinished`. No grant IDs or run IDs need to be copied. Kiro's own
tool confirmation settings remain separate from Harness authority. A workspace-only
stdio connection keeps its existing three goal reads without creating a run.

Programmatic clients can build the same arguments with
`operator_mcp_arguments(workspace=..., operator_name="planner")`. Python callers
start named sessions with `GoalAPI(database).start_run(operator_name="planner")`.
An existing run attaches with `--run-id`; its caller retains lifecycle ownership.
Named startup cannot be mixed with a run ID or scoped grant flags.

### Use a scoped planning grant

Existing callers can still select a single scoped grant instead of a name:

```sh
operator goal grant-planning OPERATOR_ID
operator ask --definition-grant GRANT_ID "Save a goal and a plan."
```

That session can create roots and draft children only under goals saved by the
same planning grant. Later sessions selecting the same grant can continue its
plan. Withdrawal denies old sessions; a replacement grant cannot extend the old
plan. The run and saved writes retain their exact scoped grant IDs. Named and
scoped startup are mutually exclusive. Inspect a saved plan with
`operator goal show ROOT_ID --tree` or ask a fresh advisory session.

### Delegate subgoal creation

In a fresh workspace, use `operator goal grant-subgoals PARENT_ID OPERATOR_ID`
and pass the returned grant ID to `operator ask --definition-grant GRANT_ID`.
Ask the operator to break the named goal into subgoals and save them for review.
Each saved child starts at revision 1 in draft status with success criteria.
Inspect the plan with `operator goal show PARENT_ID --tree`. An interruption can
leave a partial plan, so the next operator can inspect the children before continuing.

A grant permits direct children under a draft, active, or paused parent. An
identical authorized retry can retrieve a saved child after the parent completes
or is revoked at the same revision. A change to the parent definition makes an
older request stale. After reviewing the new revision, use a new key for new work.

### Delegate completion of a subgoal

Register an operator, record evidence on the subgoal and run
`operator goal grant-completion GOAL_ID OPERATOR_ID`. Pass the returned grant
`id` to the next review session.

```sh
operator ask --completion-grant GRANT_ID \
  "Review this goal. If you judge the evidence sufficient, complete it. Otherwise tell me what's missing."
```

The operator chooses whether to complete the assigned subgoal. A saved
completion records the operator’s ID, rationale and cited observations. Use
`operator goal show GOAL_ID --history` to see the decision and the evidence
with its original attribution. Withdraw authority with
`operator goal withdraw-completion GRANT_ID`. A new grant requires a new session.
[Command catalog](../CATALOG.md#workspace-goals)

### Create a draft goal

```sh
uv run --package harness-operator operator goal create "Keep the sample config file at mode 0600."
```

Codex drafts the outcome, success criteria, and measurement plan from your
request. `duration` describes a one-time result or a standing goal.
`duration_days` records the time window when supplied. For example, “Track food
for seven days” saves a window of 7 days. An unspecified window is stored as null.
“Log food on seven distinct dates within 14 days starting December 1, 2026” sets
`target_distinct_dates` to 7, `duration_days` to 14, and `window_start` to
`2026-12-01`. The draft can show progress as soon as it is saved.

The command saves a draft, prints its ID, and asks a focused question if it
needs clarification. Unclear details can stay open. SQLite keeps your original
request and any question alongside the first revision. View the draft with
`operator ask "List draft goals."`

### Manage workspace goals

The commands below call the workspace’s Python goal API directly. They work
with FastAPI stopped. Explicit creation saves an active goal and prints JSON
with its ID and revision.
Use the returned IDs in later commands. For example, if the parent ID is 1 and
the new child ID is 2, the following commands revise and complete the child.

```sh
operator goal create --title "Lose 20 lb"
operator goal create --parent 1 --title "Track food" --duration-days 7 \
  --success-criteria "A food entry each day" --measurement-plan "Review the log"
operator goal revise 2 --duration-days 14
operator goal complete 2 --revision 2 --confirmation "I reviewed all fourteen entries."
operator goal show 2 --history
operator goal show 1 --tree
operator goal list
```

Use `--reference REF` to record an owner-supplied app reference. Repeating the
same completion returns the saved decision. Changing a completed definition
reopens that goal and keeps the earlier evidence in its revision history.

### Record progress while a goal is active

In a fresh workspace, these commands create goal 1 and record two reports about Monday.

```sh
operator goal create --title "Food log" --target-distinct-dates 7
operator goal observe 1 --reported-date 2026-11-23 --confirmation "I logged lunch" --retry-key lunch
operator goal observe 1 --reported-date 2026-11-23 --confirmation "I logged dinner" --retry-key dinner
operator goal progress 1
operator goal revise 1 --target-distinct-dates 14
operator ask "What progress have I made on my food log, and how do we know?"
```

Both confirmations support one distinct date. Progress changes from 1/7 to 1/14,
and the goal stays active. `operator goal progress 1 --revision 1` evaluates the
seven-date rule with all evidence available now. Use `operator goal show 1 --history`
to see when the confirmations arrived and when the target changed. [Command catalog](../CATALOG.md#workspace-goals)


## Identity and attribution

| Current entry point | What the application establishes |
| --- | --- |
| Skill catalog and revision reads | The manifest ID identifies a skill across folder moves. `SkillAPI` scopes the catalog, revision lookup and reverse lookup of reading calls to the workspace account identified by `ADMIN_USER_ID`. The manifest author is the source’s declared author. |
| Goal and run reads | `GoalAPI` scopes goals, goal activity and operator runs to the workspace account identified by `ADMIN_USER_ID`. |
| Goal CLI and HTTP writes | Local owner writes use the workspace account as `submitted_by` for reports and `recorded_by` for completion. HTTP writes have no established caller and return null for those identities. In message-based creation, Codex drafts the definition and the CLI saves it through `GoalAPI` in the same account. |
| Account CLI and HTTP endpoints | A numeric user or operator ID selects an existing record. Named registration assigns the owner from `--user` or HTTP `owner_user_id`, defaulting to `admin`. These operations record no separate initiating identity. |
| Bare `operator register` | Starts Codex sign-in. Named registration creates a workspace operator record. |
| `operator ask --operator NAME` and named local stdio | Trusted local startup binds a fresh recorded run to the active owner-scoped numeric registration. All existing operator MCP tools use that standing authority, rechecked on every write; grant IDs stay null. |
| Advisory `operator ask` and MCP | The assistant reads saved goals through the admin-scoped MCP goal tools. History tools require a recorded run and can read across operators in the same workspace. |
| `operator ask --completion-grant GRANT_ID` | The assistant can also complete the specific subgoal covered by the active grant. Harness derives the registered operator from the grant. |
| `operator ask --definition-grant GRANT_ID` | The assistant can create top-level goals, create draft children under one parent, plan a tree under goals its planning grant saved, or revise one goal. The run’s bound grant determines the registered operator, permitted action and scope. |
| `operator work` owner commands | The local workspace owner selects the goal revision, registered operator, brief, skill revisions and optional source checkout. The trusted owner prepares an attempt, binds its scratch directory and issues or revokes its credential separately. `operator work --workspace PATH` selects the workspace for these operations and for serving worker MCP. |
| Worker MCP | A Bearer credential establishes one attempt and its exact grant. Tools accept no caller-selected attempt, operator or goal ID. Saved artifacts retain the attempt, work item, goal revision, registered operator and grant; every worker operation, including a retry, rechecks that authority. |
