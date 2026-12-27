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

---

## 3. Honest Statistical Attribution & Sufficiency

- **Never fabricate component attribution:**
  - Do **not** subtract independent marginal percentiles (`p95(A+B) - p95(A)` is not `p95(B)`).
  - Do **not** subtract aggregate CPU from elapsed wall time and label the remainder "DB time" (parallel workers, sleeps, I/O, and scheduler waits overlap).
  - Label source-derived operation counts as **counts**, never as elapsed wall time.
- **Live Bucket-Ceiling Gate (ban blind theoretical budgets):** Never lock a multi-lever optimization plan from theoretical savings estimates before measuring both the **essential-work floor** and a **defensible removable upper bound** on the real substrate in the **same metric, operating regime, and completed-work boundary** as the required cut. For wall-clock caps, account for **critical path and concurrency overlap** (never summing parallel worker CPU or subtracting marginal percentiles). If the measured removable bound cannot close the gap, stop micro-optimization immediately and reframe architecture or cadence; if uncertain, run the cheapest real measurement first.
- **Work elimination before capacity (No-Hardware-Excuse Law):** Compare mechanisms that remove work (narrowing projections, pipelining or consolidating read exchanges, set-oriented batching, avoiding plan/pool churn, decoupling fixture setup) against scheduling or parallelism changes.
  - An isolated matched runner may serve as the frozen representative regime for a verification-loop gate, whereas a quieter host or isolated run remains only a documented **diagnostic control**—never architectural closure—for a contention-sensitive production SLO.
  - Only when measured essential work genuinely exceeds physical hardware ceilings ([optimize](../../optimize/SKILL.md)) should you escalate capacity, admission control, or service-level targets transparently to the owner.

---

## 4. Verification & Feedback-Loop Architecture

Treat test suites, fixtures, and pre-commit/CI loops as first-class engineered systems:
- **Premise & Cadence Audit (before tuning hooks or suites):** Audit whether local hooks (`pre-commit`/`pre-push`) are absorbing absent CI responsibilities or enforcing a static total-suite ceiling that rots as coverage grows. Never default to bumping a static global suite cap or shifting the same single-host bottleneck from `pre-commit` to `pre-push` when live profiling hits an essential-work floor. Replace static total-suite ceilings via an authorized ruling with **per-operation scaling invariants** (bounded query/sync counts, per-endpoint latency, zero leaks), slim local hooks, and full-suite execution on an appropriate authorized cadence/runner—preserving correctness, coverage, and real spend limits (never mandating paid CI or loosening real spend caps).
- **Separate proving a mechanism from manufacturing fixture state:** Audit slowest tests for setup/call/teardown splits. Hunt fixtures that repeatedly execute full production pipelines, sleep loops, or per-item serial lease/reap transactions solely to synthesize preconditions for unrelated downstream assertions (e.g., statistical scoring or reporting tests).
- **Safe fixture decoupling:** Build bulk fixture state at the nearest trustworthy seam on the real scratch store using valid constraints, roles, and clocks, **while retaining** a real-path end-to-end control for the upstream mechanism itself. Prove differential equivalence (identical stored state, seals, and verdicts between old and new setup) before swapping.
- **Zero weakened oracles:** Never delete real isolation/drift/fresh-schema tests, replace real enforcers with mocks, add test-only production bypass flags (`fsync=False`, skip-auth env vars), or use approximate/asynchronous DB statistics views for exact dirty-state detection.

---

## 5. Two-Part Performance Verification

Never force noisy elapsed-time claims into a brittle single-run determinism check, and never let structural counters replace end-to-end timing for actual performance or speedup claims:
1. **Deterministic offline structural witness:** Assert exact outputs, preserved safety/snapshot semantics (re-homing any concurrency barrier if SQL shape changed), bounded SQL/sync-exchange counts, zero unintended blob opens, and surviving prepared-plan reuse across clean/dirty transitions.
2. **Matched-regime empirical timing ([optimize](../../optimize/SKILL.md)):** Run A/A baseline stability and interleaved baseline/candidate trials (`control → candidate → control`) on equivalent completed work, reporting load regime, sample count, measured boundary, tail support, and every known failing run (using an isolated matched runner only where frozen as the representative verification-loop regime, never as a substitute for a contention-sensitive production SLO).
