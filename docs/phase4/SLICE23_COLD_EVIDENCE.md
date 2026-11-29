# Slice 23 cold MCP baseline

Base: `5204d4c`, before production changes. Command: `uv run --locked --all-packages python docs/phase4/SLICE23_COLD.py`; exit **0**. Zero AI sessions. The owner CLI registered `planner` and issued a `create_goal` grant; a programmatic client drove the shipped stdio module in one recorded run bound to that grant.

```text
Tool 'create_subgoal' not listed, no validation will be performed
Write tools under create_goal grant: ["create_goal"]
create_goal: {"goal_id": 1, "revision": 1, "status": "draft"}
create_subgoal isError: True - create_subgoal is unavailable in this session.
call 1 create_goal returned committed {'goal_id': 1, 'revision': 1}
call 2 create_subgoal denied committed None
Goals saved: [1]
```

**Gap:** the run saves the root, but `create_subgoal` is not discovered and a direct call under the returned root ID is denied, because the run binds a `create_goal` grant and a run can bind only one grant. Adding a child required a second, parent-scoped owner grant and a new session. Source: [SLICE23_COLD.py](SLICE23_COLD.py).
