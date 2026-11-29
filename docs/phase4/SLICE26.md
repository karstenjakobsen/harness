**I’d make Slice 26 “Let an operator delegate work on a saved goal revision through MCP.”** After the Slice 25 workspace fix, this is the first missing step in the user journey. Today the operator can save a goal and launch a *prepared* attempt, but a person still has to translate the goal into a worker assignment. Writing that brief is exactly the judgment you wanted the operator to own.

I’d give the slice **one new MCP tool**:

```python
delegate_work(goal_id, expected_revision, brief, workspace_input, retry_key) -> WorkItem
```

- **The operator decides** whether work is needed, how much to delegate, and what the worker should deliver. Optional skill hints go in the brief.
- **Harness records** the immutable brief, workspace input, goal revision, delegating operator, and committing run and call. Reuse `WorkAPI.delegate_work` and extend its authorization to named sessions. An identical retry returns the original work item.
- **The owner can inspect** what was delegated through the existing `get_goal_work(goal_id)`. The work item exists even if a worker never runs.

**Acceptance can be entirely cold.** In an empty workspace, register `planner`, use `operator call` to create a goal, then call `delegate_work`.d From a fresh process, use only the goal ID to recover the exact brief and its committing call. Replay the delegation and verify **one work item, zero attempts, zero scheduler calls**, with the goal still open. Also check that an advisory session cannot delegate. That exercises the same MCP path available to `ask` and Kiro.

I’d leave model, effort, credentials, scratch, and Nomad out of this slice. Those choices belong to an **execution attempt**. The distinction pays off the first time a worker fails: the operator can try another worker against the same brief and retain both attempts. If the brief itself was wrong, it can delegate a new work item.