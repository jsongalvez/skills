# Performance, Work Decomposition & Verification Loops

Open on demand from [principal-architect](../SKILL.md) when latency, throughput, contention, scaling, operating cost, or slow dev/test/CI loops are in scope, or whenever a proposal recommends extra hardware, quieter hosts, or looser budgets.

The primary question is not only where the system spends time—it is **why the system requires that work at all**.

---

## 1. Define the Delivered Workload & Audit the Instrument

- **Pin the real operating regime:** Define the completed unit of value, representative input sizes and independently growing dimensions, concurrency, competing load, cold vs. warm state, and effective config. Never treat a failed, truncated, or short-circuited run as completed work time.
- **Inspect the measuring instrument before trusting its numbers:** Trace what starts and stops the clock, which statements/calls are counted vs. excluded (e.g., transaction setup commands, JSON decoding, assertions), whether an in-process test client adds thread/event-loop portal hops absent in production, and whether test hooks match exact SQL substrings that a query optimization would silently disable. Measure component and end-to-end boundaries separately without weakening or replacing the agreed end-to-end acceptance gate.

---

## 2. Decompose Work & Waiting Beyond Big-O

Asymptotic flatness (`O(1)` queries) is necessary for scaling and **never** sufficient for latency or contention health. Trace all four work multipliers:

1. **Sequential synchronization points:** Count every synchronous round-trip across process, network, or database boundaries—including `BEGIN`, `SET TRANSACTION`, individual reads/writes, `COMMIT`, lock waits, and sync-to-async thread/IPC portal hops. Under CPU contention, each sequential exchange multiplies OS scheduler queue waits.
2. **Real query-plan & I/O work:** Inspect actual execution plans (`EXPLAIN (ANALYZE, BUFFERS)` or engine equivalent) under the **effective runtime role** on realistic data. Hunt multi-join view re-expansions, `SELECT *` pulling unused wide JSON/blob columns, excessive shared buffer hits per returned row, and planning time dominating execution time. Never infer bad plans—or approve speculative indexes—from SQL text alone.
3. **Broken amortization & lifecycle churn:** Trace initialization, reuse, invalidation, and teardown across ordinary transitions. Verify whether caches and prepared statements actually survive the next operation (e.g., `ALTER`, DDL, or session-setting changes like replication-role toggles silently wiping `pg_prepared_statements`), and hunt per-request or per-test connection-pool, worker-thread, or schema-rebuild churn.
4. **Asymptotic & multiplication traps:** Hunt `N+1` queries, `O(N^2)` nested scans/hashing/concatenation, serial per-item SQL loops inside transactions, per-item blob/file opens on metadata/inspect routes, and unbounded result materialization.

**Why work remains:** When material work repeats or a reuse/optimization branch did not apply, inspect the deciding branch for `applied`, `refused` with the decisive guard or bound, or `unconsidered / unknown`. Prefer an existing on-demand decision trace to downstream counts or universal instrumentation. Check whether diagnostics change execution (for example, by skipping caching or memoization); diagnostic-mode results prove neither stock timing nor equivalence, and missing rows do not prove the work was absent.

### Flow Sizing for Queued or Staged Work

**Applies only when** queued or staged work materially binds delivery (request queues, job pipelines, or multi-stage build/review queues); otherwise skip and record nothing.

- **Matched-population Little's Law accounting:** Over one window and identical entry/exit boundaries, reconcile admitted/exiting rates, time-weighted queued and in-service WIP, residence-time distribution, and unfinished units (include in-service work in both WIP and residence; separate useful completions from retries, timeouts, and discards). Under a supported steady-state regime or an empty-to-empty interval, `mean WIP = admitted rate × mean residence` is a measurement consistency check—never a capacity cap or tail-latency promise. When admitted arrivals stay above all terminal exits from that same measured population (useful completions plus cancellations, timeouts, discards, and terminal failures), backlog grows unboundedly and steady-state averages do not apply; reduce admitted arrivals or work per item before tuning queues, and report useful completions separately so a bounded queue sustained by timeouts, discards, failures, or retries is not mistaken for healthy throughput.
- **Variability & saturation knee:** Waiting climbs nonlinearly as offered load nears the constraining stage's effective service rate, amplified by arrival and service variability (bursts, heavy tails, correlated stalls). Size headroom and eliminate variance against the real deadline obligation—never adopt a universal utilization cap.
- **Paced replenishment to the real constraint:** Keep only the smallest ready buffer in front of the measured slowest useful stage that prevents measured starvation under real variability, pace upstream releases to its useful completion rate and overflow contract, eliminate work at that stage first (§3), and remeasure whenever the constraint shifts.
- **Falsifier:** Under matched load (including a burst that must drain), release extra upstream work without changing the constraint; if residence rises without higher useful completions, the extra release was pure queueing. Verify useful completions, queue age/tail, and unresolved backlog at unchanged obligations.

