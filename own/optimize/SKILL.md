---
name: optimize
description: Use when optimizing performance, speed, memory, cost, bandwidth or throughput across any domain (web, backend, OS, architecture, embedded, constrained hardware, physical ops), vetting a benchmark or speedup claim, or hyperoptimizing under tight budgets. Computes real physical ceilings first, removes waste in descending leverage order, gates every change with noise-controlled interleaved proofs and guardrails, and locks regime-specific trade-offs explicitly.
---

# Optimize

**Gate — skip or fast-path:**
- **Skip** on functional bug fixes, feature work, or code-scope trimming (`minimum-work`), when locating an unknown bottleneck (`locate`), or when questioning whether optimizing this component serves the end goal (`climb`).
- **Benchmark-vet fast path:** When only vetting a performance claim or A/B result, run **Step 1 (guardrails & regime) + Step 2 (physical ceiling plausibility) + Step 4 (noise-controlled proof & sanity checks)** and stop.

Optimization and hyperoptimization obey three coupled laws (`Ceiling × Controlled Proof × Regime Specialization`): first close the gap to the **measured physical ceiling** of the **binding resource** without sacrificing other properties (moving *to* the Pareto frontier); then—only when structural waste is cleared or fixed budgets still bind—**hyperoptimize** along the frontier by locking a narrow operating regime and trading generality, abstraction layers, or bounded fidelity explicitly; gate every change under noise control and hard guardrails so drift, setup bias, or broken work never masquerade as a win.

## Steps

1. **Pin target, guardrails, and operating regime.**
   - Name the primary metric, a realistic representative workload, and hard **guardrails** (correctness, output fidelity, memory/power/cost caps, worst-case tails), citing authority via `orient`.
   - Declare the **operating regime** (target hardware, concurrency, input envelope) and allowed trade-off classes: lossless only, or which explicit lossy/generality trades are permitted.
   Done when: metric, workload, guardrails, operating regime, and allowed trade-offs are written down.

2. **Measure real capacities and compute the physical ceiling.**
   - Measure actual capacities directly (memory/network bandwidth, compute, IOPS, station cycle rate, RTT) — rely on live measurements, never spec sheets.
   - Identify the **binding resource** capping end-to-end output (run `locate` if where time or cost concentrates is unknown; run `climb` if moving this part cannot move the goal). Slack resources have zero marginal return; skip them.
   - Compute the theoretical ceiling (`essential work ÷ binding capacity`, accounting for serial contention and synchronization scaling) and current % of ceiling. If the target exceeds physics, report the arithmetic immediately.
   Done when: measured capacities, binding resource, theoretical ceiling, and current % of ceiling are recorded.

3. **Transform in descending leverage — lossless first, hyperoptimize only inside a locked regime.**
   - **Phase 1 — Lossless optimization (move *to* the Pareto frontier):** Apply structural moves in descending payoff order before micro-tuning:
     1. *Eliminate work* the outcome never observes (culling, tree-shaking, zero-copy, removing dead stages or unneeded round-trips).
     2. *Avoid repeating and reshape representation* (caching, indexing, precomputation/lookup tables, batching, compression, contiguous cache-aligned data layouts).
     3. *Align with physical hierarchy and cut contention/synchronization stalls* (cache/edge locality, pipelining/overlap, async, lock-free or sharded paths).
     4. *Micro-tune execution mechanics only at the floor* (tile/thread sizing, register/ISA packing, cycle counting — only after structural waste is gone).
   - **Phase 2 — Hyperoptimization (move *along* the Pareto frontier):** Enter only when Phase 1 plateaus or fixed budgets (tight RAM, small caches, hard frame/power deadlines) sit beyond general abstractions:
     1. *Bind static invariants early* (turn anything fixed in this regime into compile-time constants, static layouts, or lookup tables).
     2. *Collapse abstraction boundaries* (flatten portable layers so data and code map directly onto the target machine's mechanics).
     3. *Spend an explicit trade-off budget* (precision/fidelity, memory-for-speed, or maintainability-for-speed against Step 1's fidelity bar) and record the exact regime boundary where the specialization breaks.
   Done when: each planned change names its phase, mechanism, expected ceiling-gap reduction, and (if Phase 2) its trade-off and break boundary.

4. **Prove one change at a time under noise control and guardrails.**
   - Freeze workload, environment (isolate shared-host contention via `coordinate`; guard live targets via `safe-step`), and harness; verify by diffing each layer (git commit and working tree, config, schema/indexes, warm/cold state) that before and after sides differ **only** in the tested change.
   - Calibrate the **A/A noise floor** (identical baseline vs. baseline) and interleave repeated runs (**control → candidate → control**) across independent invocations/warmups so drift, warmup, and hidden setup bias cannot fake a delta.
   - Apply **Twyman's Law**: treat any dramatic speedup as a probable defect until you verify full work ran inside the timed window, zero errors or skipped routes were hidden, outputs stayed valid/non-degenerate, and every guardrail held.
   - Accept one isolated change only when it clears the noise floor with every guardrail green; else revert in full. Log every trial — wins and rejections — in an append-only ledger (`hypothesis, change, controls vs. candidate, guardrails, verdict, reason`).
   Done when: every kept or reverted change has an isolated, interleaved, guardrail-checked ledger row clearing noise.

5. **Stop cleanly and hand off.**
   - Stop when the target is met, remaining headroom to the ceiling is not worth added complexity, or consecutive levers land inside noise; escalate to `climb` if only a route change breaks the ceiling.
   - Report via `plain-report`: baseline vs. final vs. ceiling, what drove gains, rejected hypotheses, accepted trade-offs, and locked regime assumptions maintainers must preserve.
   Done when: final numbers vs. baseline and ceiling sit beside accepted trade-offs, locked regime bounds, and ruled-out ideas.

## Examples

- **Fixed hardware & web:** A 3D game at 21 fps on N64 (4 MB RDRAM, 4 KB TMEM, 33.3 ms deadline) or a 4.8 s mobile dashboard. *Optimize:* pin frame/TTI target, guardrails, and regime (Step 1); measure real bandwidth/RTT/TMEM ceilings instead of micro-tuning a small helper (Step 2); cut unused work and reshape layouts/bundles first, then—where fixed N64 budgets bind—lock the N64 regime to collapse portable OOP layers into TMEM-sized contiguous tiles, static lookup tables, and budgeted LOD/fog trade-offs with break boundaries recorded (Step 3); prove each change with interleaved controls above the A/A floor and sanity checks in a ledger (Step 4); stop at target and report trade-offs (Step 5).
- **Non-software fulfillment line:** A coffee roastery packing line ships 120 bags/hour vs. 200/hour and someone wants a faster label printer (4 s/bag). *Optimize:* pin throughput target and roast/seal guardrails (Step 1); measure every station's rate to derive the theoretical ceiling and prove whether the 4 s labeler (900/hour capacity) is slack with zero payoff (Step 2); cut wasted motion and rebalance around the real bottleneck before capital spend (Step 3); test one change per cycle across replicated interleaved shifts above shift noise while guarding seal integrity and logging trials (Step 4); stop at target or ceiling (Step 5).
