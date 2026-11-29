# Slice 25 — Reduce the operator CLI to register, ask and call

An owner registers a named operator once. They can then ask it to choose tools in a conversation or invoke a single operator MCP tool themselves. Both paths use the workspace and operator selected at startup. The CLI always uses the built-in owner, `admin`.

## Public commands

```sh
operator register planner
operator ask --operator planner "Save a goal for a small Python hello-world script."
operator call --operator planner --list
operator call --operator planner list_goals
operator call --operator planner get_goal_tree --json '{"goal_id":1}'
```

- [x] **Register.** Require a name. Return the active registration and numeric ID as JSON. An identical repeat in the same workspace returns the same ID. Implement registration identity in the public model. A previously unregistered identity stays inactive. Remove user selection and the bare-command Codex login shortcut.
- [x] **Ask.** Keep plain advisory conversations and named conversations with standing authority. Remove the scoped-grant selection flags from Click. Preserve workspace selection, tracing and the existing trusted launch configuration where applicable.
- [x] **Call.** Require a registered operator name. Use the shipped operator MCP server over stdio with the selected workspace and name, as a local MCP client would. Use server discovery for `--list`, including tool names and input schemas. For invocation, accept one tool name and an optional JSON object, defaulting to `{}`. Print machine-readable JSON on success. Malformed arguments, startup failures and MCP tool errors produce a nonzero exit and a diagnostic on stderr.
- [x] Support the same explicit workspace destination across all three commands, defaulting to the caller's working directory. For prepared launches, pass trusted configuration through server startup. Tool arguments carry only the inputs the server advertises.
- [x] Let the named stdio server own its recorded run and audit each invocation. One invocation starts zero AI sessions. Use the MCP client library for discovery and calls. Adding a tool to operator MCP should require zero Click changes. Worker MCP keeps its separate endpoint and attempt credential.

## Remove the parallel CLI

- [x] Delete every other registered Click command and its obsolete adapter code, including user management, operator get/list/unregister, goal, run and work commands. Remove aliases for deleted commands. Use `operator --help` as the public inventory.
- [x] Keep this cut at the CLI boundary. Preserve the model and HTTP operations that have independent callers, including owner revocation. Removing an owner command does not grant that operation to the operator. Keep the standalone MCP server entry points used by Kiro and workers.
- [x] Update maintained callers, fixtures and Make targets. Use `call` when exercising operator MCP and the public model for fixture setup that genuinely needs owner authority. Retire tests whose sole contract was a deleted CLI command. Historical evidence scripts can remain at their recorded revisions without repair or reruns.
- [x] Update the command catalog and first-use examples. Remove instructions in current guides and agent guidance that depend on retired commands. State the current worker boundary once in the handoff guide. A prepared attempt can be launched through MCP. Preparing a new attempt from a goal is still outside the operator CLI.

## Acceptance

- [x] In an empty temporary workspace, invoke the installed CLI in separate processes. Verify the top-level help lists exactly `register`, `ask` and `call`. Register twice and verify one active operator under `admin`. Check that a retired command fails.
- [x] Compare `call --list` with discovery from the shipped named stdio server. Through `call`, create a draft goal with a retry key, capture its returned ID, and read its tree from a fresh process. Check the saved revision links to the creating MCP call and the named operator. Replay the creation and verify it returns the same goal. Use an explicit workspace outside the process working directory.
- [x] Check malformed JSON, an unknown operator and an unknown tool. Verify failure exits and that no goal is created. Keep these tests cold with zero model sessions and zero Nomad jobs.
- [x] Run `make check` and `make test`. Separately run the applicable signed-in `ask` check and report its result. Capture the new CLI acceptance using the repository's current evidence convention.


## Handoff — 2026-11-29

Implemented the installed CLI inventory as `register`, `ask` and `call`.
Registration is owner/name scoped in `OperatorAPI`, with identical mission retries
returning the active ID and a different mission conflicting. Fresh schemas enforce
one active name per owner; reopening does not migrate or rewrite saved databases.
Unregistered numeric identities remain inactive when their names are registered again.

`call` is a generic MCP client of the shipped named stdio server. Discovery supplies
the tool schemas, and the server owns each run and its tool-call audit. Success
prints the structured result (or the MCP envelope without a structured result);
argument/startup/tool failures return nonzero with stderr diagnostics. Trusted
prepared-launch configuration goes through startup, including for fixture-proven
launch and read-only replay. No per-tool Click adapter was added.

