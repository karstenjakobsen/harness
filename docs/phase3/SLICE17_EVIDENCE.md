# Slice 17 evidence

Recorded on 2026-11-28. Slice 17 extracts worker job construction into the
public `render_nomad_worker_job` function and its packaged Jinja template.
The development command calls the installed API renderer, then adds its own
three `phase2_*` metadata fields and optional Kiro probe flag.

The evidence establishes preservation of the Phase 2 render command's complete
output for **fresh Slice 17 inputs**. It establishes no new live execution:
zero Nomad submissions, image builds/pulls, credential issuance and AI sessions
were used for this slice's acceptance. Signed-in and Nomad tests are outside
this renderer-only scope.

## Independent references and installed-package check

[Reference provenance](../../dev/phase2/slice17/PROVENANCE.md) records the baseline
commit `fdc330fdb3d02b560b4e1d90ab35b25d90568474` and capture commands. The references
were frozen before extraction from a new equipment-inventory assignment, fresh
attempts and a disposable workspace. Earlier evidence receipts, jobs and workload
fixtures were not reused.

| Case | Worker | Provider delivery | Comparison |
| --- | --- | --- | --- |
| A | Codex / API key | Private runtime file | Complete saved command output equals frozen A.json. |
| B | Kiro / API key | Private runtime file | Complete saved command output equals frozen B.json. |
| C | Codex / API key | Nomad Variable | Complete saved command output equals frozen C.json. |

The test builds a non-editable API wheel with the declared PEP 517 backend,
locked and installed by `make setup`, using an empty build cache and no network.
It installs the wheel into an isolated environment with locked dependencies and
copies the development command outside the checkout. Concrete IDs, volume references,
endpoint and UID/GID are supplied as recorded inputs. The caller asserts it
imports the wheel's renderer. Its complete parsed jobs match the frozen outputs
with zero masked, normalized or omitted fields; saved receipt digests cover the
final jobs and repeated rendering preserves them.

A separate process imports only the wheel and renders all five configurations
(A/B/C plus no-flags and explicit saved login). Its audit hook rejects file reads
outside installed dependencies and the standard library, and blocks database,
network and subprocess use. Its PATH has no runtime executables. The packaged
Jinja is available, task configurations match, and experiment metadata and the
Kiro probe flag are absent. No work-item ID or receipt is supplied.

Focused coverage also verifies:

- No-flags Codex omits all four launch-selection environment variables; explicit
  saved login emits them. Saved-launch fallback and caller-only Kiro brief mode
  retain their behavior.
- Different briefs, optional hints and filenames through fresh caller workspaces
  produce identical worker jobs when execution inputs are fixed. Smoke rendering
  retains OUTPUT_FILE and literal argument/HCL escaping.
- Credential identities resolved to the same file delivery yield the same job;
  file versus Nomad Variable changes bootstrap/templates, and variable path
  changes its reference while retaining destination and permissions.
- Public input validation, parameter sensitivity, deterministic fresh results,
  input immutability and absence of ambient secret reads. An empty explicit
  task-user value is rejected without replacing a previously saved job; its
  regression failed before the defaulting fix and passed afterward.
- Preparation has no worker calls, artifact, launched timestamp or execution
  outcome. ExecutionBackend, WorkloadSpec, NomadBackend and schema are unchanged.

## Focused evidence run

After `make setup`, as described in
[README](../../README.md#render-a-nomad-worker-job), run:

```sh
UV_CACHE_DIR=/tmp/harness-uv-cache bash docs/phase3/SLICE17_EVIDENCE.sh
```

The script runs the public renderer, architecture and wheel-backed caller tests
with warnings treated as errors. It reuses these tests rather than implementing
a second acceptance suite. Captured output:

```text
..............................................Case A: wheel-backed development command matched the complete frozen job; zero masked fields.
.Case B: wheel-backed development command matched the complete frozen job; zero masked fields.
.Case C: wheel-backed development command matched the complete frozen job; zero masked fields.
.....Standalone wheel: five worker configurations matched; checkout, database, network, subprocess and login reads unavailable.
.....
58 passed in 39.15s
```

## Repository verification

All checks passed after the final production and caller changes:

```sh
UV_CACHE_DIR=/tmp/harness-uv-cache make check
UV_CACHE_DIR=/tmp/harness-uv-cache UV_TOOL_DIR=/tmp/harness-uv-tools \
  uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
UV_CACHE_DIR=/tmp/harness-uv-cache PYTHONWARNINGS=error make test
```

Lint and formatting output:

```text
uv run --locked ruff check .
All checks passed!
uv run --locked ruff format --check .
140 files already formatted
```

Type checking used ty 0.0.112 across all three production source packages:

```text
All checks passed!
```

Full offline test suite result, with warnings treated as errors:

```text
================ 396 passed, 14 deselected in 224.26s (0:03:44) ================
```

The 14 deselected cases are signed-in/live and Nomad tests. `make test-live`
and real Nomad acceptance were not run, as required by the renderer-only scope.
The full suite ran outside the filesystem sandbox because its HTTP TestClient
checks require that environment. Whitespace and evidence-script syntax checks
also passed.

## Review follow-up

The seven-point review found no production dependency on development code,
transport or persistence in the renderer, experiment metadata in its public
surface, or change to existing execution/domain contracts. Public names and
ValueError validation follow the existing Nomad adapter conventions.

It fixed two endpoint-validation gaps: an explicit empty development worker MCP URL
no longer silently selects localhost, and the public runtime binding rejects
invalid/zero ports and whitespace in URLs with a predictable ValueError.
Regression tests reproduced the failures before the fixes. The caller resolves
its endpoint once for both the job and receipt.

The review also reproduced the wheel test's hidden dependence on a warmed
build-backend cache. `uv-build` is now a locked development dependency matching
the declared build requirements. The test builds via PEP 517 with that installed
backend and a new empty cache, so normal setup suffices. Golden jobs and their
baseline provenance were unchanged. No new mocks or rendering abstraction were
introduced.
