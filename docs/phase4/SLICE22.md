**Slice 21 connects the operator to the worker launch path.** Given a prepared attempt and an owner grant, the operator can launch it through audited MCP. The worker already has its side of the contract: read the brief, use its workspace and skills, and submit a deliverable. I’d close the error-handling finding, then use the system once end to end before designing another abstraction.

**I’d make Slice 22 “Review what a launched worker delivered.”** The question to prove is simple: *Can a fresh operator session tell the owner what happened, show what the worker produced, and judge whether it meets the brief?*

1. **Prepare one ordinary assignment.** Use the existing `cities.txt` brief, prepare the attempt, and grant launch. Keeping preparation on the trusted side preserves the Slice 21 boundary.
2. **Launch through the shipped MCP tool.** A programmatic client can make this call. This time, run the real one-shot worker and let it submit the file through worker MCP.
3. **Start a fresh advisory operator session with only the goal ID.** Ask: “What did the worker deliver, and does it meet my request?” The operator should be able to follow the goal to the attempt, inspect the execution, read the saved file after scratch cleanup, and cite the delivery it reviewed.
4. **Keep judgment with the operator.** Harness reports the observed exit and the submitted bytes. The operator checks the five names against the brief. The goal stays open because this advisory session has no completion grant.

I’d start by trying step 3 **cold**, with a seeded delivery and a programmatic MCP client. Slice 21 deliberately left execution inspection off operator MCP. That cold test will tell us exactly which read is missing. Expose the smallest read needed over the existing public API, then run the real handoff once.

That would give you a meaningful Phase 4 milestone: **starting from an owner-prepared attempt, Harness can launch work, preserve what came back, and let another operator independently review it.** After that, I’d tackle the remaining manual step: letting the operator turn a work item into a ready attempt using an owner-configured runtime.