Retired owner Click adapters, aliases and their command-only tests. Maintained owner
fixtures use public models, while operator invocation acceptance uses MCP `call`.
The concurrent work-read snapshot regression moved to the model suite. Scoped
programmatic and standalone MCP callers remain supported. Worker HTTP now starts
with `python -P -m harness_mcp.worker --workspace PATH`, retaining its separate
credential-bound endpoint. `make test-live` selects signed-in operator checks and
excludes Nomad worker cases with separate prerequisites.

Verification:

- `make check`: passed.
- `make test`: **537 passed, 19 deselected**.
- Installed CLI cold acceptance: **12 passed**, with zero AI sessions and zero real
  Nomad jobs; discovery parity, default/explicit destinations, identity, retries,
  audit links, retired commands/options and failure exits checked.
- Prepared launch via `call`: **1 passed**, using the local HTTP fixture; one
  submission, inspection-only replay and null standing-authority grant IDs.
- Public registration and HTTP contract: **11 passed**.
- Signed-in `make test-live`: eight checks passed; the ninth initially failed on
  a fixture assertion that the database did not exist after constructing `GoalAPI`.
  Changed it to assert an empty goal list; that exact signed-in check then passed.
  All nine applicable signed-in checks have passed, including named creation,
  advisory retrieval, history, skills and discretion before/after stronger evidence.

[Evidence script](SLICE25_EVIDENCE.sh) and [captured results](SLICE25_EVIDENCE.md)
identify the tested candidate. Initial sandbox stdio timeouts were resolved by
running acceptance outside the sandbox. An initial wheel dependency-installation
failure used an empty temporary uv cache; the final complete suite used the
populated cache and passed. No real worker/Nomad acceptance or Kiro UI session was
run, and no developer cluster was started, stopped or changed. Historical evidence
scripts and captures remain unchanged.

Preparing a new worker attempt from a goal remains outside the operator CLI.
Owner revocation, evidence submission, work preparation and other independently
called model/HTTP operations remain available through those interfaces; removing
Click commands adds no operator authority.


## Review follow-up — 2026-11-29

Reviewed boundaries, naming/API consistency, cleanup, contracts, conventions,
verification and test quality. No new layer-boundary or API naming issue was found.
Fixed two static typing issues in error formatting and authority-to-tool mapping;
public names, permissions and response shapes are unchanged. Removed stale,
duplicate retired-option tests, strengthened startup/error audit checks, and added
concurrent registration and legacy-workspace ambiguity coverage.

Live acceptance exposed a valid missing-membership-confirmation explanation that
the matcher rejected. Two deterministic acceptance cases failed first; a narrow
matcher extension and three additional rejection cases now pass. Named review
specifies its goal ID and uses the same open-ended request before/after stronger
evidence. A subsequent offline failure exposed a host clock rollback; a controlled
clock reproduces it, and history tests now order sequential reviews by stable run
IDs without changing production timestamps.

Final verification: lint/formatting passed; **543 offline tests passed with warnings
as errors**, 19 live/Nomad cases deselected; static type checking passed for all
three production packages. All **29 matcher cases** and the deterministic clock
regression passed. The signed-in full run passed eight cases; the corrected
discretion case passed on its targeted rerun, so all nine applicable live cases
have passed across those runs. No real scheduler/worker or Kiro UI acceptance was
run, and the developer cluster was left alone.

[Review script](SLICE25_REVIEW_EVIDENCE.sh) and
[review capture](SLICE25_REVIEW_EVIDENCE.md) preserve the final candidate hashes,
checks, initial failures and corrections. Earlier evidence and concurrent user
edits were preserved; this review performed no Git staging or commit.

## Workspace review follow-up — 2026-11-29

`ask` resolves the selected workspace before opening its database and uses that
same absolute destination for the Codex process, MCP working directory and MCP
workspace argument. A cold installed-CLI regression invokes `ask` from another
project with a relative workspace path. Its stand-in Codex reads the selected
project's README and reports both process and MCP configuration paths; the run
is saved only in the selected workspace. The test failed on the caller's working
directory before the fix and passed afterward. All seven launcher tests pass.

The command catalog documents file-read destination selection. The terminology
link for worker commands now points to the supported worker handoff guide.
Verification is captured by the supplemental
[workspace evidence script](SLICE25_WORKSPACE_EVIDENCE.sh) and
[capture](SLICE25_WORKSPACE_EVIDENCE.md); existing evidence remains unchanged.

Final verification: `make check` passed; `make test` passed with **544 passed,
19 deselected**; signed-in `make test-live` passed with **9 passed,
554 deselected**. `git diff --check` passed. No real Nomad/worker or Kiro UI
acceptance was run, and no developer cluster was changed.
