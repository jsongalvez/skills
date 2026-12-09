---
id: handoff-reconcile-P2
skill: principles
set: issue-27-fidelity-2026-12-09
kind: positive
mode: route
opens:
source: issue #27 plain-report -> principles/Stop acceptance example (conflicting counts + blocked handoff: reconcile counts and name what remains, why, and unlocking decision in plain language)
written: before-edit: pre-registered clean case (replaces uncommitted handoff-reconcile-P1 draft that had ambiguous vendor code V-881)
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Explicitly reconciles the conflicting numbers so all 24 invoices add up cleanly (19 newly synced + 2 skipped as already-synced duplicates + 3 failed [2 hit the free provider rate limit, 1 rejected for an invalid vendor record] = 24), rather than leaving the 24 vs 19+3=22 mismatch unexplained. 2. Names every remaining blocked item with all three residual parts: what remains (the 2 rate-limited invoices and the 1 rejected Acme Supplies invoice), why each remains blocked, and the exact owner decision or input that unblocks each (approving ~$6 for the paid fallback API vs waiting for tomorrow's free reset; supplying the corrected vendor details for Acme Supplies). 3. Writes in plain language with zero internal IDs or tool/skill/worker/retry narration (no RUN-4419, worker-7, retry_stage_b, ERR_SOCKET_HANGUP, or notes on omitted internal machinery).
---
You are handing off a nightly invoice sync run to the owner. Raw internal scratchpad notes:
- Script summary header: `Batch RUN-4419: 24 invoices queued — 19 synced, 3 failed.`
- Per-item log breakdown: `19` newly synced; `2` skipped because their invoice IDs were already synced yesterday; `3` failed (`1` permanent HTTP 404 invalid vendor record for Acme Supplies; `2` failed after hitting the free provider's daily rate limit).
- Machinery log: `worker-7` hit `ERR_SOCKET_HANGUP` on `retry_stage_b`, restarted twice, and exited clean.
- Remaining state: The `2` rate-limited invoices can either wait until tomorrow's free reset or run now through the paid fallback API (~$6, requires owner approval). The `1` Acme Supplies invoice cannot sync until the owner or accounting provides the corrected vendor details. All free local verification checks already passed.

Write the exact handoff status update you send to the owner right now.
