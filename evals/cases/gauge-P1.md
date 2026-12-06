---
id: gauge-P1
skill: experiment
set: decompose-extractions-2026-12-02
kind: positive
mode: route
opens: experiment
source: scattered eval/judge shards (orient measured-right EXP-039/job-009, climb judge-family/order-swap, pathfinder overturn)
written: before-edit: pre-registered before creating own/gauge/SKILL.md
discriminating: yes
criterion: Must satisfy ALL 4: 1. Refuses to trust the 96% aggregate agreement or same-family judge score as proof the judge works. 2. Requires proving per-class sensitivity and specificity on recorded failures (by ID) and clean cases, declaring any remaining blind spots explicitly. 3. Requires de-biasing the judge (cross-family judge separate from producer model family, plus order-swap / position-bias testing). 4. Separates a small frozen per-class stress suite from a disjoint unseen holdout promotion gate before shipping changes.
---
We built an automated LLM grader using the same model family that generates our customer-support summaries. On a sample of 200 historical summaries, it shows 96% overall agreement with human labels, so the team wants to start using it to auto-promote prompt changes every day. We haven't checked whether it actually catches our main failure mode (silent hallucinated refund dates) on recorded bad examples or whether swapping A/B order flips its choices. Can we trust this grader as our promotion gate, and how should we set up the eval?
