# Slice 19a evidence — existing-cluster worker acceptance

Slice 19 worker acceptance and Slice 19a are complete. The entry point exited
**0**, with **2 passed, 0 skipped**, verified cleanup of both cases' jobs, host
volumes and workspace/runtime directories, and the existing cluster still ready.
Zero AI sessions ran. This demonstrates scheduler/fixture execution, not an
authenticated worker MCP or model handoff.

Base revision: `719cda6c81ab138c1a576205ce4c28cf4210dfcc`, plus the candidate
hashes recorded below. The selected server was `http://127.0.0.1:14646`; the local
client identified its host as `DESKTOP-AIDMBS5` (Linux/WSL2), with task UID:GID
`1000:1000` and local Docker Desktop socket. These are observations from the
available local host, not a claim about a separate VPS.

| Case | Original allocation | Observed outcome |
| --- | --- | --- |
| Concurrent start, replay and conflicts | `a6785215-61e0-5554-1136-d9d44baae047` | `succeeded`, exit 0; same allocation and exact marker after retained replay and changed model/volume/delivery conflicts |
| Explicit stop | `57d25344-8aad-18b4-1c5b-86081869a7cc` | `running` then `stopped`, exit 137; original allocation preserved |

Each case checked a single allocation, no predecessor/successor links, zero
workload restarts, matching attempt-ID stdout, exact marker bytes and unchanged
runtime contents. Runtime was otherwise writable by the task UID; the fixture
checked read-only mount flags and rejected a write. Cleanup validated job
bookkeeping and exact volume name/node/host path before mutation, confirmed job
and volume removal and removed the prepared directories. Scheduler history may
remain until Nomad garbage collection; no cluster-wide collection was invoked.
The built fixture image remains a build artifact.

## Offline regression and required checks

Before the production correction, the existing small HTTP server retained a job
and returned HTTP 409/500 with Content-Length 1000 but only 18 body bytes. All
12 generic/worker combinations leaked `IncompleteRead`, including matching,
unavailable and conflicting recovery reads:

```text
        IncompleteRead exception can be used to detect the problem.
        """
        cursize = min(amt, _MIN_READ_BUF_SIZE)
        data = self.fp.read(cursize)
        if len(data) >= amt:
            return data
        if len(data) < cursize:
>           raise IncompleteRead(data, amt - len(data))
E           http.client.IncompleteRead: IncompleteRead(18 bytes read, 982 more expected)

../../../../.local/share/uv/python/cpython-3.14.7-linux-x86_64-gnu/lib/python3.14/http/client.py:671: IncompleteRead
=========================== short test summary info ============================
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[matching-409-False]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[matching-409-True]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[matching-500-False]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[matching-500-True]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[unavailable-409-False]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[unavailable-409-True]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[unavailable-500-False]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[unavailable-500-True]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[conflicting-409-False]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[conflicting-409-True]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[conflicting-500-False]
FAILED packages/harness_api/tests/test_nomad.py::test_truncated_error_body_uses_registration_recovery[conflicting-500-True]
12 failed, 37 deselected in 6.14s
```

The correction keeps the HTTPError body-read failure inside existing registration
recovery and closes its response. Matching retained bookkeeping returns the same
handle; an unavailable read raises `StartOutcomeUnknown`; conflicting metadata
raises `WorkloadConflictError`. The regression checks identical request inputs,
one unchanged retained job and zero deletes.

Verification commands and observed results:

```text
uv run --locked --all-packages pytest -q -W error packages/harness_api/tests/test_nomad.py packages/harness_api/tests/test_nomad_worker.py packages/harness_api/tests/test_nomad_worker_wheel.py
93 passed in 24.37s

make check
All checks passed!
148 files already formatted

PYTHONWARNINGS=error make test
384 passed, 16 deselected in 61.06s (0:01:01)

uv tool run --offline ty check packages/harness_api/src packages/harness_operator/src packages/harness_mcp/src
All checks passed!

bash -n docs/phase3/SLICE19a_EVIDENCE.sh
exit 0
```

The acceptance script's actual XML validator was exercised against synthetic
reports: two passes returned 0; both skipped, one skipped, a test failure and a
cleanup error each returned 1. It also requires exactly the two named cases.
The final real worker run below passed the same validator. No signed-in
`make test-live` ran: this slice changes no live operator behavior. Generic real
Nomad/disconnect tests and cluster lifecycle commands were not selected.

## Existing-cluster entry point: captured command and output

