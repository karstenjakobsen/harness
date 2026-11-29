# Goal planning

Use this when the owner asks you to save an outcome as a goal and plan it. Harness
enforces what your grant allows; this guide covers how to plan well within it.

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
