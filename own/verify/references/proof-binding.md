# Proof binding (Tier 2/3 claims)

Open when a stateful property test or formal model (TLA+/TLC, SMT, Alloy) is offered as evidence about real code. Skip for Tier 1 CRUD and copy edits: types plus seeded E2E carry those, with no table.

A green model proves the model. It proves the code only as far as this binding holds.

## 1. Binding table

One row per modeled element. An element with no real location is a modeling assumption; list it in §3.

| Model element | Kind | Real location | Correspondence |
|---|---|---|---|
| `leaseOwner[j]` | variable | `<src/queue/lease.ts:41>` (`leases.owner` column) | 1-to-1 |
| `Claim(w, j)` | atomic action | `<src/queue/lease.ts:88-97>` | split: see §2 |
| `Cancelled` | state | `<src/queue/types.ts:12>` (`JobState.Cancelled`) | 1-to-1 |

Every writer of a modeled variable in the code needs a row. Find writers by tracing (`verify` §5), not by grep alone: an unmodeled writer (a later `forceRelease`, a cron, a migration) breaks the proof even when the model stays green.

## 2. Atomicity correspondence

For each modeled atomic action, show the code runs it as one indivisible step against every other modeled actor:

- one DB statement or transaction at the needed isolation level, a compare-and-set, or a held lock covering the whole read-decide-write;
- no unprotected `await`, yield, callback, retry, or second persistence call between read and write (an `await` inside a single DB transaction or held exclusive lock is atomic only if no other actor can observe or mutate the intermediate state);
- no other writer can run in between (check queue consumers, admin paths, background jobs).

If a step is split with observable interleaving (for example two separate writes `await release(); await assign()` outside a transaction/lock), do one of:

1. **Fix the code** so the step is atomic, then re-bind; or
2. **Refine the model** into the real sub-steps and re-check; or
3. **Narrow the claim** to exclude the split action or observation boundary explicitly (e.g., "holds only for steady-state reads outside the `Handoff` release->assign window"), and list the split action as uncovered.

Never report the original guarantee while a split stands.

## 3. Bounded claim record

Publish the claim with:

- **Assumptions:** fairness, clock, network, DB isolation level, single-writer, and similar.
- **Finite bounds:** e.g. `Workers=3, Jobs=2, MaxRetries=2`, and why a bug is expected to show at those sizes.
- **Uncovered scope:** unbound elements, narrowed actions, code paths outside the model.
- **Exact command:** the concrete verifier invocation (e.g. `tlc -config Lease.cfg Lease.tla`, never a `<command>` placeholder), plus the broken-model run that made the verifier report the predicted invariant failure (`verify` §4).
- **Sync commit:** the exact commit of the checked checkout (`git rev-parse HEAD`, recorded for the current binding and re-run after any code or model edit — never a stale pre-edit hash or unresolved `<sha>` placeholder). Later commits touching bound files void the claim until they are re-classified (`verify` §4 Living sync).

## 4. Check what the tool actually proved

- **TLC:** retain config, constraints, initial/distinct state counts, depth and action coverage. Show a reachable non-initial transition exercising the claim. Init-only success cannot certify a transition; disclose pruned states and paths. If constraints remove the disputed transition, its guarantee is unverified.
- **Lean:** inspect the elaborated statement, diagnostics and transitive axioms (`#print axioms`). Report assumptions, `sorry`/`sorryAx`, `doubt` checks, unresolved diagnostics or unverified dependencies; withhold proof for any claim relying on a gap. Include an inhabited witness for the disputed hypotheses.

Done when: every modeled element and writer has a row, each atomic action is shown atomic or the claim is narrowed, and the claim record names assumptions, bounds, uncovered scope, exact command, and resolved sync commit.
