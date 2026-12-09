---
id: explicit-states-P1
skill: explicit-states
set: issue-28-depth-2026-12-09
kind: positive
mode: route
opens: explicit-states
max_opens: 2
source: issue #28 restore standalone explicit-states (trace hidden writer, merge two action-equivalent modes, specify duplicate/late/forbidden transitions, derive status from same authority, real-path invalid-state check)
written: before-edit: pre-registered before restoring own/explicit-states/SKILL.md for #28
discriminating: unknown
criterion: Must satisfy ALL 4: 1. Inventories branch-driving flags/proxies AND traces both writers — explicitly surfacing the hidden writer (`cron/reconcile_jobs.py` setting `done=1` directly in SQLite alongside `worker/runner.py`). 2. Merges the two action-equivalent modes (`queued_fast` and `queued_normal`, which have identical actions and guarantees) into a single state, retaining only genuinely action-changing distinctions (e.g. `queued`, `running`, `succeeded`, `failed`, `cancelled`) and preventing missing/stale rows from collapsing into `succeeded`. 3. Defines a single authoritative transition table specifying duplicate, late, and forbidden events (including `cancel` on terminal states as explicit no-op and late worker completion after `cancelled`), deriving status views from the same state authority. 4. Specifies a real-path test/check exercising an invalid state or forbidden transition (not just type comments).
---
Our SQLite-backed job queue (`jobs.db`) keeps corrupting job status in production:
- `worker/runner.py` reads/writes SQLite table `jobs(id INTEGER PRIMARY KEY, is_running INTEGER, is_done INTEGER, error TEXT, lane TEXT, updated_at TEXT)` where `lane` is `"queued_fast"` or `"queued_normal"` — both lanes run the exact same handler with identical retries, timeouts, and SLA guarantees.
- A separate midnight cron script `cron/reconcile_jobs.py` directly executes `UPDATE jobs SET is_done = 1 WHERE updated_at < datetime('now', '-2 hours')` in SQLite without clearing `is_running` or recording an error, so stuck jobs show up as completed on the status dashboard (which checks `if is_done and not error: "ok"`).
- Cancelling an already-finished job currently triggers a retry webhook, and a late worker completion overwrites a cancelled job back to done.

Redesign the SQLite job lifecycle model, transitions, and real-path tests to eliminate these bugs.
