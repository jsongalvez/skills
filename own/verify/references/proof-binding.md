# Proof binding (Tier 2/3 claims)

Open when a stateful property test or formal model (TLA+/TLC, SMT, Alloy, Lean) is offered as evidence about real code. Skip for Tier 1 CRUD and copy edits: types plus seeded E2E carry those, with no table.

A green model proves the model. It proves the code only as far as this binding holds.

## 1. Binding table & directional approximation ledger

One row per modeled element or nontrivial construct. An element with no real location is a modeling assumption; list it in §4. Classify every correspondence directionally rather than as binary match/mismatch:

- **`exact`** — faithfully reproduces source semantics on the admitted domain;
- **`over`** — over-approximates behaviors (a green proof carries over; a counterexample may be spurious and must be replayed);
- **`under`** — restricts domains, paths, or weak-memory schedules (a green proof downgrades to **no bug found in the model, under assumptions** listing retained scope);
- **`divergent`** — differs in both directions (forces **inconclusive** on source unless proven unreachable on admitted inputs).

| Model element | Kind | Real location | Class & correspondence |
|---|---|---|---|
| `leaseOwner[j]` | variable | `<src/queue/lease.ts:41>` (`leases.owner` column) | `exact` (1-to-1) |
| `Claim(w, j)` | atomic action | `<src/queue/lease.ts:88-97>` | `under` (split: see §2) |
| `Cancelled` | state | `<src/queue/types.ts:12>` (`JobState.Cancelled`) | `exact` (1-to-1) |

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

**Assume-at-the-boundary concurrency protocol:** when the verifier lacks full runtime concurrency or weak-memory semantics, isolate shared objects behind minimal APIs, pin the weakest required boundary guarantee (atomicity, sequential consistency, or linearizability) inside the approved spec, prove sequential units against that contract, and record the exact missing semantics needed to discharge it in §4. Ban hand-waved interleaving prose or ad-hoc memory models.

## 3. 3-part non-vacuity gate & trust-boundary disclosure

A green checker run proves nothing if the state space never moved or proof obligations were bypassed. Before any Tier 2/3 "no bug found" headline, require all three gates:

1. **Safety companion** on the exact same `Pre` (no stuck state, crash, or UB);
2. **Reached-call / terminal witness** (a checked run reaching and returning from the target path);
3. **Domain coverage witness** proving `Pre` covers the real caller domain rather than a degenerate point.

Disclose explicitly:

- **TLA+/TLC reachability & truncation:** report distinct states generated, max depth, and whether `Init`-only checks, `CONSTRAINT`/`ACTION_CONSTRAINT` pruning, depth caps, or `-deadlock` flags truncated the explored graph. Confirm every modeled transition fired (`action coverage > 0`) so vacuous or deadlocked specs cannot pass as proofs.
- **Lean / proof-assistant doubt paths:** audit `#print axioms <theorem>` on the compiled artifact and fail/disclose any `sorry`, `admit`, custom `axiom`, `unsafe`/`implemented_by`, or `native_decide` trust-boundary escape. A proof containing `sorry` or unchecked axioms is `unsupported`, never proven.

## 4. Bounded claim record

Publish the claim with:

- **Assumptions:** fairness, clock, network, DB isolation level, single-writer, and similar.
- **Finite bounds:** e.g. `Workers=3, Jobs=2, MaxRetries=2`, and why a bug is expected to show at those sizes.
- **Uncovered scope:** unbound elements, narrowed actions, truncated state constraints, code paths outside the model.
- **Exact command & frozen spec hash:** the concrete verifier invocation (e.g. `tlc -config Lease.cfg Lease.tla`, never a `<command>` placeholder), the pre-proof frozen spec SHA-256 (`spec_sha256` in `.maintain-verify.json` via `skills-maintain verify-paths --freeze-spec`; any later spec edit requires a new hash + logged reason), plus the broken-model run that made the verifier report the predicted invariant failure (`verify` §4).
- **Sync commit:** the exact commit of the checked checkout (`git rev-parse HEAD`, recorded for the current binding and re-run after any code or model edit — never a stale pre-edit hash or unresolved `<sha>` placeholder). Later commits touching bound files void the claim until they are re-classified (`verify` §4 Living sync).

Done when: every modeled element and writer has a row, each atomic action is shown atomic or the claim is narrowed, TLC/Lean vacuity and axiom boundaries are disclosed, and the claim record names assumptions, bounds, uncovered scope, exact command, and resolved sync commit.
