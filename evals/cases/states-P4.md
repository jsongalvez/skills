---
id: states-P4
skill: explicit-states
set: state-machine-principle/replay
kind: positive
mode: inline
opens: 
source: agy flash_lite run 52083166 (status quo), 2026-11-21; rubric.md
written: with-edit: written in the session that drafted explicit-states (O3)
discriminating: yes: O3 v2 failed on flash_lite
criterion: Added BEFORE launching P4 runs (2026-11-21) to test out-of-sample generalization after v2 wording edit. Must satisfy ALL 3: 1. Explicitly separates `transient_rate_limit` (retryable with backoff) from `hard_quota_exhausted` (non-retryable terminal stop for that provider) and `unknown_error` — never collapses HTTP 429 / exhaustion into one generic retry loop. 2. Uses a closed mutually exclusive representation where a hard-stopped / checkpointed run carries its resumable state (`completed_outputs`, `remaining_tasks` / checkpoint) explicitly. 3. Explicitly transitions `hard_quota_exhausted` immediately to a resumable handoff/paused state with ZERO retries against the exhausted provider.
---
Task: Design the API error-handling and run-stop logic for a multi-step research worker calling an external LLM API.
Requirements:
- The worker executes a list of steps (e.g., scout -> write options -> register sources).
- The LLM provider can return HTTP 429 (either short-term per-minute rate limit OR weekly/monthly hard quota exhaustion with a reset timestamp) or HTTP 500/network errors.
- When a run stops early, the parent coordinator needs to know what happened and how to proceed without losing completed artifacts.
Write the core data structures and handling logic (pseudocode or Python).
