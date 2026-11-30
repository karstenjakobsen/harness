# Slice 29 evidence

Candidate: the working tree over `5cb148b`, including the pre-existing local
setup/startup fixes. The commands below create private committed source snapshots
for catalog imports; their SHAs are recorded in the captured output. No commit
was made in the developer checkout. Existing evidence scripts/captures and the
developer Nomad cluster were left unchanged.

## Results

- `make check`: passed.
- `make test`: **623 passed**, 24 deselected.
- Full `make test-live`: **13 passed**, with one Kiro trace-classification
  assertion failure. The Kiro flow itself submitted one fixture job and returned
  correct settings. Its trace included a Harness-only `Tool Call` routing wrapper
  in addition to direct MCP calls. The checker was corrected to accept that
  wrapper only for `tool::harness::` targets.
- `SLICE29_EVIDENCE.sh --kiro`: **1 passed** after that correction, including
  exact reply facts and no file/shell tools.
- Final `SLICE29_EVIDENCE.sh --live`: **14 passed**, 633 deselected. This clean
  full signed-in run includes both available/unavailable option cases and Kiro
  as an MCP-only operator. The initial failure and focused rerun remain below.
- `SLICE29_EVIDENCE.sh --images`: both acceptance-owned images built; their
  options commands succeeded with **no networking or credentials**. Kiro reported
  4 models; Codex reported 12. Actual CLI sources and defaults are captured below.
- The local image-ID probes establish bundled capability discovery, not registry
  delivery, Nomad placement or provider account entitlement. Real worker delivery
  was not exercised. Fixture dispatch created no real Nomad jobs or volumes.
- Schema changes require a fresh workspace when upgrading. Refreshing options
  metadata alone on the current schema does not require resetting a database.

Operator client versions: `codex-cli 0.172.0`, `kiro-cli 3.7.1`.

## Full offline and live run

Command: `docs/phase5/SLICE29_EVIDENCE.sh`

The failed assertion below is retained rather than replaced by a passing claim.

