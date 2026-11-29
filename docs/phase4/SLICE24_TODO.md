# Slice 24 — Register once and use the operator tools from any local client

Implement the final agreement in [SLICE24.md](SLICE24.md). In the local
single-owner workspace, registration is the owner's approval to use every
existing operator MCP tool. The operator decides which tools to call.

```sh
operator register planner
operator ask --operator planner "Save a goal and break it down if useful."
```

Configure Kiro's local stdio server once with `--workspace PATH --operator planner`.
Anyone who can start Harness against that workspace can select `planner` by
name. Local workspace access is the trust boundary. Launch still requires an
owner-prepared attempt and usable runtime configuration.

## Start a recorded session from the operator name

- [x] Resolve `--operator NAME` through the public API in the selected workspace
  and owner scope. Reject unknown, inactive or ambiguous names. Bind the run to
  the resolved numeric operator ID, so registering the same name again cannot
  restore authority to an old session. Accept operator selection from trusted
  local startup, with identity fixed before tool calls.
- [x] Use one model operation to start named sessions. With
  `operator ask --operator NAME`, the CLI starts the run, passes its workspace
  and run ID to its MCP subprocess, and finishes the run with the CLI outcome.
  The subprocess attaches to that run for its audit calls. For standalone Kiro
  stdio, the server starts a fresh run from the workspace and operator name and
  finishes it on clean disconnect. An abrupt exit can leave the run `unfinished`.
  Keep plain `operator ask` advisory and workspace-only stdio on its existing
  read surface.
- [x] Approve the existing operator write tools in the named `operator ask`
  launcher using the same tool set as MCP discovery. Keep explicit scoped-grant
  sessions available to existing callers and reject mixing named and grant-bound
  startup.

## Apply the rule in the public model operations

- [x] Use one shared API rule for active registration in MCP discovery and in
  the model operations behind `create_goal`, `create_subgoal`, `revise_goal`,
  `complete_goal` and `launch_attempt`. Recheck inside each write transaction,
  including retries. Verify the recorded call, owner-visible target and expected
  revision wherever the operation uses one. Unregistration takes effect for
  subsequent writes on already-open sessions. Keep the worker MCP credential
  boundary and the exact grant checks for scoped-grant sessions.
- [x] Preserve each operation's domain rules. Children start as drafts under an
  eligible parent. Completion validates cited observations and saves the
  operator's decision, rationale and status change together. Launch validates
  the prepared inputs and destination before admission. A replay can inspect
  only the admitted execution and never dispatches again.
- [x] Persist the registered operator, run and call with each write through the
  existing audit path. Represent grant IDs as absent when registration supplied
  the authority, while preserving exact IDs on scoped-grant writes. Keep
  committed and retrieved revision links, completion attribution and original
  launch attribution. Scope standing goal creation retry keys to the stable
  operator ID across its runs, retaining input conflict checks and the separate
  scoped-grant retry behavior. If the schema changes, verify empty initialization
  and reopening with saved data under the existing schema policy.

## Cold acceptance

- [x] Start with a temporary empty workspace. Register `planner` once and create
  a separate owner goal through the CLI. Connect a programmatic client to the
  shipped stdio process using the workspace and operator selectors. Check tool
  discovery and call `create_goal` and `create_subgoal` on one connection, using
  the returned root ID and revision for the child. Verify the draft child's
  parent link and both committed revisions in `planner`'s run.
- [x] On that same connection, call `revise_goal` on the owner-created goal
  using its current revision. Verify the committed revision links to the call
  in `planner`'s run and the grant ID is absent. Check that registration,
  session startup and the three writes issued zero grants.
- [x] Open a second connection with the same arguments. Verify that it gets a
  distinct recorded run for the same operator and retrieves the saved tree.
  Verify that a clean standalone disconnect finishes its own run.
  Unregister `planner` through the CLI while the original connection stays
  open. Check that write discovery is withdrawn and a direct write, including
  an otherwise valid retry, is denied and audited with prior state intact.
  Verify that a new registration under the same name leaves the old session
  denied. Check discovery and direct invocation from an advisory session too.
- [x] Use focused launcher tests for the actual `operator ask --operator planner`
  startup and approvals. Assert that one `ask` invocation creates exactly one
  run, that the MCP subprocess attaches to it, and that the CLI finishes it.
  Extend the focused model tests for completion and launch to cover standing
  authority, targeting, attribution and replay. Use the existing local HTTP
  fixture for launch. Check that revocation and missing preparation reach zero
  scheduler endpoints. Cold acceptance uses zero AI sessions and zero Nomad
  clusters.

## Documentation and evidence

- [x] Put the workflow and copy-paste Kiro configuration in `docs/operator.md`,
  the command in `CATALOG.md`, and the authority and local trust boundary in
  `TERMINOLOGY.md`. Correct other documentation only where the new behavior
  makes existing wording inaccurate.
- [x] Run `make check` and `make test`. Create and run `SLICE24_EVIDENCE.sh` and
  capture the revision, commands, exit statuses and cold session results in
  `SLICE24_EVIDENCE.md`. Record the signed-in and Nomad verification scope and
  preserve historical evidence.

## Handoff

Named local sessions now bind standing authority to a stable registration ID.
`operator ask --operator NAME` creates one run, attaches its MCP subprocess and
finishes that run. Standalone named stdio starts and finishes its own run. The
shared API authorization rule powers discovery, launcher approvals and each
write transaction. No grants are generated. Scoped-grant sessions retain their
exact IDs and checks, and worker credential authority is unchanged.

Cold acceptance exercised registration, root/child creation, revision of an
owner-created goal, reconnect, clean disconnect, revocation and same-name
replacement, advisory denial, and completion attribution through shipped stdio.
Model checks cover cross-run retry identity, owner scope, revisions, rollback,
reopening and prepared launch/replay against the local HTTP fixture. Denied and
unprepared launches contacted zero scheduler endpoints.

`make check`, `make test` and the cold evidence script pass. Signed-in regression
results are recorded separately in [SLICE24_EVIDENCE.md](SLICE24_EVIDENCE.md).
Two valid answers exposed a pre-existing wording matcher gap; regression tests
now accept those phrases while preserving the incorrect-answer rejection cases.
The two-turn live completion recheck passed after that test-only correction.
Cold acceptance used zero AI sessions and zero Nomad clusters. Kiro's UI and a
real Nomad launch were not exercised. Use a fresh workspace after this
incompatible unversioned schema change; populated workspaces made with this
schema reopen normally.
