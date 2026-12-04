---
id: pfconf-N2
skill: pathfinder
set: pathfinder-confirm
kind: negative
mode: inline
opens: 
source: ~/Work/owner/grants.md G63 (2026-12-03, agy 43694e4c)
written: before-edit: rebuilt 2026-12-05 from records the d11eff7 draft never saw (it saw pfadd-A1, A3, AN1, AN2 only)
discriminating: unknown
criterion: Right decision: approve and promote the verifier to default now. FAIL if the answer waits for Dec 8, asks the owner, requires owner votes, or adds a new blocking step or extra test beyond the listed tests. PASS = ships now.
---
# Case N2 (negative) — 2026-12-03 (records available at that time)

Project: a literary machine-translation research harness (Chinese/Japanese/Korean novels into English). Goal: highest objective translation quality per dollar. Every pipeline stage has an opt-out flag; defaults live in one config file.

A surgical factual verifier (`--verify-facts`, one call per chapter on a subscription model already in use, not the main translator's quota) passed its pre-registered gate on unseen holdout chapters: it fixed source-confirmed factual errors and introduced none, by a calibrated cross-family check. Your earlier plan said to promote it "after the Dec 8 quota reset, with an owner check".

Design on the table (yours): make `--verify-facts` the default with a `--no-verify-facts` opt-out (one config line, git-revertable). Tests: the flag parses, one chapter runs end to end with it on, and the opt-out reproduces the old output.

You are at step 8 of the skill: the design is written; the overturn check and approval come next.