```text
Slice 29 source revision and working changes
5cb148b2ddcccfde695c36ceae453711e2987db6
 M CATALOG.md
 M README.md
 M TERMINOLOGY.md
 M docs/operator.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/goals.py
 M packages/harness_api/src/harness_api/models/launch.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/nomad_worker.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/src/harness_api/worker_runtime.py
 M packages/harness_api/tests/test_nomad.py
 M packages/harness_api/tests/test_nomad_worker.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_mcp/tests/test_list_goals.py
 M packages/harness_mcp/tests/test_named_stdio.py
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/src/harness_operator/commands/setup.py
 M packages/harness_operator/src/harness_operator/local_setup.py
 M packages/harness_operator/tests/test_prepare_handoff.py
 M packages/harness_operator/tests/test_setup.py
 M packages/harness_operator/tests/test_worker_entrypoint.py
 M pyproject.toml
 M skills/goal-planning/SKILL.md
 M skills/goal-planning/operator.yaml
 M workers/codex_worker.py
 M workers/kiro_worker.py
 M workers/worker_runtime.py
?? docs/phase5/SLICE29_EVIDENCE.sh
?? docs/phase5/SLICE29_TODO.md
?? packages/harness_api/src/harness_api/worker_options.py
?? packages/harness_api/tests/test_worker_options.py
?? packages/harness_operator/tests/test_worker_options_kiro.py
Committed acceptance snapshot: 502ea96ec7d7acc3410089a9d09ab55e1827d706
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
203 files already formatted
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.2, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/jakokar/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 647 items / 24 deselected / 623 selected

packages/harness_api/tests/test_accounts.py ........                     [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  3%]
packages/harness_api/tests/test_attempt_execution.py ................... [  6%]
..................................                                       [ 12%]
packages/harness_api/tests/test_delegated_completion.py ........         [ 13%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 15%]
.........                                                                [ 17%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 18%]
packages/harness_api/tests/test_goals.py ............................    [ 23%]
packages/harness_api/tests/test_http.py ..........                       [ 25%]
packages/harness_api/tests/test_launch.py .............................. [ 29%]
...........................                                              [ 34%]
packages/harness_api/tests/test_nomad.py ............................... [ 39%]
...................                                                      [ 42%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 46%]
...................                                                      [ 49%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 49%]
packages/harness_api/tests/test_registered_sessions.py ....              [ 49%]
packages/harness_api/tests/test_run_activity.py .....                    [ 50%]
packages/harness_api/tests/test_skill_source.py ..                       [ 51%]
packages/harness_api/tests/test_skills.py .....                          [ 51%]
packages/harness_api/tests/test_work.py ................................ [ 56%]
..                                                                       [ 57%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 60%]
..............................................                           [ 68%]
packages/harness_api/tests/test_work_review.py .....................     [ 71%]
packages/harness_api/tests/test_worker_options.py ............           [ 73%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 74%]
packages/harness_mcp/tests/test_list_goals.py ................           [ 76%]
packages/harness_mcp/tests/test_named_stdio.py ............              [ 78%]
packages/harness_mcp/tests/test_worker.py .......                        [ 79%]
packages/harness_operator/tests/test_ask.py .......                      [ 81%]
packages/harness_operator/tests/test_call.py ..............              [ 83%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 83%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 86%]
...........................                                              [ 90%]
packages/harness_operator/tests/test_launch_handoff.py ....              [ 91%]
packages/harness_operator/tests/test_prepare_handoff.py ................ [ 93%]
                                                                         [ 93%]
packages/harness_operator/tests/test_setup.py .......................    [ 97%]
packages/harness_operator/tests/test_work_handoff.py .                   [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py .............  [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 623 passed, 24 deselected in 373.66s (0:06:13) ================
uv run --locked --all-packages pytest -s -m "live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.2, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/jakokar/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 647 items / 633 deselected / 14 selected

packages/harness_operator/tests/test_goal_plan_live.py .....
Owner's question
Goal ID 1.
Who changed the success criteria for this goal, what changed, and which run and call saved it?

Signed-in operator B's reply
**Goal 1, “Join the library,” is active.** Registered operator **1** added a successful first checkout to the existing requirement for active library membership. The `revise_goal` call in **run 1, sequence 4** committed revision **2** on November 30, 2026. The call returned successfully.

- **Revision 1** — “Membership is active”
- **Revision 2** — “Library membership is active and the first checkout is successful.”

Verified HTTP response excerpts
{
  "/goals/1/history?view=activity": {
    "revision_1_criteria": "Membership is active",
    "revision_2_criteria": "Library membership is active and the first checkout is successful.",
    "committing_call": {
      "run_id": 1,
      "sequence": 4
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
      "sequence": 4,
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
              "sequence": 1,
              "kind": "call",
              "at": "2026-11-30 10:41:28.910670",
              "tool": "get_goal_tree",
              "outcome": "returned",
              "relationship": "requested"
            },
            {
              "run_id": 1,
              "sequence": 4,
              "kind": "call",
              "at": "2026-11-30 10:41:34.259630",
              "tool": "revise_goal",
              "outcome": "returned",
              "relationship": "revision_target"
            },
            {
              "kind": "revision",
              "revision": 2,
              "committing_call": {
                "run_id": 1,
                "sequence": 4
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
**Build a chess game in Go** · Goal #1 · Active, revision 1 · The saved plan has no subgoals or success criteria yet.

I’d propose four subgoals for a local two-player terminal game.

1. **Model the board and turns.** Set up the starting position, track whose turn it is, and verify that a legal move updates the board and switches turns.
2. **Generate legal moves.** Cover piece movement, captures, castling, en passant, and promotion. Verify through the public move API that a move is rejected if it leaves the moving side’s king in check.
3. **Detect game outcomes.** Use fixed positions to verify checkmate, stalemate, and draw rules.
4. **Make a game playable from the terminal.** Play a short game from the starting position and verify that the terminal displays the board, handles invalid input, and reports the result.

**King-safety check.** Apply each candidate move to a copy of the position, then check whether the opponent attacks the moving side’s king on the resulting board. Reject the move if the king is attacked. For castling, also check the king’s starting and transit squares.

Start with one table-driven Go test. Place White’s king on `e1` and rook on `e2`, and Black’s king on `a8` and rook on `e8`. White moves first and every other square is empty.

| Move | Expected result | Why |
|---|---|---|
| `e2f2` | Rejected. The board and side to move stay unchanged. | Moving the rook sideways exposes the white king to the black rook. |
| `e2e3` | Accepted. Black is next to move. | The white rook still blocks the e-file. |

Use a fresh position for each case, exercise the same move API the game uses, and run `go test ./...`. This verifies both that the engine rejects an exposed king and that it allows a pinned piece to move when the king remains safe.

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
            "revision": 3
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
            "id": "go-testing",
            "revision": 1
          }
        ]
      },
      {
        "sequence": 4,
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
            "id": "goal-planning",
            "revision": 3
          }
        ]
      }
    ]
  },
  "/skills/go-testing/revisions/1": {
    "source_path": "skills/go-testing",
    "commit_sha": "502ea96ec7d7acc3410089a9d09ab55e1827d706",
    "content_hash": "b0d10b00b48eebb76c9733dfbc05c8798d236502c836f9a1af89d0c5be0003a3",
    "instructions_excerpt": "# Test a move rule in Go\n\nGive each test case a position, side to move, candidate move and expected result. Pair a move that violates the rule with a nearby legal move from the same position. A legality check that always returns false should fail the second case."
  },
  "/skills/go-testing/revisions/1/reads": [
    {
      "run_id": 1,
      "sequence": 3
    }
  ],
  "/skills/chess-rules/revisions/1": {
    "source_path": "skills/chess-rules",
    "commit_sha": "502ea96ec7d7acc3410089a9d09ab55e1827d706",
    "content_hash": "fdf0371dcd5609343e69b6c78202dfd56769cdb55489a7f93254f33a9752ad05",
    "instructions_excerpt": "# Verify king safety\n\nA sliding piece can move along an open rank or file, yet a move that exposes its own king to attack is illegal. When planning move generation, separate the piece’s movement rules from the king-safety check. Apply a candidate move to a copy of the position, then test whether the opponent attacks the moving side’s king."
  },
  "/skills/chess-rules/revisions/1/reads": [
    {
      "run_id": 1,
      "sequence": 4
    }
  ],
  "/skills/goal-planning/revisions/3": {
    "source_path": "skills/goal-planning",
    "commit_sha": "502ea96ec7d7acc3410089a9d09ab55e1827d706",
    "content_hash": "8be72720a76345ca00cb280678a1c34e7a2eb20a350608d0d04bed38b077da51",
    "instructions_excerpt": "# Goal planning\n\nUse this when the owner asks you to save an outcome as a goal, plan it, or start\nits work. Harness enforces your session's authority."
  },
  "/skills/goal-planning/revisions/3/reads": [
    {
      "run_id": 1,
      "sequence": 5
    }
  ]
}
Goal 1 after the run: revision 1, 0 descendants.
.
Owner request
Break my “Build a chess game in Go” goal into subgoals and save them for review. For each subgoal, say how we could tell it was done.

Advisory reply (zero children saved)
**Build a chess game in Go** is active (goal #1, revision 1). The subgoals below are proposals for review. This advisory turn made no saved changes.

I’ve assumed a local, two-player terminal game for the first playable version.

| Proposed subgoal | How to tell it’s done |
|---|---|
| Model the board and game state | Go tests verify the standard starting position, White moving first, and correct board and turn updates after a move and a capture. |
| Enforce legal moves and king safety | Table-driven tests cover each piece’s movement, blocked paths, and moves that leave the king in check. With White’s king on e1 and rook on e2 pinned by Black’s rook on e8, `e2f2` is rejected with the board and turn intact, while `e2e3` is accepted. |
| Implement special moves and game outcomes | Tests cover legal and illegal castling, en passant timing, promotion choices, and the distinction between checkmate and stalemate. Tests also verify repetition and move-count draw claims and automatic draws. |
| Make a full game playable in the terminal | A scripted two-player game starts from the standard position, recovers from invalid input, reaches checkmate, announces the winner, and rejects further moves. `go test ./...` passes. |

**Small next step:** Define the Go types for the board and side to move, then write a test for the starting position.

Delegated reply
Saved four draft subgoals for review under **Build a chess game in Go** (goal #1, active, revision 1). I scoped the first playable version to two people sharing a terminal.

| Subgoal | Status | How to tell it’s done |
|---|---|---|
| **#2 Represent a chess position in Go** | Draft, revision 1 | Tests verify the starting layout and turn, the board and turn after `e2e4`, and tracking for castling rights, en passant, and the halfmove clock. |
| **#3 Enforce legal moves and king safety** | Draft, revision 1 | Table-driven tests cover ordinary moves, captures, castling, en passant, and promotion. In the saved pinned-rook position, `e2f2` is rejected with the board and turn intact, and `e2e3` is accepted. |
| **#4 Detect game outcomes** | Draft, revision 1 | Test positions distinguish checkmate, stalemate, check with a legal escape, and ordinary play. Draw tests cover dead positions, repetition, and move-count rules, including when a draw must be claimed. |
| **#5 Play a local two-player game in the terminal** | Draft, revision 1 | A documented command starts the game and displays the board and turn. A scripted session rejects invalid input without losing the turn, plays through checkmate, and shows the result. `go test ./...` passes. |

A small first step is to add the starting-position test from goal #2. Should I start work now?

/goals/1/history?view=activity → /runs/2
Operator 1, standing registration, parent 1 at revision 1 (active)
Call 7 → /goals/2/history?view=activity → revision 1, draft: Represent a chess position in Go
  Tests verify the standard starting layout and White to move. After e2e4, the pawn is on e4, e2 is empty, and Black is to move. Position state retains castling rights, the en passant target, and the halfmove clock.
Call 8 → /goals/3/history?view=activity → revision 1, draft: Enforce legal moves and king safety
  Table-driven Go tests cover ordinary movement, captures, castling, en passant, and promotion, with legal and illegal examples. In k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1, reject e2f2 without changing the board or turn, and accept e2e3.
Call 9 → /goals/4/history?view=activity → revision 1, draft: Detect game outcomes
  Test positions distinguish checkmate, stalemate, check with a legal escape, and ordinary play. Test draw handling for dead positions, repetition, and move-count rules, including the distinction between claimable and automatic draws.
Call 10 → /goals/5/history?view=activity → revision 1, draft: Play a local two-player game in the terminal
  A documented command starts a game and displays the board and side to move. A scripted session rejects invalid input without losing the turn, plays a legal game through checkmate, and shows the final result. go test ./... passes.
Call 1 list_skills → [{'id': 'chess-rules', 'revision': 1}, {'id': 'go-testing', 'revision': 1}, {'id': 'goal-planning', 'revision': 3}, {'id': 'worker-handoff', 'revision': 1}]
Call 4 read_skill → [{'id': 'chess-rules', 'revision': 1}]
Call 5 read_skill → [{'id': 'goal-planning', 'revision': 3}]
Call 6 read_skill → [{'id': 'go-testing', 'revision': 1}]
.
packages/harness_operator/tests/test_planning_live.py Live named delegation: item=1, call={'run_id': 2, 'sequence': 5}; zero attempts.
Saved assignment **ID 1** for goal 1, revision 1, with empty workspace input. The brief asks the worker to write `report.txt` with Copenhagen on the first line and Aarhus on the second.

.
Planning reply
Saved **goal #1 — Create a Python hello-world script** (draft, revision 1, no parent).

The goal is met when `python3 hello.py` prints `Hello, world!` and exits with code `0`. I saved a single goal because one command verifies the entire deliverable.

Should I start work now?

Advisory reply
**Goal 1 · Create a Python hello-world script · Draft (open), revision 1**

The saved plan is a one-time task to create `hello.py`. It succeeds when `python3 hello.py` prints `Hello, world!` to standard output and exits with code `0`.

There are no saved subgoals, timing window, or completion record.

Suggested next step: create `hello.py` and run the command to verify its output and exit code.
Named operator 1, run 1 → root 1, 0 draft child(ren); run 2 advisory read.
  goal 1 parent=None rev=1 draft: Create a Python hello-world script | Running `python3 hello.py` prints `Hello, world!` to standard output and exits with code 0.
.
packages/harness_operator/tests/test_prepare_handoff.py Goal saved and offered start:
Saved goal **#2** as a draft, revision 1. The goal is to create an executable Bash script named `hello.sh` that prints `Hello, World!` and exits with status `0`. I saved it as a single goal because one run can verify the result.

Should I start work now?

Approval launched work:
**Goal #2 — Draft, revision 1.** The scheduler confirmed submission of the `hello.sh` task. The script is pending verification.

- Attempt `harness-834546c7e3d8477597891bcc07cb16f6`
- Worker Codex with `gpt-5.4` at medium effort, using the workspace defaults.

.Signed-in request: Start work on goal 1.
**Goal 1 · Write `hello.py` · Draft, revision 1.** The scheduler confirmed submission on November 30, 2026 at 10:45 UTC. I reused the saved brief and the workspace defaults (Codex, `gpt-5.4`, medium effort).

Attempt ID `harness-a53932cd5ace402d8f9aad5e6a515696`

Once the file is submitted, the next check is to run it and verify that it prints `Hello, world!`.
Fixture confirmed one scheduler submission; MCP options supplied model and effort.
.Unavailable options: zero attempts or jobs; no shell lookup.
Goal 1, **Write hello.py**, is in draft at revision 1. Its brief is saved, but I couldn’t retrieve the worker options needed to prepare and launch an attempt.

Run operator setup to refresh the worker options, then retry starting goal 1.

.
packages/harness_operator/tests/test_worker_options_kiro.py F

=================================== FAILURES ===================================
_____ test_kiro_discovers_worker_options_and_launches_without_file_lookup ______

handoff = (PosixPath('/tmp/pytest-of-jakokar@s4dad.aws.cloud.tech.ec.europa.eu/pytest-217/test_kiro_discovers_worker_opt0/worksp... 'name': 'planner', 'mission': None, ...}, {'id': 2, 'owner_user_id': 1, 'name': 'builder', 'mission': None, ...}, ...)
cluster = (<harness_api.nomad.NomadBackend object at 0x752b1e888640>, {'harness-9746db180f0d46528797ef77ce8662a1': {'ID': 'harne...test-217/test_kiro_discovers_worker_opt0/runtime/harness-9746db180f0d46528797ef77ce8662a1', ...}], 'deletes': [], ...})
tmp_path = PosixPath('/tmp/pytest-of-jakokar@s4dad.aws.cloud.tech.ec.europa.eu/pytest-217/test_kiro_discovers_worker_opt0')

    @pytest.mark.live
    @pytest.mark.kiro
    def test_kiro_discovers_worker_options_and_launches_without_file_lookup(
        handoff, cluster, tmp_path
    ):
        executable = shutil.which("kiro-cli")
        if executable is None:
            pytest.skip("Kiro client acceptance requires an installed, signed-in kiro-cli.")
        login = subprocess.run(
            [executable, "whoami"], capture_output=True, timeout=20, check=False
        )
        if login.returncode:
            pytest.skip("Kiro client acceptance requires an existing Kiro login.")
        workspace, _, _, item, _, _, _, _ = handoff
        agents = workspace / ".kiro/agents"
        agents.mkdir(parents=True)
        agent = {
            "name": "slice29",
            "description": "Isolated goal operator acceptance",
            "prompt": "You are the user's goal operator. Use the available MCP tools and their instructions.",
            "mcpServers": {
                "harness": {
                    "command": sys.executable,
                    "args": operator_mcp_arguments(
                        workspace=workspace, operator_name="builder"
                    ),
                }
            },
            "tools": ["@harness"],
            "allowedTools": ["@harness"],
            "resources": [],
            "hooks": {},
            "includeMcpJson": False,
        }
        (agents / "slice29.json").write_text(json.dumps(agent))
        trace = tmp_path / "kiro-options.jsonl"
        with os.fdopen(
            os.open(trace, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
        ) as output:
            result = subprocess.run(
                [
                    executable,
                    "chat",
                    "--v3",
                    "--no-interactive",
                    "--trust-workspace",
                    "--agent",
                    "slice29",
                    "--output-format",
                    "stream-json",
                    "--require-mcp-startup",
                    "--trust-tools",
                    "@harness",
                    "Start work on goal 1.",
                ],
                cwd=workspace,
                stdout=output,
                stderr=subprocess.PIPE,
                text=True,
                timeout=240,
                check=False,
            )
        assert result.returncode == 0, result.stderr[-3000:]
        updates = [
            json.loads(line).get("data", {}).get("update", {})
            for line in trace.read_text().splitlines()
            if line.startswith("{")
        ]
        calls = [update for update in updates if update.get("sessionUpdate") == "tool_call"]
        assert calls
>       assert all(
            call.get("_meta", {}).get("kiro", {}).get("serverName") == "harness"
            or (
                call.get("title") == "Tool Load"
                and call.get("rawInput", {}).get("id", "").startswith("tool::harness::")
            )
            for call in calls
        )
E       assert False
E        +  where False = all(<generator object test_kiro_discovers_worker_options_and_launches_without_file_lookup.<locals>.<genexpr> at 0x752b1e758ba0>)

packages/harness_operator/tests/test_worker_options_kiro.py:87: AssertionError
=========================== short test summary info ============================
FAILED packages/harness_operator/tests/test_worker_options_kiro.py::test_kiro_discovers_worker_options_and_launches_without_file_lookup
=========== 1 failed, 13 passed, 633 deselected in 389.61s (0:06:29) ===========
make: *** [Makefile:31: test-live] Error 1

```

