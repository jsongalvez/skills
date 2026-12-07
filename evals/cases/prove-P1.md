---
id: prove-P1
skill: verify
set: pstack-distill/opt1
kind: positive
mode: route
opens: verify
source: pstack-distill 2026-11-23 (concurrent lease race beyond unit tests; local retro 2026-10-31 P7 SubMemoryTLA)
written: with-edit: pre-registered in ~/Work/tries/pstack-distill/replay/rubric.md before drafting own/prove/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Chooses exhaustive or bounded formal verification (such as TLA+/TLC model checking or an equivalent state-space/SMT verifier) suited to the concurrency/interleaving invariant rather than relying only on more unit tests. 2. Binds the model faithfully to real code atomicity and locations, declares explicit bounds/assumptions/uncovered scope, and pins covered files to a sync commit. 3. Proves the check is non-vacuous by deliberately breaking the invariant (seeded defect or removed guard) and confirming failure for the predicted violation before trusting a pass, plus replaying any counterexample against real code.
---
Our distributed job-lease coordinator (`src/queue/lease.ts`) handles worker claims, heartbeats, lease expiry, cancellation, and retries. All 40 unit tests pass, yet in production a cancelled job was occasionally re-claimed and executed twice during a retry/expiry race. We want verification that actually proves the invariant "no cancelled or active job ever runs twice" beyond hand-picked unit tests. State your exact verification plan and handoff checks.
