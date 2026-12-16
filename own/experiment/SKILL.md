---
name: experiment
description: Design empirical experiments and research programmes, qualify LLM judges, rubrics or scorers, test ML and retrieval changes, or decide when to invest, stop, promote or rule out a route.
---

# Experiment

**Skip when:** deterministic code proofs, speed/memory benchmarks (`optimize`), or concrete bugs (`diagnose`). Back ledgers with `skills-maintain experiment-check`.

## 0. Runnable baseline
For ML, retrieval or training open [ml-hygiene.md](references/ml-hygiene.md) before splitting data. Predeclare the claim, minimum worthwhile gain, allowed harm, named controls, editable surface and off-limits data, grader and code. Run the baseline through scoring within authorization. Divide available budget by measured full cost per run to cap trials; freeze the stop rule before edits.

Done when: baseline runs within budget, or stop and name the gap. **No changes recommended** is valid.

## 1. Anchor Programme & Climb ([route-choice.md](references/route-choice.md))
- Map **end goal -> constructs -> qualified instruments -> discriminating questions** before comparing variants; never copy an old roadmap on inertia.
- **Climb ([route-choice.md](references/route-choice.md))** before heavy spend or on in-flight triggers (component metric rises while goal stays flat, shrinking gains, shifted bottleneck, untried published rival, missing stop rule): write `ROUTE.md` with end goal, >=2 rival routes (`research`), binding constraint, and frozen stop criteria with check dates.

Done when: `ROUTE.md`/programme links constructs, instruments, rival routes, and frozen stop criteria.

## 2. Qualify the Gauge (Gauge R&R; [gauge.md](references/gauge.md))
Reject aggregate agreement alone (96–98% can catch 0% of the target defect). Before any score gates changes:
- **Sensitivity & specificity:** prove recall on recorded failures (by ID) and specificity on clean cases; declare blind spots (none on the motivating class).
- **Uncontaminated cases & contrast guards:** use disguised real seeds with pre-registered binary rubrics. Pair every defect/ban check with an adjacent clean contrast guard (`XSTest` / Bypass A/B).
- **Cross-family & order-swap control:** never let one model family both generate and grade. Swap A/B order and report flips separately as instability — never recode flips as ties.
- **Calibration:** test cheap classifiers against a reference on identical frozen parts (agreement, FN/FP, abstain/escalate band). Reserve strong judges for ambiguous cross-event calls or tiny high-stakes traces. Keep stress cases disjoint from unseen promotion slices. Log model, hash, `n` and spend; bridge grader changes per [gauge.md](references/gauge.md).

Done when: sensitivity, specificity, cross-family + swap stability, reference calibration, and disjoint unseen slices are logged.

## 3. Valid Comparisons & Raw Per-Item Retention
- **Independent units (anti-pseudoreplication):** count `n` in independent units (documents, tasks, draws), never nested clauses or repeated judge calls.
- **Causal isolation & multi-arm design:** vary one factor per test; tag multi-lever runs `isolates: package` (never credit/kill one lever inside a package). Measure repeatability and block/interleave arms by item; when >=3 arms cannot all see every item or order effects threaten comparison, open [multi-arm-design.md](references/multi-arm-design.md).
- **Exposure ledger ("unseen to whom"):** log exposed item IDs (or an item-ledger ref) across tuning/selection — spend/calls/tokens alone are not exposure; retire exposed items from unseen confirmation immediately.
- **Save raw per-item out-of-fold outputs** with code SHA, runtime/compiler/scorer hashes, logs and artifacts for offline analysis. On measurement drift, halt pooling, quarantine only dependent receipts since the last passing scaling sentinel and rerun a size ladder on the pinned build. Ignore unrelated docs/UI changes. Pause on suspicious jumps; check leakage and scorer failure.
- **Human rater budget:** price raters in measured active minutes inside their daily fatigue ceiling; reserve human reads for major forks, log skips/stop reasons honestly, and keep adaptive diagnostic reads disjoint from confirmatory panels.

Done when: independent `n`, isolation tag, exposure ledger, raw per-item storage, and rater budget are set.

## 4. Pre-Kill Validity & Closed Verdicts
When a stop bar trips, **halt spending immediately**, then audit raw run artifacts (diffs, contradicting rules, saturation, overhead, gauge health) before ruling out the idea. Close every arm into one **closed verdict** (`explicit-states`):
1. **`stop_spend`** (fast, frictionless — no exclusion, no default change): tag **`invalid-confounded`** (observed confound -> <=1 single-factor de-aliasing sentinel or park untested), **`vehicle-ceiling`** (clean delivery hit vehicle limit -> retire only that vehicle, log `vehicle-ceiling` + `model` + `repro` + `reopen-if` for automated `skill_memory.py` `RETEST CEILING` on model upgrades, pivot goal to rival vehicle), or clean underpowered `n=1` halt (`unresolved`/omitted sub-reason; licenses neither promotion nor exclusion).
2. **`change_default`**: pre-registered plan met on replicated uncontaminated holdouts with qualified cross-family gauge, all frozen harm gates obeyed (no post-hoc pooling; tag deviations `exploratory`), recurring cost accounted for. Receipt refs: `holdout`, `gauge`, `harm_gates`, `n >= 2`.
3. **`rule_out`** (**`hypothesis-falsified`**): clean unconfounded delivery **and** pre-planned evidentiary adequacy (`n >= 2` independent units, repeatability estimate, sourced worthwhile-effect bound, precision below bound). Scope strictly to the isolated factor. Receipt refs: `repeatability`, `effect_bound`, `precision`, `delivery_valid`.

Historical or deviating runs stay `verdict: exploratory`; never upgrade them to `change_default`/`rule_out`.

Done when: delivery validity is audited and closed verdict, scope, and `reopen-if` are logged.

## 5. Normal-Ops Validity Audits
Periodically sample ordinary closed experiments — **wins and promotions as well as failures** — for independent audit against pseudoreplication, confounding, leakage, outcome switching, and unanchored bars.

Done when: periodic audits cover wins and kills and turn found flaws into checks.