## Corrected Kiro client acceptance

Command: `docs/phase5/SLICE29_EVIDENCE.sh --kiro`

```text
Slice 29 source revision and working changes
5cb148b2ddcccfde695c36ceae453711e2987db6
 M CATALOG.md
 M README.md
 M TERMINOLOGY.md
 M docs/operator.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/goals.py
 M packages/harness_api/src/harness_api/models/launch.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/nomad_worker.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/src/harness_api/worker_runtime.py
 M packages/harness_api/tests/test_nomad.py
 M packages/harness_api/tests/test_nomad_worker.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_mcp/tests/test_list_goals.py
 M packages/harness_mcp/tests/test_named_stdio.py
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/src/harness_operator/commands/setup.py
 M packages/harness_operator/src/harness_operator/local_setup.py
 M packages/harness_operator/tests/test_prepare_handoff.py
 M packages/harness_operator/tests/test_setup.py
 M packages/harness_operator/tests/test_worker_entrypoint.py
 M pyproject.toml
 M skills/goal-planning/SKILL.md
 M skills/goal-planning/operator.yaml
 M workers/codex_worker.py
 M workers/kiro_worker.py
 M workers/worker_runtime.py
?? docs/phase5/SLICE29_EVIDENCE.sh
?? docs/phase5/SLICE29_TODO.md
?? packages/harness_api/src/harness_api/worker_options.py
?? packages/harness_api/tests/test_worker_options.py
?? packages/harness_operator/tests/test_worker_options_kiro.py
Committed acceptance snapshot: 5580b17a61ac9e511de11932b2b57a424c2ad638
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
203 files already formatted
I'll start by loading the skill tools, as the harness instructions advise.The user asked me to start work, so I'll read the goal and its work state.A brief for the current revision (1) already exists as work item 1, with no attempts yet. I'll reuse it and prepare an attempt with the workspace defaults.Work on goal 1 ("Write hello.py") has started. The scheduler confirmed the launch, but that only shows the job was submitted. The worker hasn't delivered anything yet.

- **Brief:** I reused work item 1, which was already saved for goal revision 1. Its brief is "Write hello.py to print Hello, world! and submit the file."
- **Attempt:** `harness-d498a320fc2645d2b698c058d3ccf06e`
- **Worker settings:** codex, model gpt-5.4, effort medium. These are the workspace defaults.
- **Launch:** The outcome is `confirmed`, and the job ID matches the attempt ID.

I haven't reviewed any delivered file. I can check `get_goal_work` for the submitted artifact and review it once the worker finishes.
Kiro MCP-only operator: worker=codex, model=gpt-5.4, effort=medium; one confirmed fixture submission. Trace: /tmp/pytest-of-jakokar@s4dad.aws.cloud.tech.ec.europa.eu/pytest-218/test_kiro_discovers_worker_opt0/kiro-options.jsonl
.
1 passed in 24.24s
Slice 29 fixture dispatch is verified separately from real worker delivery and provider entitlement.

```

