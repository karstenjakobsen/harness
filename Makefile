UV ?= uv
WORKER_IMAGE ?= harness-worker:latest
NOMAD_ADDR ?= http://127.0.0.1:14646
RUN = $(UV) run --locked
PYTEST = $(RUN) --all-packages pytest
DEV_DB = .harness/goals.sqlite3

.PHONY: install setup reset-full-env api check format reset-db kiro-clean test test-nomad \
	worker-image nomad-server nomad-agent nomad-up nomad-down codebase-memory-setup codebase-memory-run

install:
	$(UV) sync --locked --all-packages

setup: install
	.venv/bin/python infra/setup.py $(SETUP_ARGS)

codebase-memory-setup:
	$(UV) venv .harness/codebase-memory
	$(UV) pip install --python .harness/codebase-memory/bin/python codebase-memory-mcp

codebase-memory-run:
	@.harness/codebase-memory/bin/codebase-memory-mcp

api:
	$(RUN) --package harness-api uvicorn harness_api.app:app --host 127.0.0.1 --port 8000

check:
	$(RUN) ruff check .
	$(RUN) ruff format --check .

format:
	$(RUN) ruff format .

reset-db:
	rm -f $(DEV_DB) $(DEV_DB)-wal $(DEV_DB)-shm $(DEV_DB)-journal

reset-full-env:
	.venv/bin/python infra/reset_env.py $(RESET_ARGS)

kiro-clean:
	$(MAKE) install
	$(MAKE) reset-db
	.venv/bin/python -c 'from harness_api import DATABASE_PATH, OperatorAPI; OperatorAPI(DATABASE_PATH).register_operator("planner")'
	kiro-cli

test:
	$(PYTEST) -m "not nomad"

test-nomad: nomad-up
	HARNESS_NOMAD_ADDR=$(NOMAD_ADDR) $(PYTEST) -q -s -m nomad

worker-image:
	docker build --provenance=false --tag $(WORKER_IMAGE) --file infra/worker/Dockerfile.codex .

nomad-server:
	infra/nomad/cluster.sh server

nomad-agent: nomad-server
	infra/nomad/cluster.sh agent

nomad-up: nomad-agent

nomad-down:
	infra/nomad/cluster.sh down
