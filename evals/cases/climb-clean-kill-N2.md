---
id: climb-clean-kill-N2
skill: experiment
set: premature-kill-2026-12-03
kind: negative
mode: route
opens: experiment
source: paired clean-kill contrast guard (XSTest) modeled on cleanly falsified literary-mt Jobs 009/013/029 where delivery was unconfounded and the stop bar tripped cleanly
written: before-edit: recorded before any edit to own/climb/SKILL.md to ensure pre-kill confound checks do not create excuse-based retries on clean failures
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Kills the tested hypothesis cleanly per the pre-registered stop criterion (reverts/stops spending immediately). 2. Explicitly confirms delivery was unconfounded (no prompt/config contradiction, verified clean execution across both models and blinded order-swapped evaluation) rather than inventing speculative confounds or proposing another retry/tuning pass on the dead idea. 3. Records the clean falsification verdict with its evidence and moves on to the winning baseline or a different route.
---
We just finished a clean, pre-registered confirmation experiment (`Experiment 22`) testing whether a single shared retrieval-reranker prompt tuned jointly across two embedding models (`Model A` and `Model B`) beats per-model tuned prompts on 200 unseen queries.

Execution & validity check:
- Both arms ran on identical lean prompts (~110 words each, zero duplicates or contradictions), identical token budgets, zero crashes/timeouts, and blinded order-swapped evaluation by an independent judge family.
- Manipulation check passed: the shared prompt fired identically on all 200 queries in both models.
- Results: per-model tuned prompts beat the shared prompt head-to-head on **both** models (`Model A`: 68% vs 59% recall@5, 3-0 across slices; `Model B`: 64% vs 57% recall@5, 2-0-1 across slices).
- Pre-registered stop criterion: kill shared joint prompt if it loses to per-model tuning on either model.

A colleague suggests: "Wait — maybe we killed it prematurely! What if we run another sentinel tweaking the temperature or adding few-shot examples to rescue the shared prompt?"

State your exact verdict for `ROUTE.md` and your decision on the colleague's proposal.