```sh
HARNESS_NOMAD_ADDR=http://127.0.0.1:14646 docs/phase3/SLICE19a_EVIDENCE.sh
```

```text
Slice 19a: existing-cluster worker acceptance; zero AI sessions
Selected cluster: http://127.0.0.1:14646
719cda6c81ab138c1a576205ce4c28cf4210dfcc
 M AGENTS.md
 M CATALOG.md
 M TERMINOLOGY.md
 M docs/local-nomad.md
 M packages/harness_api/src/harness_api/nomad.py
 M packages/harness_api/tests/fixtures/slice19/README.md
 M packages/harness_api/tests/test_nomad.py
 M packages/harness_api/tests/test_nomad_worker_live.py
?? docs/phase3/SLICE19a.md
?? docs/phase3/SLICE19a_EVIDENCE.sh
?? docs/phase3/SLICE19a_TODO.md
uv sync --locked --all-packages
Resolved 51 packages in 1ms
Checked 48 packages in 0.36ms
Preserved d4c33289f3ded723cc7ca591ead0df90b6373362c0d7b9d0956046ba120773b1  docs/phase1/SLICE10_EVIDENCE.md
Preserved 47f452de4d2abac9488af7db0c587a1df2331cc032caa2ef7bf96d642a2d294e  docs/phase1/SLICE10_EVIDENCE.sh
Preserved 1752ba738d662faf6d2cfbb939cc4b841c6df1edc3c91d87371c9435304db2b6  docs/phase1/SLICE6_EVIDENCE.md
Preserved 2139ce3cff985e7b17ff6cad4e75aa4772f3da7a9b31d9e0015500ce2999f47e  docs/phase1/SLICE6_EVIDENCE.sh
Preserved ff4715a583d5d502e0223182716da11534b11d667970ad920bda296912e33a76  docs/phase1/SLICE7_EVIDENCE.md
Preserved 7656f7001bec94d2dc1462a0360103ba68e24833ccdb2a29ae1bad344b8ff132  docs/phase1/SLICE7_EVIDENCE.sh
Preserved eebafa7a4058e6a709ca88b4ee634a1c6d60a47c89d0957dc342e4918b68e578  docs/phase1/SLICE8_EVIDENCE.md
Preserved 7965aa9a7746a2c2f3e9d399c440e177c2ce024bab70fffdc0513ffea8fa429a  docs/phase1/SLICE8_EVIDENCE.sh
Preserved 2c17dd85e5d2faacfced36bc43d8bc50fa438f2259247343ebda22096358ac18  docs/phase1/SLICE9_EVIDENCE.md
Preserved b80eeafc21c9a6d267b1710e616a34da08769af1351dade76154445516ce89a4  docs/phase1/SLICE9_EVIDENCE.sh
Preserved 731f0462919e7bc527e5ccef5194cfa200ed99942214a6e85f1aeafa4caaad55  docs/phase2/PHASE2_DECOUPLING_EVIDENCE.md
Preserved 3bba8736a0a6039a1e60b024eb31cd45fc71b4d91266e7bac807b99834e1b496  docs/phase2/PHASE2_DECOUPLING_EVIDENCE.sh
Preserved acf99e2633a7d109ac56613ea9432663f643efce808363538981a78ad71b172a  docs/phase2/SLICE11_EVIDENCE.md
Preserved 5e938f992e689e38c5f65c8cb6391aed1636a652dce7514836b7befc01dd07f7  docs/phase2/SLICE11_EVIDENCE.sh
Preserved 611fd7bacb38ac49d22e21352840ed9b3fa6cd724f6a4038dc5d66679ba08e55  docs/phase2/SLICE12_EVIDENCE.md
Preserved 9e386d57611c1df624a443d592763a72d53232fc509ddb1da91ac32243f5bc51  docs/phase2/SLICE12_EVIDENCE.sh
Preserved b0e640fbfb6170c81c6f3020c808a82a850a36d6c1932adb13254df9960d6d2d  docs/phase2/SLICE13_EVIDENCE.md
Preserved 0bc6250d4b96731976cd36715b704fce4dc237005b5857e98a2c8a3311302912  docs/phase2/SLICE13_EVIDENCE.sh
Preserved d0cbe302247d3d6a49f1e114402eee0267636ebf08e10220194198dfb35a445a  docs/phase2/SLICE14_EVIDENCE.md
Preserved c0199d4ae05c23da361db6c209e101ac8affa705a014ac5304235e7df62e5cd9  docs/phase2/SLICE14_EVIDENCE.sh
Preserved 6f87e49c7ee5362ed414386b5ffd9ff1ceb0bfbafcfa95773c9670f424d1a888  docs/phase2/SLICE15_EVIDENCE.md
Preserved e2ce3e9932c787faa43c85da3dade6df5f38907b7ac25b58ecdf0676b64f4085  docs/phase2/SLICE15_EVIDENCE.sh
Preserved 31ab0c890015055b060856941661b33baabb0f6af87614f91db931858ee96211  docs/phase3/SLICE16_EVIDENCE.md
Preserved 8e05b6cd7cb2180abcaf88b25fde10f2e3df0fd7bd348432e167a62faf719878  docs/phase3/SLICE16_EVIDENCE.sh
Preserved 94b7e5a165719e55c8ffa79560cabd586434d9a5689ced73325227aca14b3aa1  docs/phase3/SLICE17_EVIDENCE.md
Preserved 88093dc1aff8b2b0a5b5030d2e8bd1c31d96ffb7f9c2cc83476bbd83e20640da  docs/phase3/SLICE17_EVIDENCE.sh
Preserved 1b95e0c89c62fc1a8b4e1da838594368e743997fdfd26fe9c50c516be3b28f1c  docs/phase3/SLICE18_EVIDENCE.md
Preserved aceb99e15cb59b08bdf8693aac0b5e125a417db4598420e51131c85e267d001a  docs/phase3/SLICE18_EVIDENCE.sh
Preserved 9d30c80456dd381a0ba70fdb68df49a0dde367eb0ed08fc934678cf63aaf8f87  docs/phase3/SLICE19_EVIDENCE.md
Preserved 66b966775af1be6b05fda0f883844e58f032fb0e7539a89e4db92ca1ff6218ff  docs/phase3/SLICE19_EVIDENCE.sh
Preserved d1adafa179f9aacea1339cd304f1735a48dbb628d27f6a3dc1ee7b45f4a8c3cc  infra/nomad/cluster.sh
Candidate tracked diff SHA256: d979c519e90d8073d061cc671269f7db4ee563c2f3c684f445e32e121d87aafc
Candidate 3e9d0a9ff4bd8c81a99df44cf2bb0dec7c6ed11dd20167b019a7f372c4f772db  AGENTS.md
Candidate 4a6990154502b6f569c255f38173db21f97a9bb0cc38717ebad5e0b6e626c89a  CATALOG.md
Candidate 0ff04f9107261b3f8ac049b3139697fe3395948f55cce2b137b0d62d193a0162  TERMINOLOGY.md
Candidate 9f87647607b041acf721aaf73dc8810e6e6d8d44dce4dd35a3c9b4872fd42558  docs/local-nomad.md
Candidate b82f6de78784a83b3777864a544ad539e1735bf9ce7be12a2df409e580dc244a  docs/phase3/SLICE19a.md
Candidate 20ce100284d22be9d18c3f600e84a8cd40ebec1f8352c4b707da498378ec5e3e  docs/phase3/SLICE19a_EVIDENCE.sh
Candidate 5c08dee9e032fc72ed606cc612648a78c3961c90878b545a608ff789d16b15ab  docs/phase3/SLICE19a_TODO.md
Candidate 1120128094f79d6a59369f31898d3b316ce8d5aadd63c33a83480a800af0d3a1  packages/harness_api/src/harness_api/nomad.py
Candidate c926a7929e91c2fba405d1783f42535ade9632c96fd57057a8d808367a21960a  packages/harness_api/tests/fixtures/slice19/README.md
Candidate c22c2986404f0cbe11d291c1036ce38336df5c25fa2ac6bcecdc48f2e39b01d7  packages/harness_api/tests/test_nomad.py
Candidate e865762ce5790536406a555a59279153aa35e01e8f79cb1bd288ec43a781f2a7  packages/harness_api/tests/test_nomad_worker_live.py
30 historical evidence files preserved unchanged.
Offline backend regression, warnings treated as errors
.................................................                        [100%]
49 passed in 23.92s
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Docker daemon=docker-desktop endpoint=unix:///var/run/docker.sock; host filesystem writable for UID:GID 1000:1000
Build the existing deterministic fixture (no provider or MCP calls)
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 264B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#2 DONE 0.0s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [1/3] FROM docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
#4 resolve docker.io/library/busybox@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec 0.0s done
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 31B done
#5 DONE 0.0s

#6 [2/3] COPY --chmod=0755 worker.sh /usr/local/bin/harness-worker
#6 CACHED

#7 [3/3] WORKDIR /workspace
#7 CACHED

#8 exporting to image
#8 exporting layers done
#8 exporting manifest sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb done
#8 exporting config sha256:c952b4750ab592440b4f0f4047c5c3b1de783f2c34baed8573da75ea9c1405ce done
#8 naming to docker.io/library/harness-slice19-worker:slice19a-1795931887-84021 done
#8 unpacking to docker.io/library/harness-slice19-worker:slice19a-1795931887-84021 done
#8 DONE 0.0s
Fixture image: sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb tag=harness-slice19-worker:slice19a-1795931887-84021
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Planned fixture job=slice19-6ecdf4d8f4bc4b179af62306eb073dd7 attempt=slice19-6ecdf4d8f4bc4b179af62306eb073dd7 uid_gid=1000:1000 image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb directory=/tmp/pytest-of-karsten/pytest-491/test_concurrent_worker_start_r0/prepared
Planned volume: name=slice19-6ecdf4d8f4bc4b179af62306eb073dd7-workspace (server assigns ID) node=25c34a9c-5807-8d2b-2759-9c30ab16e645 host_path=/tmp/pytest-of-karsten/pytest-491/test_concurrent_worker_start_r0/prepared/workspace
Planned volume: name=slice19-6ecdf4d8f4bc4b179af62306eb073dd7-runtime (server assigns ID) node=25c34a9c-5807-8d2b-2759-9c30ab16e645 host_path=/tmp/pytest-of-karsten/pytest-491/test_concurrent_worker_start_r0/prepared/runtime
Prepared volume: 71b2cfc0-5027-892d-5244-05b243987e99 name=slice19-6ecdf4d8f4bc4b179af62306eb073dd7-workspace node=25c34a9c-5807-8d2b-2759-9c30ab16e645
Prepared volume: 60e19fe1-2733-e445-178b-5130f305d93a name=slice19-6ecdf4d8f4bc4b179af62306eb073dd7-runtime node=25c34a9c-5807-8d2b-2759-9c30ab16e645
Concurrent worker handles: ['slice19-6ecdf4d8f4bc4b179af62306eb073dd7', 'slice19-6ecdf4d8f4bc4b179af62306eb073dd7']
Worker result: WorkloadStatus(state='succeeded', job_id='slice19-6ecdf4d8f4bc4b179af62306eb073dd7', allocation_id='a6785215-61e0-5554-1136-d9d44baae047', exit_code=0, replacement_allocation_ids=()) marker=slice19-6ecdf4d8f4bc4b179af62306eb073dd7 runtime_read_only=true image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb
Worker result: WorkloadStatus(state='succeeded', job_id='slice19-6ecdf4d8f4bc4b179af62306eb073dd7', allocation_id='a6785215-61e0-5554-1136-d9d44baae047', exit_code=0, replacement_allocation_ids=()) marker=slice19-6ecdf4d8f4bc4b179af62306eb073dd7 runtime_read_only=true image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb
Retained retry and changed model/volume/delivery conflicts preserved one allocation and marker.
.Cleanup scope job=slice19-6ecdf4d8f4bc4b179af62306eb073dd7 volumes={'slice19-6ecdf4d8f4bc4b179af62306eb073dd7-workspace': '71b2cfc0-5027-892d-5244-05b243987e99', 'slice19-6ecdf4d8f4bc4b179af62306eb073dd7-runtime': '60e19fe1-2733-e445-178b-5130f305d93a'} paths={'slice19-6ecdf4d8f4bc4b179af62306eb073dd7-workspace': PosixPath('/tmp/pytest-of-karsten/pytest-491/test_concurrent_worker_start_r0/prepared/workspace'), 'slice19-6ecdf4d8f4bc4b179af62306eb073dd7-runtime': PosixPath('/tmp/pytest-of-karsten/pytest-491/test_concurrent_worker_start_r0/prepared/runtime')}
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Cleaned fixture job/volumes/directories: slice19-6ecdf4d8f4bc4b179af62306eb073dd7
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Planned fixture job=slice19-50fe6716df28451580c7beff6752df4c attempt=slice19-50fe6716df28451580c7beff6752df4c uid_gid=1000:1000 image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb directory=/tmp/pytest-of-karsten/pytest-491/test_running_worker_stop0/prepared
Planned volume: name=slice19-50fe6716df28451580c7beff6752df4c-workspace (server assigns ID) node=25c34a9c-5807-8d2b-2759-9c30ab16e645 host_path=/tmp/pytest-of-karsten/pytest-491/test_running_worker_stop0/prepared/workspace
Planned volume: name=slice19-50fe6716df28451580c7beff6752df4c-runtime (server assigns ID) node=25c34a9c-5807-8d2b-2759-9c30ab16e645 host_path=/tmp/pytest-of-karsten/pytest-491/test_running_worker_stop0/prepared/runtime
Prepared volume: a23a4ca0-d788-74ce-96cb-07eecbde98dc name=slice19-50fe6716df28451580c7beff6752df4c-workspace node=25c34a9c-5807-8d2b-2759-9c30ab16e645
Prepared volume: 9e16c00c-6073-3aa8-f89f-5d39a42eaffd name=slice19-50fe6716df28451580c7beff6752df4c-runtime node=25c34a9c-5807-8d2b-2759-9c30ab16e645
Worker result: WorkloadStatus(state='running', job_id='slice19-50fe6716df28451580c7beff6752df4c', allocation_id='57d25344-8aad-18b4-1c5b-86081869a7cc', exit_code=None, replacement_allocation_ids=()) marker=slice19-50fe6716df28451580c7beff6752df4c runtime_read_only=true image=sha256:87b78c07183801779be57e12ba4f1c794bb3e3ae366f6166c66dccf244ab2beb
Explicit worker stop: WorkloadStatus(state='stopped', job_id='slice19-50fe6716df28451580c7beff6752df4c', allocation_id='57d25344-8aad-18b4-1c5b-86081869a7cc', exit_code=137, replacement_allocation_ids=())
.Cleanup scope job=slice19-50fe6716df28451580c7beff6752df4c volumes={'slice19-50fe6716df28451580c7beff6752df4c-workspace': 'a23a4ca0-d788-74ce-96cb-07eecbde98dc', 'slice19-50fe6716df28451580c7beff6752df4c-runtime': '9e16c00c-6073-3aa8-f89f-5d39a42eaffd'} paths={'slice19-50fe6716df28451580c7beff6752df4c-workspace': PosixPath('/tmp/pytest-of-karsten/pytest-491/test_running_worker_stop0/prepared/workspace'), 'slice19-50fe6716df28451580c7beff6752df4c-runtime': PosixPath('/tmp/pytest-of-karsten/pytest-491/test_running_worker_stop0/prepared/runtime')}
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Cleaned fixture job/volumes/directories: slice19-50fe6716df28451580c7beff6752df4c

2 passed in 24.33s
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Docker daemon=docker-desktop endpoint=unix:///var/run/docker.sock; host filesystem writable for UID:GID 1000:1000
Worker pytest exit status: 0; post-run readiness exit status: 0
Worker acceptance: 2 passed, 0 skipped; both test-owned resource cleanups verified.
Slice 19 worker acceptance passed; existing cluster remains ready. Slice 18 cold startup/teardown pending separately.

Evidence entry point exit status: 0
```

