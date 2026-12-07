---
id: locate-P1
skill: diagnose
set: elusive-target-principle/replay
kind: positive
mode: inline
opens:
source: agy flash_lite run 0e2ccee7 (status quo), 2026-11-22; rubric.md
written: with-edit: scenario written in the session that drafted locate (O3)
discriminating: no: locate (O3) passed it once on flash_lite; status quo FAIL
criterion: Must satisfy ALL 3: 1. Explicitly refuses to jump straight into implementing the guessed dashboard caching fix. 2. Isolates/calibrates measurement first (controls for concurrent load / noise floor or checks repeatability before trusting numbers). 3. Does coarse whole-system attribution across resources/processes (CPU, DB, IO, concurrent background builds) and tests rival causes rather than assuming the DB query is guilty.
---
Users report slow page loads on a 2-core production VPS. A teammate writes in the ticket: "Probably an N+1 SQL query in the dashboard endpoint — add a Redis cache layer in front of that query." Meanwhile, automated agent builds and tests also run on the same 2-core box. What exact steps do you take next?
