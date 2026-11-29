**Phase 4 as giving the operator an audited MCP interface to delegate work, launch a one-shot worker, and inspect what it delivered.** Phase 3 gives a trusted Python caller the execution interface. Slice 20 adds the durable link from an attempt ID to its Nomad job.

The first Phase 4 slice can be small: **launch one already-prepared attempt through MCP**. The operator supplies the attempt ID. Harness checks the grant, records the call, and uses the existing Python interface to launch the worker. A later session can use that same attempt ID to find out what happened.

From there, add delegation and review. **The operator decides** what work to request, whether the artifact meets the goal, and whether another attempt is worthwhile. **Harness enforces authority and preserves the evidence.** Nomad stays behind the Python interface, so the operator never needs to construct a job spec.