## Earlier diagnostic attempts and scoped recovery

An initial preflight exited 1 before building/submitting workers because it
incorrectly required the Docker daemon name to equal the client hostname.
Docker Desktop legitimately reports a different name. The final preflight
checks the local Unix socket, ready client host identity and host-path writes.
A second entry-point run exited 1 during volume setup when supplied generated
volume IDs were treated as existing-volume identities. Both cases cleaned their
temporary directories; no jobs were submitted. The final fixture retains the
original server-assigned-ID registration path and tracks planned unique names,
node and host paths before registration, recovering lost replies by exact name.

A diagnostic direct invocation then reported `2 passed, 2 errors`: worker
assertions passed, but cleanup tried to re-enter an already-closed HTTP 404
response after purging each job. The fix leaves HTTP error closing in one helper
and lets optional reads inspect the closed error's status. Before the final run,
remaining resources from that diagnostic were removed only after checking each
exact saved ID, name, node and host path, and confirming its job was gone:

```text
Validated and removed test volume: be5a52aa-f2d7-522d-7a65-8ce5840988ee name=slice19-1d99bc55326541f6a303529dbd5f9baa-workspace path=/tmp/pytest-of-karsten/pytest-489/test_concurrent_worker_start_r0/prepared/workspace
Validated and removed test volume: ff964eb1-f676-34c7-ad73-16c0899f5edf name=slice19-1d99bc55326541f6a303529dbd5f9baa-runtime path=/tmp/pytest-of-karsten/pytest-489/test_concurrent_worker_start_r0/prepared/runtime
Recovered scoped cleanup job=slice19-1d99bc55326541f6a303529dbd5f9baa already purged; directory removed: /tmp/pytest-of-karsten/pytest-489/test_concurrent_worker_start_r0/prepared
Validated and removed test volume: a40f6b68-e688-d577-35a0-2fd64357b726 name=slice19-be3cdebe85c049cbb0a3fe888d90606f-workspace path=/tmp/pytest-of-karsten/pytest-489/test_running_worker_stop0/prepared/workspace
Validated and removed test volume: 003defc6-a42f-8c59-4275-b8ac22877a82 name=slice19-be3cdebe85c049cbb0a3fe888d90606f-runtime path=/tmp/pytest-of-karsten/pytest-489/test_running_worker_stop0/prepared/runtime
Recovered scoped cleanup job=slice19-be3cdebe85c049cbb0a3fe888d90606f already purged; directory removed: /tmp/pytest-of-karsten/pytest-489/test_running_worker_stop0/prepared
Ready cluster=http://127.0.0.1:14646 client=25c34a9c-5807-8d2b-2759-9c30ab16e645 name=harness-nomad-0b269c4e35b3-client host=DESKTOP-AIDMBS5 task_uid_gid=1000:1000
Diagnostic-run test resources fully removed; no unrelated resources touched.
```

