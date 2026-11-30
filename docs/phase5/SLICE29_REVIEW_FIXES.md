# Slice 29 review fixes

This follow-up fixes the three uncommitted-code review findings. The original
`SLICE29_EVIDENCE.sh` and `SLICE29_EVIDENCE.md` are preserved unchanged.

## Changes

- The recorded MCP invocation retains its original arguments. Preparation passes
  the original nullable selections to the public model, so FastMCP cannot turn
  the string `"null"` into an omitted setting. Actual JSON null values still use
  defaults. Invalid literal selections create no attempt or runtime resources;
  a literal string advertised by a fixture catalog remains selectable.
- Setup reads the previous same-worker snapshot to recover preferences without
  requiring its old image to match the new image. It validates those preferences
  against the new catalog before publishing. Normal discovery and preparation
  still require an exact image match. Worker switches retain their existing
  default-selection behavior.
- Worker options accept both image formats supported by the runtime:
  `sha256:…` and `repository@sha256:…`. Snapshot/runtime references must still
  match exactly.

## Regression reproduction

Tests were added before the production fixes. The bare-image and image-refresh
tests failed with these observations:

```text
test_worker_options_support_the_runtimes_bare_image_digest:
    expected available, received unavailable
test_setup_keeps_valid_preferences_when_the_worker_image_changes:
    expected effort medium, received low
2 failed, 35 deselected
```

The installed CLI/MCP regression also failed before the fix:

```text
test_invalid_selection_makes_no_reservation_or_runtime_resources[selection6]:
    selection = {'worker': 'null'}
    expected command failure, received exit code 0 and a ready preparation
1 failed, 6 passed, 13 deselected
```

The sandbox denied the fixture's loopback socket before that regression could
run; rerunning outside the sandbox reproduced the actual bug above. All fixture
work uses isolated temporary workspaces and a local fake scheduler.

## Verification

The focused API/setup run after the fixes passed: **35 passed, 2 deselected**.
Static checks passed: Ruff lint, all 204 Python files formatted, and staged and
unstaged whitespace checks.

The full acceptance command reuses the unchanged evidence script:

```sh
UV_OFFLINE=1 docs/phase5/SLICE29_EVIDENCE.sh
```

Its base revision is `5cb148b2ddcccfde695c36ceae453711e2987db6`; the script's
private committed source snapshot is
`a010d2fcf1f4db48e27f6b4d6e3d24df0d567059`. The run log is
`/tmp/harness-slice29-review-checks.log`. The private snapshot lets sessions read
the changed skill from committed Git content without committing this checkout.

Full offline verification passed:

```text
631 passed, 24 deselected in 384.51s (0:06:24)
```

This includes all nullable-selection regressions, both image/reference tests,
fresh-process preparation/retries, setup replacement and authority checks. The
two managed-worker probes also passed outside the sandbox.

The initial signed-in run completed with **13 passed, 1 failed** in 393.57s.
The failed check rejected every shell command, including a legitimate read of
the installed Ponytail `SKILL.md`. Its trace showed worker options coming from
MCP and a confirmed launch with the advertised defaults; it did not search
files for model or effort settings.

The trace check now allows only a single `cat` of `SKILL.md` under the installed
Codex skills/plugin directories. Runtime-file reads, source searches and chained
commands remain rejected. Six small parser tests passed, covering allowed reads
and those rejected cases. Final Ruff lint/format checks passed as well.

Both affected live scenarios were rerun through separate installed CLI/MCP
processes with an isolated committed catalog snapshot
`d0061f666c368a1036f963d326477648f9c222bd`:

```text
Signed-in request: Start work on goal 1.
Attempt harness-d5f7339b25e0449e801971a3f4abf5c2
Worker codex, model gpt-5.4, effort medium
Fixture confirmed one scheduler submission; MCP options supplied model and effort.
Unavailable options: zero attempts or jobs; no shell lookup.
2 passed in 44.94s
```

The follow-up log is `/tmp/harness-slice29-review-live-followup.log`. The other
13 live cases were already green, including the approval-to-launch workflow and
Kiro's isolated MCP-only operator test. The Kiro attempt was
`harness-cb725814f6014fedbbe47fa2d5538867`, with worker `codex`, model `gpt-5.4`,
effort `medium` and a confirmed fixture submission. No production code changed
after the full offline/live run; only the trace assertion and its parser tests
changed before the targeted rerun.

These results establish orchestration and selection handling. Real worker
delivery, provider entitlement and Nomad lifecycle behavior were not retested.
The developer cluster was left running and existing workspace data was untouched.
