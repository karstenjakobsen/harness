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
It populates an isolated environment directly from the project lock with
third-party runtime dependencies only, excluding workspace packages and development
tools, then installs the wheel with `--no-deps`. No registry-index resolution is
needed. It copies the development command outside the checkout. Concrete IDs,
volume references, endpoint and UID/GID are supplied as recorded inputs. The caller asserts it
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
bash docs/phase3/SLICE17_EVIDENCE.sh
```

The script runs the public renderer, architecture and wheel-backed caller tests
with warnings treated as errors. It reuses these tests rather than implementing
a second acceptance suite. Captured output:

```text
....................................................Case A: wheel-backed development command matched the complete frozen job; zero masked fields.
.Case B: wheel-backed development command matched the complete frozen job; zero masked fields.
.Case C: wheel-backed development command matched the complete frozen job; zero masked fields.
.....Standalone wheel: five worker configurations matched; checkout, database, network, subprocess and login reads unavailable.
.....
64 passed in 36.25s
```

## Repository verification

All checks passed after the final production and caller changes:

```sh
proof_dir=/tmp/harness-slice17-setup-proof-o5nnsewh
UV_CACHE_DIR="$proof_dir/cache" UV_PROJECT_ENVIRONMENT="$proof_dir/project-env" UV_OFFLINE=1 make check
UV_CACHE_DIR=/tmp/harness-uv-cache UV_TOOL_DIR=/tmp/harness-uv-tools \
  uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
UV_CACHE_DIR="$proof_dir/cache" UV_PROJECT_ENVIRONMENT="$proof_dir/project-env" \
  UV_OFFLINE=1 PYTHONWARNINGS=error make test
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
================ 402 passed, 14 deselected in 216.91s (0:03:36) ================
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

The declared PEP 517 build backend is a locked development dependency.
The wheel builds with that installed backend and a new empty build cache. Runtime
dependencies are now populated directly from the project lock, rather than
resolved by name through registry-index cache entries. Golden jobs and their
baseline provenance remain unchanged. No new mocks or rendering abstraction were
introduced.

## Volume, attempt-ID and setup regressions

Runtime bindings now reject an identical workspace and runtime volume reference
before producing a job. Resolving different volume names to separate host paths
remains runtime preparation's responsibility; rendering performs no host lookup.

The renderer and WorkAPI preparation/read operations share the original domain
attempt-ID validator: 1–128 ASCII URL-safe characters starting with a letter or
digit. New regressions cover the reported two-word ID, overlong IDs, an invalid
leading character and valid punctuation/128-character boundaries. The identical
volume test and all three new invalid-ID cases failed before the fixes.

The wheel fixture now uses `uv sync --locked --no-default-groups
--no-install-workspace` into its separate environment, then installs the local
API wheel with `uv pip install --no-deps`. Runtime packages come from the lock's
artifact references instead of a package-name lookup. Neither editable workspace
packages nor development tools are installed in the wheel environment.

Ordinary setup was verified in a newly created project environment and empty
cache, without any dependency-warming command. After setup, the evidence script
ran with `UV_OFFLINE=1` and passed all 64 tests. Reproduce with:

```sh
proof_dir=$(mktemp -d)
UV_CACHE_DIR="$proof_dir/cache" UV_PROJECT_ENVIRONMENT="$proof_dir/project-env" make setup
UV_CACHE_DIR="$proof_dir/cache" UV_PROJECT_ENVIRONMENT="$proof_dir/project-env" UV_OFFLINE=1 \
  bash docs/phase3/SLICE17_EVIDENCE.sh
```

The actual proof used `/tmp/harness-slice17-setup-proof-o5nnsewh`. Ordinary setup
installed 48 locked packages. It printed the existing uv 0.12.5 fast-build
warning about the declared uv-build 0.9 range; acceptance builds force the
declared PEP 517 backend and pass. The fixture still builds using a separate
empty build cache, and standalone rendering still blocks network/runtime access.

With that same setup cache, an offline probe of the previous name-based
httpx installation reproduced the reported failure:

```text
Using Python 3.14.7 environment at: /tmp/harness-slice17-setup-proof-o5nnsewh/old-resolver-probe
  × No solution found when resolving dependencies:
  ╰─▶ Because httpx was not found in the cache and you require httpx==0.28.1,
      we can conclude that your requirements are unsatisfiable.

hint: Packages were unavailable because the network was disabled. When the network is disabled, registry packages may only be read from the cache.
```

The lock-based fixture passed using that cache, without resolving an index or
warming it separately. Existing frozen A/B/C comparisons and all five standalone
wheel configurations continue to pass.
