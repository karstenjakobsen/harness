# Slice 28 evidence

Candidate checked on 2026-11-30 in the working tree based on
`49653c070454170de424443ca4dfec137230027c`.

## Offline verification

Command output from [SLICE28_EVIDENCE.sh](SLICE28_EVIDENCE.sh) is summarized
below. The first run found an empty package cache entry for the existing
wheel test. The rerun used a temporary uv cache populated from the lockfile.

```text
$ make install
Checked 48 packages
$ make check
All checks passed!
198 files already formatted
$ make test
================ 583 passed, 21 deselected in 180.36s (0:03:00) ================
$ uv run --locked --all-packages pytest -q -W error packages/harness_operator/tests/test_setup.py
10 passed in 1.46s
```

Shell syntax, Docker Compose configuration and diff checks also passed.

## Signed-in operator verification

```text
$ make test-live
Fixture confirmed one scheduler submission.
================ 11 passed, 593 deselected in 291.98s (0:04:51) ================
```

These tests use the existing signed-in operator and scheduler fixture.

## Managed worker MCP smoke check

Started the real transient user service in a temporary workspace. The smoke
check used the installed package and the regular workspace database.

```text
Real transient systemd service reused its invocation; loopback health identified it and unauthenticated MCP returned 401.
Stopped only the temporary workspace service.
```

## Real Nomad handoff

The real acceptance command ran in a disposable worktree. Installation and
checkout-scoped `assert-down` passed. The port check exited before startup.

```text
$ HARNESS_SLICE28_DISPOSABLE=1 docs/phase5/SLICE28_EVIDENCE.sh --real
Slice 28 real worker handoff preflight
BLOCKED: reserved loopback ports unavailable: [14646, 14647, 14649]. No startup or teardown invoked.
```

Live image delivery, Nomad placement and both providers' artifact submissions
remain unverified. The current environment did not provide `OPENAI_API_KEY`.
