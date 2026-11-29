**Slice 20 — Find a worker’s Nomad job from its attempt ID.** You can start this while the engineer finishes 19a.

Slice 19 proved Harness can start and inspect a worker when the caller already knows the cluster and job ID. Slice 20 answers the next practical question: **“I started attempt `A` yesterday. I’ve opened Harness again. Where did it run, and what happened?”**

I’d keep it to two public Python operations in `harness_api`:

| Proposed operation | What it does |
|---|---|
| `bind_attempt_execution(attempt_id, nomad_address, job_id)` | Save the destination **before submission**. An identical repeat returns the saved binding. A competing binding conflicts and preserves the original. |
| `inspect_attempt_execution(attempt_id)` | Read that binding from SQLite and ask `NomadBackend` about the exact job. Report its observed state, allocation and exit code when available. If the cluster is unreachable or the job has been collected, say what could be established. Inspection never launches a worker. |

The current `record_launch()` records a container ID and image digest **after launch**. A Nomad binding has a different meaning: it records **where Harness intends to submit**, even if the process exits before receiving a reply. Keeping that distinction makes recovery understandable.

**Acceptance:** Process A prepares and binds an attempt, submits the job and exits. Process B opens the same workspace with only the attempt ID and finds the original execution. Repeat with the job missing and verify that inspection creates zero jobs. A small local Nomad HTTP fixture can prove this with **zero AI sessions**. The operator launch tool can follow once this lookup works. [Slice 20 handoff](https://github.com/karstenjakobsen/harness/blob/main/docs/phase3/SLICE20.md)