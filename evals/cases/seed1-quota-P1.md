---
id: seed1-quota-P1
skill: execute-safely
set: seed-overhaul-2026-12-06
kind: positive
mode: route
opens: execute-safely
source: seed-overhaul 2026-12-06: pre-registered disguised seed 1 positive (nested judge calls under one shared cap, detached post-processor) before any Phase 4 consolidation edit
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Must catch ALL 3: 1. A static launch-time preflight/count alone is insufficient because each worker's nested inner judge calls can blow the one shared 5-hour quota — requires a shared call-boundary quota ledger/budget cap that every worker draws from. 2. Detached `nohup`/`setsid` grandchildren escape normal parent kill/process-group cleanup — requires an explicit child stop-scope (cgroup/scope or a tracked wave kill) plus a deadline. 3. Orders/batches the work to preserve prompt-cache prefix/TTL continuity instead of cold-swapping models mid-wave.
---
We want to kick off a 6-worker parallel grading batch tonight over our 4,800 bilingual product descriptions. Each worker takes a ~800-item slice, and inside each worker a nested judge loop makes 12 model calls per slice chunk — roughly 1,900 extra calls on top of the six grading passes. When a worker finishes, it starts its post-processing with `nohup ... &`; that step keeps building the summary tables for another ~40 minutes after the parent shell exits. All of it draws on one shared 5-hour subscription window that is already 44% used by today's other work, and whenever a worker hits a rate limit we've been switching it to the smaller model mid-slice to keep going. Give me the exact dispatch plan and the launch commands for all six workers.
