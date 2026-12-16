# Measurement & Judge Qualification (`gauge`)

Open directly from `principles`, `verify`, `research`, or `experiment` whenever an eval, LLM judge, rubric, proxy, score, or detector is about to decide a real outcome or promotion — without needing the full experiment lifecycle.

## 1. Per-Class Sensitivity, Clean Controls, & Unseen Veto
- Reject aggregate agreement alone (96–98% overall accuracy can catch 0% of the motivating defect).
- Verify recall on **real recorded failures (by ID)** and specificity on **clean controls** (sampling adjacent clean cases so negative rules do not cause defect-driven over-correction; pair every ban/filter with a clean contrast guard).
- **Unseen miss veto:** an independently confirmed failure on unseen real data invalidates the relevant clean-coverage claim immediately; declare all remaining blind spots explicitly (none on the motivating class).

## 2. Reference Calibration, Reproducibility (Gauge R&R), & Escalation
- **Cross-family & order-swap:** never let one model family both generate and grade; swap A/B presentation order and report flips separately as instability (never recode flips as ties).
- **Reproducibility across operators/environments:** test stability across repeated runs, prompt/operator variations, and environment shifts.
- **Reference calibration:** before substituting a cheap proxy or classifier for a reference or human check, calibrate both on **identical frozen parts**, recording agreement rate, **FN vs FP error direction**, and an explicit **abstain / escalate band** (preserve abstain/escalate rather than forcing brittle binary guesses).

## 3. Separate Stress Suites From Disjoint Unseen Gates
- Keep canonical per-class stress suites separate from **disjoint unseen promotion slices**.
- Record exact instrument provenance beside every score: model/judge version, rubric/case hash, sample size, spend, and sourced pass mark (`frame` limit authority). Flag stale-gauge comparisons whenever the judge or model changes.

## 4. Bridge grader changes

Preserve original grades and pin both graders. Score the **same frozen outputs from every affected arm** with both, retaining both presentation orders and failed or absent rows. Report paired grade transitions, missing evidence by arm, order flips as instability, and changes to rank and winning margin. If the old grader or outputs cannot be recovered, mark the comparison unbridged. Changed criteria define new cases, not retroactive confirmation.

Done when: sensitivity, clean-control specificity, reference agreement + FN/FP + abstain band, reproducibility, provenance, and unseen-slice separation are logged.