---

## 3. Honest Statistical Attribution & Sufficiency

- **Never fabricate component attribution:**
  - Do **not** subtract independent marginal percentiles (`p95(A+B) - p95(A)` is not `p95(B)`).
  - Do **not** subtract aggregate CPU from elapsed wall time and label the remainder "DB time" (parallel workers, sleeps, I/O, and scheduler waits overlap).
  - Label source-derived operation counts as **counts**, never as elapsed wall time.
- Before locking multi-lever tuning, [measure the live work floor and removable ceiling](../../optimize/SKILL.md) in the regime and completed-work boundary of the target.
- **Work elimination before capacity (No-Hardware-Excuse Law):** Compare work-removing mechanisms (narrower projections, fewer exchanges, batching, amortized plans or fixtures) against scheduling and parallelism. Do not treat more hardware, silenced neighbors, or weaker real budgets as architecture fixes.
  - An isolated matched runner may serve as the frozen representative regime for a verification-loop gate, whereas a quieter host or isolated run remains only a documented **diagnostic control**—never architectural closure—for a contention-sensitive production SLO.
  - Only when measured essential work genuinely exceeds physical hardware ceilings ([optimize](../../optimize/SKILL.md)) should you escalate capacity, admission control, or service-level targets transparently to the owner.

---

## 4. Verification & Feedback-Loop Architecture

Treat test suites, fixtures, and pre-commit/CI loops as first-class engineered systems:
- **Premise & Cadence Audit:** Classify the budget before tuning: real external/user SLO, explicit spend/capacity authority, or representative completed-work requirement, versus artificial ratchet or misallocated runner/cadence. For verification loops, ask whether local hooks (`pre-commit`/`pre-push`) absorb absent CI work or enforce a static total-suite ceiling that rots as coverage grows. Never default to bumping a static global suite cap or shifting the same single-host bottleneck from `pre-commit` to `pre-push` when live profiling hits an essential-work floor. Replace static total-suite ceilings via an authorized ruling with **per-operation scaling invariants** (bounded query/sync counts, per-endpoint latency, zero leaks), slim local hooks, and full-suite execution on an appropriate authorized cadence/runner—preserving correctness, coverage, and real spend limits (never mandating paid CI or loosening real spend caps).
- **Separate proving a mechanism from manufacturing fixture state:** Audit slowest tests for setup/call/teardown splits. Hunt fixtures that repeatedly execute full production pipelines, sleep loops, or per-item serial lease/reap transactions solely to synthesize preconditions for unrelated downstream assertions (e.g., statistical scoring or reporting tests).
- **Safe fixture decoupling:** Build bulk fixture state at the nearest trustworthy seam on the real scratch store using valid constraints, roles, and clocks, **while retaining** a real-path end-to-end control for the upstream mechanism itself. Prove differential equivalence (identical stored state, seals, and verdicts between old and new setup) before swapping.
- **Zero weakened oracles:** Never delete real isolation/drift/fresh-schema tests, replace real enforcers with mocks, add test-only production bypass flags (`fsync=False`, skip-auth env vars), or use approximate/asynchronous DB statistics views for exact dirty-state detection.

---

## 5. Two-Part Performance Verification

Never force noisy elapsed-time claims into a brittle single-run determinism check, and never let structural counters replace end-to-end timing for actual performance or speedup claims:
1. **Deterministic offline structural witness:** Assert exact outputs, preserved safety/snapshot semantics (re-homing any concurrency barrier if SQL shape changed), bounded SQL/sync-exchange counts, zero unintended blob opens, and surviving prepared-plan reuse across clean/dirty transitions.
2. **Matched-regime empirical timing:** Follow [optimize](../../optimize/SKILL.md) for stability, interleaved equivalent-work trials, and disclosure.
