---
name: optimize
description: Optimize throughput, latency, compute, cost, bandwidth or memory; investigate OOMs, timeouts and context caps, vet benchmarks and tune under tight budgets.
---

# Optimize

**Skip when:** functional bugs (`diagnose`) or scope trimming. **Benchmark-vet fast path:** Steps 1, 2, and 4 only.

## 1. Pin Target, Guardrails, Regime, & Gap Priority
- Pin metric, workload, concurrency, input bounds and guardrails (correctness, fidelity, tails, cost and memory). Record a recipe card: OS, CPU/GPU, driver, model, quantization, cache state and profile. Separate portable defaults from flags validated only on this stack.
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
- **Lossless trace deduplication & proportionate tiering:** when replayed multi-turn histories inflate eval/inference cost, factor repeated prefix events into one stored copy with ordered per-call references guaranteeing **exact request reconstruction** while preserving genuine repeated actions (e.g., real retries) as distinct events. Keep deterministic schema/format validation in code, route narrow per-turn binary flags to a calibrated low-cost classifier (escalating uncertain flags to a targeted secondary/human check rather than sending all flags to the frontier judge), and reserve the frontier model exclusively for cross-turn reasoning using **retrieved, cited trace slices — never the full raw or full deduplicated transcript**. Only skip dedupe stores and multi-tier pipelines on tiny one-off high-stakes traces (grade directly in one strong model call).
- **Regime-locked hyperoptimization (after lossless plateaus):** bind static invariants, collapse layers, or spend a fidelity budget — record break boundary.
- **Route pricing:** exercise the actual selector. Weight each workload class's observed end-to-end cost by its traffic share, including misroutes, escalation and fallback work. Unknown mix permits only conditional estimates. Unexplained savings establish no mechanism.

Done when: each change names phase, mechanism, gap reduction, and break boundary.

## 4. Interleaved A/A Proof & Twyman's Law
- Isolate host contention (`execute-safely`); diff commit, config, schema, and warm/cold state to prove one change.
- Establish stable A/A noise first. Interleave matched A/B trials (control -> candidate -> control, `skills-maintain compare`) across typical and demanding inputs. Start before dispatch; synchronize, consume results and verify completion inside the timed region. Compare full outputs under the declared equivalence rule.
- **Twyman's Law & physical plausibility:** treat big speedups as probable defects until full work, zero hidden errors/skips, valid outputs, and guardrails are verified. Never treat matching query plans as proof of noise when untouched routes regress — check shared-host CPU/I/O contention and bound plausible gains against Step 2's physical ceiling before reporting a verdict.
- Keep only changes clearing noise with green guardrails; else revert. **Stop & route pivot:** when consecutive levers land inside measured A/A noise or remaining headroom to the physical ceiling cannot repay added complexity, stop tuning this component immediately, report the measured ceiling, and pivot to route choice (ranking rival routes by goal value per scarce resource) instead of tuning indefinitely. Report baseline vs final vs ceiling, trade-offs, and locked bounds (`principles`).

- Report tail support: distinct tasks separately from repeats, jitter and external stalls. For inference, split cold/warm time to first token (TTFT), decode rate, memory and error bounds by CUDA, Vulkan or unified-memory setup. Mark unmeasured cells explicitly.

Done when: the trial ledger shows complete equivalent work, noise, regime and guardrail outcomes for every claimed gain.
