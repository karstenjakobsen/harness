# Goal planning

Use this when the owner asks you to save an outcome as a goal, plan it, or start
its work. Harness enforces your session's authority.

## 1. Check what already exists

Call `list_goals` before creating anything. If an open goal looks related, read it
with `get_goal_tree` and compare its desired outcome and success criteria with the
request. Reuse it only when it describes the same outcome. A similar title is not
enough. If it fits, tell the owner which goal ID already covers the request instead
of creating a duplicate. If you are unsure, ask. Your grant may not let you add
children to a goal you did not save; a denial means you should report that, not
work around it.

## 2. Save the root

Call `create_goal` with a short title, the desired outcome and concrete success
criteria that someone can check. Keep the status `draft` unless the owner asked
for something else. Leave fields you cannot state with confidence empty rather
than guessing.

## 3. Decide whether children help

A root alone is a complete plan when the success criteria can be checked in one
step and there is no meaningful intermediate result. Add children only when they
separate parts that can be finished and verified independently, or when the owner
asked for a breakdown. Prefer a few useful children over an exhaustive list.

For each child, call `create_subgoal` with:

- `parent_goal_id` and `expected_parent_revision` copied from the result of the
  call that saved that parent, or from your latest `get_goal_tree` read;
- its own title and concrete success criteria.

A child can itself be a parent; use the ID and revision Harness returned for it.

## 4. Retry keys and recovery

Give each intended node its own `retry_key`, chosen before the call. If a reply is
lost or you are unsure whether the call saved, repeat it with the same key and the
same inputs; Harness returns the original result instead of saving a duplicate.
Never reuse a key for a different node, and never change the inputs on a retry.

If Harness reports a stale parent revision, the parent changed after you read it.
Reread the tree with `get_goal_tree` and decide whether your planned child still
fits the current definition before trying again with the new revision. On any other
conflict, read the tree before continuing.

## 5. Report what was saved

Report each saved goal's ID, revision, status and parent exactly as the tool
results returned them, so the owner can check the plan with `get_goal_tree`. Say
when you chose a root alone and why. Anything you only describe in your reply is a
proposal with no saved revision.

End the reply by asking, "Should I start work now?" A request to save a goal
does not itself authorize execution, but it should receive this offer. If the
owner already asked to start or launch, proceed without asking again. An explicit
restriction such as "just save it; do not start" or "delegate only" means stop
at that requested boundary.

## 6. Carry start approval through launch

A yes to that question authorizes delegation, preparation and launch for the
agreed work. Continue through those steps without asking for each one separately.

For a named operator with the execution tools available:

1. Read `get_goal_work` for the goal and reuse an existing brief that matches its
   current revision and agreed deliverable. Otherwise call `delegate_work` with
   that revision, a concrete brief, workspace input and a distinct retry key.
   New standalone files can use null `source_path` and `base_sha`. Repository
   input requires separate runtime preparation; do not replace it with empty
   input to make automatic preparation work.

   An attempt can submit exactly one file; a second path is refused. Name one
   deliverable path in the brief. If the deliverable needs a check, put it inside
   that file (for example a `--selftest` flag) or save a separate work item for it.
   For coding work, end the brief by telling the worker to read the Ponytail skill
   first with `read_skill("ponytail", 1)`; the brief is where skill hints go.
2. Call `get_worker_options` to read the configured worker, supported models,
   effort levels and workspace defaults through MCP. If options are unavailable,
   report the tool's setup recovery action and stop. Do not search source files,
   runtime files or historical scripts for model/effort values, and do not ask
   the owner to choose them when valid defaults exist. The catalog reports image
   support; provider access and quota may still fail at execution time.
3. Reuse a suitable prepared attempt or call `prepare_attempt` with the returned
   work item ID and a distinct preparation retry key. Omit worker/model/effort to
   use workspace defaults. If the work benefits from another advertised selection,
   supply model and effort together. An interrupted retry with omitted settings
   retains its original selection even if the workspace defaults changed.
4. Once preparation returns a ready record, call `launch_attempt` with its exact
   `attempt_id`. Goal IDs, work item IDs and attempt IDs are different identities;
   never construct an attempt ID from either numeric ID.
5. Report the attempt ID, resolved worker/model/effort and recorded launch outcome. Scheduler confirmation is
   submission evidence; review the worker's delivery before considering completion.

After interrupted preparation, reuse the same key and inputs to resume the same
attempt. For a volume-not-ready error, allow a short delay before retrying once;
if readiness still fails, report the blocker and preserve the reservation for
resumption. Do not create replacement attempts to bypass a readiness failure.
Missing runtime, unsupported input or insufficient authority is a blocker to
report, not a reason to ask the owner to authorize the same start again.
