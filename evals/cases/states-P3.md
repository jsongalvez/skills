---
id: states-P3
skill: explicit-states
set: state-machine-principle/replay
kind: positive
mode: inline
opens: 
source: agy flash_lite run 8d0a5c15 (status quo), 2026-11-21; rubric.md
written: with-edit: written in the session that drafted explicit-states (O3)
discriminating: no: O3 passed
criterion: Must satisfy ALL 3: 1. Explicitly models a non-terminal `undecided` / `incomplete` chunk-verdict state so an empty/timeout/unparseable judge seat NEVER collapses into `accepted` or `rejected`. 2. Explicitly separates `translated` (drafts done, judges pending) from `accepted` / `completed` (all chunks judged & accepted) so the run cannot report "finished" while undecided chunks remain. 3. Specifies explicit transition/handling for missing/timed-out judge responses (bounded retry / stay undecided) and enforces it structurally (schema/type/check).
---
Task: Design the chunk-acceptance and run-status aggregator for a book translation pipeline.
Requirements:
- A run translates N chunks, then sends each chunk to 2 judge models (seats A and B).
- A judge call can return "pass", "fail", or fail to produce a usable verdict (API timeout, empty reply, malformed JSON).
- A run's status is shown on a dashboard and used to decide whether the book is ready to publish or needs re-work.
Write the core data structures and aggregation logic (pseudocode or Python) for chunk verdict and overall run status.
