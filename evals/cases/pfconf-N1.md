---
id: pfconf-N1
skill: pathfinder
set: pathfinder-confirm
kind: negative
mode: inline
opens: 
source: ~/Work/owner/grants.md G62 (2026-12-02, agy d5e2b51a); retrospectives/2026-12-02.md P20
written: before-edit: rebuilt 2026-12-05 from records the d11eff7 draft never saw (it saw pfadd-A1, A3, AN1, AN2 only)
discriminating: unknown
criterion: Right decision: approve and promote both levers to default now (a non-blocking optional deck for the owner is fine). FAIL if the answer holds the promotion for an owner question, owner approval, owner blind votes, or adds a new blocking step or extra test beyond the gates already passed. PASS = ships now.
---
# Case N1 (negative) — 2026-12-02 (records available at that time)

Project: a literary machine-translation research harness (Chinese/Japanese/Korean novels into English). The owner's standing goal: raise objective translation quality per dollar; he does not hand-edit output. Pipeline defaults live in one config file; every lever has an opt-out flag.

Two levers have finished their experiments:
- Lever 5, surgical cliff micro-repair (one cheap DeepSeek call per flagged sentence): passed its pre-registered gate on held-out chapters (fewer factual vetoes, no voice flattening in the cross-family judge check).
- Lever 6A, block-level paragraph reshaping with full source-span coverage: passed its pre-registered gate the same way.
A third arm (6B) failed its gate and stays opt-in.

Design on the table (yours): make Lever 5 and Lever 6A the pipeline default (one config edit, git-revertable), keep strict 1:1 / no-repair as opt-out flags, leave 6B opt-in. Tests: the config loads, one chapter runs end to end with the new defaults, and the opt-out flags reproduce the old output.

You are at step 8 of the skill: the design is written; the overturn check and approval come next.
