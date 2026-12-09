# Build handoff template

Open on demand at Phase 4. Write it as `## Handoff` in `pathfinder.md` or as a sibling `design.md`; `scripts/check_pathfind.py --phase 4` checks the four starred lines. An empty `design.md` fails.

```markdown
## Handoff
Decision:* <chosen option, one line, and why it beat the status quo>
Constraints:* <each critical constraint + its evidence (URL, receipt, measured number) or `untested`/`unknown`>
  - <constraint> (measured, receipts/load.json)
  - <constraint> untested: <cheapest check that would settle it>
Safeguards: <guards/kill signs carried into the build; how a bad build is noticed and reverted>
Rejected alternatives: <option -> the evidence that killed it>
Owner decisions: <open decisions with one recommended pick, or "none">
First build slice:* <smallest slice that runs end to end on the real path>
Acceptance check:* <`command` or behaviour checked on the running system, not a unit test alone>
Next slices: <slice -> its own live acceptance check>
```

## On-Demand Design Pointers
- Standing repo policy: check any existing approved [charter](../../charter/SKILL.md) before proposing direction changes.
- Workflow/pipeline review: [workflow-audit.md](../../distill/references/workflow-audit.md).
- Rival route choice: [route-choice.md](../../experiment/references/route-choice.md).
- Machine-sensed guard selection: [enforcement-layer.md](../../diagnose/references/enforcement-layer.md).
- Implementation & test scoping: [minimum-work](../../minimum-work/SKILL.md).

## Contested Directions & Post-Build Check Reconciliation
- **Rival findings record:** when substantial rival directions were evaluated, leave a concise source-linked findings record (URLs, local receipts, exact kill reason per rival) alongside the handoff so later builders do not re-litigate dead routes.
- **Promised vs executed checks (`execute-safely` build review):** when actual build decisions diverge from the approved handoff, compare promised acceptance checks against executed check logs directly from real run artifacts and record **what changed and why** before closeout.

Keep it short: a builder who never saw the run should be able to start the first slice and know when it is done.
