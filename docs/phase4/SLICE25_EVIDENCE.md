# Slice 25 evidence

> User manual test

▸ What's new
  Approve for me, cloud sessions, memory, local sandbox and specs.
────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
  can you create goals ?

• Thought for 1s...
    ╰ Yes, I have goal-creation tools available, so I should confirm that and ask what goal they'd like to set up.
• Yes. I can create goals and subgoals through the harness tools, and I can also list goals, revise them, and track their progress.

  What should the goal be? Send the goal text and any requirements. If it's a subgoal, include the parent goal.

▸ Credits: turn 0.12 • session 0.12 | Time: 3s
────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
  list all goals

    ▸ 2 steps · 1 harness, 1 other                                                                                                                                                                                                                      0.1s

• Permission policy changed to approve for me


• Done. There are no saved goals.

  Send me the goal text and I'll create the first one.

▸ Credits: turn 0.32 • session 0.44 | Time: 17s
────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
  lets create a simple goal. create a hello world python script. bash and should just be able to be called once

    ▸ 1 step · 1 other                                                                                                                                                                                                                                  0.0s

• Thought for 1s...
    ╰ That phrase about bash being called once is ambiguous, but I'll treat it as a constraint meaning the script should only need to run a single time, and note that in the success criteria. I'll default to marking this as a draft status for safety.
    ▸ 1 step · 1 harness                                                                                                                                                                                                                                1.2s

• Done. I created goal 1, "Create a hello world Python script", at revision 1 with status draft.

  - Success criteria: the script prints "Hello, World!", and bash is called only once, to run it.
  - Assumption: I read "bash should just be able to be called once" as a limit on bash calls, not on how often the script can run. Tell me if you meant something else.
  - Status: I left it as a draft, so it isn't active yet. I can activate it or assign it if you want.

▸ Credits: turn 0.26 • session 0.71 | Time: 9s
────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
  what can we do with the goal ?

• Done. These are the actions I can take on goal 1:

  - Revise it: change the title, criteria, or status, for example from draft to active. This creates a new revision, and the goal ID stays the same.
  - Add subgoals: break it into smaller goals.
  - Launch an attempt: have a worker try to complete it.
  - Check progress: view the goal's progress, its work and its activity.
  - Read artifacts: open the work artifacts, runs, and attempt executions it produced.
  - Complete it: mark it done by citing evidence.

  I'd suggest activating the goal and then launching an attempt. Do you want me to?

▸ Credits: turn 0.08 • session 0.80 | Time: 2s
────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
  break it into smaller goals.

    ▸ 1 step · 1 other                                                                                                                                                                                                                                  0.0s

• Two subgoals: write the script, then run it once.
    ▸ 2 steps · 2 harness                                                                                                                                                                                                                               2.1s

• Done. I created two draft subgoals under goal 1.

  - Goal 2, "Write hello_world.py": the script is written with file tools, with no bash.
  - Goal 3, "Run hello_world.py with a single bash call": one bash call runs the script and the output is "Hello, World!".

  Completing the subgoals doesn't complete goal 1. Goal 1 still needs its own completion decision. I can activate them or launch an attempt next if you want.

▸ Credits: turn 0.43 • session 1.23 | Time: 14s
────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
  Check progress

    ▸ 4 steps · 2 harness, 2 other                                                                                                                                                                                                                      2.7s

• No progress yet. All three goals are still drafts with no work started.

  - Goal 1, Create a hello world Python script: draft, revision 1, no operator, no completion, no evidence.
  - Goal 2, Write hello_world.py: draft, revision 1, no operator, no completion.
  - Goal 3, Run hello_world.py with a single bash call: draft, revision 1, no operator, no completion.

  Goal 1's progress result is "unavailable". Nothing has been assigned or attempted.

  Next step is to activate the goals and launch an attempt. Do you want me to?

▸ Credits: turn 0.42 • session 1.65 | Time: 13s
────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
  yes

    ▸ 2 steps · 2 other                                                                                                                                                                                                                                 0.0s

• Thought for 1s...
    ╰ I notice revise_goal lacks a status field, so I can't activate it that way, and launch_attempt needs an existing prepared attempt_id which I don't have—I'm stuck here and should report this blocker.
