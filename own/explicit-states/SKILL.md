---
name: explicit-states
description: Use for flags, statuses, nulls, timers, retries, leases, rate limits, quota exhaustion, or lifecycles where distinct conditions collapse into defaults. Inventories all readers/writers, enforces closed 1-to-1 state representations and one total transition table on the actual storage engine, proves invalid transitions fail on the real path, and runs bounded finite-state oracles on concurrent/crash seams.
---

# Explicit States

Leaving a lifecycle implicit across scattered booleans, nulls, defaults, and side writers lets impossible combinations exist, collapses missing or stale readings into clean outcomes, and wakes terminal runs on late events. **Derive impossible states away** into one closed, 1-to-1 state and transition authority enforced at the boundary.

**Skip when:** genuinely continuous numeric calculations (thresholds, moving averages, pure stateless transforms) or throwaway exploration whose modes are not yet known.

## 1. Inventory Hidden State, Proxies, Readers, & Writers

- List every boolean flag, status column, nullable attribute, counter, timestamp, lease, exit code, and sentinel proxy (silence, empty list, zero count, missing error) that changes what is true or allowed over time.
- Trace **every reader and writer** across all processes, workers, scheduled jobs, cleanup scripts, migrations, and status views ([caller reach](../verify/references/caller-reach.md)). One forgotten side writer (e.g., a reconciler flipping a DB flag directly) defeats any state model that ignores it.

## 2. Enumerate Real, Action-Changing States

Partition reality into a **closed** set of named states where two states remain separate **if and only if** they require a different action or guarantee:
- Keep these distinct so unresolved outcomes **never** default to zero, clean, `succeeded`, or `retryable`:
  - `unknown`, `missing`, `stale`, or `estimated` (vs. fresh direct observation);
  - `reserved` and `pending` (work claimed or completed but not yet accepted);
  - `undecided` (judge/check timed out or returned unusable output);
  - short transient rate limit (wait + retry) vs. `hard-exhausted` quota (never retry same provider; stop and preserve resume state);
  - **typed terminal states** (`succeeded`, `failed`, `cancelled`, `gave_up`).
- **Proxies never upgrade to outcomes:** a cron timeout never backfills `is_done=1` as `succeeded`; migrating ambiguous legacy rows without worker proof maps them to `unknown`/`stale`, never `succeeded`; a missing cost is `unknown`, never `0`. Before irreversible or high-stakes actions, require a fresh direct reading.
- **Merge action-equivalent modes:** collapse labels/lanes that run identical handlers, retries, timeouts, and guarantees so mode bloat never hides real invariants.

## 3. Tighten to 1-to-1 Boundary Representation

- Replace independent flags and optional fields with one mutually exclusive representation (tagged union, typed enum with per-state payload, or DB `CHECK`/discriminated schema) carrying only the fields valid in that state.
- Require **expected-head / compare-and-swap checks** on state mutations so stale writers cannot overwrite newer transitions.
- Parse external/raw inputs once at the boundary into that representation; downstream code and status views consume the parsed state directly instead of re-checking raw flags.

## 4. Define One Total Transition Table

Put every legal move `(state × event) -> next_state` and guard in **one** authoritative transition function or table—callers submit events and never set arbitrary target states directly:
- Specify **duplicate**, **late**, **out-of-order**, **forbidden**, and **terminal-state** events explicitly (`cancel` on a terminal state is an explicit no-op that never queues a wake/retry; late worker completion after `cancelled` is rejected/ignored and never overwrites to `succeeded`).
- Route unrecognized events or variants to an explicit loud rejection rather than falling through to a default.
- Bound retries explicitly and define which terminal state follows retry exhaustion.

## 5. Enforce on Actual Engine & Prove Invalid Moves on Real Path

- Enforce closed states and transitions on the highest machine-sensed layer of the system's **actual storage/runtime engine** (never swap SQLite or another engine unasked): **compile-time exhaustiveness > DB `CHECK`/trigger/expected-head CAS > guard > script**. Never let a state-pair trigger permit `running -> succeeded` without the required completion event/evidence.
- **Bounded finite-state oracle (concurrency, lease, append, restart seams):** for concurrent or crash-recoverable seams, run a small bounded finite-state oracle (or model check) over short event sequences proving both **(a) a reachable valid path** to terminal completion and **(b) rejection of adjacent invalid transitions** (double-claim, stale-head append, post-terminal wake, duplicate lease expiry).
- **Real-path negative test:** exercise at least one invalid state/backfill and one out-of-state/late event through the real storage and transition path.
- **Derive dashboards/status from the same authority:** never reconstruct status from raw flags in UI or reporting layers.

## Done when
- Every state-bearing field/proxy maps all readers and writers (including background jobs), every real action-changing condition has its own name, proxies never upgrade to outcomes, and action-equivalent modes are merged.
- Illegal combinations are unrepresentable, mutations check expected head/state, and one total transition table handles duplicate, late, terminal, and unrecognized events.
- Invalid states and forbidden transitions fail on the real storage/runtime path, concurrent/lease/restart seams pass a bounded finite-state oracle, and status views derive directly from the canonical state authority.
