# Slice 25 workspace follow-up evidence — 2026-11-29

The cold installed-CLI regression was added before the launcher fix. Running
`uv run --locked --all-packages pytest -q packages/harness_operator/tests/test_ask.py -k cold`
failed at `assert observed["cwd"] == str(selected)`: the stand-in Codex reported
`caller` instead of the selected workspace. After the fix, all seven launcher
tests passed, including that regression. The selected path is relative and
contains spaces, quotes and Unicode; the test checks the README contents, Codex
working directory, MCP working directory and workspace argument, saved run and
absence of a database in the caller's project.

The initial sandbox run could not write to the existing uv cache. Verification
then ran with access to the existing cache and signed-in Codex session.

The supplemental script below passed lint/formatting, 544 offline tests and nine
signed-in tests. Real Nomad/worker and Kiro UI acceptance were not run. No cluster
lifecycle commands were issued. Existing evidence scripts and captures were
preserved unchanged.

Command: `docs/phase4/SLICE25_WORKSPACE_EVIDENCE.sh` (exit 0).

````text
Slice 25 workspace follow-up: one resolved workspace for run storage, Codex and MCP.
Command: git rev-parse HEAD
c9f45be2f7e8c64c3f1aa2d9d919b9bf0bf015e6
Exit status: 0
Command: git status --short
 M CATALOG.md
 M TERMINOLOGY.md
 M packages/harness_operator/src/harness_operator/codex.py
 M packages/harness_operator/tests/test_ask.py
?? docs/phase4/SLICE25_WORKSPACE_EVIDENCE.sh
Exit status: 0
Candidate fc8c3d4577f86143adeae1045b19e78806799e30bf43e9bb5612e404f357f533 CATALOG.md
Candidate e7245076f9d48492d718d64de720b890cf3360239014230fcbea397bf01b6a6b TERMINOLOGY.md
Candidate 594a94ba28b332d586f473b7987cb487a16c5473bcacd5d6890c8cbd4db5cb01 packages/harness_operator/src/harness_operator/codex.py
Candidate 2bf117d18f1abbbf55c5a9eead3b35b15391c4e5676e31ec75e32c0f3da1a93a packages/harness_operator/tests/test_ask.py
Candidate 8bd97fdaf5386774a751052f2f97d1dd3b674cae599d43623e2edc3ecdfb2059 docs/phase4/SLICE25_WORKSPACE_EVIDENCE.sh
Command: make check
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
183 files already formatted
Exit status: 0
Command: make test
uv run --locked --all-packages pytest -m "not live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 563 items / 19 deselected / 544 selected

packages/harness_api/tests/test_accounts.py ........                     [  1%]
packages/harness_api/tests/test_accounts_http.py .....                   [  2%]
packages/harness_api/tests/test_architecture.py .........                [  4%]
packages/harness_api/tests/test_attempt_execution.py ................... [  7%]
..................................                                       [ 13%]
packages/harness_api/tests/test_delegated_completion.py ........         [ 15%]
packages/harness_api/tests/test_delegated_definitions.py ............... [ 18%]
.........                                                                [ 19%]
packages/harness_api/tests/test_goal_progress.py ...........             [ 21%]
packages/harness_api/tests/test_goals.py ............................    [ 26%]
packages/harness_api/tests/test_http.py ..........                       [ 28%]
packages/harness_api/tests/test_launch.py .............................. [ 34%]
..........................                                               [ 38%]
packages/harness_api/tests/test_nomad.py ............................... [ 44%]
...................                                                      [ 48%]
packages/harness_api/tests/test_nomad_worker.py ........................ [ 52%]
...................                                                      [ 56%]
packages/harness_api/tests/test_nomad_worker_wheel.py .                  [ 56%]
packages/harness_api/tests/test_registered_sessions.py ....              [ 56%]
packages/harness_api/tests/test_run_activity.py .....                    [ 57%]
packages/harness_api/tests/test_skill_source.py ..                       [ 58%]
packages/harness_api/tests/test_skills.py .....                          [ 59%]
packages/harness_api/tests/test_work.py ................................ [ 65%]
..                                                                       [ 65%]
packages/harness_api/tests/test_work_delegation.py ..................... [ 69%]
...........................                                              [ 74%]
packages/harness_api/tests/test_work_review.py .....................     [ 78%]
packages/harness_api/tests/test_workspace_ids.py ......                  [ 79%]
packages/harness_mcp/tests/test_list_goals.py ................           [ 82%]
packages/harness_mcp/tests/test_named_stdio.py .......                   [ 83%]
packages/harness_mcp/tests/test_worker.py .......                        [ 84%]
packages/harness_operator/tests/test_ask.py .......                      [ 86%]
packages/harness_operator/tests/test_call.py .............               [ 88%]
packages/harness_operator/tests/test_checkout_fixture.py ..              [ 88%]
packages/harness_operator/tests/test_goal_plan_live.py ................. [ 91%]
...........................                                              [ 96%]
packages/harness_operator/tests/test_launch_handoff.py ....              [ 97%]
packages/harness_operator/tests/test_work_handoff.py .                   [ 97%]
packages/harness_operator/tests/test_worker_entrypoint.py ...........    [ 99%]
packages/harness_operator/tests/test_worker_review.py .                  [100%]