• Blocked. I can't activate the goals or launch an attempt with the tools I have.

  - Activating: revise_goal has no status field, so I can't change a draft to active. A goal can only be created as active, not changed afterward.
  - Launching: launch_attempt needs an attempt ID that was already prepared. I have no tool to prepare one, and none exists yet.

  Options:
  - Recreate as active: I create a new goal 1 with status: active, plus new subgoals. But subgoals are always created as drafts. The old drafts would stay in the list, since I can't delete them.
  - Do it outside the tools: you activate the goals and prepare an attempt through the harness CLI, then give me the attempt ID to launch.

  Which do you prefer?

▸ Credits: turn 0.21 • session 1.87 | Time: 5s


> AUTOMATED

Verified on 2026-11-29 against base revision `e412b77a27711dc9c4c6f48dc4fdb16ccd62050a` and the working-tree candidate
identified in the cold capture below.

- `make check`: passed.
- `make test`: **537 passed, 19 deselected**.
- Installed CLI acceptance: **12 passed**. Exactly `register`, `ask`, `call`;
  repeat admin registration; discovery parity with the shipped named server;
  cross-process draft creation, tree read and retry; original committing call and
  operator; explicit/default destinations; retired commands/options and failure exits.
- Prepared launch through `call`: **1 passed**, using a local HTTP fixture.
  Startup carries trusted configuration; named runs have null grant IDs; replay
  observes the original launch with only one fixture submission.
- Model registration and HTTP contract: **11 passed**.
- Signed-in operator checks: **all nine applicable cases passed across the full
  run and targeted rerun**. The full `make test-live` attempt had eight passes and
  one fixture failure: constructing `GoalAPI` already initializes its database.
  After replacing the absent-file assertion with an empty-goal assertion, the
  exact failing signed-in case passed (**1 passed**). Both captures are below.

Cold acceptance used zero AI sessions and zero real Nomad jobs. Signed-in checks
used Codex and temporary workspaces without Nomad. No cluster lifecycle operation,
real worker launch or Kiro UI session was run. Existing historical evidence was
left unchanged. Preparing attempts and owner administration remain outside this CLI.

The first sandboxed MCP runs timed out; running the same subprocess path outside
the sandbox exposed a test fixture with no Git in PATH, which was corrected for
named skill-catalog startup. An initial broad offline run used an empty temporary
uv cache and failed only its wheel dependency installation; the final complete
run below used the populated cache and passed.

## Captured cold run

Command: `docs/phase4/SLICE25_EVIDENCE.sh` (exit 0).

````text
Slice 25 cold acceptance: installed register/ask/call CLI; zero AI sessions and zero real Nomad jobs.
Command: git rev-parse HEAD
e412b77a27711dc9c4c6f48dc4fdb16ccd62050a
Exit status: 0
Command: git status --short
 M AGENTS.md
 M CATALOG.md
 M Makefile
 M README.md
 M TERMINOLOGY.md
 M docs/http-api.md
 M docs/operator.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/models/accounts.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/tests/launch_support.py
 M packages/harness_api/tests/test_accounts.py
 M packages/harness_api/tests/test_accounts_http.py
 M packages/harness_api/tests/test_registered_sessions.py
 M packages/harness_api/tests/test_work.py
 M packages/harness_mcp/src/harness_mcp/worker.py
 M packages/harness_mcp/tests/test_named_stdio.py
 M packages/harness_operator/pyproject.toml
 M packages/harness_operator/src/harness_operator/__init__.py
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/src/harness_operator/commands/ask.py
 D packages/harness_operator/src/harness_operator/commands/get.py
 D packages/harness_operator/src/harness_operator/commands/goal.py
 D packages/harness_operator/src/harness_operator/commands/list.py
 M packages/harness_operator/src/harness_operator/commands/register.py
 D packages/harness_operator/src/harness_operator/commands/run.py
 D packages/harness_operator/src/harness_operator/commands/unregister.py
 D packages/harness_operator/src/harness_operator/commands/user.py
 D packages/harness_operator/src/harness_operator/commands/work.py
 M packages/harness_operator/src/harness_operator/terminal.py
 D packages/harness_operator/tests/test_accounts_cli.py
 M packages/harness_operator/tests/test_ask.py
 D packages/harness_operator/tests/test_create_goal.py
 D packages/harness_operator/tests/test_goal_cli.py
 M packages/harness_operator/tests/test_goal_plan_live.py
 M packages/harness_operator/tests/test_launch_handoff.py
 M packages/harness_operator/tests/test_planning_live.py
 D packages/harness_operator/tests/test_register.py
 D packages/harness_operator/tests/test_work_cli.py
 M packages/harness_operator/tests/test_work_handoff.py
 M packages/harness_operator/tests/test_worker_review.py
 M packages/harness_operator/tests/test_worker_review_live.py
 M uv.lock
