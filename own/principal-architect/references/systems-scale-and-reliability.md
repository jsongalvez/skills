# Systems Scale & Reliability

Open on demand from [principal-architect](../SKILL.md) **only** when a proposed change makes a user outcome depend on a new or changed distributed boundary or an evidenced service-capacity/recovery limit: another independent writer, replica, shard, or failure domain; a shared cache, queue, or downstream dependency whose pressure alters authority, freshness, or useful work; or old and new versions/data coexisting across a live rollout or rollback. Name the affected path and promise, and open **only** the matching section(s).

**Skip completely and record nothing** for pure libraries, ordinary local CLIs, single-node tools, and routine single-database CRUD with none of the affected boundaries below (even when multiple stateless app copies serve one database). Neither a fashionable technology name, an existing replica, nor speculative future growth triggers this reference.

Local durability, trust/custody (`ZERO`/`LIVE`/`UNKNOWN`), and live-consumer contracts still bind via [principal-architect](../SKILL.md) and its sibling references. A single-node service with an already-binding shared admission bottleneck or live mixed-version state transition enters **only** §7 or §8; a library's public API compatibility stays in [boundaries-and-deletions.md](boundaries-and-deletions.md); local queued or staged work with no distributed boundary uses [flow sizing](performance-and-harness.md#flow-sizing-for-queued-or-staged-work) alone. Verify affected falsifiers offline on isolated scratch instances with deterministic barriers and injected faults ([fault witnesses](state-accounting-and-durability.md#5-offline-concurrency--fault-witnesses)) during implementation/merge verification, or bind them as `NOT RUN` offline `Done when` gates at `design` scope; never launder an unrun check as `PASS`.

---

## 1. Capacity & Recovery Envelope Before Topology

Before choosing a distributed topology, bound sustained and peak arrivals by operation class, burst duration, active working set (not just total disk bytes), retained logical vs. physical storage (indexes, WAL, compaction/rebuild headroom, fault-domain backups), per-path network traffic (including replication and rebuild amplification), and separate CPU and IOPS dimensions under the named failure and maintenance regime.

- **Beat a competent simple baseline:** Compare a multi-node topology against a competent single-node, better-layout, or batched alternative on *useful work under the same hard obligations*. Scaling out from an inefficient baseline proves nothing.
- **Separate data loss from recovery time:** Compare backup/restore against standing redundancy using acceptable data loss (RPO), time to restore **validated service** (RTO: detect, decide, restore or catch up, warm, route), and lifecycle cost. Replication copies deletions and corruption, so it is neither a backup nor proof of failover.
- **Failure mode:** Adopting distributed complexity from "fits disk so fits node" or unmeasured baselines, or mistaking replication for tested recovery.
- **Falsifier:** Measure the binding resource under a representative workload mix ([optimize](../../optimize/SKILL.md)) and run a timed restore/failover drill under the real fault assumption proving both data-loss and validated-service recovery bounds; stop at the simpler baseline if it meets the same obligations at lower lifecycle cost.

---

## 2. Workload Asymmetry, Hot Keys & Write-Side Amplification

Profile work across `operation × tenant/key × payload size`, explicitly capturing the hottest keys and shifting popularity rather than averages. Query plans and `N+1` stay in [performance-and-harness.md](performance-and-harness.md); skip when ordinary single-DB CRUD has no independently amplifying path.

- **Charge amplification where it lands:** Compare direct query, same-store derived projection, cached partial projection, and async copy under the *same freshness and correctness contract*—charging storage, push fan-out (`source writes × recipient distribution`), lookup/merge/miss work on pull, re-index/backfill churn, invalidation, ordering, and lag rather than read latency alone.
- **Separate application fan-out from storage amplification:** Account for physical read, write, and space amplification (such as secondary indexes blocking cheap in-place/heap updates, or LSM compaction debt and write stalls) under sustained mixed load, not short write-only benchmarks that hide deferred merge cost.
- **Failure mode:** Fast mean read latency masking a hottest-key/publisher fan-out collapse or write-lane stalls during compaction and re-indexing.
- **Falsifier:** Sustained mixed read/write run with hottest-key skew and high-fanout writes executed through compaction/rebuild churn under effective runtime roles, measuring tail latency and physical I/O/space amplification against unchanged freshness and correctness gates.

