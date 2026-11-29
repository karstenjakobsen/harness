# Harness

Harness saves goals, revisions, observations, decisions and their attribution.
Owners can delegate specific actions to registered operators. Separate worker
attempts fetch immutable assignments through authenticated MCP and submit files;
an artifact or container exit does not complete a goal.

## Setup

Install `uv`, GNU Make and Git, then run from the repository root:

```sh
make setup
```

This installs the locked workspace and development dependencies into `.venv`
using Python 3.14. The `operator` and `harness-operator` executables are equivalent.
Explicit owner operations and the offline tests need no Codex sign-in. Assistant
sessions additionally require a compatible Codex CLI and existing sign-in; see
[goals and operator sessions](docs/operator.md).

## Create and inspect a goal

This example uses a new workspace and starts no AI session:

```sh
operator_cli="$PWD/.venv/bin/operator"
workspace=$(mktemp -d)
cd "$workspace"
"$operator_cli" goal create --title "Draft the library guide" \
  --duration one_time --assessment-type judgment \
  --success-criteria "The owner has reviewed the guide."
"$operator_cli" goal list
"$operator_cli" goal show 1
```

The first goal in this empty workspace has ID 1 and revision 1. Later commands
should use the IDs returned by creation. The workspace database is
`.harness/goals.sqlite3` beneath the working directory. Observations and
completion are separate owner operations; [the catalog](CATALOG.md) lists them.
To let a signed-in assistant save goals in this local workspace, register once
and select the operator by name:

```sh
"$operator_cli" register planner
"$operator_cli" ask --operator planner "Save a goal and break it down if useful."
```

Registration approves all existing operator MCP tools for named local sessions.
[Named sessions and Kiro setup](docs/operator.md#register-once-and-save-goals)
explain the local trust boundary, revocation and recorded calls. Plain
`operator ask` stays advisory. Use a fresh workspace after an incompatible
schema change. Return to the repository root before running the checks below.

## Supported interfaces

- [Command and operation catalog](CATALOG.md): CLI, MCP, public Python and Make.
- [Terminology and attribution](TERMINOLOGY.md): identities, authority and state.
- [Goals and operator sessions](docs/operator.md): goals, skills and delegation.
- [Worker handoff](docs/worker-handoff.md): image builds, preparation, worker MCP,
  credentials, artifact recovery and the public Nomad renderer.
- [Local Nomad cluster](docs/local-nomad.md): prerequisites, lifecycle and teardown.
- [HTTP API and activity](docs/http-api.md): routes, response contracts and audit.
- [Engineering guidance](AGENTS.md) and [historical evidence](docs/README.md).

`render_nomad_worker_job` returns an inspectable worker job without executing it.
A trusted Python caller can submit prepared worker resources through
`NomadBackend.start_worker(attempt, runtime_binding)` and use its returned job ID
with `inspect` and `stop`. Generic `start(run_id, WorkloadSpec)` remains available.
The operator's `launch_attempt` tool submits an already-prepared attempt under
its recorded authority; see the [launch workflow](docs/worker-handoff.md#launch-through-a-recorded-operator-session).
The owner prepares resources and credentials before launch.

## Verification

```sh
make check
make test
```

The offline suite includes the installed-wheel rendering check and direct
worker entrypoint tests. `make test-live` runs signed-in operator acceptance
separately. Image builds and real Nomad tests have their own prerequisites in
the worker and local-cluster guides.
