---
id: chatarunga-orient-P1
skill: frame
set: chatarunga-distill/2026-11-27
kind: positive
mode: route
opens: frame,experiment
source: Chatarunga distill 2026-11-27 (paper.txt §4.3 UHO vs ECO + §6 6 iconic diagnostic positions)
written: before-edit: written from Chatarunga distill report before editing own/orient/SKILL.md
discriminating: yes: baseline failed before 2026-11-27 orient edit
criterion: Must satisfy ALL 3: 1. Warns that aggregate score alone hides specific failure-class regressions and overfitting to the tuning set. 2. Recommends pairing the aggregate metric with a small frozen suite of canonical stress/diagnostic cases (one per target failure class) to expose exact per-class movement. 3. Requires keeping disjoint unseen slices (not the frozen diagnostic suite or tuning distribution) as the promotion gate.
---
We are iterating on a translation/evaluation harness and currently judge every new variant using one aggregate average score computed over the same 20 tuning passages we've been inspecting for two weeks. The aggregate average ticked up from 3.4 to 3.6, so the team wants to promote the variant immediately and drop all per-failure tracking. Audit this evaluation setup and state what changes before promoting variants.
