# State, Accounting, Durability & Concurrency

Open on demand from [principal-architect](../SKILL.md) when stateful workflows, exact numerics/spend, external side effects, retries, clocks, concurrency, snapshot isolation, or batched persistence are in scope.

---

## 1. Exact Numeric, Spend & Clock Safety

- **Exact representations:** Trace units, currencies, precision, rounding points, NULLs, and serialization end-to-end. Ban IEEE-754 floats (and `Decimal(float)`) in money, rates, quotas, or exact accounting; require integer minor units or fixed `Decimal` with explicit rounding rules.
- **Unknown is never zero:** Ban silent coercions (`or 0`, `COALESCE(cost, 0)`, SQL `SUM()` masking NULLs, or `except: pass` on accounting writes; [diagnose](../../diagnose/SKILL.md), [explicit-states](../../explicit-states/SKILL.md)). Preserve explicit `UNKNOWN` / `UNCERTAIN` states through persistence and reporting.
- **Distinct accounting classes & versioned caps:** Keep incompatible cost/resource classes (e.g., incremental cash spend, attributed pool cost, modeled equivalents) stored and summed separately. Never overwrite historical caps in place when past admissions depend on them; enforce caps atomically at admission.
- **Authoritative clocks:** Use monotonic clocks for local elapsed duration, shared authoritative DB/server clocks (`clock_timestamp()`, never transaction-frozen `now()` or uncalibrated worker wall clocks) for distributed deadlines and cooldowns, and timezone-aware timestamps everywhere.

---

## 2. Crash, Throttling & Retry Durability

Trace the full effect lifecycle and name exact crash-window line pairs:
`authorize → reserve → commit intent → dispatch → receive → record outcome → settle → adopt`

- **Durable intent before irreversible dispatch:** Never trigger an external side effect before its durable accounting/intent record commits; never hold an open DB transaction across external network I/O.
- **Explicit uncertainty on timeouts/crashes:** A timeout or crash after dispatch is `UNCERTAIN`, never "not sent". Require stable idempotency keys, capped backoff with jitter, hard attempt/spend ceilings, and reconciliation before redispatch. Never promise exactly-once external execution without an enforceable external guarantee.
- **Survive post-handler faults:** Trace `except`/`finally` as rigorously as the happy path. Response-parsing failures, secondary accounting errors, or late policy/exposure rejections must **never** roll back or suppress already-incurred charges or rate-limit/429 cooldowns—late policy rejections block *adoption* only.
- **Atomic file publication & fresh restores:** Use temp-file + `fsync` + atomic rename (never in-place overwrites). Verify unreclaimed reservations have tested reclamation and restore points prove freshness against current authority rather than silently reverting committed effects.

---

## 3. Concurrency, Lock Order & Snapshot Isolation

- **Torn-snapshot discipline:** Multi-statement reads under default `READ COMMITTED`, autocommit, or separate pooled connections are a *lead*, not an automatic `P0`. Prove the defect by showing: (1) the promised coherent view, (2) a reachable interleaved committed writer, and (3) the resulting hybrid/impossible view. If no such writer or coherence contract exists, certify `CLEAN @ anchors` (and still check performance in [performance-and-harness.md](performance-and-harness.md)).
- **Coherent read fixes:** Use a single set-oriented statement, `REPEATABLE READ READ ONLY` (or engine equivalent), or an immutable revision pin. Keep fresh authorization checks outside long-lived snapshots when revocation must take effect immediately.
- **Atomic admission & total lock ordering:** Eliminate check-then-act (TOCTOU) races with `SELECT ... FOR UPDATE`, atomic conditional updates, or authoritative unique constraints—never in-memory shared caps. Audit explicit AND implicit lock order (including FK and unique-index locks) across all mutating transactions to prevent deadlocks.
- **Metadata/blob consistency:** Bind content-store/file reads to the exact immutable digest or revision established by the metadata snapshot, and protect shared blobs from deletion while still referenced.

---

## 4. Safe Batching & Multi-Row Mutations

When converting serial per-item loops into set-oriented batched writes for performance:
- Preserve the enclosing transaction, canonical lock order, external-blob verification before publication, stable ID/foreign-key association, deferred constraints, trigger semantics, idempotent conflict handling, and complete rollback on mid-batch failure.
- Prove differential equivalence (identical stored rows, digests, seals, and receipts) against the serial path plus an injected mid-batch fault showing zero partial publication.

---

## 5. Offline Concurrency & Fault Witnesses

- **Real storage, deterministic barriers:** Use scratch instances of the real database/storage engine with two real connections coordinated by deterministic barriers (never timing sleeps). Mock external network transport only.
- **Exhaustive seam checks:** Inject crashes on each side of commit/send, inject rate-limit responses followed by post-handler exceptions and skewed worker clocks, exercise rounding ties / unknown usage / duplicate receipts / concurrent last-unit claims, and verify both rejection of invalid transitions and completion of authorized recovery.
