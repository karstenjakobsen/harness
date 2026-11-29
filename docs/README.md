# Documentation

Current guides:

- [Goals and operator sessions](operator.md)
- [Worker handoff and image builds](worker-handoff.md)
- [Local Nomad cluster](local-nomad.md)
- [HTTP API and activity](http-api.md)

The root [catalog](../CATALOG.md) lists supported interfaces, and
[terminology](../TERMINOLOGY.md) defines identities, authority and recorded state.

## Historical plans and evidence

`phase1/`, `phase2/` and completed slices in `phase3/` preserve design decisions,
checklists, evidence scripts and captured results. Historical scripts run against
their recorded revision, with that revision's prerequisites and paths. Their
commands and relative links may refer to code subsequently retired. Existing
evidence scripts and captures are preserved unchanged; they are not a current
acceptance suite or supported walkthrough.

[298a880](https://github.com/karstenjakobsen/harness/tree/298a880) is the last
reviewed revision containing the complete Phase 2 experiment runner, fixtures,
frozen rendering references and tests. Use that revision when investigating
those experiments. Current acceptance is described by the active slice and
supported Make targets.
