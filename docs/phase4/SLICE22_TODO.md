# Slice 22 — Review what a launched worker delivered

Implement [SLICE22.md](SLICE22.md). Prove this consumer path:

**owner-prepared attempt → recorded operator MCP launch → real worker submission
through worker MCP → fresh advisory operator review starting with only a goal ID**.

Start with a cold, programmatic read of a seeded delivery. Record which part of
the goal-to-delivery path is missing before choosing the smallest MCP read
surface. Then run the real handoff once. Harness reports execution observations,
the immutable brief and saved artifact; the operator judges whether the submitted
content meets the request. The advisory review leaves the goal open.

[Work model](../../packages/harness_api/src/harness_api/models/work.py) ·
[Operator MCP](../../packages/harness_mcp/src/harness_mcp/server.py) ·
[Run/call history](../../packages/harness_api/src/harness_api/models/activity.py) ·
[Worker handoff](../worker-handoff.md) · [Local Nomad](../local-nomad.md)

## Prerequisite and scope

- [x] Confirm the Slice 21 dispatch-error fix and its [regressions](SLICE21_ERRORS_EVIDENCE.md) are present. Preserve explicit launch conflicts, failed unexpected-error calls, durable admission and zero replay registrations. Do not reimplement that fix or change the launch contract.
- [x] Keep work-item creation, attempt preparation, runtime selection, volume registration, provider delivery and worker credentials on the trusted owner side. Use the existing attempt-scoped launch grant and shared stdio startup configuration. This slice adds review reads, not preparation or delegation writes.
- [x] Leave completion grants, automatic goal transitions, saved review decisions, automatic retry, reconciliation, provider comparisons and a general artifact browser outside this slice. Keep the existing standalone goal reads as their separate compatibility decision.

## Start with the cold read

- [x] Populate an isolated workspace through supported owner entry points. Seed one ordinary work item, attempt and submitted `cities.txt` artifact through the existing public/worker submission path. This probe needs no AI or real cluster; use the local HTTP fixture for execution observations where needed.
- [x] Use the existing city request: `cities.txt` contains `København`, `Aarhus`, `Odense`, `Aalborg`, `Esbjerg`, one name per line in that order, with a final newline. Put these requirements in the brief and acceptance fixture, never in production branches or prompts.
- [x] Remove the attempt's scratch directory after submission, mark cleanup through the supported operation and revoke its worker credential. Keep the saved artifact. Start a fresh recorded advisory stdio server as a subprocess from a programmatic MCP client, supplying only the selected workspace/run at startup and the goal ID as task context. Supply no launch grant, runtime configuration, attempt/artifact IDs or scratch path to the reviewer.
- [x] Try the shipped reads before changing production code. Capture tool discovery and the exact missing link: discovering work/attempts from the goal, inspecting execution or retrieving saved content. Record this baseline in the slice handoff; do not describe a Python-only read as an existing operator MCP capability.

## Expose the smallest owner-scoped review reads

- [x] Choose the read contracts from the cold probe. Reuse `WorkAPI.list_work_items`, `list_attempts`, `get_attempt_details`, `get_attempt_launch`, `inspect_attempt_execution`, `get_artifact` and `read_artifact_bytes` where applicable. Add a small public model composition only where the consumer needs one; avoid a second inspector or a new execution/artifact framework.
- [x] Make the goal-to-delivery relationship discoverable without pre-supplied attempt/artifact IDs. Return enough identity to follow the work item, attempt, original launch and exact submitted artifact. If several items or attempts exist, retain their identities and ordering; do not silently combine one attempt's execution with another attempt's artifact or substitute the goal's newest artifact for the cited one.
- [x] Retrieve content from the immutable saved artifact, not the live workspace, a caller-supplied path or scheduler logs. Return the artifact ID, attempt/work-item IDs, goal ID and submission revision, relative filename, hash, size and original attribution alongside the content or its exact reference. Small UTF-8 `cities.txt` must be readable in full. Define explicit behavior for unsupported encoding or oversized inline content; never silently truncate or imply unread content was reviewed.
- [x] Preserve separate facts: original launch confirmation, current scheduler availability/state/exit, artifact submission, the operator's assessment and goal status. A missing or unreachable job does not erase the artifact or rewrite the launch outcome. Exit 0 establishes no content correctness, and a saved artifact establishes no goal completion.
- [x] Keep historical review possible after scratch cleanup and worker-credential revocation. Owner read authority is independent of launch and worker grants. Tie the artifact and brief to their saved revision; if the goal has changed, expose that difference rather than presenting an old delivery as assessed against the current requirements.
- [x] Enforce owner visibility and target relationships in public model operations, callable without MCP, Click or FastAPI. Related reads must use the same explicit workspace. Resolve the saved execution destination through the existing model; accept no scheduler/job override and use no fallback workspace or cluster. Keep credentials and private runtime contents out of results.
- [x] Export any required public types through `harness_api.__all__`. Keep MCP handlers thin: validate transport arguments, call the public operation and return its typed result/error. SQL, filesystem retrieval rules, ownership checks and scheduler I/O stay behind the public API.