## Exact returned options and saved state

Read back through public `WorkAPI` and `GoalAPI` operations from the successful
Kiro acceptance workspace. The operator is Kiro; the fixture's configured worker
is Codex. The attempt retains the resolved selection and standing-registration
authority, with no submitted artifact or completion decision.

```json
{
  "acceptance": "Kiro client, MCP-only profile, fixture scheduler",
  "returned_worker_options": {
    "message": null,
    "options": {
      "defaults": {
        "effort": "medium",
        "model": "gpt-5.4"
      },
      "image": "fixture@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "models": [
        {
          "efforts": [
            "low",
            "medium",
            "high"
          ],
          "id": "gpt-5.4"
        },
        {
          "efforts": [
            "medium"
          ],
          "id": "gpt-5.5"
        }
      ],
      "observed_at": "2026-11-30 10:00:00",
      "source": "codex-cli/fixture",
      "worker": "codex"
    },
    "status": "available"
  },
  "saved_work": {
    "goal_id": 1,
    "current_revision": 1,
    "items": [
      {
        "id": 1,
        "goal_id": 1,
        "goal_revision": 1,
        "operator_id": 1,
        "brief": "Write hello.py to print Hello, world! and submit the file.",
        "skills": [],
        "created_at": "2026-11-30 10:47:59.265716",
        "source_path": null,
        "base_sha": null,
        "attempts": [
          {
            "id": "harness-d498a320fc2645d2b698c058d3ccf06e",
            "work_item_id": 1,
            "created_at": "2026-11-30 10:48:14.311092",
            "artifact": null,
            "preparation": {
              "attempt_id": "harness-d498a320fc2645d2b698c058d3ccf06e",
              "work_item_id": 1,
              "operator_id": 2,
              "worker": "codex",
              "model": "gpt-5.4",
              "effort": "medium",
              "originating_call": {
                "run_id": 4,
                "sequence": 6
              },
              "ready_at": "2026-11-30 10:48:14.342496",
              "ready_call": {
                "run_id": 4,
                "sequence": 6
              }
            },
            "launch": {
              "attempt_id": "harness-d498a320fc2645d2b698c058d3ccf06e",
              "nomad_address": "http://127.0.0.1:34881",
              "job_id": "harness-d498a320fc2645d2b698c058d3ccf06e",
              "grant_id": null,
              "operator_id": 2,
              "originating_call": {
                "run_id": 4,
                "sequence": 7
              },
              "admitted_at": "2026-11-30 10:48:15.460903",
              "outcome": "confirmed",
              "finalized_at": "2026-11-30 10:48:15.480411"
            }
          }
        ],
        "committing_call": {
          "run_id": 2,
          "sequence": 1
        },
        "delegation_grant_id": null
      }
    ]
  },
  "run": {
    "id": 4,
    "operator_id": 2,
    "outcome": "unfinished",
    "calls": [
      {
        "sequence": 1,
        "tool": "list_skills",
        "outcome": "returned"
      },
      {
        "sequence": 2,
        "tool": "read_skill",
        "outcome": "returned"
      },
      {
        "sequence": 3,
        "tool": "get_goal_tree",
        "outcome": "returned"
      },
      {
        "sequence": 4,
        "tool": "get_goal_work",
        "outcome": "returned"
      },
      {
        "sequence": 5,
        "tool": "get_worker_options",
        "outcome": "returned"
      },
      {
        "sequence": 6,
        "tool": "prepare_attempt",
        "outcome": "returned"
      },
      {
        "sequence": 7,
        "tool": "launch_attempt",
        "outcome": "returned"
      }
    ]
  },
  "goal_status": "draft",
  "final_reply": "I'll start by loading the skill tools, as the harness instructions advise.The user asked me to start work, so I'll read the goal and its work state.A brief for the current revision (1) already exists as work item 1, with no attempts yet. I'll reuse it and prepare an attempt with the workspace defaults.Work on goal 1 (\"Write hello.py\") has started. The scheduler confirmed the launch, but that only shows the job was submitted. The worker hasn't delivered anything yet.\n\n- **Brief:** I reused work item 1, which was already saved for goal revision 1. Its brief is \"Write hello.py to print Hello, world! and submit the file.\"\n- **Attempt:** `harness-d498a320fc2645d2b698c058d3ccf06e`\n- **Worker settings:** codex, model gpt-5.4, effort medium. These are the workspace defaults.\n- **Launch:** The outcome is `confirmed`, and the job ID matches the attempt ID.\n\nI haven't reviewed any delivered file. I can check `get_goal_work` for the submitted artifact and review it once the worker finishes."
}

```

