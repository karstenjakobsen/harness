# Slice 23 — Let the operator save a goal and its plan in one conversation

Implement [SLICE23.md](SLICE23.md). Prove this consumer path:

**empty workspace → owner enables planning once for `planner` → one recorded
`operator ask "Build me X"` → saved root goal and optional draft children →
fresh session retrieves the same tree**.

The operator decides whether decomposition is useful. Harness enforces the
planning scope, records each write against its MCP call and makes retries safe.
No worker launch, work item, attempt or Nomad setup belongs in this slice.

[Goal model](../../packages/harness_api/src/harness_api/models/goals.py) ·
[Operator MCP](../../packages/harness_mcp/src/harness_mcp/server.py) ·
[Launcher](../../packages/harness_operator/src/harness_operator/codex.py) ·
[Schema](../../packages/harness_api/src/harness_api/schema.sql) ·
[Operator guide](../operator.md) · [Catalog](../../CATALOG.md)

## Prerequisite and scope

- [x] Keep the existing definition grants unchanged: `create_goal` takes no goal, `create_subgoal` is bound to one existing parent and `revise_goal` to one goal. Their CLI commands, MCP tools, retry keys and one-grant-per-run rule stay compatible.
- [x] Leave worker delegation, launch, completion, goal activation, revision of saved children and automatic decomposition outside this slice. Harness adds no rule that requires or forbids subgoals for a given request.
- [x] Keep request-specific content (hello-world, `python3 hello.py`, `Hello, world!`) in acceptance fixtures and the user's message, never in production branches, tool descriptions or prompts.

## Start with the cold baseline

- [x] Make the baseline programmatic and AI-free. Populate an isolated empty workspace through the CLI (`operator register planner`, `operator goal grant-create OPERATOR_ID`), start a recorded run bound to that grant and start the shipped stdio module as a subprocess from a programmatic MCP client.
- [x] Through that client, save a root with `create_goal`, then try `create_subgoal` under the returned root ID. Record the exact gap: `create_subgoal` is not discovered, and a direct call is denied because the run binds a `create_goal` grant. Capture this baseline in the slice handoff before changing production code.

## Add a planning grant

- [x] Add one owner-issued definition action for planning, scoped to a registered operator and no goal. It authorizes `create_goal` for top-level goals and `create_subgoal` for draft children whose parent was saved under the same planning grant, at any depth below such a root. Owner-created goals, goals from other grants and goals the grant only retrieved by another grant remain out of scope.
- [x] Decide and document retry across sessions. Tie the parent check to the grant, using the existing `goal_creation_retries` link, so a later recorded session bound to the same active grant can continue a plan after a crash or lost reply. A withdrawn grant stops further writes; a replacement grant cannot extend the old plan.
- [x] Enforce the scope in the public model operation inside the write transaction: recorded call, tool, target parent and expected parent revision, owner, registered operator, active grant and the parent's provenance under that grant. Recheck on every call, including a retry-key replay. Keep the existing stale-revision and closed-parent conflicts.
- [x] Reuse `create_delegated_goal` and `create_delegated_subgoal` and the existing creation fingerprints. Do not add a batch "save tree" operation; each node is one attributable MCP call with its own retry key. Children default to `draft` with required success criteria, as today.
- [x] Add `GoalAPI` issuance through the existing `grant_definition` path and export any new public type through `harness_api.__all__`. Update the schema directly if the action constraint needs it, and test first use and reopening a populated workspace.

## Expose it through the existing entry points