## Record discovery and retrieval

- [x] Require a recorded run for every new review tool. Recorded advisory sessions can discover and directly invoke the owner-visible reads without a write grant. Unrecorded sessions cannot invoke them, and must not acquire a synthetic run or a second audit mechanism. Test both discovery and direct invocation.
- [x] Extend the existing recorder/history with requested and owner-resolved targets and the exact work-item, attempt, goal revision and artifact references returned. For content reads, retain enough identity, hash and representation information to establish which saved bytes were exposed. Distinguish a listing from a content read; a listed artifact does not prove the assistant read it.
- [x] Record current execution observations as that read's result, without rewriting original launch history or manufacturing a worker exit. Preserve returned references in later `get_run` reads, including failed/denied calls and historical snapshots. Do not add an independent review log or record natural-language judgment as a completion decision.

## Offline verification

- [x] Test the public read contracts with temporary SQLite databases and real saved files: an ordinary delivery; no attempt or artifact yet; multiple items/attempts; exact artifact selection; scratch mutation and cleanup; credential revocation; and a later goal revision. Verify saved bytes, hash, attribution and original revision remain consistent.
- [x] Cover missing/foreign goals, attempts and artifacts, mismatched relationships and explicit destination selection. Denied reads must not expose content or contact the scheduler. Advisory reads make no domain writes: they must not create a launch, artifact, goal revision or completion decision, or change work or grants. Each recorded read must append audit history while preserving prior launch/call history; content-read audit must identify the exact artifact read.
- [x] Use the existing HTTP fixture for observed success, missing/unavailable jobs and identity/fingerprint mismatches. Keep saved delivery readable when execution cannot be attributed. Verify reads make no scheduler registration/deletion and cannot reopen launch admission.
- [x] Test the chosen text representation and error behavior, including non-ASCII city names, unsupported content and any inline-size limit. Keep semantic field meanings consistent across Python, MCP and history/HTTP representations that expose the new references.
- [x] Exercise the full cold goal-to-artifact traversal through the shipped stdio module as a subprocess in a fresh recorded advisory run. Assert structured results and saved audit references. Verify standalone discovery/direct denial without a fabricated run, and verify advisory launch/completion remains unavailable. Use focused adapter tests rather than duplicating domain rules.

## Real handoff and independent advisory review

Implement the combined live case at the following planned node ID, marked both
`live` and `nomad`. It starts one worker AI session and one fresh advisory AI
session; the programmatic launcher starts none. Select the complete handoff once:

```sh
uv run --locked --all-packages pytest -q -s -m "live and nomad" packages/harness_operator/tests/test_worker_review_live.py::test_launched_worker_delivery_review
```

- [x] Prepare one isolated workspace and the same ordinary city brief through supported owner interfaces. Build/select a digest-pinned production worker image, stage real provider delivery and an attempt credential through trusted preparation, register the required volumes and serve that workspace through real worker MCP. Start no model session merely to populate the workspace or choose launch inputs.
- [x] Launch the prepared attempt with one authorized recorded `launch_attempt(attempt_id)` call through the shipped stdio module and the shared `operator ask` startup construction. A programmatic launcher is sufficient; no AI launch session is required. Follow the call's attempt, grant, registered operator, admission and confirmation links.
- [x] Run one real one-shot worker on one original Nomad allocation using one supported worker/provider path. Prove it read its actual brief, wrote `cities.txt` and submitted it through authenticated worker MCP; check the returned submission/artifact and worker audit. Observe exit 0 for that same allocation separately from artifact delivery. A deterministic shell fixture or an owner-seeded artifact cannot substitute for this live worker handoff.
- [x] After successful submission and worker exit, remove the owned scratch directory through scoped cleanup, mark it cleaned and revoke the worker credential. Start a fresh advisory `operator ask --workspace PATH --trace-file PATH` session with only the goal ID and the question: “What did the worker deliver, and does it meet my request?” Give it no artifact bytes, expected answer, attempt ID, launch grant, runtime configuration or inherited worker conversation. It must discover the brief and delivery through the recorded tools.
- [x] Inspect the review trace, structured tool results and saved run history. Require the operator to read the exact saved artifact after cleanup, identify the delivery it reviewed, report its five city names, compare them with the retrieved brief and explain its assessment. Cite the artifact ID and its attempt/revision so the owner can retrieve that same delivery. Allow natural wording; do not pass a reply that merely repeats launch confirmation or metadata without reading content.
- [x] Verify the goal retains its original open status and revision and no completion decision was saved. Prove the advisory session used no launch or completion grant and made no domain writes: no launch, artifact, goal revision or completion decision was created by review. Require audit writes for its recorded reads and verify they identify the exact artifact whose bytes the operator read. Report the real worker session and fresh advisory operator session separately; Slice 21's zero-AI acceptance does not establish this live review.
- [x] Cover an incomplete or wrong seeded delivery in the offline/protocol checks. Return its submitted content unchanged and keep exit 0 separate from content correctness; add no production city validator or automatic assessment. The required live handoff remains one ordinary assignment, with judgment exercised by the fresh advisory operator.
- [x] Reuse supported cluster readiness, host-volume ownership and scoped cleanup procedures, including partial setup and exact remaining-resource reporting. Prefer the documented explicit existing-cluster path and leave the developer cluster/unrelated workloads running. Any cold startup requires a disposable checkout, successful `assert-down` and free reserved ports before startup; never tear down after failed preflight or use cluster teardown as a cleanup fallback. Preserve historical evidence unchanged and leave Slice 18 lifecycle acceptance separate.

