---
name: experiment
description: Use when planning a research programme, designing or running empirical experiments, concluding promotion or exclusion verdicts, budgeting scarce human evaluation, or auditing research validity. Enforces instrument-first programmes, independent experimental units and exposure ledgers, realistic human-rater budgets, asymmetric decision-typed verdicts (`stop_spend` vs. `change_default` vs. `rule_out`), and proactive normal-operations validity audits.
---

# Experiment

**Gate — skip when:**
- You are calibrating an automated judge, scorer, or rubric alone (`gauge`), or decomposing an emergent subjective quality into objective mechanisms (`operationalize`).
- You are microbenchmarking speed, memory, latency, or throughput (`optimize`), checking deterministic code/proofs (`prove`, `stress-test`), or exploring a vague problem before outside prior art (`pathfinder`).
- You are making a straightforward deterministic code change or unit test with no empirical comparison (`minimum-work`).

Empirical research fails silently when agents run unanchored probes like experiments, mistake nested subsamples for replicates, reuse exposed test items, spend human attention as if free, or let a single bad run certify a dead end while silently rationalizing winning promotions. Ground every research line in **Programme First × Unit & Exposure Discipline × Asymmetric Decision Typing × Realistic Rater Budgets × Normal-Ops Audits**.

## Steps

1. **Anchor the research programme before running comparisons (EPA DQO × Sequential DOE × Logic Model).**
   - Refuse to copy a prior project's roadmap on inertia. Write a standing programme map linking **end goal -> observable constructs -> qualified instruments/telemetry -> ordered discriminating questions**, stating every proxy-to-end assumption and blind spot explicitly.
   - **Instruments precede comparisons:** build and qualify deterministic telemetry and objective sensors (`operationalize`, `gauge`) *before* spending runs comparing variants.
   - Screen every queued question with Heilmeier discipline: what concrete limit does it attack, what decision flips on pass vs. fail, why this route over rivals, and what midterm exam stops waste?
   Done when: the standing programme maps constructs to qualified instruments and an ordered question queue where every queued run changes a named decision.

2. **Design valid comparisons (Experimental Units × Isolation × Noise × Exposure Ledger).**
   - **Separate experimental units from nested subsamples (anti-pseudoreplication):** scenes, clauses, or repeated judge calls inside one generation/document are subsamples, never independent replicates. Count `n` strictly in independent experimental units (generator draws, documents, chapters), never judge calls.
   - **Isolate causal factors (anti-confounding):** change one factor per mechanism test. Any run changing multiple levers at once is tagged `isolates: package` — it can evaluate the combined package, never credit or kill an individual component inside it.
   - **Estimate repeatability before fixing margins:** measure same-order stochasticity on frozen inputs and block/interleave arms by item; anchor every worthwhile-gain and harm margin to a real source (`orient`) rather than inventing noisy conjunctive kill gates.
   - **Maintain an exposure ledger ("unseen to whom"):** record every test item's exposure across prompt authoring, rubric tuning, candidate selection, and judging. Adaptive reuse silently turns holdouts into dev sets — retire any exposed item from unseen confirmation immediately.
   Done when: the design names independent unit and `n`, isolation scope (`single lever` vs. `package`), baseline repeatability, sourced margins, and an uncontaminated exposure ledger.

3. **Budget scarce human / expert raters as costly, fatigable instruments (Cost-Aware Active Learning × Incomplete Blocks).**
   - Measure actual active minutes per entry and enforce the rater's real daily fatigue ceiling (e.g., 30–60 min/item, max 3–5 entries/day as a ceiling, never a target). Never invent optimistic reading-time guesses or block ordinary R&D on human blind decks.
   - Reserve human judgement strictly for **major decision forks** where either outcome changes action. Rank eligible items by decision value per real minute, not raw label count.
   - When comparing >2 arms, use small randomized incomplete blocks across sessions instead of all-variants decks. Log actual minutes, order, ties, skips, and stop reasons honestly (never replace unfinished hard items with easy ones).
   - **Separate diagnostic reads from confirmatory claims:** keep adaptively picked diagnostic human reads strictly disjoint from confirmatory panels, and state explicitly that adaptive diagnostic reads can diagnose flaws or guide forks, never establish a population win rate.
   Done when: ordinary screening runs without human bottlenecks, major-fork human reads are priced in measured minutes inside the daily ceiling with actual active minutes, skips, and stop reasons logged (never replacing hard items), and adaptive diagnostic reads are explicitly kept separate from confirmatory population win-rate claims.

