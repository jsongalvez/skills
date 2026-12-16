---
name: explicit-states
description: Model or review status flags, nulls, retries, leases, timers, lifecycle gates and phase-dependent pipelines where history changes behavior or defaults collapse distinct outcomes.
---

# Explicit States

**Skip when:** genuinely continuous numeric calculations (thresholds, moving averages, pure stateless transforms) or throwaway exploration whose modes are not yet known.

Leaving a lifecycle implicit across scattered booleans, nulls, defaults, and side writers lets impossible combinations exist, collapses missing/stale readings into clean outcomes, and wakes terminal runs on late events. Reify that model into one closed, 1-to-1 state and transition authority enforced at the boundary.

## 1. Inventory Hidden State, Proxies, Readers, & Writers
- List every boolean flag, status column, nullable attribute, counter, sentinel, proxy (silence, zero count, missing error, exit code), and branch condition that changes what is true or allowed over time.
- Trace **every reader and writer** across all processes, crons, workers, migrations, and status views (real-CWD caller reach) — hidden side writers (e.g. a reconciler flipping a flag directly in the DB) break any state model that ignores them.

Done when: every branch-driving condition has a row naming all readers and all writers (including background/cron writers).

## 2. Enumerate Real, Action-Changing States
Partition reality into a **closed** set of named states where two states stay separate **if and only if** they require a different action or guarantee:
- Make terminal results typed variants with their required evidence. Keep `reserved` distinct from spent and `unknown` distinct from zero or success. Separate pending, stale, undecided and hard-exhausted when their remedies differ.
- Check each signal against the action it authorizes: a proxy, estimate, stale timestamp, or missing reading stays in its own state and **never** maps to a direct-observation outcome (e.g. a cron timeout never backfills `is_done=1` as `succeeded`, and migrating ambiguous legacy rows without worker proof must map them to `unknown`/`stale`, never `succeeded`).
- **Merge action-equivalent modes:** drop or collapse labels/lanes that execute identical handlers, retries, timeouts, and guarantees so mode proliferation never hides real invariants.

Done when: every real condition maps to one named state carrying a distinct action/guarantee, proxies never upgrade to outcomes, and action-equivalent modes are merged.

## 3. Tighten to 1-to-1 Boundary Representation
- Replace independent flags and optional fields with one mutually exclusive representation (tagged union, enum with per-state payload, or DB `CHECK`/discriminated schema) carrying only the fields valid in that state.
- Parse external/raw inputs once at the boundary into that representation; downstream code and status views consume the parsed state directly instead of re-checking raw flags.

Done when: illegal flag combinations are unrepresentable and downstream consumers read only the parsed state.

## 4. Define the Total Transition Table in One Place
Put every legal move `(state × event) -> next_state` and guard in **one** authoritative transition function or table (never caller-supplied arbitrary target states):
- Explicitly specify **duplicate**, **late**, **out-of-order**, **forbidden**, and **terminal-state** events (e.g., `cancel` on a terminal state is an explicit no-op that never queues a wake/retry; late worker completion after `cancelled` is rejected/ignored, never overwrites to `succeeded`).
- Reject unknown variants. Check expected head or lease generation atomically with the update; a stale writer cannot settle a newer attempt.

Done when: one authoritative table owns all transitions, terminal states have no unintended outgoing moves, and duplicate/late/forbidden events have explicit outcomes.

## 5. Enforce on Strongest Layer & Prove Invalid Moves on Real Path
- Enforce the closed states and transitions on the highest machine-sensed layer on the system's **actual** storage/runtime engine (do not swap SQLite for another engine unasked): compile-time exhaustiveness > DB `CHECK`/trigger/schema > guard > script. Never let a state-pair trigger permit `running -> succeeded` without the required completion event/evidence.
- **Real-path invalid-state / forbidden-event check:** run a concrete test exercising at least one invalid state (or forbidden backfill) and one out-of-state/late event through the real boundary/transition path.
- For concurrency, lease, append or restart paths, construct an independent bounded finite-state oracle. State actor, event and depth bounds; enumerate interleavings. Show a reachable valid completion and rejection of adjacent invalid steps (e.g. stale completion after renewal). Compare actual persisted results to the oracle, including unchanged state after rejection. Report uncovered schedules.
- Derive status views from the same canonical state authority.

Done when: invalid combinations and forbidden transitions are blocked on the real path and status views derive from the same state authority.