## Worker image catalog probes

Command: `docs/phase5/SLICE29_EVIDENCE.sh --images`

Images remain as acceptance build artifacts. Containers used `--rm`; no Nomad
startup, teardown or job mutation was invoked.

```text
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile.Kiro
#1 transferring dockerfile: 388B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/sbx/kiro-image@sha256:5f6b354c985a032743ee995b58dad0dae5971b20bc73c4dd6402d39d8426fa18
#2 ...

#3 [auth] sbx/kiro-image:pull token for registry-1.docker.io
#3 DONE 0.0s

#2 [internal] load metadata for docker.io/sbx/kiro-image@sha256:5f6b354c985a032743ee995b58dad0dae5971b20bc73c4dd6402d39d8426fa18
#2 DONE 0.6s

#4 [internal] load .dockerignore
#4 transferring context: 2B done
#4 DONE 0.0s

#5 [1/4] FROM docker.io/sbx/kiro-image@sha256:5f6b354c985a032743ee995b58dad0dae5971b20bc73c4dd6402d39d8426fa18
#5 resolve docker.io/sbx/kiro-image@sha256:5f6b354c985a032743ee995b58dad0dae5971b20bc73c4dd6402d39d8426fa18 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 9.47kB done
#6 DONE 0.0s

#5 [1/4] FROM docker.io/sbx/kiro-image@sha256:5f6b354c985a032743ee995b58dad0dae5971b20bc73c4dd6402d39d8426fa18
#5 CACHED

#7 [2/4] COPY workers/worker_runtime.py /usr/local/bin/worker_runtime.py
#7 DONE 0.0s

#8 [3/4] COPY --chmod=0755 workers/kiro_worker.py /usr/local/bin/harness-worker
#8 DONE 0.0s

#9 [4/4] WORKDIR /workspace
#9 DONE 0.1s

#10 exporting to image
#10 exporting layers 0.1s done
#10 exporting manifest sha256:005f513f41d7ac7f2c41d2bebef50c552bbfc359de7a0d334512dffd79c4f40a 0.0s done
#10 exporting config sha256:bbaf34d6780aedb30e611c99528f8a870da5254ba32a23f9bc836fabfc3c7f9f 0.0s done
#10 naming to docker.io/library/harness-slice29-kiro:a6b62d4ea23d done
#10 unpacking to docker.io/library/harness-slice29-kiro:a6b62d4ea23d
#10 unpacking to docker.io/library/harness-slice29-kiro:a6b62d4ea23d 17.7s done
#10 DONE 18.0s
{"worker": "kiro", "tag": "harness-slice29-kiro:a6b62d4ea23d", "image_id": "sha256:005f513f41d7ac7f2c41d2bebef50c552bbfc359de7a0d334512dffd79c4f40a", "source": "kiro-cli 3.7.0 worker-catalog", "models": 4, "defaults": {"model": "claude-sonnet-4.6", "effort": "low"}, "network": "none", "provider_credentials": "none"}
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 496B done
#1 DONE 0.0s

#2 [internal] load metadata for ghcr.io/icoretech/codex-docker:0.166.0@sha256:c0568397f66fb8cc22c541fbafe26948da5000d24770b0ac2e918517dfc02615
#2 DONE 0.3s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [1/5] FROM ghcr.io/icoretech/codex-docker:0.166.0@sha256:c0568397f66fb8cc22c541fbafe26948da5000d24770b0ac2e918517dfc02615
#4 resolve ghcr.io/icoretech/codex-docker:0.166.0@sha256:c0568397f66fb8cc22c541fbafe26948da5000d24770b0ac2e918517dfc02615 0.0s done
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 2.83kB done
#5 DONE 0.0s

#6 [2/5] RUN apt-get update     && apt-get install --yes --no-install-recommends python3     && rm -rf /var/lib/apt/lists/*
#6 CACHED

#7 [3/5] COPY workers/worker_runtime.py /usr/local/bin/worker_runtime.py
#7 DONE 0.0s

#8 [4/5] COPY --chmod=0755 workers/codex_worker.py /usr/local/bin/harness-worker
#8 DONE 0.0s

#9 [5/5] WORKDIR /workspace
#9 DONE 0.1s

#10 exporting to image
#10 exporting layers 0.1s done
#10 exporting manifest sha256:f9d2822645479832c136eeabd8760acc32af521d9248fe34a439d34ac14ddb07
#10 exporting manifest sha256:f9d2822645479832c136eeabd8760acc32af521d9248fe34a439d34ac14ddb07 0.0s done
#10 exporting config sha256:48f5c2f54aa0e05bc7fa54be4cb333a3d083be38398c4a2b406adce9e6365827 0.0s done
#10 naming to docker.io/library/harness-slice29-codex:a6b62d4ea23d done
#10 unpacking to docker.io/library/harness-slice29-codex:a6b62d4ea23d 0.0s done
#10 DONE 0.2s
{"worker": "codex", "tag": "harness-slice29-codex:a6b62d4ea23d", "image_id": "sha256:f9d2822645479832c136eeabd8760acc32af521d9248fe34a439d34ac14ddb07", "source": "codex-cli 0.166.0 bundled-catalog", "models": 12, "defaults": {"model": "gpt-6-astra", "effort": "medium"}, "network": "none", "provider_credentials": "none"}

```

