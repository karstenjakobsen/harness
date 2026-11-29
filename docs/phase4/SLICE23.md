**In an empty workspace, the operator’s first write is `create_goal`.** For “build me a small Python hello-world script,” one top-level goal is enough. The operator can save the requested outcome and a success criterion: running `python3 hello.py` prints `Hello, world!` and exits with code `0`. A subgoal is optional. A worker comes later.

You can try that flow **today** without creating the goal yourself. From the empty workspace, with the Harness environment active:

1. Run `operator register planner` and copy the **operator ID**.
2. Run `operator goal grant-create OPERATOR_ID` and copy the **grant ID**.
3. Give the operator your request with that grant:

   ```bash
   operator ask --definition-grant GRANT_ID \
     "I want a small Python hello-world script. Create and save a goal for it, include how we'll know it works, and tell me its ID."
   ```

Then run `operator ask "Which goals are open?"` from the same directory. The goal should now appear because the operator saved it through audited MCP.

We agree on the next **user-facing outcome**: from an empty workspace, you should be able to say `operator ask "Build me X"`, and the operator should save a goal and decide whether it needs subgoals.

**`create_goal` and `create_subgoal` are already exposed through MCP.** The gap is that `create_goal` requires a creation grant, while `create_subgoal` requires a separate grant tied to a parent ID. In an empty workspace that parent ID doesn’t exist yet, and today an `ask` session can bind only one grant.

I’d call the next slice **“Let the operator save a goal and its plan in one conversation.”** The owner enables planning once for `planner`. A single recorded session can then create a root goal and add draft children beneath the root it just created. The operator decides whether decomposition is useful. Each write remains attributable to its MCP call.

**Acceptance:** start with zero goals, ask once, then open a fresh session and retrieve the saved tree. No manual grant between parent and child, no worker launch, and no Nomad setup. For hello-world, a tree containing just the root is a valid plan.