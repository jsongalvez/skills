---
name: experiment
description: Use when planning a research programme, designing/running empirical experiments, calibrating an LLM judge/rubric/scorer/eval, committing substantial effort to one line, or stopping/promoting/ruling out an experiment. Enforces Gauge R&R, independent units, exposure ledgers, raw per-item OOF saving, pre-kill delivery validity, and closed verdicts (`stop_spend` | `change_default` | `rule_out`).
---

# Experiment

**Skip when:** deterministic code proofs, speed/memory benchmarks (`optimize`), or concrete bugs (`diagnose`). Back ledgers with `skills-maintain experiment-check`.

## 1. Anchor Programme & Climb ([route-choice.md](references/route-choice.md))
- Map **end goal -> constructs -> qualified instruments -> discriminating questions** before comparing variants; never copy an old roadmap on inertia.
- **Climb ([route-choice.md](references/route-choice.md))** before heavy spend or on in-flight triggers (component metric rises while goal stays flat, shrinking gains, shifted bottleneck, untried published rival, missing stop rule): write `ROUTE.md` with end goal, >=2 rival routes (`research`), binding constraint, and frozen stop criteria with check dates.

Done when: `ROUTE.md`/programme links constructs, instruments, rival routes, and frozen stop criteria.

## 2. Qualify the Gauge (Gauge R&R; [gauge.md](references/gauge.md))
Reject aggregate agreement alone (96–98% can catch 0% of the target defect). Before any score gates changes:
- **Sensitivity & specificity:** prove recall on recorded failures (by ID) and specificity on clean cases; declare blind spots (none on the motivating class).
- **Uncontaminated cases & contrast guards:** use disguised real seeds with pre-registered binary rubrics. Pair every defect/ban check with an adjacent clean contrast guard (`XSTest` / Bypass A/B).
- **Cross-family & order-swap control:** never let one model family both generate and grade. Swap A/B order and report flips separately as instability — never recode flips as ties.
- **Reference calibration, tiered grading, & disjoint holdouts:** calibrate cheap/narrow binary classifiers against a reference on identical frozen parts (agreement + FN/FP direction + explicit abstain/escalation band) before letting them gate runs; reserve frontier judges for ambiguous cross-event judgment (on tiny one-off high-stakes traces, grade directly in one strong model call instead of building calibration/tier infrastructure). Separate canonical stress suites from **disjoint unseen promotion slices**. Record gauge provenance (model, hash, `n`, spend).

Done when: sensitivity, specificity, cross-family + swap stability, reference calibration, and disjoint unseen slices are logged.

## 3. Valid Comparisons & Raw Per-Item Retention
- **Independent units (anti-pseudoreplication):** count `n` in independent units (documents, tasks, draws), never nested clauses or repeated judge calls.
- **Causal isolation & multi-arm design:** vary one factor per test; tag multi-lever runs `isolates: package` (never credit/kill one lever inside a package). Measure repeatability and block/interleave arms by item; when >=3 arms cannot all see every item or order effects threaten comparison, open [multi-arm-design.md](references/multi-arm-design.md).
- **Exposure ledger ("unseen to whom"):** log exposed item IDs (or an item-ledger ref) across tuning/selection — spend/calls/tokens alone are not exposure; retire exposed items from unseen confirmation immediately.
- **Raw per-item OOF saving, substrate pinning, & leakage pause:** persist raw per-item outputs and commit-linked run receipts (code SHA, runtime/compiler/scorer build hash, logs, artifacts) from every trial so ensembling and re-scoring run offline at `$0`. **Substrate drift invalidation:** when a runtime/measurement dependency changes, halt pooling, quarantine **only** receipts dependent on that substrate since the last passing scaling sentinel, and rerun a size ladder on the pinned build — never quarantine clean receipts or halt batches when an unrelated dependency (docs/UI) changes and the pinned runtime hash is unchanged. **Auto-pause immediately** and audit for baseline/label leakage or broken scorers on suspicious score jumps before trusting or promoting.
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
