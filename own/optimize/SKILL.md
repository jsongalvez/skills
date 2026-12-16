---
name: optimize
description: Use for speed, cost, memory/OOM, cap trade-offs, routing cost, or benchmark vetting. Computes physical ceilings, pins hardware recipes, isolates expensive sub-cases without cutting global caps, proves timed work via A/A + interleaved A/B, and discloses tail support.
---

# Optimize

**Skip when:** functional bugs (`diagnose`) or scope trimming. **Benchmark-vet fast path:** Steps 1, 2, and 4 only.

## 1. Pin Target, Guardrails, Hardware Recipe, & Gap Priority
- Name primary metric, **realistic workload contrast** (representative mix, not toy micro-loops alone), hard **guardrails** (correctness, output equivalence, tails, cost/memory caps), and **operating regime**.
- **Hardware-pinned recipe card:** record exact OS, CPU/GPU, driver/runtime, model, quantization, cache state, and profile — explicitly separating **portable defaults** from **stack-specific flags**.
- Prioritize levers by **`uphill` counterfactual gap-to-target** (`skills-maintain ratchet --compact` or headroom × leverage) over polishing fast paths.

Done when: metric, realistic workload, guardrails, hardware-pinned recipe card, and prioritized gap are written.

## 2. Measure Live Capacities & Physical Ceiling
- Measure real capacities directly (bandwidth, compute, IOPS, RTT, cycle rate) — never spec sheets.
- Locate the **binding resource** (`diagnose` if unknown); skip slack resources.
- Compute physical ceiling (`essential work ÷ binding capacity`, with serial contention) and current % of ceiling; report immediately if target exceeds physics.

Done when: live capacities, binding resource, ceiling, and % of ceiling are recorded.

## 3. Clear Waste, Price Sub-Cases & Routing Mix, & Lock Regimes
- **Lossless first:** cut unobserved work, reshape layouts/caching/batching, and remove sync stalls before micro-tuning.
- **Differential cost pricing (never shrink global caps):** when one expensive sub-case (tail route, uncached OCR, cache miss, giant input) drives cost/OOMs, **reject cutting global timeouts or context/memory caps** across healthy callers; meter, isolate (separate pool/queue), cache, or gate *only* that sub-case, leaving healthy routes untouched.
- **Workload-mix-weighted routing cost:** price multi-tier/routed architectures using the **actual selector** over a declared workload mix, counting misroutes, escalations, retries, and fallbacks in the denominator. An unknown mix yields a **conditional estimate only**; an unexplained cost drop is never proof of the claimed mechanism until route distribution and output equivalence are verified.
- **Lossless trace deduplication & proportionate tiering:** when replayed multi-turn histories inflate cost, factor repeated prefix events into one stored copy with ordered per-call references guaranteeing **exact request reconstruction** while preserving genuine repeated actions (e.g., real retries) as distinct events. Keep deterministic validation in code, route narrow per-turn binary flags to a calibrated low-cost classifier (escalating uncertain flags rather than sending all flags to a frontier model), and reserve frontier reasoning for retrieved, cited slices — skipping multi-tier machinery on tiny one-off high-stakes traces.
- **Regime-locked hyperoptimization (after lossless plateaus):** bind static invariants, collapse layers, or spend a fidelity budget — record exact break boundary.

Done when: each change names phase, mechanism, gap reduction, routing-mix assumptions (if applicable), and break boundary.

## 4. A/A Stability, Interleaved A/B, & Timed-Work Proof
- Isolate host contention (`execute-safely`); diff commit, config, schema, and warm/cold state to prove one change in a matched regime.
- **A/A stability + interleaved A/B:** measure an **A/A noise floor** first, then run interleaved trials (**control -> candidate -> control**, `skills-maintain compare`) with **output-equivalence verification**.
- **Timed-work completion & Twyman's Law:** prove the **work is actually consumed and completed inside the timer** (never stop the clock at async enqueue, lazy handle creation, or un-flushed GPU streams). Treat big speedups as probable defects until full work, zero hidden errors/skips, valid outputs, and guardrails are verified; check shared-host CPU/I/O contention when untouched routes regress and bound plausible gains against Step 2's ceiling.
- **Inference & tail-latency disclosure:** report **warm and cold TTFT, decode throughput, memory footprint, and error bounds** separately across backends (CUDA, Vulkan, unified memory). For tail latency (`p95`/`p99`), disclose **tail support** — separating distinct task count from within-task repeats, host jitter, and external stalls.
- Keep only changes clearing A/A noise with green guardrails; else revert. **Stop & route pivot:** when consecutive levers land inside A/A noise or remaining headroom to ceiling cannot repay complexity, stop tuning immediately, report the ceiling, and pivot to rival routes ranked by goal value per scarce resource (`principles`).

Done when: every trial carries a hardware-pinned, A/A-calibrated, interleaved, output-verified ledger row proving timed completion and disclosing tail support.
