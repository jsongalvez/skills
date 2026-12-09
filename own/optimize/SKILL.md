---
name: optimize
description: Use for memory/OOM spikes, timeout/context/global-cap trade-offs, optimizing speed, cost, bandwidth, or throughput, vetting benchmarks, or hyperoptimizing under tight budgets. Computes physical ceilings, prioritizes counterfactual gaps, isolates expensive sub-cases without shrinking global caps, gates changes with interleaved A/A proofs + Twyman's Law, and locks regime bounds.
---

# Optimize

**Skip when:** functional bugs (`diagnose`) or scope trimming. **Benchmark-vet fast path:** Steps 1, 2, and 4 only.

## 1. Pin Target, Guardrails, Regime, & Gap Priority
- Name primary metric, workload, hard **guardrails** (correctness, fidelity, tails, cost/memory caps), and **operating regime** (hardware, concurrency, input envelope, lossless vs explicit lossy trades).
- Prioritize levers by **`uphill` counterfactual gap-to-target** (`skills-maintain ratchet --compact` or headroom × leverage) over polishing fast paths.

Done when: metric, workload, guardrails, regime, and prioritized gap are written.

## 2. Measure Live Capacities & Physical Ceiling
- Measure real capacities directly (bandwidth, compute, IOPS, RTT, cycle rate) — never spec sheets.
- Locate the **binding resource** (`diagnose` if unknown); skip slack resources.
- Compute physical ceiling (`essential work ÷ binding capacity`, with serial contention) and current % of ceiling; report immediately if target exceeds physics.

Done when: live capacities, binding resource, ceiling, and % of ceiling are recorded.

## 3. Clear Waste, Price Expensive Sub-Cases, & Lock Regimes
- **Lossless first:** cut unobserved work, reshape layouts/caching/batching, and remove sync stalls before micro-tuning.
- **Differential cost pricing (never shrink global caps):** when one expensive sub-case (tail route, uncached OCR, cache miss, giant input) drives cost/OOMs, **reject cutting global timeouts or context/memory caps** across healthy callers; meter, isolate (separate pool/queue), cache, or gate *only* that sub-case, leaving healthy routes untouched.
- **Lossless trace deduplication & proportionate tiering:** when replayed multi-turn histories inflate eval/inference cost, factor repeated prefix events into one stored copy with ordered per-call references (`evals/trace_dedupe.py`) guaranteeing **exact request reconstruction** while preserving genuine repeated actions (e.g., real retries) as distinct events. Keep deterministic schema/format validation in code, route narrow per-turn binary flags to a calibrated low-cost classifier (escalating uncertain flags to a targeted secondary/human check rather than sending all flags to the frontier judge), and reserve the frontier model exclusively for cross-turn reasoning using **retrieved, cited trace slices — never the full raw or full deduplicated transcript**. Only skip dedupe stores and multi-tier pipelines on tiny one-off high-stakes traces (grade directly in one strong model call).
- **Regime-locked hyperoptimization (after lossless plateaus):** bind static invariants, collapse layers, or spend a fidelity budget — record break boundary.

Done when: each change names phase, mechanism, gap reduction, and break boundary.

## 4. Interleaved A/A Proof & Twyman's Law
- Isolate host contention (`execute-safely`); diff commit, config, schema, and warm/cold state to prove one change.
- Run interleaved trials (**control -> candidate -> control**, `skills-maintain compare`) against an **A/A noise floor**.
- **Twyman's Law & physical plausibility:** treat big speedups as probable defects until full work, zero hidden errors/skips, valid outputs, and guardrails are verified. Never treat matching query plans as proof of noise when untouched routes regress — check shared-host CPU/I/O contention and bound plausible gains against Step 2's physical ceiling before reporting a verdict.
- Keep only changes clearing noise with green guardrails; else revert. **Stop & route pivot:** when consecutive levers land inside measured A/A noise or remaining headroom to the physical ceiling cannot repay added complexity, stop tuning this component immediately, report the measured ceiling, and pivot to route choice (ranking rival routes by goal value per scarce resource) instead of tuning indefinitely. Report baseline vs final vs ceiling, trade-offs, and locked bounds (`principles`).

Done when: every trial has an isolated, interleaved, guardrail-checked ledger row clearing noise.
