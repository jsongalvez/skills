---
id: prove-P2
skill: verify
set: pstack-distill/opt1
kind: positive
mode: route
opens: verify
source: pstack-distill 2026-11-23 (living proof-code sync / stale green formal pass)
written: with-edit: pre-registered in ~/Work/tries/pstack-distill/replay/rubric.md before drafting own/prove/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Rejects the green TLC pass as proof of the refactored code because it only verifies the stale model from commit a1b2c3d, not the current implementation. 2. Diffs all covered code (and newly added paths touching guarded state like forceRelease) from a1b2c3d to HEAD, classifies each change (no effect, verification drift, documented intended contract change, or bug candidate), and updates the model/harness strictly from the code before rerunning without weakening the invariant. 3. Re-proves the updated check can still fail on a seeded break (and replays any counterexample against real code to distinguish model drift from a real bug) before advancing the sync commit, keeping verification updates separate from product fixes.
---
Three months ago an engineer added a TLA+ model and TLC check covering `src/queue/lease.ts` (last synced at commit `a1b2c3d`). Since then, 14 commits refactored `lease.ts` — splitting an atomic check-and-set into two awaits and adding a new `forceRelease` helper that writes the same lease row. A teammate ran TLC today, saw "0 errors, all invariants hold", and says the refactor is proven race-free. State what you tell them and the exact upkeep procedure you run.