?? docs/phase4/SLICE25_EVIDENCE.sh
?? docs/phase4/SLICE25_TODO.md
?? packages/harness_operator/src/harness_operator/commands/call.py
?? packages/harness_operator/tests/test_call.py
Exit status: 0
Tested tracked diff SHA256 (excluding capture and progress checklist): 3aacae0655132d894278cbad2f06e5e44207fb6848701599f913fd7bd0df591e
Candidate 1b70c2bd5271b27ffd81a0e3a9b3f649a35e9c27315fd89c19442525726e3eb1 AGENTS.md
Candidate 7da4588e271151ffad97f4d58182c0b559ba2860594b6444c55c2a56723f6328 CATALOG.md
Candidate 4c8babfd8fd4c330a85e0c9c4c849d5b1d070246af36d94cab9e3b8f39215921 Makefile
Candidate 1089e5d91880b5716a1d300029237fae114fad2d699b1128a8969e3628589bfd README.md
Candidate cc710a86872604f7b24007232097430c691aed9f3e37125981c16a771cfa8709 TERMINOLOGY.md
Candidate c8f79e92e7148a47fe5ac3b26890c820d375cfac21806030d1984b65bd7156aa docs/http-api.md
Candidate d3cc3a1ef4d8ddda8ab545c2393b69ca3547c02811cb6e6fb681a8a5bba297f0 docs/operator.md
Candidate 598f96ff8557588d3b7a829181e75abeb16012e3a941c6354ab8860fd6e5660f docs/phase4/SLICE25_EVIDENCE.sh
Candidate f7b051a7345c6dc23f5e84c3b8aa42090924c427392bdb7a1c0ff479e27ba470 docs/worker-handoff.md
Candidate 32c686cfdc6c5a2178fdcb19263f71442d6f14c68da526491945d47db23e4ddc packages/harness_api/src/harness_api/models/accounts.py
Candidate 9343662fc208791490d5023a3f0245730e5a2dd3d0655eeac69f29e4961e7fc2 packages/harness_api/src/harness_api/schema.sql
Candidate 6dd3921b1e7c6c1f04c7ab7c33b0dfb71f190d5266854d6d6d657f6af3c67149 packages/harness_api/tests/launch_support.py
Candidate 2c3a372cdca1ed5605b2eb063d3d62534ec8e275706130f0ded2311cafa3cd6f packages/harness_api/tests/test_accounts.py
Candidate 7ea8e84e3b2b2cea4bdac741865e9eb9b7f32a08caed6a936327dcd6cad367ed packages/harness_api/tests/test_accounts_http.py
Candidate 4bece46b42ae877e2f5d0246e4154885d91883310b9f49a4be2a60681c3747ad packages/harness_api/tests/test_registered_sessions.py
Candidate 2485a565a3181fa593a38cc4c70541809ebf7d7f6cb962116df20bbfaf64ef64 packages/harness_api/tests/test_work.py
Candidate 333bf61b0fe5ede67f53157113764d0df39e0c5b33804d8a8c99977bf6529125 packages/harness_mcp/src/harness_mcp/worker.py
Candidate e4b0a875d3568611763ad4b48f2d57ba967e9451a3e325caaf9179bcb07ffe15 packages/harness_mcp/tests/test_named_stdio.py
Candidate ccbfd7526455009ee35d40e42a0165e3742bec4da6e6a9173d9672d6dee6abd9 packages/harness_operator/pyproject.toml
Candidate 1b88db95510fc5e28022b1c33f438ee55524d4864f49934527a85c247ff80fc9 packages/harness_operator/src/harness_operator/__init__.py
Candidate 12400246e1ec99284b18a7afc29bee9236d263d96435b6421c669988c6d735c1 packages/harness_operator/src/harness_operator/codex.py
Candidate 20376f7cdfe165a7af6b300d13386269ab962f28b7efb5bddedf053331c4a77c packages/harness_operator/src/harness_operator/commands/ask.py
Candidate beac0046bc2249a13201185f90f1380a9b41bff9cbe5e9da3cf2167acec9350e packages/harness_operator/src/harness_operator/commands/call.py
Candidate deleted packages/harness_operator/src/harness_operator/commands/get.py
Candidate deleted packages/harness_operator/src/harness_operator/commands/goal.py
Candidate deleted packages/harness_operator/src/harness_operator/commands/list.py
Candidate b88e2a2cbf3da260a8a1d138435058f0140048ebd98bc4df2cb36079aa753dc0 packages/harness_operator/src/harness_operator/commands/register.py
Candidate deleted packages/harness_operator/src/harness_operator/commands/run.py
Candidate deleted packages/harness_operator/src/harness_operator/commands/unregister.py
Candidate deleted packages/harness_operator/src/harness_operator/commands/user.py
Candidate deleted packages/harness_operator/src/harness_operator/commands/work.py
Candidate 10820613eddf9b1ef6b6aa3f829690cd720fe03ca19e9d99ca35c1dcfbaf27e8 packages/harness_operator/src/harness_operator/terminal.py
Candidate deleted packages/harness_operator/tests/test_accounts_cli.py
Candidate 1a931df4f00054f0777f539fa847764cce5f3b5d6633e4a71b86425ad878c1e1 packages/harness_operator/tests/test_ask.py
Candidate 02f66bf08ee4540cf6c8644b49278090e23a631f0df2fee7752ef7fd7ebf323a packages/harness_operator/tests/test_call.py
Candidate deleted packages/harness_operator/tests/test_create_goal.py
Candidate deleted packages/harness_operator/tests/test_goal_cli.py
Candidate f3f5dafbf3316f18a641b5fa6faedb920ccb75f99b6268bc0a7f9ff19caef7c1 packages/harness_operator/tests/test_goal_plan_live.py
Candidate 9f97ee26cdbba71e6cb427a6702947726317dc34b7b81f8746b71ed82614d569 packages/harness_operator/tests/test_launch_handoff.py
Candidate 83b195b3724b14a59600dff32e4e1b8e329ff2dbd71bc94dc3989679d417a00a packages/harness_operator/tests/test_planning_live.py
Candidate deleted packages/harness_operator/tests/test_register.py
Candidate deleted packages/harness_operator/tests/test_work_cli.py
Candidate 1bc4292373ba0c509755763109c06a4b6b56240b538cf96046fae63152f54709 packages/harness_operator/tests/test_work_handoff.py
Candidate dec972bd261b399b7263f2734c1c7eb26d9cca249baebbb7ea8da7dcf8c116ba packages/harness_operator/tests/test_worker_review.py
Candidate 072b7887d64319f30ea8f2d5ef4bf17f07314b43305c77b605b34e81d5560779 packages/harness_operator/tests/test_worker_review_live.py
Candidate 168da65dbca8b2c5855ebc725825e596322d6477017b998a70bfac51af7e9ce7 uv.lock
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
182 files already formatted
Exit status: 0
Command: make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 556 items / 19 deselected / 537 selected