- [x] Add a thin owner CLI command, for example `operator goal grant-planning OPERATOR_ID`, that returns the grant ID and operator ID. Withdrawal uses the existing `operator goal withdraw-definition-grant`.
- [x] Keep `operator ask --definition-grant GRANT_ID` as the only session flag. When the bound grant is a planning grant, the MCP server registers both `create_goal` and `create_subgoal`. Handlers stay thin and call the public model operations; the recorder continues to capture `parent_goal_id` and `expected_parent_revision` as targets.
- [x] Update the `operator ask` launcher. Today it uses the grant action as the name of one approved MCP tool and selects instructions from a fixed map keyed by grant action, so a model/MCP-only change would leave the shipped CLI unable to start or correctly configure a planning session. Map the planning grant to approved tools `create_goal` and `create_subgoal`, and add planning instructions that let the operator decide whether to add children, chain each child to the parent ID and revision returned in this run, and use a distinct retry key per node. Keep the instructions free of request-specific content.
- [x] Add a focused launcher test that checks the actual startup arguments for a planning grant: an `approval_mode="approve"` entry for both `create_goal` and `create_subgoal`, the bound definition grant and run ID passed to the MCP server, and the planning instructions selected. Existing single-action grants still approve exactly their one tool.
- [x] Resolve the grant through the run, as today. Unrecorded or advisory sessions cannot discover or invoke either write tool, and a planning session gains no revision, completion, delegation or launch tool.
- [x] Return enough from each write for the operator to chain the next call: goal ID, revision and status. `get_goal_tree` in a fresh session must show the saved root and children without any extra owner step.

## Offline verification

- [x] Test the model with temporary SQLite databases: root only; root with children; a grandchild under a planned child; retry-key replay of root and child, including after the run ended and a new session continues under the same grant; conflicting replay; stale parent revision.
- [x] Test the authority boundary directly: a valid planning grant; a parent created by the owner; a parent created under a different `create_goal` or planning grant; a session using a plain `create_goal` grant trying `create_subgoal`; a grant withdrawn after session start; regrant and verify the old session and the new grant both cannot extend the withdrawn plan; an unregistered operator. A denied call appears in audit history as a failed call, creates no goal or retry record and has no committed or retrieved revision link. Failed transactions likewise create no goal or retry record. Earlier history stays intact.
- [x] Verify each saved node links to its committed or retrieved call revision in `get_run`, attributed to the registered operator and grant.
- [x] Through the shipped stdio module as a subprocess, check tool discovery and direct invocation for a planning session, a plain `create_goal` session and an advisory session. Add focused CLI tests for the new grant command's argument mapping, output and error exit code.

## Cold protocol proof

Prove the new capability deterministically, independent of what the live
operator chooses. Use a programmatic MCP client against the shipped stdio module
as a subprocess, with zero AI sessions.

- [x] In a fresh empty workspace populated through the CLI, issue one planning grant and start one recorded run bound to it. In that run, save a root with `create_goal` and a draft child with `create_subgoal` using the returned root ID and revision. Check both structured results and their committed revision links in `get_run`.
- [x] Start a fresh recorded advisory run with no write grant and call `get_goal_tree(root_id)`. Match the child's parent link to the root, and the root and child IDs and revisions to the planning run's results. `list_goals` alone does not prove the relationship.
- [x] Repeat the baseline with the old `create_goal` grant in the same harness so the evidence shows the child denial and the planning success side by side.

## Live acceptance

Add one signed-in live test in the operator package, marked `live`, that starts
from an empty workspace and uses only supported CLI entry points.

- [x] Register `planner`, issue one planning grant, then run one `operator ask --definition-grant GRANT_ID --trace-file PATH "Build me a small Python hello-world script ..."`. Give no goal ID, parent ID or intermediate grant.
- [x] Inspect the trace, structured tool results and saved run history. Require at least one committed `create_goal` whose desired outcome and success criteria cover running `python3 hello.py`, printing `Hello, world!` and exiting with code `0`. Leave the operator free to decide on decomposition: accept a root alone or a root with draft children, and allow natural wording. Any child must be under the saved root, linked to its own call and attributed to the planning grant. The parent–child capability itself is proven by the cold protocol proof, not by this session.
- [x] Open a fresh advisory session and ask for the saved goals. Check that it retrieves the same root ID and tree through `get_goal_tree(root_id)`, with matching IDs, parent links and revisions. Verify no work item, attempt, launch or completion decision exists.
- [x] Keep the signed-in acceptance at exactly two AI sessions (one planning session, one fresh advisory session) and record any skip. No worker, Nomad cluster or cluster preflight is involved.

