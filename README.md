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

This installs the Harness API, MCP servers and development dependencies into
`.venv` using Python 3.14.

## Connect your local agent

[Register a workspace operator and configure Kiro](docs/operator.md#connect-kiro-over-local-stdio).
The agent starts `harness_mcp.server` with the workspace path and operator name.
Ask it to save a goal, then inspect the goal with `get_goal_tree`. Use the IDs
returned by MCP in subsequent calls.

With Kiro configured for this checkout and `planner`, run `make kiro-clean`
to delete the dev database, register `planner` again and launch Kiro.

To launch workers, [set up the local worker runtime](docs/worker-handoff.md#set-up-a-local-worker-runtime).
After an incompatible schema change, select a fresh workspace directory.

## Documentation

- [Command and operation catalog](CATALOG.md): MCP, public Python and Make.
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
worker entrypoint tests. Image builds and real Nomad tests have their own
prerequisites in the worker and local-cluster guides.
