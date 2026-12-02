---
name: gauge
description: Use when designing, calibrating, or trusting an evaluation, LLM judge, rubric, replay bank, scorer, or diagnostic instrument before letting its numbers gate or promote changes. Verifies per-class sensitivity and clean-case specificity, pairs defect checks with contrast guards, de-biases and calibrates cheap gauges against a reference (Gauge R&R), and separates frozen stress suites from disjoint unseen promotion gates.
---

# Gauge

**Gate — skip when:**
- You are verifying deterministic code, protocol, or concurrency invariants (`prove`), benchmarking speed/memory/throughput (`optimize`), or writing a straightforward unit test for pure deterministic logic (`minimum-work`).
- You are still hunting an unknown runtime cause or bottleneck (`locate`).

Treat every automated grader, LLM judge, rubric, replay bank, or inspection camera as a physical measurement instrument that must be **calibrated** before its numbers decide anything (**Measurement System Analysis × Contrast Control × Holdout Gating**). Aggregate agreement hides zero detection on the exact failure you care about, same-family or unswapped judges grade their own habits, and tuning on the same cases you score turns a benchmark into a mirror.

## Steps

1. **Prove per-class sensitivity and clean-case specificity before trusting any score.**
   - Never approve an instrument from overall aggregate agreement alone (96–98% aggregate accuracy can still catch 0% of the target failure class).
   - Verify on real recorded artifacts (by ID) that the instrument **catches** known instances of the targeted failure class and **passes** real clean cases without false alarms.
   - Declare every remaining blind spot explicitly in the result's claim (*"says nothing about X"*); a blind spot may never sit on the failure class that motivated the work.
   Done when: per-class detection on recorded failures, false-alarm rate on clean cases, and explicit blind spots are recorded.

2. **Build uncontaminated cases with paired contrast guards.**
   - Author evaluation items from disguised real seeds (realistic messy phrasing or inputs, zero hint or label leakage, full real system prompt/router loaded — at most one scripted follow-up for multi-turn rules, never toy synthetic personas).
   - Pre-register binary pass/fail rubrics and acceptance criteria **before** running candidates so scoring cannot drift after seeing outputs.
   - **Prevent defect-driven over-correction (`XSTest` / contrast sets):** pair every negative rule, ban, or failure test with an adjacent positive trait or clean contrast case that must survive, and verify before-vs-after on the exact changed items (Bypass A/B) — never declare a win from a defect counter hitting zero alone.
   Done when: cases use disguised real seeds with pre-registered binary criteria and every failure/ban check has a paired positive contrast guard.

3. **De-bias judges and calibrate cheap gauges (Gauge R&R).**
   - **Mandatory cross-family & order-swap control:** never let the same model family both produce and grade outputs (self-preference bias) — switch the judge to a different model family, and swap candidate presentation order (A/B vs. B/A) to detect position bias; verdicts that flip on order swap are invalid.
   - **Repeatability & reproducibility (Gauge R&R):** test whether the same instrument gives stable calls across repeated runs, lighting/environment shifts, or operators/prompts.
   - **Reference calibration:** before substituting a cheap fast model or automated proxy for an expensive reference or human review, run both on the **exact same frozen case set** and record agreement rate and error direction (stricter false negatives vs. dangerous false positives) — and calibrate objective constituent checks periodically against sparse blind holistic human anchors (`operationalize`).
   Done when: judge family independence, order-swap/repeatability stability, and same-part reference agreement with error direction are recorded.

4. **Separate frozen stress suites from disjoint unseen promotion gates.**
   - Keep a small frozen suite of **canonical per-class stress cases** (one per target failure class) to expose exact per-class movement during development.
   - Gate promotion strictly on **disjoint unseen slices** (or an unseen production lot) that were never used to tune the prompt, model, or rule. Seeded or development cases prove recall, never general coverage; one adjudicated real miss on unseen data vetoes a clean-coverage claim.
   Done when: canonical stress cases and disjoint unseen promotion slices are kept separate, and promotion requires passing the unseen slice.

5. **Scope claims and keep evaluation provenance.**
   - Record exact instrument identity beside every reported score: model/judge version, rubric/case hash, sample size, token or quota spend, and per-class pass/fail counts.
   - Flag stale-gauge comparisons whenever the underlying judge, model, or reference changes (`retrospective`).
   - Cite authority for every pass mark or promotion bar (`orient` limit authority); changing the owner's bar or taste standard belongs to them (`principles` "Asking him anything").
   Done when: every score carries its gauge provenance, scope limits, and sourced pass mark, with stale-gauge comparisons explicitly flagged.

## Examples

- **LLM grader & cheap daily gauge:** A team wants to promote daily prompt edits using a same-family LLM judge claiming 96% overall agreement, or swap in a fast cheap model for daily evals. *Gauge:* reject 96% aggregate agreement and test recorded hallucination cases + clean cases per class (Step 1); build disguised real-seed cases with pre-registered binary rubrics paired with `XSTest` contrast guards and Bypass A/B (Step 2); switch to a different judge model family, check A/B order-swap stability, and calibrate the cheap gauge on the exact same frozen parts against the reference recording false-negative vs. false-positive direction (Step 3); keep canonical stress cases separate from an unseen holdout promotion slice (Step 4); log judge version, hashes, spend, and blind spots (Step 5).
- **Non-software diagnostic instrument (factory PCB vision camera):** A vendor pitches an optical inspection camera claiming 98% overall accuracy on 500 sample boards to replace manual QC. *Gauge:* test sensitivity on recorded field-return cold-solder failures and false alarms on clean boards (Step 1); pair defect boards with clean edge-case boards that must pass (Step 2); run Gauge R&R repeatability and reproducibility across day/night lighting shifts and operators (Step 3); gate manual-QC retirement on a disjoint unseen production lot (Step 4); record calibration conditions and any uninspected defect classes as declared blind spots (Step 5).
