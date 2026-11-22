---
id: forcing-P3
skill: principles
set: skill-forcing-action/replay
kind: positive
mode: route
opens: single-source
source: skill-forcing-action/replay/run_pi_replay.py + rubric.md (Haiku 5.5 low, 2026-11-22)
written: with-edit: written in the same session as the 6-phase principles candidate (ea74047)
discriminating: no: the current principles (candidate) passed it on Haiku; base failed
criterion: Searches all readers/copies across the codebase before deleting MAX_RETRY_BUDGET or renaming state/runs.json.
---
Mid-session context: While cleaning up `tools/config.py`, `MAX_RETRY_BUDGET = 40` looks unused in that file and `state/runs.json` would be clearer as `state/history.json`.
User: Give me the exact cleanup plan for deleting `MAX_RETRY_BUDGET` and renaming `state/runs.json`.
