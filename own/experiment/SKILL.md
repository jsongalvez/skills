---
name: experiment
description: Use for empirical programmes, ML/eval design, judge calibration, hillclimbing, or stop/promote calls. Enforces Step-0 gates, Gauge R&R, independent n, exposure ledgers, raw OOF saving, and closed verdicts (stop_spend | change_default | rule_out).
---

# Experiment

**Skip when:** deterministic code proofs, speed/memory benchmarks (`optimize`), or concrete bugs (`diagnose`). Back ledgers with `skills-maintain experiment-check`. For ML/eval sourcing, splits, build variance, treatment delivery, `n`-vs-`reps`, full-cost accounting, and epistasis ledgers, open [ml-hygiene.md](references/ml-hygiene.md).

## 1. Anchor Programme, Step-0 Gate, & Climb ([route-choice.md](references/route-choice.md))
- **Pre-declare before running:** state the falsifiable claim, **practical improvement bar**, **allowed harm** (non-regression floor), and **named controls** (baseline + decoys).
- **Step-0 runnable-eval gate (mandatory before tuning/hillclimbing):** prove the evaluation pipeline runs end-to-end on a tiny clean slice, pin an explicit **mutable vs off-limits boundary** (what candidates may edit vs frozen data/grader/acceptance code), and derive a **budget/stop rule from measured per-run cost**. **`no changes recommended` is a first-class valid outcome** when no variant clears the practical bar inside budget.
- **Climb ([route-choice.md](references/route-choice.md))** before heavy spend or on in-flight triggers (component metric rises while goal stays flat, shrinking gains, shifted bottleneck, untried published rival, missing stop rule): write `ROUTE.md` with end goal, >=2 rival routes (`research`), binding constraint, and frozen stop criteria with check dates.

Done when: claim, practical bar, allowed harm, named controls, Step-0 runnable gate, mutable/off-limits fence, measured-cost stop rule, and `ROUTE.md` (when climbing) are logged.

## 2. Qualify the Gauge (Gauge R&R; [gauge.md](references/gauge.md))
Reject aggregate agreement alone (96–98% can catch 0% of the motivating defect). Before any score gates changes:
- **Sensitivity & specificity:** prove recall on recorded failures (by ID) and specificity on clean contrast guards (`XSTest` / Bypass A/B); declare blind spots (none on the motivating class).
- **Cross-family & order-swap control:** never let one model family both generate and grade. Swap A/B order and report flips separately as instability — never recode flips as ties.
- **Reference calibration, bridging, & disjoint holdouts:** calibrate cheap classifiers against a reference on identical frozen parts (agreement + FN/FP direction + explicit abstain/escalation band) before gating runs; reserve frontier judges for ambiguous cross-event judgment (on tiny one-off high-stakes traces, grade directly in one strong model call). On any grader or rubric change, run [gauge.md](references/gauge.md) §4's bridging protocol — never overwrite old scores or treat changed criteria as retroactive confirmation. Separate stress suites from **disjoint unseen promotion slices** and log gauge provenance (model, hash, `n`, spend).

Done when: sensitivity, specificity, cross-family + swap stability, reference calibration (or bridge), and disjoint unseen slices are logged.

## 3. Valid Comparisons, Delivery Accounting, & Raw Retention ([ml-hygiene.md](references/ml-hygiene.md))
- **Independent units (`n` vs `reps`):** count `n` strictly in independent units (documents, tasks, draws), never nested clauses, execution retries, or repeated judge calls; ban $1/\sqrt{n \times \text{reps}}$ effective-sample inflation.
- **Causal isolation, delivery accounting, & multi-arm design:** vary one factor per test; tag multi-lever runs `isolates: package` (never credit/kill one lever inside a package). Track treatment delivery (`attempted`, `delivered`, `wrong_arm`, `unknown`) keeping **all assigned runs in the denominator**. Measure pre-scoring build/index variance on unchanged builds; block/interleave arms by item (for >=3 arms or order risks, open [multi-arm-design.md](references/multi-arm-design.md)).
- **Exposure ledger ("unseen to whom"):** log exposed item IDs across tuning/selection — spend/tokens alone are not exposure; retire exposed items from unseen confirmation immediately.
- **Raw per-item OOF saving, substrate pinning, & leakage pause:** persist raw per-item outputs and commit-linked run receipts (code SHA, runtime/scorer/dataset hash, logs, full denominator-fixed cost) so ensembling and re-scoring run offline at `$0`. **Substrate drift invalidation:** when a runtime/measurement dependency changes, halt pooling, quarantine **only** receipts dependent on that substrate since the last passing scaling sentinel, and rerun a size ladder on the pinned build — ignore unrelated docs/UI changes when the pinned hash holds. **Auto-pause immediately** on suspicious score jumps to audit leakage or broken scorers.
- **Human rater budget:** price raters in measured active minutes inside daily fatigue ceilings; log skips/stop reasons honestly and keep diagnostic reads disjoint from confirmatory panels.

Done when: independent `n`, isolation + delivery accounting, exposure ledger, raw per-item storage, matched cost regime, and rater budget are set.

## 4. Pre-Kill Validity & Closed Verdicts
When a stop bar trips, **halt spending immediately**, then audit raw artifacts (diffs, delivery failures, saturation, build noise, gauge health) before ruling out the idea. Record negative runs and multi-lever interactions in the epistasis ledger (`ml-hygiene.md`) and close every arm into one **closed verdict** (`explicit-states`):
1. **`stop_spend`** (fast, frictionless — no exclusion, no default change): tag **`invalid-confounded`** (<=1 single-factor de-aliasing sentinel or park untested), **`vehicle-ceiling`** (retire only that vehicle; log `vehicle-ceiling` + `model` + `repro` + `reopen-if` for `skill_memory.py` `RETEST CEILING` on model upgrades; pivot to rival vehicle), or clean underpowered `n=1` halt (`unresolved`; licenses neither promotion nor exclusion).
2. **`change_default`**: pre-registered plan met on replicated uncontaminated holdouts with qualified cross-family gauge, all frozen harm gates obeyed (no post-hoc pooling; tag deviations `exploratory`), and full recurring cost accounted for. Receipt refs: `holdout`, `gauge`, `harm_gates`, `n >= 2`.
3. **`rule_out`** (**`hypothesis-falsified`**): clean unconfounded delivery **and** pre-planned evidentiary adequacy (`n >= 2` independent units, repeatability estimate, sourced worthwhile-effect bound, precision below bound). Scope strictly to the isolated factor. Receipt refs: `repeatability`, `effect_bound`, `precision`, `delivery_valid`.

Historical or deviating runs stay `verdict: exploratory`; never upgrade them to `change_default`/`rule_out`.

Done when: delivery validity is audited and closed verdict, scope, and `reopen-if` are logged.

## 5. Normal-Ops Validity Audits
Periodically sample ordinary closed experiments — **wins and promotions as well as failures** — for independent audit against pseudoreplication, confounding, leakage, outcome switching, and unanchored bars.

Done when: periodic audits cover wins and kills and turn found flaws into checks.
