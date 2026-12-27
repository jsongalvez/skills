---
name: optimize
description: Use for slow test, pre-commit, dev-loop, speed, latency, memory/OOM crashes, token or model-routing cost, cap trade-offs, or vetting performance benchmarks. Pins hardware recipes, measures live capacities and physical ceilings, isolates expensive sub-cases without shrinking global caps, verifies timed-work completion via A/A + interleaved A/B, and discloses tail support, error bounds, and per-backend inference metrics.
---

# Optimize

Make the system faster or cheaper where it actually moves the goal, and prove the gain beats measurement noise.

**Skip when:** functional bugs ([diagnose](../diagnose/SKILL.md)) or scope trimming. **Benchmark-vet fast path:** Steps 1, 2, and 4 only.

## 1. Pin Target, Guardrails, Hardware Recipe, & Gap Priority

- Name the primary metric, a **realistic workload** (representative request mix, never toy micro-loops alone), hard **guardrails** (correctness, output equivalence, tail latency, memory/cost caps), and operating regime. Verify target authority: distinguish real SLOs, explicit spend/capacity authority, and representative completed-work guardrails from artificial global suite/cadence ratchets; escalate a broken cap or cadence premise to [design](../design/SKILL.md) or [principal-architect](../principal-architect/SKILL.md) instead of tuning a misallocated loop or bumping a static ratchet.
- **Hardware-pinned recipe card:** record exact OS, CPU/GPU, driver/runtime, model, quantization/precision, cache state (warm/cold), and profile—explicitly separating **portable defaults** from **host/stack-specific flags**.
- Prioritize levers by **gap-to-target (`headroom × leverage`)** rather than polishing already-fast paths.

## 2. Measure Live Capacities & Physical Ceiling

- Measure real capacities directly on this machine (memory/network bandwidth, compute, disk IOPS, RTT, cycle rate)—never trust spec sheets.
- Locate the **binding resource** ([diagnose](../diagnose/SKILL.md) if unknown); skip slack resources.
- Compute the physical ceiling (`essential work ÷ binding capacity` plus irreducible serial waits) and current % of ceiling. Before locking multi-lever tuning (never from theoretical estimates), measure both the live **essential-work floor** and a **defensible removable upper bound** in the target's **same metric, operating regime, and completed-work boundary**, accounting for **critical path and concurrency overlap** on wall time (never summing parallel worker CPU or subtracting marginal percentiles). If uncertain, run the cheapest decisive real measurement first. If the target lies beyond physics or the measured removable bound cannot close the gap, stop immediately and escalate architecture/cadence reframing to [design](../design/SKILL.md) or [principal-architect](../principal-architect/SKILL.md) rather than tuning inside an insufficient bucket or bumping a static ratchet.

## 3. Clear Waste, Price Sub-Cases & Routing Mix, & Lock Regimes

- **Lossless first:** delete unobserved work, reshape data layouts/caching/batching, and eliminate sync stalls before micro-tuning.
- **Differential cost pricing (never shrink healthy-caller runtime guardrails):** when one expensive sub-case (tail route, giant input, uncached OCR, cache miss) drives cost or OOMs, **reject cutting runtime timeouts, context limits, or memory/cost caps** across healthy callers. Isolate (separate pool/queue), meter, cache, or gate *only* that sub-case. This protects actual healthy-caller runtime guardrails, not artificial global suite or cadence ratchets.
- **Workload-mix-weighted routing cost:** price multi-tier/routed architectures using the **actual selector** over a declared workload mix, counting misroutes, escalations, retries, and fallbacks in the denominator. An unknown mix yields a **conditional estimate only**; **an unexplained cost drop is never proof of the claimed mechanism until route distribution and output equivalence are verified**.
- **Lossless trace deduplication & proportionate tiering:** when replayed multi-turn histories inflate cost, factor repeated prefix events into one stored copy with ordered per-call references guaranteeing **exact request reconstruction** while keeping real retries as distinct events. Keep deterministic validation in code, send narrow binary flags to a calibrated low-cost classifier (escalating uncertain cases), and reserve frontier models for retrieved cited slices—skipping multi-tier plumbing on small one-off high-stakes jobs.
- **Regime-locked hyperoptimization (only after lossless plateaus):** bind static invariants, collapse layers, or spend a deliberate fidelity budget, recording the exact break boundary.

## 4. A/A Stability, Interleaved A/B, Timed-Work Proof, & Full Disclosure

- **Matched-regime diff:** isolate host contention ([execute-safely](../execute-safely/SKILL.md)); diff **commit, config, schema, and warm/cold state** before running so exactly one change varies in a matched regime.
- **A/A noise floor + interleaved A/B:** measure an A/A baseline (current vs. itself) first, then run interleaved trials (`control → candidate → control`) with **output-equivalence verification**.
- **Timed-work completion & suspect big wins:** prove work is **actually consumed and completed inside the timer** (never stop the clock at async enqueue, lazy handle creation, or unflushed GPU streams). Treat large speedups as probable defects until full work, zero hidden errors/skips, valid outputs, and green guardrails are proven; check shared-host contention if untouched routes regress and bound claims against Step 2's ceiling.
- **Inference & tail-latency disclosure:** report **warm and cold TTFT, decode throughput, memory footprint, and error bounds** separately **across backends** (CUDA, Vulkan, unified memory). For tail latency (`p95`/`p99`), disclose **tail support**—separating distinct request/task count from within-task repeats, **host jitter, and external stalls**.
- **Keep or pivot:** keep only changes clearing A/A noise with green guardrails; revert the rest. When consecutive levers land inside noise or remaining ceiling headroom cannot repay complexity, stop immediately, report the ceiling, and pivot via [route choice](../experiment/references/route-choice.md).

## Done when
- Verified cap premise, primary metric, realistic workload, guardrails, hardware-pinned recipe card, live capacities, binding resource, essential-work floor vs. live removable bucket ceiling (same metric/regime/boundary), and % of ceiling are recorded.
- Expensive sub-cases are isolated without shrinking actual healthy-caller runtime guardrails (timeouts, context limits, memory/cost caps—distinct from artificial suite/cadence ratchets, which were escalated rather than tuned inside an insufficient bucket), and routing claims verify actual route distribution and output equivalence.
- Every kept change clears A/A noise in a commit/config/schema/warm-cold-matched interleaved A/B trial proving timed completion, output equivalence, error bounds, backend separation, and tail support.