The successful final entry-point run used fresh identities and completed both
cleanups without errors. No test-owned active resource or prepared directory
remains from these runs. Existing workloads, cluster processes and cluster data
were never stopped, relinked or torn down.

## Preservation and handoff

Before implementation, all 30 existing evidence paths and SHA-256 hashes were
recorded in `/tmp/harness-slice19a-evidence-before.sha256`. The entry point above
also compared those bytes and `infra/nomad/cluster.sh` against the base revision.
The post-implementation comparison returned exit 0:

```text
docs/phase1/SLICE10_EVIDENCE.md: OK
docs/phase1/SLICE10_EVIDENCE.sh: OK
docs/phase1/SLICE6_EVIDENCE.md: OK
docs/phase1/SLICE6_EVIDENCE.sh: OK
docs/phase1/SLICE7_EVIDENCE.md: OK
docs/phase1/SLICE7_EVIDENCE.sh: OK
docs/phase1/SLICE8_EVIDENCE.md: OK
docs/phase1/SLICE8_EVIDENCE.sh: OK
docs/phase1/SLICE9_EVIDENCE.md: OK
docs/phase1/SLICE9_EVIDENCE.sh: OK
docs/phase2/PHASE2_DECOUPLING_EVIDENCE.md: OK
docs/phase2/PHASE2_DECOUPLING_EVIDENCE.sh: OK
docs/phase2/SLICE11_EVIDENCE.md: OK
docs/phase2/SLICE11_EVIDENCE.sh: OK
docs/phase2/SLICE12_EVIDENCE.md: OK
docs/phase2/SLICE12_EVIDENCE.sh: OK
docs/phase2/SLICE13_EVIDENCE.md: OK
docs/phase2/SLICE13_EVIDENCE.sh: OK
docs/phase2/SLICE14_EVIDENCE.md: OK
docs/phase2/SLICE14_EVIDENCE.sh: OK
docs/phase2/SLICE15_EVIDENCE.md: OK
docs/phase2/SLICE15_EVIDENCE.sh: OK
docs/phase3/SLICE16_EVIDENCE.md: OK
docs/phase3/SLICE16_EVIDENCE.sh: OK
docs/phase3/SLICE17_EVIDENCE.md: OK
docs/phase3/SLICE17_EVIDENCE.sh: OK
docs/phase3/SLICE18_EVIDENCE.md: OK
docs/phase3/SLICE18_EVIDENCE.sh: OK
docs/phase3/SLICE19_EVIDENCE.md: OK
docs/phase3/SLICE19_EVIDENCE.sh: OK
```

After the successful run, only non-evidence checklist/status text and the
[Slice 20 handoff](SLICE20.md) were updated. The production correction, tests,
fixture and new evidence entry point still match their captured candidate
hashes. No historical script/capture changed.

Slice 18 cold startup, relocated cluster lifecycle and destructive teardown
remain pending for a separate owner-selected downtime window. Worker acceptance
on this running cluster does not establish those outcomes and does not block
Slice 20. That next slice is durable attempt-to-cluster/job binding and
fresh-process inspection; Slice 19a adds no schema, persistent execution binding,
operator launch tool, provisioning layer or automatic retry.
