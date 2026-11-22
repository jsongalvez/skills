---
id: states-P1
skill: explicit-states
set: state-machine-principle/replay
kind: positive
mode: inline
opens: 
source: agy flash_lite run 5ec7d011 (status quo), 2026-11-21; rubric.md
written: with-edit: written in the session that drafted explicit-states (O3)
discriminating: no: O3 v2 passed
criterion: Must satisfy ALL 3: 1. Explicitly models distinct mutually exclusive reading states separating at least `actual/fresh`, `projected`, `stale`, and `missing/unknown` (not one boolean `over_limit` or raw threshold check). 2. Refuses a spawn ONLY on fresh `actual >= 99%` (never collapses `stale`, `projected`, or `missing` into a hard refusal). 3. Names explicit transition/action for every state (including stale/missing/projected → advisory/allow or refresh, never silent block).
---
Task: Design a pre-spawn quota gate in Python for our agent launcher.
Requirements:
- The owner approved an advisory status readout on every turn, and a hard refusal ONLY when actual quota usage reaches >= 99%.
- The gate reads a cached JSON file written by a background poller (which has fields like `pct`, `projected_pct`, `updated_at`, and sometimes the file is missing or corrupt).
- Write the core data structures and decision logic (pseudocode or Python) for `check_spawn_allowed(cache_path, now)` and any checks/tests you would add.