packages/harness_api/tests/test_accounts.py ......                       [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  7%]
..................................                                       [ 13%]
packages/harness_api/tests/test_delegated_completion.py ........         [ 15%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 17%]
.........                                                                [ 19%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 21%]
packages/harness_api/tests/test_goals.py ............................    [ 26%]
packages/harness_api/tests/test_http.py ..........                       [ 28%]
packages/harness_api/tests/test_launch.py .............................. [ 34%]
..........................                                               [ 39%]
packages/harness_api/tests/test_nomad.py ............................... [ 44%]
...................                                                      [ 48%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 52%]
...................                                                      [ 56%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 56%]
packages/harness_api/tests/test_registered_sessions.py ....              [ 57%]
packages/harness_api/tests/test_run_activity.py .....                    [ 58%]
packages/harness_api/tests/test_skill_source.py ..                       [ 58%]
packages/harness_api/tests/test_skills.py .....                          [ 59%]
packages/harness_api/tests/test_work.py ................................ [ 65%]
..                                                                       [ 65%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 69%]
...........................                                              [ 74%]
packages/harness_api/tests/test_work_review.py .....................     [ 78%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 79%]
packages/harness_mcp/tests/test_list_goals.py ................           [ 82%]
packages/harness_mcp/tests/test_named_stdio.py .......                   [ 84%]
packages/harness_mcp/tests/test_worker.py .......                        [ 85%]
packages/harness_operator/tests/test_ask.py .......                      [ 86%]
packages/harness_operator/tests/test_call.py ............                [ 89%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 89%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 92%]
......................                                                   [ 96%]
packages/harness_operator/tests/test_launch_handoff.py .....             [ 97%]
packages/harness_operator/tests/test_work_handoff.py .                   [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 537 passed, 19 deselected in 143.47s (0:02:23) ================
Exit status: 0
== Separate installed CLI processes: inventory, admin registration, discovery parity, create/read/retry, audit, errors and destinations ==
Command: uv run --locked --all-packages pytest -q -s -W error packages/harness_operator/tests/test_call.py
Processing request of type ListToolsRequest
Cold installed CLI: exactly register/ask/call; repeat registration ID=1; discovery parity; goal=1 created, read and replayed across processes; committing run=3; zero AI sessions/jobs.
............
12 passed in 23.69s
Exit status: 0
== Prepared launch through call: fixture-only submission and read-only replay ==
Command: uv run --locked --all-packages pytest -q -s -W error packages/harness_operator/tests/test_launch_handoff.py -k call_launch
.
1 passed, 4 deselected in 2.68s
Exit status: 0
== Public registration identity and HTTP response contract ==
Command: uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_accounts.py packages/harness_api/tests/test_accounts_http.py
...........                                                              [100%]
11 passed in 0.91s
Exit status: 0
Command: git diff --check
Exit status: 0
PASS Slice 25 cold acceptance. Signed-in ask acceptance is reported separately. No Nomad lifecycle or real workload acceptance was run.
````

## Signed-in run and fixture correction

Command: `UV_CACHE_DIR=/tmp/harness-uv-cache make test-live` (exit 2 from the one
fixture failure described above; eight signed-in checks passed).

````text
uv run --locked --all-packages pytest -s -m "live and not nomad"
   Building harness-operator @ file:///home/karsten/projects/github/karstenjakobsen/harness/packages/harness_operator
warning: `build_system.requires = ["uv-build>=0.9.27,<0.10.0"]` does not contain the current uv version 0.12.5
      Built harness-operator @ file:///home/karsten/projects/github/karstenjakobsen/harness/packages/harness_operator
Uninstalled 1 package in 0.63ms
Installed 1 package in 3ms
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 552 items / 543 deselected / 9 selected

packages/harness_operator/tests/test_goal_plan_live.py F....
Owner's question
Goal ID 1.
Who changed the success criteria for this goal, what changed, and which run and call saved it?

Signed-in operator B's reply
Registered operator **ID 1** changed Goal 1, **Join the library**. Revision 1 required active membership. Revision 2 added a requirement to successfully complete the first library checkout.

**Run 1, call 5** (`revise_goal`) saved revision 2 on November 29, 2026, at 14:59:17 as recorded. The call returned successfully and showed the goal as **active**.

Verified HTTP response excerpts
{
  "/goals/1/history?view=activity": {
    "revision_1_criteria": "Membership is active",
    "revision_2_criteria": "Library membership is active and the first library checkout has been completed successfully.",
    "committing_call": {
      "run_id": 1,
      "sequence": 5
    },
    "activity_read": {
      "run_id": 2,
      "sequence": 1
    }
  },
  "/runs/1": {
    "operator_id": 1,
    "definition_grant": null,
    "call": {
      "sequence": 5,
      "tool": "revise_goal",
      "outcome": "returned",
      "committed_revision": {
        "goal_id": 1,
        "revision": 2
      }
    }
  },
  "/runs/2": {
    "operator_id": 2,
    "granted_goal_id": null,
    "calls": [
      {
        "sequence": 1,
        "tool": "get_goal_activity",
        "outcome": "returned",
        "returned_history": {
          "goal_id": 1,
          "timeline": [
            {
              "kind": "revision",
              "revision": 1,
              "committing_call": null
            },
            {
              "run_id": 1,
              "sequence": 2,
              "kind": "call",
              "at": "2026-11-29 14:59:09.716790",
              "tool": "list_goals",
              "outcome": "returned",
              "relationship": "listed"
            },
            {
              "run_id": 1,
              "sequence": 3,
              "kind": "call",
              "at": "2026-11-29 14:59:09.736502",
              "tool": "get_goal_tree",
              "outcome": "returned",
              "relationship": "requested"
            },
            {
              "run_id": 1,
              "sequence": 5,
              "kind": "call",
              "at": "2026-11-29 14:59:17.534442",
              "tool": "revise_goal",
              "outcome": "returned",
              "relationship": "revision_target"
            },
            {
              "kind": "revision",
              "revision": 2,
              "committing_call": {
                "run_id": 1,
                "sequence": 5
              }
            }
          ]
        }
      },
      {
        "sequence": 2,
        "tool": "get_run",
        "outcome": "returned",
        "returned_history": {
          "run_id": 1,
          "outcome": "succeeded",
          "calls": [
            {
              "run_id": 1,
              "sequence": 1,
              "outcome": "returned",
              "committed_event_id": null,
              "retrieved_event_id": null,
              "committed_revision": null,
              "retrieved_revision": null
            },
            {
              "run_id": 1,
              "sequence": 2,
              "outcome": "returned",
              "committed_event_id": null,
              "retrieved_event_id": null,
              "committed_revision": null,
              "retrieved_revision": null
            },
            {
              "run_id": 1,
              "sequence": 3,
              "outcome": "returned",
              "committed_event_id": null,
              "retrieved_event_id": null,
              "committed_revision": null,
              "retrieved_revision": null
            },
            {
              "run_id": 1,
              "sequence": 4,
              "outcome": "returned",
              "committed_event_id": null,
              "retrieved_event_id": null,
              "committed_revision": null,
              "retrieved_revision": null
            },
            {
              "run_id": 1,
              "sequence": 5,
              "outcome": "returned",
              "committed_event_id": null,
              "retrieved_event_id": null,
              "committed_revision": {
                "goal_id": 1,
                "revision": 2
              },
              "retrieved_revision": null
            }
          ]
        }
      }
    ]
  }
}
B's run made no goal changes.
.
Owner's question
For my ‘Build a chess game in Go’ goal, what subgoals would you propose, and how would you verify that a move cannot leave your own king in check?

Signed-in operator's reply
**Build a chess game in Go** · Goal #1 · Active · Revision 1. The saved goal has no subgoals or success criteria yet. I’d start with a local two-player command-line game.

### Proposed subgoals

1. **Represent the position.** Load the starting position and test positions from FEN. Verify that the board, side to move, castling rights, and en passant square load correctly.
2. **Generate legal moves.** Implement piece movement, captures, and king safety, then cover castling, en passant, and promotion. Verify through the public move API that legal moves succeed and rejected moves leave the position unchanged.
3. **Play and finish a game.** Accept moves in the terminal, display the board, and report checkmate and draws. Verify a scripted game from the starting position through checkmate, with separate fixtures for stalemate and other draw rules.

### How I’d verify king safety

Apply each candidate move to a copy of the position, including any capture or special-move effects. Find the moving side’s king on the resulting board and reject the move if the opponent attacks that square. Use a square-attack check that accounts for pawn attack directions and adjacent kings.

Start with a table-driven Go test using `k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1`. White’s rook on e2 shields its king on e1 from Black’s rook on e8.

| Move | Expected | What it verifies |
|---|---|---|
| `e2f2` | Rejected | Moving off the e-file exposes White’s king. Assert that the board and side to move stay unchanged. |
| `e2e3` | Accepted | The pinned rook can move along the e-file while still shielding its king. |

The smallest next step is to write those two cases against the public move API and run `go test ./...` once the API is in place.

Verified HTTP response excerpts
{
  "/runs/1": {
    "mode": "advisory",
    "outcome": "succeeded",
    "calls": [
      {
        "sequence": 2,
        "tool": "list_skills",
        "outcome": "returned",
        "returned_skills": [
          {
            "id": "chess-rules",
            "revision": 1
          },
          {
            "id": "go-testing",
            "revision": 1
          },
          {
            "id": "goal-planning",
            "revision": 1
          },
          {
            "id": "worker-handoff",
            "revision": 1
          }
        ]
      },
      {
        "sequence": 3,
        "tool": "read_skill",
        "outcome": "returned",
        "returned_skills": [
          {
            "id": "chess-rules",
            "revision": 1
          }
        ]
      },
      {
        "sequence": 5,
        "tool": "read_skill",
        "outcome": "returned",
        "returned_skills": [
          {
            "id": "go-testing",
            "revision": 1
          }
        ]
      },
      {
        "sequence": 6,
        "tool": "read_skill",
        "outcome": "returned",
        "returned_skills": [
          {
            "id": "goal-planning",
            "revision": 1
          }
        ]
      }
    ]
  },
  "/skills/chess-rules/revisions/1": {
    "source_path": "skills/chess-rules",
    "commit_sha": "e412b77a27711dc9c4c6f48dc4fdb16ccd62050a",
    "content_hash": "fdf0371dcd5609343e69b6c78202dfd56769cdb55489a7f93254f33a9752ad05",
    "instructions_excerpt": "# Verify king safety\n\nA sliding piece can move along an open rank or file, yet a move that exposes its own king to attack is illegal. When planning move generation, separate the piece’s movement rules from the king-safety check. Apply a candidate move to a copy of the position, then test whether the opponent attacks the moving side’s king."
  },
  "/skills/chess-rules/revisions/1/reads": [
    {
      "run_id": 1,
      "sequence": 3
    }
  ],
  "/skills/go-testing/revisions/1": {
    "source_path": "skills/go-testing",
    "commit_sha": "e412b77a27711dc9c4c6f48dc4fdb16ccd62050a",
    "content_hash": "b0d10b00b48eebb76c9733dfbc05c8798d236502c836f9a1af89d0c5be0003a3",
    "instructions_excerpt": "# Test a move rule in Go\n\nGive each test case a position, side to move, candidate move and expected result. Pair a move that violates the rule with a nearby legal move from the same position. A legality check that always returns false should fail the second case."
  },
  "/skills/go-testing/revisions/1/reads": [
    {
      "run_id": 1,
      "sequence": 5
    }
  ],
  "/skills/goal-planning/revisions/1": {
    "source_path": "skills/goal-planning",
    "commit_sha": "e412b77a27711dc9c4c6f48dc4fdb16ccd62050a",
    "content_hash": "d873a678064187b2aacf8822ba1e5ee654949f1824831d229f68f33bf534769b",
    "instructions_excerpt": "# Goal planning\n\nUse this when the owner asks you to save an outcome as a goal and plan it. Harness\nenforces what your grant allows; this guide covers how to plan well within it."
  },
  "/skills/goal-planning/revisions/1/reads": [
    {
      "run_id": 1,
      "sequence": 6
    }
  ]
}
Goal 1 after the run: revision 1, 0 descendants.
.
Owner request
Break my “Build a chess game in Go” goal into subgoals and save them for review. For each subgoal, say how we could tell it was done.

Advisory reply (zero children saved)
**Build a chess game in Go** · Goal #1 · Active · Revision 1

I assumed a local two-player terminal game. The advisory session has no tool for creating subgoals, so these proposals are ready for review here and have no saved goal IDs.

| Proposed subgoal | How to tell it’s done |
|---|---|
| Model the board and game state | A Go test verifies the standard starting position, White to move, and both sides’ castling rights. Applying `e2e4` moves the pawn and passes the turn to Black. |
| Enforce legal moves | Table-driven tests cover piece movement, check, castling, en passant, and promotion. With White’s king on e1 and rook on e2 facing Black’s rook on e8, `e2f2` is rejected without changing the board or turn, while `e2e3` is accepted. |
| Detect game results | Tests verify that Fool’s Mate ends in a Black win, that stalemate and a king-versus-king position end in draws, and that a position with legal replies stays in play. Tests also cover the repetition and move-count rules. |
| Make a full game playable in the terminal | Two players can start a game, see the board and whose turn it is, enter moves, recover from invalid input, and see the final result. A scripted game verifies that flow, and `go test ./...` passes. |

**Small next step:** Add the starting-position test and the `e2e4` state-transition test.

Delegated reply
**Build a chess game in Go** (goal #1, active, revision 1) now has four draft subgoals saved for review. I assumed the first playable version would be a terminal game for two local players.

- **#2 · Draft · Revision 1 · Model positions and turns.** Done when Go tests verify the standard starting position and confirm that a move and a capture update the expected squares and pass the turn.
- **#3 · Draft · Revision 1 · Validate legal moves.** Done when table-driven tests cover legal and illegal moves, including castling, en passant, and promotion. In the saved pinned-rook test position, `e2–f2` must be rejected with the board and turn preserved, and `e2–e3` must be accepted.
- **#4 · Draft · Revision 1 · Detect game endings.** Done when tests distinguish checkmate from stalemate, detect dead positions, and verify when repetition and move-count draws can be claimed or apply automatically.
- **#5 · Draft · Revision 1 · Play a complete game from the terminal.** Done when a scripted game starts from the standard position, rejects invalid input without advancing the turn, plays through checkmate, and reports the correct winner. `go test ./...` must also pass.

A small first step is to write the starting-position test for #2.

/goals/1/history?view=activity → /runs/2
Operator 1, standing registration, parent 1 at revision 1 (active)
Call 7 → /goals/2/history?view=activity → revision 1, draft: Model positions and turns
  Tests verify the standard starting position and check that a move and a capture update the expected squares and turn.
Call 8 → /goals/3/history?view=activity → revision 1, draft: Validate legal moves
  Table-driven Go tests cover legal and illegal moves, including each special move. In `k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1`, reject e2–f2 and preserve the board and turn, and accept e2–e3.
Call 9 → /goals/4/history?view=activity → revision 1, draft: Detect game endings
  Tests verify checkmate and stalemate with no legal moves, dead positions, and claimable and automatic draw thresholds for repetition and move counts.
Call 10 → /goals/5/history?view=activity → revision 1, draft: Play a complete game from the terminal
  A scripted game starts from the standard position, rejects an invalid move without advancing the turn, accepts legal input through checkmate and reports the correct winner. `go test ./...` passes.
Call 1 list_skills → [{'id': 'chess-rules', 'revision': 1}, {'id': 'go-testing', 'revision': 1}, {'id': 'goal-planning', 'revision': 1}, {'id': 'worker-handoff', 'revision': 1}]
Call 4 read_skill → [{'id': 'goal-planning', 'revision': 1}]
Call 5 read_skill → [{'id': 'chess-rules', 'revision': 1}]
Call 6 read_skill → [{'id': 'go-testing', 'revision': 1}]
.
packages/harness_operator/tests/test_planning_live.py 
Planning reply
**Goal ID 1 — Create a Python hello-world script** · Draft, revision 1.

The goal is met when `python3 hello.py` prints `Hello, world!` and exits with code `0`.

Next step is to create `hello.py` and run that command. I saved a single goal because one run checks both criteria.

Advisory reply
**Goal 1 — Create a Python hello-world script** · Draft (open) · Revision 1 · One-time

Create `hello.py`. The saved check is to run `python3 hello.py` and verify that it prints `Hello, world!` to standard output and exits with code `0`.

No subgoals or completion decision are saved.

**Suggested next step** — Create `hello.py` and run the saved check.
Named operator 1, run 1 → root 1, 0 draft child(ren); run 2 advisory read.
  goal 1 parent=None rev=1 draft: Create a Python hello-world script | Running `python3 hello.py` prints `Hello, world!` to standard output and exits with code 0.
.

=================================== FAILURES ===================================
___________________ test_ask_explains_saved_plan_through_mcp ___________________

live_directory = PosixPath('/tmp/pytest-of-karsten/pytest-556/test_ask_explains_saved_plan_t0/live-k6r8la6e')
workspace = PosixPath('/tmp/pytest-of-karsten/pytest-556/test_ask_explains_saved_plan_t0/live-k6r8la6e/workspace')
run = <function run.<locals>.invoke at 0x76d90373d590>
goal = <harness_api.models.goals.GoalAPI object at 0x76d90386f230>

    @pytest.mark.live
    def test_ask_explains_saved_plan_through_mcp(live_directory, workspace, run, goal):
        database = workspace / ".harness/goals.sqlite3"
>       assert not database.exists()
E       AssertionError: assert not True
E        +  where True = exists()
E        +    where exists = PosixPath('/tmp/pytest-of-karsten/pytest-556/test_ask_explains_saved_plan_t0/live-k6r8la6e/workspace/.harness/goals.sqlite3').exists

packages/harness_operator/tests/test_goal_plan_live.py:154: AssertionError
=========================== short test summary info ============================
FAILED packages/harness_operator/tests/test_goal_plan_live.py::test_ask_explains_saved_plan_through_mcp
=========== 1 failed, 8 passed, 543 deselected in 326.99s (0:05:26) ============
make: *** [Makefile:26: test-live] Error 1
````

Command: `uv run --locked --all-packages pytest -q -s -m 'live and not nomad' packages/harness_operator/tests/test_goal_plan_live.py::test_ask_explains_saved_plan_through_mcp`
(exit 0 after the fixture correction).

````text
.
1 passed in 18.63s
````