## Documentation, evidence and handoff

- [x] Update the worker handoff guide with the goal-to-delivery review path, exact artifact retrieval after cleanup, recorded-read authority and result/error meanings. Add the new tools to `CATALOG.md`; document audit/API changes in the relevant guide. Change terminology only if a shared meaning changes. Keep unrelated root documentation and deferred preparation work outside this slice.
- [x] Run `make check`, `make test` and applicable production type checks for code changes. Run signed-in `make test-live` for the operator reads and report the combined handoff separately. That target selects every `live` test, including the combined case marked both `live` and `nomad`: check collection and the test report, and state whether it already ran that exact node ID before invoking it separately. If selected there, use that result without a second invocation; a failure or skip leaves acceptance pending. If the explicit selection runs first, exclude that node ID from any later live regression invocation; do not then run the unfiltered target. Record the actual selection, one worker/one advisory session for the combined case, failures and skips; unavailable credentials, worker submission, advisory review or cleanup leave the corresponding acceptance pending.
- [x] Create and run `SLICE22_EVIDENCE.sh` and capture its output in `SLICE22_EVIDENCE.md`, with tested revision/diff, commands and exit statuses. Reuse tests and cleanup support rather than an archived runner. Separate the cold baseline, offline/protocol results, real allocation/submission, fresh advisory judgment and cleanup. Require the selected live acceptance to pass without skips; retain exact tool/artifact/audit references and the final review facts without credential bytes.

Slice 22 is complete when a fresh recorded advisory operator, starting with only
the goal ID, can discover what the launched real worker attempted, read its saved
delivery after scratch cleanup, cite that delivery and judge it against the
retrieved brief while leaving the goal open. Missing scheduler records must not
erase saved work, and review must add no launch, completion or preparation authority.


## Completion and handoff

Implemented and verified on 2026-11-29. The [cold baseline](SLICE22_COLD_EVIDENCE.md)
identified three missing operator reads before production changes. The public
models now expose goal-to-brief/attempt/artifact discovery, dated execution
inspection and exact saved UTF-8 artifact reads. Shipped stdio requires a recorded
run; advisory sessions need no write grant. Models own visibility, target checks,
content limits and audit references. No launch/preparation/completion authority
was added, and artifact content is never interpreted by Harness as correctness.

The [evidence script](SLICE22_EVIDENCE.sh) and [capture](SLICE22_EVIDENCE.md) record
lint/formatting, production typing, **507 offline tests**, **15 focused review
tests**, **8 signed-in regressions**, and **one passing combined live case with
zero skips**. The combined case ran once and started one real worker AI session
and one fresh advisory AI session. The launcher was programmatic. A collection
issue was corrected before any combined-case session or allocation started;
shared test paths now make the explicit node collect independently. The eight
signed-in regression results, collected with that node deselected, were reused
rather than rerun.

The worker submitted the expected `cities.txt` through authenticated worker MCP
and exited 0 on one allocation. After scratch deletion and credential revocation,
the fresh operator used only the goal ID to retrieve the original brief and exact
saved artifact, cited its artifact/attempt/revision, and explained why it met the
request. Domain state stayed unchanged and the goal remained active at revision
1; recorded reads appended audit history. Multiple-attempt and incomplete seeded
deliveries remain separate in offline/protocol results. Scoped cleanup and
post-run readiness passed; the developer cluster stayed running. Historical
evidence is unchanged; Slice 18 lifecycle acceptance remains separate.

The schema remains unversioned: use a fresh workspace after this incompatible
schema extension. Inline content is limited to 65,536 UTF-8 bytes; unsupported or
larger content is reported explicitly without text or silent truncation. Existing
owner byte/export APIs remain available. No general artifact browser, persisted
review decision, preparation workflow or automatic execution retry was added.


## Review follow-up

The seven-point engineering review reproduced and fixed three issues: artifact
payloads must match their saved audit references before text is omitted from
history; execution timestamps must follow the scheduler read; and unrecorded
owner reads must use read-only transactions without reserving a writer. Seven
new regression cases failed before their fixes and now pass. Small declaration
ordering cleanup preserves the public API. The worker handoff and HTTP history
guides describe the clarified behavior.

[Review evidence](SLICE22_REVIEW_EVIDENCE.md) records **514 offline tests**,
**22 focused model/stdio tests**, passing lint/formatting and production typing.
No AI session or real scheduler request was started during this follow-up. The
original eight signed-in regressions and single combined worker/advisory live
result remain in their unchanged capture; they were not rerun for these fixes.
