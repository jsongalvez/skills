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

Keep it short: a builder who never saw the run should be able to start the first slice and know when it is done.