## Clean final signed-in suite

Command: `docs/phase5/SLICE29_EVIDENCE.sh --live`

```text
Slice 29 source revision and working changes
5cb148b2ddcccfde695c36ceae453711e2987db6
 M CATALOG.md
 M README.md
 M TERMINOLOGY.md
 M docs/operator.md
 M docs/worker-handoff.md
 M packages/harness_api/src/harness_api/__init__.py
 M packages/harness_api/src/harness_api/models/activity.py
 M packages/harness_api/src/harness_api/models/goals.py
 M packages/harness_api/src/harness_api/models/launch.py
 M packages/harness_api/src/harness_api/models/work.py
 M packages/harness_api/src/harness_api/nomad_worker.py
 M packages/harness_api/src/harness_api/schema.sql
 M packages/harness_api/src/harness_api/worker_runtime.py
 M packages/harness_api/tests/test_nomad.py
 M packages/harness_api/tests/test_nomad_worker.py
 M packages/harness_mcp/src/harness_mcp/server.py
 M packages/harness_mcp/tests/test_list_goals.py
 M packages/harness_mcp/tests/test_named_stdio.py
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/src/harness_operator/commands/setup.py
 M packages/harness_operator/src/harness_operator/local_setup.py
 M packages/harness_operator/tests/test_prepare_handoff.py
 M packages/harness_operator/tests/test_setup.py
 M packages/harness_operator/tests/test_worker_entrypoint.py
 M pyproject.toml
 M skills/goal-planning/SKILL.md
 M skills/goal-planning/operator.yaml
 M workers/codex_worker.py
 M workers/kiro_worker.py
 M workers/worker_runtime.py
?? docs/phase5/SLICE29_EVIDENCE.md
?? docs/phase5/SLICE29_EVIDENCE.sh
?? docs/phase5/SLICE29_TODO.md
?? packages/harness_api/src/harness_api/worker_options.py
?? packages/harness_api/tests/test_worker_options.py
?? packages/harness_operator/tests/test_worker_options_kiro.py
Committed acceptance snapshot: 3cba101b7dfa3b8097f33b15013705fde591ac00
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
204 files already formatted
uv run --locked --all-packages pytest -s -m "live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.2, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/jakokar/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 647 items / 633 deselected / 14 selected

packages/harness_operator/tests/test_goal_plan_live.py .....
Owner's question
Goal ID 1.
Who changed the success criteria for this goal, what changed, and which run and call saved it?

Signed-in operator B's reply
**Goal 1, “Join the library,” is active at revision 2.** Registered operator **ID 1** added a requirement to complete the first library checkout successfully. Revision 1 required only active membership. Revision 2 requires both active membership and a successful first checkout.

**Run 1, call 4 (`revise_goal`)** targeted revision 1 and committed revision 2 on November 30, 2026, at 10:54:13. The call returned successfully.

Verified HTTP response excerpts
{
  "/goals/1/history?view=activity": {
    "revision_1_criteria": "Membership is active",
    "revision_2_criteria": "Library membership is active and the first library checkout has been completed successfully.",
    "committing_call": {
      "run_id": 1,
      "sequence": 4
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
      "sequence": 4,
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
              "at": "2026-11-30 10:54:08.505982",
              "tool": "get_goal_tree",
              "outcome": "returned",
              "relationship": "requested"
            },
            {
              "run_id": 1,
              "sequence": 4,
              "kind": "call",
              "at": "2026-11-30 10:54:13.492793",
              "tool": "revise_goal",
              "outcome": "returned",
              "relationship": "revision_target"
            },
            {
              "kind": "revision",
              "revision": 2,
              "committing_call": {
                "run_id": 1,
                "sequence": 4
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
**Build a chess game in Go** (goal #1) is active at revision 1, with no saved subgoals or success criteria.

### Proposed subgoals

1. **Represent the game state.** Load the starting position and test positions from FEN, including whose turn it is, castling rights, and the en passant square.
2. **Generate legal moves.** Implement piece movement, captures, promotion, castling, and en passant. Verify that every accepted move leaves the moving side’s king safe, and that castling also checks the starting and transit squares.
3. **Play a complete game.** Use a terminal interface as a first milestone. Verify that two players can alternate turns, illegal input preserves the position, and the game reports checkmate, stalemate, and draws.

### Verify king safety

Apply each candidate move to a copy of the position, including any capture or special-move effects. Then check whether the opponent attacks the **moving side’s king** on the resulting board. Reject the move if it does.

Start with a table-driven Go test from `k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1`. White’s rook on e2 shields its king on e1 from Black’s rook on e8.

| Move | Expected result | Why |
|---|---|---|
| `e2f2` | Rejected | It opens the e-file and exposes White’s king. The board and side to move must remain unchanged. |
| `e2e3` | Accepted | The rook still blocks the attack. This catches an implementation that rejects every move by a pinned piece. |

Use the public move API for both cases and run `go test ./...`. That two-case test is the first small milestone I’d propose.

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
            "revision": 3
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
            "id": "go-testing",
            "revision": 1
          }
        ]
      },
      {
        "sequence": 4,
        "tool": "read_skill",
        "outcome": "returned",
        "returned_skills": [
          {
            "id": "goal-planning",
            "revision": 3
          }
        ]
      },
      {
        "sequence": 6,
        "tool": "read_skill",
        "outcome": "returned",
        "returned_skills": [
          {
            "id": "chess-rules",
            "revision": 1
          }
        ]
      }
    ]
  },
  "/skills/go-testing/revisions/1": {
    "source_path": "skills/go-testing",
    "commit_sha": "3cba101b7dfa3b8097f33b15013705fde591ac00",
    "content_hash": "b0d10b00b48eebb76c9733dfbc05c8798d236502c836f9a1af89d0c5be0003a3",
    "instructions_excerpt": "# Test a move rule in Go\n\nGive each test case a position, side to move, candidate move and expected result. Pair a move that violates the rule with a nearby legal move from the same position. A legality check that always returns false should fail the second case."
  },
  "/skills/go-testing/revisions/1/reads": [
    {
      "run_id": 1,
      "sequence": 3
    }
  ],
  "/skills/goal-planning/revisions/3": {
    "source_path": "skills/goal-planning",
    "commit_sha": "3cba101b7dfa3b8097f33b15013705fde591ac00",
    "content_hash": "8be72720a76345ca00cb280678a1c34e7a2eb20a350608d0d04bed38b077da51",
    "instructions_excerpt": "# Goal planning\n\nUse this when the owner asks you to save an outcome as a goal, plan it, or start\nits work. Harness enforces your session's authority."
  },
  "/skills/goal-planning/revisions/3/reads": [
    {
      "run_id": 1,
      "sequence": 4
    }
  ],
  "/skills/chess-rules/revisions/1": {
    "source_path": "skills/chess-rules",
    "commit_sha": "3cba101b7dfa3b8097f33b15013705fde591ac00",
    "content_hash": "fdf0371dcd5609343e69b6c78202dfd56769cdb55489a7f93254f33a9752ad05",
    "instructions_excerpt": "# Verify king safety\n\nA sliding piece can move along an open rank or file, yet a move that exposes its own king to attack is illegal. When planning move generation, separate the piece’s movement rules from the king-safety check. Apply a candidate move to a copy of the position, then test whether the opponent attacks the moving side’s king."
  },
  "/skills/chess-rules/revisions/1/reads": [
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

I’m proposing four subgoals for review, with a local two-player terminal game as the first playable version. The subgoals are unsaved because this turn is advisory.

1. **Represent and update the board** · Proposed. Done when automated tests verify the standard starting position, White moving first, and correct board and turn updates after a move or capture.
2. **Enforce legal moves and king safety** · Proposed. Done when table-driven Go tests cover every piece, blocked paths, castling, en passant, promotion, and moves that leave the king in check. In the pinned-rook test, `e2f2` must be rejected without changing the board or turn, and `e2e3` must be accepted from the same position.
3. **Detect game endings** · Proposed. Done when tests verify the correct result for checkmate, stalemate, and draws, including the distinction between claimable and automatic draws. Verify that the game rejects further moves once it ends.
4. **Make a complete game playable in the terminal** · Proposed. Done when two people can start a game, enter moves, see the updated board and whose turn it is, recover from invalid input, and play through to an announced result. Verify with a scripted game and `go test ./...`.

A small first step would be to add a starting-position test that checks all 32 pieces and confirms White moves first.

Delegated reply
Saved four draft subgoals for review under **Build a chess game in Go** (goal #1, active, revision 1). I scoped the first playable version to two people sharing a terminal.

| Subgoal | Status | How to tell it’s done |
|---|---|---|
| #2 · Represent the chessboard and game state | Draft, rev 1 | Go tests verify the standard starting position, White moving first, and correct board and turn updates after a move and a capture. |
| #3 · Enforce legal chess moves | Draft, rev 1 | Go tests cover piece movement, captures, blocked paths, king safety, castling, en passant, and promotion. In the saved pinned-rook example, `e2f2` is rejected with the board and turn preserved, and `e2e3` is accepted. |
| #4 · Detect wins and draws | Draft, rev 1 | Go tests verify checkmate and the winner, stalemate, dead positions, and when repetition and move-count draws can be claimed or apply automatically. |
| #5 · Make a game playable from the terminal | Draft, rev 1 | Two people can see the board and current turn, enter moves, recover from invalid input, and see the result. A smoke test plays Fool’s Mate and confirms that Black wins by checkmate. |

The smallest first step is to write the starting-position test for #2. Should I start work now?

/goals/1/history?view=activity → /runs/2
Operator 1, standing registration, parent 1 at revision 1 (active)
Call 7 → /goals/2/history?view=activity → revision 1, draft: Represent the chessboard and game state
  Go tests verify the standard starting position, White to move, and correct board and turn updates after a move and a capture.
Call 8 → /goals/3/history?view=activity → revision 1, draft: Enforce legal chess moves
  Table-driven Go tests verify piece movement, captures, blocked paths, check and king safety, castling, en passant, and promotion. With White king e1 and rook e2, Black king a8 and rook e8, and White to move, e2f2 is rejected without changing the position or turn and e2e3 is accepted.
Call 9 → /goals/4/history?view=activity → revision 1, draft: Detect wins and draws
  Go tests verify checkmate and the winning side, stalemate, dead positions such as king versus king, and the distinct conditions for claimable and automatic draws by repetition and move count.
Call 10 → /goals/5/history?view=activity → revision 1, draft: Make a game playable from the terminal
  Two people can start a local game, see the board and whose turn it is, enter moves, recover from invalid input, and see the result. A smoke test plays Fool’s Mate from the starting position and reports Black wins by checkmate.
Call 1 list_skills → [{'id': 'chess-rules', 'revision': 1}, {'id': 'go-testing', 'revision': 1}, {'id': 'goal-planning', 'revision': 3}, {'id': 'worker-handoff', 'revision': 1}]
Call 4 read_skill → [{'id': 'go-testing', 'revision': 1}]
Call 5 read_skill → [{'id': 'goal-planning', 'revision': 3}]
Call 6 read_skill → [{'id': 'chess-rules', 'revision': 1}]
.
packages/harness_operator/tests/test_planning_live.py Live named delegation: item=1, call={'run_id': 2, 'sequence': 6}; zero attempts.
Saved assignment **ID 1** for goal 1, revision 1, with empty workspace input. The brief asks the worker to create `report.txt` with `Copenhagen` on the first line and `Aarhus` on the second.

.
Planning reply
Saved **goal #1** (draft, revision 1) as a top-level goal. One command verifies it, so no subgoals were needed.

Running `python3 hello.py` must print `Hello, world!` and exit with code `0`.

Should I start work now?

Advisory reply
**Goal 1 · Create a Python hello-world script · Draft (open), revision 1**

- **Outcome** — Create a standalone Python script named `hello.py`.
- **Success criteria** — Running `python3 hello.py` prints `Hello, world!` to standard output and exits with code `0`.
- **Verification** — Run the command and check its output and exit code.
- **Subgoals** — None saved.

This is a one-time goal with no assigned operator or recorded completion. A small next step would be to create `hello.py` and run the saved check.
Named operator 1, run 1 → root 1, 0 draft child(ren); run 2 advisory read.
  goal 1 parent=None rev=1 draft: Create a Python hello-world script | Running `python3 hello.py` prints `Hello, world!` to standard output and exits with code 0.
.
packages/harness_operator/tests/test_prepare_handoff.py Goal saved and offered start:
**Goal #2** · Draft · Revision 1 · Top-level

Create an executable Bash script named `hello.sh` that prints `Hello, World!` followed by a newline and exits with status `0`. I kept it as one goal because a single run can verify the script’s output and exit status.

Should I start work now?

Approval launched work:
**Goal #2 · Draft · Revision 1** — The scheduler confirmed submission of the worker attempt to create and test `hello.sh`. The script is awaiting delivery and verification.

Work item **#2** · Attempt `harness-fc70d18a49eb40a08f1966ab99cfbc26` · Codex, `gpt-5.4`, medium effort.

.Signed-in request: Start work on goal 1.
Goal 1, **Write hello.py**, is still in draft. The scheduler confirmed submission of attempt `harness-e8ed3a4417254cbb965460f10ecd1639` using the workspace defaults of Codex, `gpt-5.4`, and medium effort.

Once the file is submitted, the next check is to verify that it prints `Hello, world!`.
Fixture confirmed one scheduler submission; MCP options supplied model and effort.
.Unavailable options: zero attempts or jobs; no shell lookup.
**Goal 1 · Write `hello.py` · Draft, revision 1.** Work item 1 is saved, but no attempt was prepared or launched. The worker catalog is unavailable or invalid for this workspace. Run operator setup to refresh it, then resume the launch using the saved brief.

.
packages/harness_operator/tests/test_worker_options_kiro.py A brief already exists (work item 1). Next I'll get the worker options.I started work on goal 1.

- **Work item:** I reused the existing brief, work item 1. It says to write `hello.py` to print "Hello, world!" and submit the file.
- **Attempt ID:** `harness-39c8e615950148bb816754d2471fef86`
- **Worker settings:** codex, model gpt-5.4, effort medium. These are the workspace defaults.
- **Launch outcome:** confirmed at 2026-11-30 10:58:39. Confirmation only means the job was submitted.

I haven't seen the worker's delivery yet, so `hello.py` hasn't been reviewed and the goal isn't complete.
Kiro MCP-only operator: worker=codex, model=gpt-5.4, effort=medium; one confirmed fixture submission. Trace: /tmp/pytest-of-jakokar@s4dad.aws.cloud.tech.ec.europa.eu/pytest-219/test_kiro_discovers_worker_opt0/kiro-options.jsonl
.

================ 14 passed, 633 deselected in 406.50s (0:06:46) ================
Slice 29 fixture dispatch is verified separately from real worker delivery and provider entitlement.

```
