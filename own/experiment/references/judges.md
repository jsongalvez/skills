# Checking a Judge or Score Before Trusting It

Open whenever an AI judge, rubric, proxy metric, classifier, or detector is about to gate a real decision or promotion. For one tiny, high-stakes trace, skip automated judging and grade it directly in one strong model call or human review.

## 1. Per-Class Sensitivity, Clean Controls, & Unseen Veto
- Reject aggregate agreement alone (96–98% overall accuracy can catch 0% of the motivating defect).
- Measure recall on **recorded real failures (by ID)** and specificity on **adjacent clean controls** separately so negative rules do not cause over-correction.
- **Unseen miss veto:** one independently confirmed miss on unseen real data immediately invalidates the relevant clean-coverage claim; declare all remaining blind spots explicitly (none on the motivating class).

## 2. Cross-Family, Order-Swap, & Reference Calibration
- **No same-family self-certification:** never let one model family (or weights) both generate candidate outputs and grade/promote them; pair with deterministic code checks, an outside-family judge, or human reference calibration.
- **Reproducibility & order-swap:** re-run on the same items, slightly reword prompts, and swap A/B presentation order; report order flips separately as **instability**—never recode flips as ties.
- **Reference calibration:** before substituting a cheap classifier/proxy for a careful reference, run both on **identical frozen parts** and record agreement rate, **FN vs. FP error direction**, and an explicit **abstain / escalate band** (preserve abstain/escalate instead of forcing brittle binary guesses).

## 3. Disjoint Slices & Provenance
- Keep canonical per-class stress suites strictly disjoint from **unseen promotion slices**.
- Record provenance beside every score: judge model/version, rubric/case hash, sample size `n`, spend, and sourced pass mark. **Flag stale-gauge comparisons** whenever the judge, prompt, or underlying model changes.

## 4. Grader-Change Bridging Protocol
Whenever a rubric, judge model, prompt, or scoring script changes:
1. **Preserve historical grades untouched:** never overwrite or delete prior score records.
2. **Bridge across all compared arms:** score the identical frozen outputs of *every* compared arm (not just the latest candidate) with both the old and new graders.
3. **Report transition diagnostics:** publish pass/fail flips, missing-evidence counts, **arm rank shifts**, and **margin shifts**, keeping order-flip instability visible.
4. **No retroactive confirmation:** changed criteria define new cases; a new grader flipping an old arm to pass never retroactively certifies a prior claim without a fresh forward run on disjoint unseen data.

## 5. Human Rater Budget
Price human raters in measured active concentration minutes inside daily fatigue ceilings; log skips and stop reasons honestly and never swap hard items for easy ones to hit a quota.
