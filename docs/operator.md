# Goals and operator sessions

## First use

Run `make install` and [connect your local agent](#connect-kiro-over-local-stdio).
The workspace is selected by `--workspace PATH` and defaults to the server's
working directory. Harness initializes `.harness/goals.sqlite3` on first use
and reopens populated databases in place. After an incompatible schema change,
select a fresh directory.

## Register once and save goals

Registration authorizes a named local session to use operator MCP tools.
An identical registration under the same owner and name returns the same
numeric ID. Names are case-sensitive after trimming surrounding whitespace.
An active name with a different mission conflicts. Reusing an unregistered
name creates a new ID.

Named startup requires one active registration under `admin`. The shipped
stdio server starts one recorded run per connection, audits invocations and
finishes the run on clean disconnect. In your agent, use `list_goals` to
discover saved goals, `create_goal` to save a goal, and `get_goal_tree` to
inspect it using the returned ID.

Named sessions can save goals and draft children, revise goals, complete goals
using existing observations and a rationale, delegate work briefs, and prepare
and launch worker attempts.
These use standing registration authority and retain null grant IDs. Creation
retry keys belong to the numeric registration across its runs: reuse the same
key and inputs after uncertain delivery, and use a new key for another goal.
Children start at revision 1 as drafts. Parent completion remains a separate decision.

When work is useful, `delegate_work` saves the operator's chosen brief against an
open goal's current revision. Delegation retry keys also belong to the numeric
registration across runs, separately from goal creation keys. No worker attempt
is prepared or launched. Another named operator can recover the brief and its
committing call with `get_goal_work`, starting from the goal ID. See the
[delegation workflow](worker-handoff.md#delegate-a-work-brief-through-mcp).

Local workspace access is the trust boundary: anyone able to start Harness there
can select an operator by name. The owner can revoke it with
`OperatorAPI(database).unregister_operator(operator_id)` or HTTP
`DELETE /operators/{operator_id}`. Revocation releases open assignments and denies
later writes from open sessions, including retries. Discovery hides those writes.
A new registration with the same name never restores an old session's authority.

For a saved brief with empty workspace input, a named operator can use
`prepare_attempt` and pass its returned ID to `launch_attempt`. With the
workspace runtime configured once, the owner can ask to launch work by goal ID.
For manually prepared attempts, use `--launch-config PATH` at startup.
[Worker runtime setup and the launch workflow](worker-handoff.md#prepare-and-launch-through-a-named-operator)

## Saved goals and evidence

For worker options, preparation and launch, see the
[worker workflow](worker-handoff.md#prepare-and-launch-through-a-named-operator).

Goals have stable IDs, current status and numbered definition revisions. Use
`get_goal_tree` for requirements, descendants and decisions, `get_goal_progress`
for assessments, and `get_goal_activity` and `get_run` to inspect history. Use
`get_goal_graph` when you need everything linked to a goal at once. It returns
child goals to depth 3, work, attempts, launches, saved execution observations,
artifacts, evidence, decisions, worker calls, and every call in linked runs. See
[goal graph](http-api.md#goal-graph).

For a food log, call `create_goal` with
`{"title":"Food log","target_distinct_dates":7,"retry_key":"food-log"}`.
Pass the returned goal ID to `get_goal_progress`.

Owner evidence submission remains a public model/HTTP operation; it is not an
operator MCP tool. For example, a trusted owner can record a confirmation:

```python
from pathlib import Path
from harness_api import DATABASE_PATH, GoalAPI

api = GoalAPI(Path("/absolute/path/to/workspace") / DATABASE_PATH)
api.record_observation(
    1, confirmation="I logged lunch", reported_date="2026-11-23", retry_key="lunch"
)
```

Dated owner confirmations count distinct dates, so two reports for one day
contribute one date. Progress includes all considered evidence; contributing IDs
appear under `days`. References retain owner-supplied provenance. HTTP submissions
have unknown caller attribution and do not count as owner-confirmed dates.
Completion requires a separate decision against the current revision, with exact
citations and a rationale when an operator decides. A receipt can prompt a question
without proving membership. See [terminology](../TERMINOLOGY.md#identity-and-attribution).

### Review a worker delivery and decide

For a one-time goal, a named operator can start with `get_goal_tree` and
`get_goal_work` to find the current criteria and exact artifact. After
`read_work_artifact` returns the contents, `record_artifact_review` can save a
free-form assessment, including any criteria the delivery missed. Harness records
the worker's submitter attribution and the named operator's reviewer attribution.
The review contributes no owner-confirmed events and leaves goal status unchanged.

A successful read earlier in the same run qualifies. A returned read from
another run under the same numeric registration also qualifies, even if the
other run started later. An identical
review retry returns the original observation ID even after completion, subject
to the same registration, revision and artifact checks. A completed or revoked goal rejects
new assessments.

When the operator judges the evidence sufficient and is asked to close the goal,
it calls `complete_goal` with the current revision, the review's `evidence_id`
in `evidence_ids`, and its rationale. A cited artifact review must match that
revision. `get_goal_activity` and `get_run` retain the review and decision trail.
See [worker handoff](worker-handoff.md#review-a-saved-delivery-from-its-goal).

### Plan with versioned skills

At named stdio startup, Harness imports the committed `skills/` tree
from the Harness checkout used by `make install`. The caller can start in an empty
workspace. Each skill directory contains a UTF-8 `operator.yaml` and `SKILL.md`.
The manifest declares `kind: skill`, a stable `id` matching
`[A-Za-z0-9][A-Za-z0-9_.-]*`, a positive 64-bit integer `revision`, and a
`name`, `description`, and `author`. A duplicate manifest field rejects the
catalog. The Git reader uses the original objects for its recorded commit SHA,
including in checkouts with local replacement refs.

Recorded sessions can use `list_skills()` to discover guidance and
`read_skill(id, revision)` to retrieve it. The operator chooses which revisions
to read and which subgoals to propose. An advisory plan stays in the reply.

For coding tasks, ask the operator to use Ponytail via `read_skill("ponytail", 1)`.
Ask for lite or ultra in the task prompt when you want to override the default full
mode. [Ponytail instructions](../skills/ponytail/SKILL.md)

Discovery reflects the last successful import. Removed skills leave discovery,
but their saved revisions and provenance remain readable. Changing either file
under an existing ID and revision rejects the import; bump the revision to publish
changes. Historical reads use SQLite. Invalid keys return HTTP 422 and absent
saved revisions return 404. [Seed catalog](../skills)


### Connect Kiro over local stdio

After `make install`, register an operator in the workspace you will give Kiro.
Set the environment variable to that workspace's absolute path.

```sh
HARNESS_WORKSPACE=/absolute/path/to/workspace .venv/bin/python - <<'PYTHON'
import os
from pathlib import Path
from harness_api import DATABASE_PATH, OperatorAPI

workspace = Path(os.environ["HARNESS_WORKSPACE"])
print(OperatorAPI(workspace / DATABASE_PATH).register_operator("planner"))
PYTHON
```

Add this entry to `.kiro/settings/mcp.json` in your Kiro workspace, replacing both
absolute paths. The `-P -m` arguments require the Python executable shown below.
[Kiro configuration reference](https://kiro.dev/docs/mcp/configuration/)

```json
{
  "mcpServers": {
    "harness": {
      "command": "/absolute/path/to/harness/.venv/bin/python",
      "args": [
        "-P",
        "-m",
        "harness_mcp.server",
        "--workspace",
        "/absolute/path/to/workspace",
        "--operator",
        "planner"
      ],
      "disabled": false
    }
  }
}
```

Each connection starts a fresh recorded run and imports the committed skill
catalog. Recorded MCP sessions advertise skill discovery instructions to external
clients. The goal-planning skill asks whether to start after saving a goal; approval
covers delegation, preparation and launch without another question for each step.
Skill edits require a Git commit and a fresh connection to import the new revision.
A clean disconnect finishes that server's run; an abrupt process exit
can leave it `unfinished`. No grant IDs or run IDs need to be copied. Kiro's own
tool confirmation settings remain separate from Harness authority. A workspace-only
stdio connection keeps its existing three goal reads without creating a run.

Programmatic clients can build the same arguments with
`operator_mcp_arguments(workspace=..., operator_name="planner")`. Python callers
start named sessions with `GoalAPI(database).start_run(operator_name="planner")`.
An existing run attaches with `--run-id`; its caller retains lifecycle ownership.
Named startup cannot be mixed with a run ID or scoped grant flags.


## Scoped programmatic callers

Create scoped grants through the public models and attach the run through MCP. For example:

```python
grant = api.grant_definition("plan_goals", operator_id)
run = api.start_run(definition_grant_id=grant["id"])
```

An attached stdio server takes `--run-id` and the matching scoped selector.
A planning grant authorizes roots and draft descendants only under goals that
same grant saved. Other definition and completion grants retain their exact action
and target. The model rechecks the grant, target and revision on every write,
including retries. Withdrawal denies old sessions; a replacement grant needs a
fresh session. Owner operations remain callable through public Python and HTTP
where supported.

## Identity and attribution

Named local stdio sessions bind the stable numeric registration at startup. Public models enforce authority, attribution and state transitions.
Original observations retain their submitter and observer independently from a
later operator's completion decision. Recorded reads retain exact returned
references; tool receipt can remain unknown after a lost connection. Direct owner
model and HTTP operations have their own attribution rules and no invented MCP
call. [HTTP and activity contract](http-api.md#operator-activity)