## Documentation, evidence and handoff

- [x] Add the planning grant command to `CATALOG.md` and the planning-session tools to its MCP table. Define the planning grant in `TERMINOLOGY.md` alongside the other definition grants. Update the empty-workspace walkthrough in `docs/operator.md` to the one-grant flow, and state plainly that "enable planning once" means the owner issues the grant once: each planning conversation still selects it with `operator ask --definition-grant GRANT_ID`, and plain `operator ask` remains advisory. Change `README.md` only if first use changes.
- [x] Run `make check` and `make test`. Run signed-in `make test-live` and report the new planning acceptance separately from the existing live regressions; unavailable credentials or a skip leave live acceptance pending.
- [x] Create and run `SLICE23_EVIDENCE.sh` and capture its output in `SLICE23_EVIDENCE.md`, with tested revision, commands and exit statuses. Separate the cold baseline, offline/protocol results, cold protocol proof and live planning result. Preserve all earlier evidence unchanged.

Slice 23 is complete when, starting from zero goals, the owner issues one
planning grant, a single `operator ask` saves a root goal and whatever draft
children the operator judges useful, and a fresh session retrieves that tree.
Every write is attributable to its MCP call, retries are safe and the grant
cannot extend goals it did not create.


## Completion and handoff

Implemented and verified on 2026-11-29 at base `5204d4c`. The
[cold baseline](SLICE23_COLD_EVIDENCE.md) ran before production changes. It
confirmed that a `create_goal` run saves the root but does not discover
`create_subgoal`, and that a direct child call is denied.

**What changed.** The new `plan_goals` definition action is issued with
`operator goal grant-planning OPERATOR_ID` and has no `goal_id`. The public
`DEFINITION_ACTION_TOOLS` mapping is the single source for which MCP write tools
each action exposes. The server and the `operator ask` launcher both use it, so a
planning session approves `create_goal` and `create_subgoal` and gets planning
instructions. `create_delegated_subgoal` checks the parent's provenance inside the
write transaction. The parent must have a `goal_creation_retries` row for the same
grant. As a result, a later session under the same active grant can continue a
plan after a crash or lost reply. Owner goals, goals from other grants and goals
from a replacement grant stay out of scope. The schema `CHECK` now allows
`plan_goals` with no goal. Use a fresh workspace after this schema change. There
is no batch writer: each node is one recorded call with its own retry key.

**Verified.** The [evidence](SLICE23_EVIDENCE.md) records lint/formatting,
production typing, **522 offline tests**, the cold baseline and the cold protocol
proof. The proof ran through shipped stdio with zero AI sessions. One recorded
planning run saved a root and a draft child. A fresh advisory run then called
`get_goal_tree(root_id)` and matched the child's parent link and both revisions.
The model tests cover every authority case in the TODO. They also show that
denied calls are audited as failed with no goal, retry record or revision link.
The signed-in planning acceptance passed with zero skips and two AI sessions. The
operator saved one root with the requested success criterion and reasonably chose
no children. The fresh advisory session retrieved the same tree. No work item,
attempt, launch or completion was created. Eight signed-in regressions passed with
the planning and Nomad nodes deselected.

**Run notes.** The planning live case ran twice in total: once by hand while
developing, then once inside the evidence script, whose result is the one
captured. The Slice 22 Nomad combined case was deselected and not rerun. An early
`make test` run failed `test_nomad_worker_wheel` because uv's offline cache lacked
`cryptography`. After a normal sync filled the cache, the test passed unchanged.
A separate, uncommitted `except (ValueError, TypeError)` edit in
`models/goals.py` predates this slice. After the evidence run it reappeared in the
working tree, and `make check` now flags only that line: the project's ruff
formatter expects the unparenthesized form. It was left for the owner to keep or
drop. Earlier evidence is unchanged.

**Limitations.** Planning can't revise or activate the goals it saves, and
completion and work delegation remain separate grants. Each planning
conversation still passes `--definition-grant GRANT_ID`; plain `operator ask`
stays advisory.