4. **Freeze and enforce asymmetric decision-typed verdicts (Registered Reports × TOST Equivalence × EPA DQA).**
   - Before running, freeze the **decision sought**, primary effect, worthwhile-gain and harm limits, unit and `n`, and analysis rule (including explicit handling of ties, order flips, and informative abstentions — report flips/abstentions separately as instability, never silently recode flips into ties).
   - Classify every close into **one of three asymmetric decision types** (`explicit-states`):
     1. **`stop_spend` / `unresolved`** — **always fast, cheap, and unblocked.** A broken probe, budget cap, or single weak sentinel suffices to halt spending immediately with zero confirmatory ceremony or review gate. Record observed facts cleanly; **never** write a ceiling, dead end, or reusable exclusion, and **never** alter a live default.
     2. **`change_default`** — requires the pre-registered plan met on independently replicated, uncontaminated holdouts with qualified measurement (`gauge`), all frozen harm gates obeyed (separate any deviated or post-hoc analysis as `exploratory`; never pool away a failed stage gate), and recurring operational cost accounted for.
     3. **`rule_out`** — requires **both** clean unconfounded delivery (`climb`) **and** pre-planned evidentiary adequacy: independent replicated units (`n >= 2`), a baseline repeatability/noise estimate, a **sourced** worthwhile-effect bound (`orient` — flag and reject any unanchored or arbitrary target), and precision/equivalence showing the upper bound sits below that worthwhile gain (**non-significance or a clean `n=1` run is `stop_spend` / `unresolved`, never `rule_out`**). Scope strictly to the isolated factor or vehicle tested.
   - Where the project has a CLI or job ledger, enforce decision typing and immutable plan hashes at the record/tool layer (`strongest-layer`), not prose alone.
   Done when: the close names its licensed decision type, matches achieved evidence against frozen gates without post-hoc switching, keeps `stop_spend` frictionless, and scopes every claim to what the data support.

5. **Audit ordinary operations proactively (Aviation LOSA × Cochrane RoB 2).**
   - Reactive postmortems after user complaints miss silent false wins and hidden error classes. Periodically sample **ordinary closed experiments — including wins and promotions, not only failures** — and audit raw records/artifacts with an independent non-generating, non-judging reviewer (`gauge`) against explicit validity domains (pseudoreplication, confounding, outcome switching, adaptive leakage, unanchored bars, surrogate/transport drift, informative abstention).
   - Convert every recurring or newly uncovered validity error class into a concrete record field, automated check, or skill/eval update (`eliminate-the-class`).
   Done when: periodic audits sample normal wins and kills independently, and uncovered method-error classes become durable checks or record fields.

## Examples

- **AI/NLP prompt & pipeline research:** A team starts a v2 repo by copying v1's roadmap, proposes a 36-pair human deck assuming "4 min/pair" despite the founder taking 30–60 min (max 3–5/day), closes a clean `n=1` sentinel (12 judge calls) as permanently ruled out, and promotes a bundled change after pooling away a failed Stage A harm gate on reused holdouts. *Experiment:* map end -> constructs -> objective telemetry before comparisons (Step 1); expose `n=1` pseudoreplication, tag bundles as `package`, and retire exposed holdouts via an exposure ledger (Step 2); cancel the 36-pair deck and reserve measured human minutes for major forks only (Step 3); allow immediate frictionless `stop_spend` without `rule_out` on `n=1`, refuse post-hoc `change_default` pooling, and separate order flips from ties (Step 4); run periodic independent normal-ops validity audits covering wins as well as kills (Step 5).
- **Clinical or industrial process R&D:** A lab tests 3 simultaneous reagent/temperature changes on 1 batch (20 repeated spectrometer reads), sees a minor yield dip, and declares the reagent family impossible while skipping checks on last month's winning batches. *Experiment:* distinguish 1 batch from 20 subsamples and flag the 3-way bundle as confounded (Step 2); halt spending on that batch as `stop_spend` / `unresolved` without ruling out the reagent family until a replicated single-factor trial meets precision bounds (Step 4); audit ordinary winning batches independently against validity domains (Step 5).