================ 544 passed, 19 deselected in 139.38s (0:02:19) ================
Exit status: 0
== Signed-in operator acceptance, separate from cold/offline checks ==
Command: make test-live
uv run --locked --all-packages pytest -s -m "live and not nomad"
============================= test session starts ==============================
platform linux -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/karsten/projects/github/karstenjakobsen/harness
configfile: pyproject.toml
testpaths: packages/harness_api/tests, packages/harness_mcp/tests, packages/harness_operator/tests
plugins: anyio-4.16.0
collected 563 items / 554 deselected / 9 selected

packages/harness_operator/tests/test_goal_plan_live.py .....
Owner's question
Goal ID 1.
Who changed the success criteria for this goal, what changed, and which run and call saved it?

Signed-in operator B's reply
**Goal 1, “Join the library” — Active.** Registered operator **ID 1** changed the success criteria. Revision 1 required an active membership. Revision 2 kept that requirement and added that the first library checkout must be completed successfully.

**Run 1, call 4** (`revise_goal`) targeted revision 1 and saved revision 2 on November 29, 2026. The call returned successfully.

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
      "sequence": 2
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
        "sequence": 2,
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
              "at": "2026-11-29 16:40:53.163711",
              "tool": "get_goal_tree",
              "outcome": "returned",
              "relationship": "requested"
            },
            {
              "run_id": 1,
              "sequence": 4,
              "kind": "call",
              "at": "2026-11-29 16:40:58.108338",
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
            },
            {
              "run_id": 2,
              "sequence": 1,
              "kind": "call",
              "at": "2026-11-29 16:41:14.095625",
              "tool": "list_goals",
              "outcome": "returned",
              "relationship": "listed"
            }
          ]
        }
      },
      {
        "sequence": 3,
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
**Build a chess game in Go** (goal #1) is active at revision 1, with no saved subgoals. I’d propose a two-player terminal game as the first playable milestone.

1. **Represent a position.** Store the board, side to move, castling rights, and en passant state. Check that the starting position and test positions load correctly.
2. **Generate candidate moves and detect attacks.** Cover piece movement, blockers, and captures. Test attack detection separately, including pawn diagonals and adjacent kings.
3. **Enforce king safety.** Apply each candidate to a copy of the position, then check whether the opponent attacks the moving side’s king. Use this rule in both the legal move list and the move-playing API.
4. **Finish the game rules and terminal loop.** Add castling, en passant, promotion, checkmate, stalemate, and draws. Test special moves and end states, then play a short game through the terminal.

For the king-safety check, start with a table-driven Go test using `k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1`. White’s rook on e2 shields its king on e1 from Black’s rook on e8.

| White move | Expected | Why |
| --- | --- | --- |
| `e2f2` | Illegal | The rook opens the e-file, exposing the white king to attack. |
| `e2e3` | Legal | The rook still blocks the e-file. |

Load a fresh position for each case. Check that the legal move list excludes `e2f2` and includes `e2e3`. Through the move-playing API, also verify that rejecting `e2f2` leaves the position unchanged, including White’s turn. The legal case catches an implementation that rejects every move by a pinned piece.

The smallest next step is to write those two test cases and run them with `go test ./...` once the position and move APIs are in place.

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
            "id": "go-testing",
            "revision": 1
          }
        ]
      }
    ]
  },
  "/skills/chess-rules/revisions/1": {
    "source_path": "skills/chess-rules",
    "commit_sha": "c9f45be2f7e8c64c3f1aa2d9d919b9bf0bf015e6",
    "content_hash": "fdf0371dcd5609343e69b6c78202dfd56769cdb55489a7f93254f33a9752ad05",
    "instructions_excerpt": "# Verify king safety\n\nA sliding piece can move along an open rank or file, yet a move that exposes its own king to attack is illegal. When planning move generation, separate the piece’s movement rules from the king-safety check. Apply a candidate move to a copy of the position, then test whether the opponent attacks the moving side’s king."
  },
  "/skills/chess-rules/revisions/1/reads": [
    {
      "run_id": 1,
      "sequence": 4
    }
  ],
  "/skills/go-testing/revisions/1": {
    "source_path": "skills/go-testing",
    "commit_sha": "c9f45be2f7e8c64c3f1aa2d9d919b9bf0bf015e6",
    "content_hash": "b0d10b00b48eebb76c9733dfbc05c8798d236502c836f9a1af89d0c5be0003a3",
    "instructions_excerpt": "# Test a move rule in Go\n\nGive each test case a position, side to move, candidate move and expected result. Pair a move that violates the rule with a nearby legal move from the same position. A legality check that always returns false should fail the second case."
  },
  "/skills/go-testing/revisions/1/reads": [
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
**Build a chess game in Go** · Goal #1 · active · revision 1

The goal has no saved subgoals. This session has read access to the goal records, so the proposals below are ready for review but weren’t saved. I assumed the first version would be a local, two-player terminal game.

1. **Represent the board and apply moves.** Done when Go tests verify the standard starting position, piece movement and captures, and turn changes after accepted moves.
2. **Enforce legal moves and king safety.** Done when table-driven tests cover piece movement, blocked paths, and check. With White’s king on e1 and rook on e2 facing Black’s rook on e8, `e2f2` must be rejected with the board and turn preserved, while `e2e3` must be accepted.
3. **Handle special moves and game endings.** Done when tests cover when castling, en passant, and promotion are allowed, and verify that the game distinguishes checkmate from stalemate and recognizes repetition and move-count draws.
4. **Make a complete game playable in the terminal.** Done when two players can start a game, see the board and whose turn it is, enter moves, recover from invalid input, and play through to a displayed result. `go test ./...` passes.

A small first step is to write a Go test that checks all 32 pieces and White to move in the starting position.

Delegated reply
Saved four draft subgoals for review under **Build a chess game in Go** (goal #1, active, revision 1). I scoped the first playable version as a local two-player command-line game.

| Saved subgoal | How to tell it’s done |
|---|---|
| **#2 Model the board and game state** · Draft, rev 1 | Tests verify the starting placement of all 32 pieces, White to move, and correct board, turn, and move metadata after known moves and captures. |
| **#3 Implement legal moves and king safety** · Draft, rev 1 | Table-driven tests cover ordinary moves, blockers, captures, check, castling, en passant, and promotion. In the saved pinned-rook position, `e2f2` is rejected and leaves the board and turn intact, while `e2e3` is accepted. |
| **#4 Detect game endings and draws** · Draft, rev 1 | Tests verify Black wins Fool’s Mate, distinguish checkmate from stalemate, and cover dead positions, repetition, and move-count draws, including when a draw must be claimed. |
| **#5 Deliver a playable command-line game** · Draft, rev 1 | Two players can launch the game from the documented command and play Fool’s Mate through the announced result. Invalid input lets the same player retry, and `go test ./...` passes. |

A small first step is to write the starting-position test for #2.

/goals/1/history?view=activity → /runs/2
Operator 1, standing registration, parent 1 at revision 1 (active)
Call 7 → /goals/2/history?view=activity → revision 1, draft: Model the board and game state
  Tests verify all 32 pieces and White to move at startup, and verify board, capture, turn, and metadata updates after known moves.
Call 8 → /goals/3/history?view=activity → revision 1, draft: Implement legal moves and king safety
  Table-driven Go tests cover ordinary moves, blockers, captures, special moves, and check. With White to move in FEN k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1, e2f2 is rejected without changing the board or turn, and e2e3 is accepted.
Call 9 → /goals/4/history?view=activity → revision 1, draft: Detect game endings and draws
  Tests assert the winner after Fool’s Mate, distinguish stalemate from checkmate, and verify draw handling for dead positions, repetition, and move-count rules, including the distinction between claimable and automatic draws.
Call 10 → /goals/5/history?view=activity → revision 1, draft: Deliver a playable two-player command line game
  From the documented launch command, play Fool’s Mate to the announced result. Try malformed and illegal moves and verify the same player can retry. Run go test ./... successfully.
Call 2 list_skills → [{'id': 'chess-rules', 'revision': 1}, {'id': 'go-testing', 'revision': 1}, {'id': 'goal-planning', 'revision': 1}, {'id': 'worker-handoff', 'revision': 1}]
Call 3 read_skill → [{'id': 'goal-planning', 'revision': 1}]
Call 5 read_skill → [{'id': 'chess-rules', 'revision': 1}]
Call 6 read_skill → [{'id': 'go-testing', 'revision': 1}]
.
packages/harness_operator/tests/test_planning_live.py 
Planning reply
**Goal #1 — Create a Python hello-world script** · Draft · Revision 1 · No parent

The goal is met when `python3 hello.py` prints `Hello, world!` and exits with code `0`. I saved it as a single goal because one run verifies both criteria.

Next step is to create `hello.py` with `print("Hello, world!")` and run the check.

Advisory reply
**Goal 1 · Create a Python hello-world script** — Draft (open), revision 1, one-time goal.

- **Deliverable** — A small Python script named `hello.py`.
- **Success check** — Run `python3 hello.py` from the script’s directory. It should print `Hello, world!` to standard output and exit with code `0`.
- **Subgoals** — None saved.
- **Completion evidence** — None recorded.

**Suggested next step** — Create `hello.py` with `print("Hello, world!")`, then run the saved check.
Named operator 1, run 1 → root 1, 0 draft child(ren); run 2 advisory read.
  goal 1 parent=None rev=1 draft: Create a Python hello-world script | Running `python3 hello.py` prints `Hello, world!` and exits with code 0.
.

================ 9 passed, 554 deselected in 291.11s (0:04:51) =================
Exit status: 0
Command: git diff --check
Exit status: 0
PASS workspace follow-up. No real Nomad/worker acceptance or cluster lifecycle changes.

````
