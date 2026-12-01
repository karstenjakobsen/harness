# Harness

Harness saves goals, revisions, observations, decisions and their attribution.
Owners can delegate specific actions to registered operators. Separate worker
attempts fetch immutable assignments through authenticated MCP and submit files;
an artifact or container exit does not complete a goal.

## Setup

Install `uv`, GNU Make and Git, then run from the repository root:

```sh
make install
source .venv/bin/activate
```

This installs the locked workspace and development dependencies into `.venv`
using Python 3.14. The `operator` and `harness-operator` executables are equivalent.
Registration and direct MCP calls need no Codex sign-in. Assistant conversations
require a compatible installed Codex CLI and existing sign-in. Use
`codex login --device-auth` to sign in.

On a supported Linux host, export `KIRO_API_KEY` and run `operator setup` to
prepare local worker execution. To configure Codex, export `OPENAI_API_KEY` and
run `operator setup --worker codex`. Both commands accept `--workspace PATH`
and register the default `planner` operator in that workspace if it is missing.
Setup reports the default worker model and effort. Read supported choices with
`operator call --operator planner get_worker_options`; change preferences with
`operator setup --model MODEL --effort EFFORT --replace`. Model/effort discovery
uses the pinned worker image's catalog, not provider account entitlement.
See [worker runtime setup](docs/worker-handoff.md#set-up-a-local-worker-runtime)
for host prerequisites, reruns, and credential rotation.

## Create and inspect a goal

Register an operator and use its MCP tools without starting an AI session:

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

The first goal in this empty workspace has ID 1, revision 1 and status `draft`.
Use returned IDs in later commands. All commands accept `--workspace PATH`,
which defaults to the working directory; the database is
`.harness/goals.sqlite3` beneath that workspace.

To let a signed-in assistant choose the same MCP tools conversationally:

```sh
"$operator_cli" ask --workspace "$workspace" --operator planner \
  "Review my goal and break it down if useful."
```

`operator --help` lists `register`, `ask`, `call` and `setup`. Registration
approves existing operator MCP tools for named local sessions; plain `ask`
remains advisory. [Session and Kiro setup](docs/operator.md#register-once-and-save-goals)
explains authority, revocation and recorded calls. Use a fresh workspace after an
incompatible schema change. Historical evidence runs at its recorded revision.

## Documentation

- [Command and operation catalog](CATALOG.md): CLI, MCP, public Python and Make.
- [Terminology and attribution](TERMINOLOGY.md): identities, authority and state.
- [Goals and operator sessions](docs/operator.md): goals, skills and delegation.
- [Worker handoff](docs/worker-handoff.md): image builds, preparation, worker MCP,
  credentials, artifact recovery and the public Nomad renderer.
- [Local Nomad cluster](docs/local-nomad.md): prerequisites, lifecycle and teardown.
- [HTTP API and activity](docs/http-api.md): routes, response contracts and audit.
- [Engineering guidance](AGENTS.md) and [historical evidence](docs/README.md).

## Verification

```sh
make check
make test
```

The offline suite includes the installed-wheel rendering check and direct
worker entrypoint tests. `make test-live` runs signed-in operator acceptance
separately. Image builds and real Nomad tests have their own prerequisites in
the worker and local-cluster guides. Test
