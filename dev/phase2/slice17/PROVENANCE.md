# Slice 17 reference provenance

Captured before extraction with baseline commit `fdc330fdb3d02b560b4e1d90ab35b25d90568474`.
The three full jobs and two compact compatibility captures were generated from
`assignment.json` in one newly seeded temporary workspace, with separate fresh
attempts on the same work item. No old receipt, workload fixture or evidence job
was loaded. No credential was issued or read, and no MCP server, AI session,
image build/pull or Nomad submission occurred. Image digests are inert test inputs.

`inputs.json` records concrete renderer inputs and separate development caller
data. Replay uses these IDs, volumes, endpoint and UID/GID as inputs; comparison
never normalizes or masks output. To recapture, deliberately use the baseline
code and a new empty workspace, supplying this assignment explicitly. Freeze
new outputs before changing construction code.

Capture commands (the temporary workspace was removed afterward):

```sh
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py seed --workspace /tmp/harness-slice17-capture-y5mwq6iu/workspace --fixture /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/slice17/assignment.json --attempt-id slice17-0b59f1371c594865b94affc6ba367f91-a
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py render --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/receipt.json --image harness/codex-worker@sha256:9191919191919191919191919191919191919191919191919191919191919191 --mcp-url http://127.0.0.1:18717/mcp --worker codex --auth api-key --model gpt-5.6-luna --effort low
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py prepare --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/receipt.json --attempt-id slice17-0b59f1371c594865b94affc6ba367f91-b
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py render --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/attempts/slice17-0b59f1371c594865b94affc6ba367f91-b/receipt.json --image harness/kiro-worker@sha256:4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e4e --mcp-url http://127.0.0.1:18717/mcp --worker kiro --auth api-key --model claude-sonnet-4.6 --effort low
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py prepare --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/receipt.json --attempt-id slice17-0b59f1371c594865b94affc6ba367f91-c
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py render --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/attempts/slice17-0b59f1371c594865b94affc6ba367f91-c/receipt.json --image harness/codex-worker@sha256:9191919191919191919191919191919191919191919191919191919191919191 --mcp-url http://127.0.0.1:18717/mcp --worker codex --auth api-key --model gpt-5.6-luna --effort low --nomad-variable
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py prepare --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/receipt.json --attempt-id slice17-0b59f1371c594865b94affc6ba367f91-default
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py render --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/attempts/slice17-0b59f1371c594865b94affc6ba367f91-default/receipt.json --image harness/codex-worker@sha256:9191919191919191919191919191919191919191919191919191919191919191 --mcp-url http://127.0.0.1:18717/mcp
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py prepare --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/receipt.json --attempt-id slice17-0b59f1371c594865b94affc6ba367f91-saved-login
/home/karsten/projects/github/karstenjakobsen/harness/.venv/bin/python /home/karsten/projects/github/karstenjakobsen/harness/dev/phase2/experiment.py render --receipt /tmp/harness-slice17-capture-y5mwq6iu/workspace/phase2/attempts/slice17-0b59f1371c594865b94affc6ba367f91-saved-login/receipt.json --image harness/codex-worker@sha256:9191919191919191919191919191919191919191919191919191919191919191 --mcp-url http://127.0.0.1:18717/mcp --worker codex --auth auth-json --model gpt-5.6-luna --effort low
```