---

## 3. Cache Freshness Authority & Origin Survival

Use the smallest cache tier that removes real repeated work: process-local L1 is fragmented and cold on restart; shared L2 pools hits but adds its own latency, availability, and custody failure domain; edge caches require explicit representation/vary scope. Key authority and causal cuts stay in [isolation-and-storage.md](isolation-and-storage.md#3-causality--noninterference). Skip pure in-memory memoization with no shared origin or freshness contract.

- **Bound age from the source, not from fill:** Expiry measured from *fill time* does not bound time since *authoritative mutation* and cannot stop a delayed refill from resurrecting an overwritten value. Bound staleness by source version/age or authoritative revalidation, and reject stale refills by generation (or bypass the cache) on fresh paths.
- **Survive cache loss and negative faults:** Coalesce concurrent misses and bound waiters and refill work at the **constrained origin's scope** (process-local singleflight still floods the origin across a fleet), and define leader-error behavior. Cache authoritative absence separately with short policy-bound expiry/invalidation—never convert transient or unauthorized errors into authoritative absence ([explicit-states](../../explicit-states/SKILL.md)).
- **Failure mode:** Origin meltdown on cold start, restart, or synchronized expiry (losing a 95% hit ratio sends ~20× steady traffic to the origin before coalescing or shedding), stale refill resurrection after invalidation, or negative-caching transient faults into false "not found" responses.
- **Falsifier:** Pause an older refill across a newer write and invalidation, then empty or expire hot entries at unchanged offered load; prove bounded origin load, zero stale resurrection, and explicit degradation rather than warm hit ratio alone.

---

## 4. Partition Locality, Scatter-Gather & Live Ownership Moves

Choose partition keys by *join, transaction, and lookup locality*, maximum per-key/per-shard work (not median bytes or shard count), and movement cost. Hash keys spread independent point keys but do not split one hot logical key; range keys aid bounded scans and colocation but concentrate monotonic write frontiers. Trust/custody separation stays in [isolation-and-storage.md](isolation-and-storage.md); atomic shared-cap enforcement stays in [state-accounting-and-durability.md](state-accounting-and-durability.md).

- **Bound scatter and expose process-local state:** Cap shard fan-out and concurrent subrequests on primary paths where independent or correlated shard tail misses compound. Before running more than one replica, inventory in-memory locks, rate caps, sessions, timers, job registries, and idempotency tables—each covers one process until restart unless backed by a shared authority.
- **Pin single-writer authority through live data moves:** Copy a consistent base, catch up committed changes, verify source/target equivalence at a witnessed watermark, and cut over one write authority via routing generation while rejecting or redirecting stale routers before mutation. State what preserves rollback after the first post-cutover write, keep old placements until readers, queues, and rollback obligations clear, and never infer uninterrupted writes from an "online" label. Use §5's effect-side fencing—not router TTL—where ownership can overlap.
- **Failure mode:** Adding shards without removing hot-key or multi-key scatter, broken invariants across replicas from process-local state, or split-brain writes during resharding or migration.
- **Falsifier:** Hottest-key and multi-shard correlated-fault tail test; two-replica plus restart test for process-scoped state; cutover trace exercising stale and current routes, in-flight mutations, and rollback after the first post-cutover write.

---

## 5. Observable Consistency & Effect-Side Fencing

Specify consistency per `operation × failure mode`—never by CAP slogans or generic vendor labels. Local clocks and DB snapshots stay in [state-accounting-and-durability.md](state-accounting-and-durability.md).

- **Bind observable contracts and failover behavior:** State what acknowledgment promises (receipt, durable flush, or applied/visible state), which replicas may answer, tolerated staleness, and partition behavior (fail, wait, reroute, or explicitly labeled stale/degraded result). Name required client guarantees (read-your-writes, monotonic reads across replica switches, causal ordering) and an explicit domain conflict rule (never silently accept wall-clock last-writer-wins; per-key linearizability does not provide multi-key transaction isolation). Use a session/watermark lower bound rather than sticky routing alone when failover must preserve monotonicity.
- **Fence effects atomically at the recipient:** Election or lease expiry governs liveness (when another worker may start); it does not stop a paused predecessor or an in-flight message. Attach an authority-issued monotonic generation/epoch to every protected remote effect and check it **atomically at the effect recipient**. When immediate revocation is required, install the new acceptance floor at the recipient before activating the successor (a max-seen counter alone leaves a pre-first-call gap). Prefer an existing transactional or consensus authority over a custom leader protocol.
- **Failure mode:** Vanishing acknowledged writes or regressed reads after replica switch/failover, silent data loss under concurrent conflicts, or a paused holder committing stale mutations after ownership transferred.
- **Falsifier:** Lagged-replica, replica-switch, and failover/promotion trace against §1's recovery target; paused-old-holder vs. new-owner race—including before the new owner's first effect—proving atomic rejection of the stale generation, completion of the current generation, and monotonic epoch preservation across rollback.

---

## 6. Cross-Owner Atomic Publication & Semantic Recovery

Collapse into one local transaction whenever immediate all-or-nothing atomicity is required. Single-operation intent, uncertainty, and retries stay in [state-accounting-and-durability.md](state-accounting-and-durability.md#2-crash-throttling--retry-durability); single-writer ownership stays in [boundaries-and-deletions.md](boundaries-and-deletions.md).

- **Eliminate dual-write windows:** When a committed state change promises publication to another store or broker, commit state and publication intent atomically under one authority (transactional outbox or verified committed-log CDC carrying durable identity and ordering), paired with a retryable relay, explicit checkpointing, log-retention exhaustion recovery/reconciliation, and consumer deduplication coupled to the effect (never "exactly-once" slogans or two writable truths). Do not add a message bus or broker unless earned ([contract early, machinery when earned](boundaries-and-deletions.md#3-contract-early-machinery-only-when-earned)).
- **Bound multi-step workflows honestly:** Only where interim states are semantically legal, separate compensatable prefix steps (semantic reversal preserving concurrent valid writes—never restoring an old physical snapshot), the irreversible pivot, and resumable/reconcilable suffix steps. If immediate cross-store atomicity is genuinely required and cannot be collapsed, account for prepared-transaction lock retention, coordinator failure blocking, and recovery rather than treating compensation or a naive 2PC wrapper as non-blocking atomicity.
- **Failure mode:** Lost or phantom publications on crash between commit and send, corrupted state from interleaving-unsafe compensation, or wedged locks from unresolved prepared transactions.
- **Falsifier:** Crash seams between commit/send and broker-accept/checkpoint plus duplicate and out-of-order consumer delivery; pre-pivot abort with an intervening concurrent write (compensates without clobbering) and post-pivot pause (resumes cleanly or enters explicit unresolved reconciliation).

---

## 7. Overload Containment, Destination Budgets & Service SLIs

Limits here protect failure behavior, not normal-path performance: remove wasted work first ([work elimination](performance-and-harness.md#3-honest-statistical-attribution--sufficiency)) and size queues via [flow sizing](performance-and-harness.md#flow-sizing-for-queued-or-staged-work).

- **Admit only work that can finish in time:** Bound admission, in-flight work, and queue age at the **constrained resource or destination** (a rate+burst meter bounds neither concurrency nor queue age). Propagate remaining deadlines and backpressure so callers slow down and downstream stops expired or canceled work early. Prefer truthful early reject, defer, or labeled degradation for contractually droppable interactive work; never silently drop accepted durable, billing, or recovery work.
- **Budget retries per destination, isolate shared resources, and separate probes:** Retry or hedge at one owning layer or under one accounted end-to-end budget with **per-destination/per-shard headroom**, remaining deadline, idempotency, and bounded jitter (three total attempts across five layers can multiply to 243 leaf calls, and a small fleet-wide retry percentage can still flood slow hosts). Verify bulkheads at *shared* pools, threads, and queues, and cap recovery/breaker probes to avoid synchronized herds. Keep **readiness** (stop routing new traffic) distinct from **liveness** (restart only unrecoverable processes—never restart healthy capacity because an optional dependency failed or load spiked).
- **Observe user-visible SLIs and cross-boundary correlation:** When a service carries an agreed objective, measure user-visible outcomes with explicit denominator and window (separating on-time, eventual, rejected, and degraded results) and reconcile retry and queue counters against it. Across affected boundaries, propagate standard correlation IDs with trust-boundary redaction (excluding secret/identity baggage); sampled traces are diagnostic, never an SLI denominator or billing record. Evidence format and record hygiene stay in [observability](../../observability/SKILL.md).
- **Failure mode:** Fleet-wide retry caps flooding a slow host or shard, deep queues burning constrained workers on already-expired deadlines, liveness probes triggering restart cascades under load, or optional-dependency failures starving critical paths.
- **Falsifier:** Slow one destination under both even and skewed traffic, verifying per-destination retry caps, pre-deadline shedding ahead of constrained workers, preserved healthy-path and durable-work completion, probe stability, and herd-free re-admission—paired with a short-burst positive control that drains normally without false shedding.

---

## 8. Live Mixed-Version Rollout, Drain & Rollback Floor

Skip when every affected store is verified [`ZERO`](../SKILL.md#2-intake--per-store-data-custody-gate) and no old process, reader, or queued item can meet the new version ([delete compatibility paths](boundaries-and-deletions.md#5-proactive-deletion-sweep-complete-honest-non-distracting)). Execution rollback mechanics stay in [execute-safely](../../execute-safely/SKILL.md).

- **Expand → migrate/verify → activate → contract:** Inventory every reachable reader, writer, queued/cached/on-disk record, and the **oldest safe rollback floor** (never assume an arbitrary `N±1` band). Ship dual-compatible readers first (preserving unknown additive fields on writeback when promised), verify lagging cohorts upgraded or are safely excluded, then activate new writers. Keep backfills resumable and observable, and contract old paths only after live consumers, retained records, queued work, and rollback obligations clear.
- **Prove rollback on bytes already written, drain in-flight work, and bound shared exposure:** A feature flag stops new effects after observed propagation; it cannot rewind incompatible bytes already written. Separate endpoint withdrawal from bounded in-flight drain plus forced-shutdown handling (finish or safely requeue). A traffic switch rolls back only if the rollback floor can read and serve **new-version state already persisted**; past an irreversible format commit, specify forward recovery rather than promising rollback past the floor. When staged exposure (canary or blue/green) is warranted, compare candidate against a contemporaneous control by affected cohort, predeclare stop/revert triggers, and bound mutations to shared stores (a small traffic slice can still corrupt global state).
- **Failure mode:** Clean single-version upgrade and downgrade pass in isolation, yet a mixed fleet or post-write rollback breaks on newly written bytes, forced shutdown drops in-flight work, or an unisolated canary corrupts shared state.
- **Falsifier:** Mixed-fleet compatibility trace covering `old write → new read`, `new write → rollback-floor read`, old-writer round-trip preservation or proven exclusion, endpoint withdrawal plus graceful drain and forced kill mid-job, and explicit rollback verification after new-version writes persist.
