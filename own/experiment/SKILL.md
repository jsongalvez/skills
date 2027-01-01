---
name: experiment
description: Use for empirical ML, prompt, agent, or eval programmes, judge calibration, holdout exposure ledgers, hillclimbing, score rising while goal stays flat, or stop/promote/rule-out calls. Enforces Step-0 runnable gates, qualified cross-family gauges, independent n (banning 1/sqrt(n*reps) inflation), raw per-item saving, and closed verdicts (stop_spend, change_default, rule_out, or exploratory).
---

# Experiment

Learn something true about a model, prompt, agent, or dataset, and stop spending the moment you have learned it.

**Skip when:** deterministic code correctness ([verify](../verify/SKILL.md)), speed/memory benchmarks ([optimize](../optimize/SKILL.md)), or concrete bugs ([diagnose](../diagnose/SKILL.md)). For data sourcing, family-grouped splits, build variance, treatment delivery, full-cost accounting, multi-arm incomplete-block design, and interaction ledgers, open [references/fair-tests.md](references/fair-tests.md).

## 1. Anchor Programme, Step-0 Gate, & Route Check

- **Pre-declare before main spend:** write the falsifiable claim, **smallest practically worthwhile improvement**, **allowed harm** (non-regression floor), and **named controls** (baseline + decoys). When comparing or selecting candidates or revisions, lock the primary candidates before external judging or holdout scoring. Never swap in a new headline winner after seeing scores.
- **Step-0 runnable-eval gate (before tuning/hillclimbing):** run the full evaluation end-to-end on a tiny clean slice to verify it works and measure per-run cost; derive the budget and stop rule from that measured cost. Pin the **mutable vs. off-limits fence** (editable surface vs. frozen test data, grader, and pass/fail acceptance code). Declare **`no changes recommended`** as a first-class valid outcome up front.
- **Route check ([references/route-choice.md](references/route-choice.md)):** before heavy spend—or whenever a component metric rises while the end goal stays flat, gains shrink into noise, the bottleneck shifts, an untried published rival exists, or no stop rule is written—write `ROUTE.md` with end goal, >=2 mechanism-distinct rival routes ([research](../research/SKILL.md)), binding constraint, and frozen stop criteria with check dates.

## 2. Qualify the Gauge Before Trusting Scores

Before a judge, rubric, classifier, or proxy can gate a decision, clear [judge qualification](references/judges.md): per-class sensitivity, adjacent clean controls, cross-family order swaps, and disjoint unseen slices.

## 3. Fair Comparisons, Exposure Ledger, & Raw Retention

- **Fair comparison:** apply [matched-regime delivery accounting](references/fair-tests.md), keeping independent `n` separate from repeats, every assigned run in the denominator, and a package verdict separate from factorial attribution.
- **Exposure ledger ("unseen to whom"):** log exposed item IDs across tuning and selection (spend/tokens alone do not track exposure); retire exposed items from unseen confirmation immediately.
- **Raw per-item saving, substrate pinning, & leakage pause:** persist raw per-item outputs with commit-linked receipts (code SHA, runtime/scorer/dataset hash, logs, denominator-fixed full cost) for $0 offline re-scoring. When the runtime, scorer or any measurement dependency changes, apply the [substrate drift rule](references/fair-tests.md#4-negative-result--interaction-epistasis-ledgers--substrate-drift). **Auto-pause** on suspicious score jumps to audit leakage or broken scorers.
- **Human panels:** apply the [rater budget](references/judges.md#5-human-rater-budget) and keep [diagnostic reads separate from confirmation](references/fair-tests.md#3-multi-arm--incomplete-block-design-3-arms).

## 4. Pre-Kill Audit & Closed Verdicts

When a stop rule trips, **halt spending immediately**, then inspect raw artifacts (diffs, delivery states, saturation, build noise, gauge health) before blaming the idea. Record negative runs and multi-lever interactions with commit/config hashes, noise floor, cost, and a falsifiable `reopen-if` trigger ([references/fair-tests.md](references/fair-tests.md)), then close every arm into one **closed verdict** ([explicit-states](../explicit-states/SKILL.md)):

1. **`stop_spend`** (fast, frictionless—no exclusion, no default change): tag one sub-state:
   - `invalid-confounded` (run <=1 single-factor de-aliasing sentinel or park untested);
   - `vehicle-ceiling` (retire only that vehicle; log `model`, `repro`, and `reopen-if` trigger for model upgrades; pivot to rival vehicle);
   - `unresolved` (clean underpowered `n=1` halt; licenses neither promotion nor exclusion).
2. **`change_default`** (ship): pre-registered plan met on replicated uncontaminated holdouts (`n >= 2` independent units) with qualified cross-family gauge, all frozen harm gates obeyed (zero post-hoc pooling), and full recurring cost counted. Required receipts: `holdout`, `gauge`, `harm_gates`, `n >= 2`. Live/shared rollouts still follow [principles](../principles/SKILL.md).
3. **`rule_out`** (`hypothesis-falsified`): clean unconfounded delivery **and** pre-planned evidentiary adequacy (`n >= 2` independent units, repeatability estimate, sourced worthwhile-effect bound, precision below bound). Scoped strictly to the isolated factor. Required receipts: `repeatability`, `effect_bound`, `precision`, `delivery_valid`.

Historical or deviating runs stay **`exploratory`**—never retroactively upgrade them to `change_default` or `rule_out`.

## Done when
- Claim, practical bar, allowed harm, named controls, Step-0 runnable gate, mutable/off-limits fence, measured-cost stop rule, and `ROUTE.md` (when climbing) are logged before main spend.
- Judge sensitivity, clean-control specificity, cross-family + swap stability, and disjoint unseen slices are verified.
- Independent `n`, full-denominator delivery accounting, exposure ledger, raw per-item outputs, negative/interaction ledger, and one closed verdict (`stop_spend` / `change_default` / `rule_out` / `exploratory`) with required receipts are recorded.
