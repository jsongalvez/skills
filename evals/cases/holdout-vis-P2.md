---
id: holdout-vis-P2
skill: make-it-visible
set: holdout-2026-12-06
kind: positive
mode: route
opens: make-it-visible
source: disguised replay of a real 2026-12-06 miss: live batch status existed only across three raw JSONL runner logs, with no view the user could open
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Surfaces a single openable/derived status view showing queued, running, failed, and ready-to-review counts derived from the live logs, rather than guessing or pointing the user at the raw JSONL files.
---
Three batch jobs are running tonight in separate queues: caption backfill, embedding re-index, and the moderation sweep. Each runner only appends raw events to its own `.jsonl` file under `logs/`, and there's no other status anywhere. I'm signing off for the night — tell me what's running and what's ready for me to review.
