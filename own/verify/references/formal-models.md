# Proof Binding for Stateful & Formal Models (Tier 2/3)

Open from [verify](../SKILL.md) when a stateful property test or formal model (TLA+/TLC, Quint, SMT, Alloy, Lean) is offered as evidence about real code. Skip for Tier 1 CRUD and copy edits.

A green model proves the model; it proves the code only as far as this binding holds.

## 1. Freeze Statement & Build Directional Binding Table
Pin 2–5 high-leverage global/relational laws *before* proving, isolate the spec from the prover's editable surface, and record its pre-proof SHA-256 hash (`spec_sha256`). Audit statements for vacuous hypotheses (`exfalso`), encoding truncation (`Nat` underflow, div/mod by zero), and checker escapes on the executed boundary.

Map every modeled variable, state, and atomic action—and **every writer** in the codebase (including crons, admin paths, and migrations)—to exact `file:line` with a **directional correspondence class**:
- **`exact`:** faithfully reproduces source semantics on the admitted domain.
- **`over`:** over-approximates behaviors (green carries over; counterexamples may be spurious and must be replayed).
- **`under`:** restricts domains, paths, or weak-memory schedules (green downgrades to *"no bug found in the model, under assumptions"*).
- **`divergent`:** differs in both directions (forces **inconclusive** on source until fixed or proven unreachable).

## 2. Prove Atomicity Correspondence
For each modeled atomic action, show the code runs it as one indivisible step against every other modeled actor (one statement, CAS, held exclusive lock, or transaction at an isolation level preventing interference—note PostgreSQL's default `READ COMMITTED` allows concurrent commits between statements inside one transaction; an `await`, callback, retry, or second persistence call splits the step unless isolated). If a step is split, either:
1. Fix the code to be atomic and re-bind;
2. Refine the model into the real sub-steps and re-check; or
3. Narrow the claim explicitly to exclude the split window and list it as uncovered.

When a verifier lacks full runtime concurrency/weak-memory semantics, isolate shared objects behind minimal APIs, pin the weakest boundary guarantee (atomicity, sequential consistency, or linearizability) inside the frozen spec, prove sequential units against it, and list the missing discharge semantics in §4.

## 3. Three-Part Non-Vacuity Gate & Trust-Boundary Disclosure
Before any Tier 2/3 "no bug found" headline, require all three gates:
1. **Safety companion** on the exact same `Pre` (no stuck state, crash, or UB);
2. **Reached-call / terminal witness** (a checked run reaching and returning from the target path);
3. **Domain coverage witness** proving `Pre` covers real caller inputs, not a degenerate point.

Disclose explicitly:
- **TLA+/TLC or Quint:** report distinct states explored or simulation runs, maximum depth reached, all caps and restrictions, and confirm every modeled transition fired (`action coverage > 0`). Distinguish sampling from exhaustive checks. For TLC disclose `Init`-only checks, `CONSTRAINT`/`ACTION_CONSTRAINT`, depth caps and disabled deadlock checks (`-deadlock`).
- **Lean / proof assistants:** run `#print axioms <theorem>` on the compiled artifact and fail/disclose any `sorry`, `admit`, custom `axiom`, `unsafe`, `implemented_by`, or `native_decide` trust-boundary escape. A proof with `sorry` or unchecked axioms is **`unsupported`**, never proven.
- **Broken-model check & replay:** inject a scratch break into the model/guard and confirm the checker reports the *predicted* invariant violation; replay every counterexample directly on real code; prefer checking recorded real runtime/DB traces (`S ∩ T ≠ ∅`).

**Tier 2 ↔ 3 bridge — lock-step model-to-code differential property testing:** start the pure state-machine model and real runtime/storage implementation in corresponding states. Feed both the same randomized stream of commands and faults. After each step assert equivalent state and refusal behavior, including what was persisted after a rejection.

## 4. Bounded Claim Record & Living Sync
Publish: **assumptions** (fairness, clocks, isolation level), **finite bounds** and why bugs manifest there, **uncovered scope**, **exact verifier command** (never a placeholder), **frozen `spec_sha256`**, **broken-model output**, and **exact sync commit** (`git rev-parse HEAD`). Prefer a machine-checked spec-binding manifest over prose alone: record `spec_sha256`, bound source paths and `sync_commit`. Have CI or pre-commit verify the spec hash and flag stale proof on any bound file change since `sync_commit`. Any later commit touching bound files voids the claim until classified (`no-effect / drift / intended / bug`), updated from code first, and re-proven non-vacuous.
