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
Registration and direct MCP calls need no Codex sign-in. Assistant conversations
require a compatible installed Codex CLI and existing sign-in. Use
`codex login --device-auth` to sign in.

## Create and inspect a goal

This example starts no AI session:

```sh
operator_cli="$PWD/.venv/bin/operator"
workspace=$(mktemp -d)
"$operator_cli" register planner --workspace "$workspace"
"$operator_cli" call --operator planner --workspace "$workspace" --list
"$operator_cli" call --operator planner --workspace "$workspace" create_goal \
  --json '{"title":"Draft the library guide","retry_key":"library-guide"}'
"$operator_cli" call --operator planner --workspace "$workspace" get_goal_tree \
  --json '{"goal_id":1}'
```

The first goal in this empty workspace has ID 1 and revision 1, with status
`draft`. Use returned IDs in later commands. All three commands accept the same
`--workspace PATH`; the default is the working directory. The database is
`.harness/goals.sqlite3` beneath that workspace.

To let a signed-in assistant choose the same MCP tools conversationally:

```sh
"$operator_cli" ask --workspace "$workspace" --operator planner \
  "Review my goal and break it down if useful."
```

`operator --help` lists exactly `register`, `ask` and `call`. Registration
approves existing operator MCP tools for named local sessions; plain `ask`
remains advisory. [Session and Kiro setup](docs/operator.md#register-once-and-save-goals)
explains authority, revocation and recorded calls. Use a fresh workspace after an
incompatible schema change. Historical evidence runs at its recorded revision.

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
