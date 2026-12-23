---
name: experiment
description: Use for empirical ML, prompt, agent, or eval programmes, judge calibration, holdout exposure ledgers, hillclimbing, score rising while goal stays flat, or stop/promote/rule-out calls. Enforces Step-0 runnable gates, qualified cross-family gauges, independent n (banning 1/sqrt(n*reps) inflation), raw per-item saving, and closed verdicts (stop_spend, change_default, rule_out, or exploratory).
---

# Experiment

Learn something true about a model, prompt, agent, or dataset, and stop spending the moment you have learned it.

**Skip when:** deterministic code correctness ([verify](../verify/SKILL.md)), speed/memory benchmarks ([optimize](../optimize/SKILL.md)), or concrete bugs ([diagnose](../diagnose/SKILL.md)). For data sourcing, family-grouped splits, build variance, treatment delivery, full-cost accounting, multi-arm incomplete-block design, and interaction ledgers, open [references/fair-tests.md](references/fair-tests.md).

## 1. Anchor Programme, Step-0 Gate, & Route Check

- **Pre-declare before main spend:** write the falsifiable claim, **smallest practically worthwhile improvement**, **allowed harm** (non-regression floor), and **named controls** (baseline + decoys).
- **Step-0 runnable-eval gate (before tuning/hillclimbing):** run the full evaluation end-to-end on a tiny clean slice to verify it works and measure per-run cost; derive the budget and stop rule from that measured cost. Pin the **mutable vs. off-limits fence** (editable surface vs. frozen test data, grader, and pass/fail acceptance code). Declare **`no changes recommended`** as a first-class valid outcome up front.
- **Route check ([references/route-choice.md](references/route-choice.md)):** before heavy spend—or whenever a component metric rises while the end goal stays flat, gains shrink into noise, the bottleneck shifts, an untried published rival exists, or no stop rule is written—write `ROUTE.md` with end goal, >=2 mechanism-distinct rival routes ([research](../research/SKILL.md)), binding constraint, and frozen stop criteria with check dates.

## 2. Qualify the Gauge Before Trusting Scores

An aggregate agreement rate of 96–98% can catch 0% of the motivating defect. Before any AI judge, rubric, classifier, or proxy gates a decision, qualify it via [references/judges.md](references/judges.md):
- Prove recall on recorded real failures (by ID) and specificity on adjacent clean controls; declare blind spots (none on the motivating class).
- **Cross-family & order-swap control:** never let one model family both generate and grade; swap A/B presentation order and report flips separately as instability (never recode flips as ties).
- Calibrate cheap classifiers against a reference on identical frozen parts (agreement, FN/FP direction, abstain/escalate band); bridge rubric/grader changes without overwriting old scores or retroactively confirming prior claims; keep stress suites disjoint from unseen promotion slices.

## 3. Fair Comparisons, Exposure Ledger, & Raw Retention

- **Independent units (`n` vs. `reps`):** count `n` strictly in independent units (documents, tasks, source families), never nested clauses, execution retries, or repeated judge calls. **Ban `1/sqrt(n * reps)` effective-sample inflation** (repeats reduce within-case measurement noise, never across-case sampling error).
- **Causal isolation & delivery accounting:** vary one factor per test; tag multi-lever bundles `isolates: package` (never credit or kill one lever inside a package without factorial contrast). Tag every assigned run `delivered`, `attempted`, `wrong_arm`, or `unknown`, keeping **all assigned runs in the primary denominator**. Measure pre-scoring build/index noise on unchanged builds; block/interleave arms by item.
- **Exposure ledger ("unseen to whom"):** log exposed item IDs across tuning and selection (spend/tokens alone do not track exposure); retire exposed items from unseen confirmation immediately.
- **Raw per-item saving, substrate pinning, & leakage pause:** persist raw per-item outputs with commit-linked receipts (code SHA, runtime/scorer/dataset hash, logs, denominator-fixed full cost) for $0 offline re-scoring. **Substrate drift:** when a runtime, scorer, or measurement dependency changes, stop pooling pre/post runs, quarantine *only* dependent receipts since the last passing scaling check, and rerun a size ladder on the pinned build. **Auto-pause** on suspicious score jumps to audit leakage or broken scorers.
- **Human rater budget:** price raters in measured active minutes inside daily fatigue limits; log skips/stop reasons honestly and keep adaptive diagnostic reads disjoint from confirmatory win-rate panels.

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
