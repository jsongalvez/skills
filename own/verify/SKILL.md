---
name: verify
description: Verify untrusted claims, mock evidence or DB contamination, invariants, CI locks and anti-skip guards. Audit golden paths, real-CWD caller reach and cross-boundary effects; match proof to CRUD, stateful, billing or auth risk.
---

# Verify

**Skip when:** isolated copy/styling or trivial local edits with zero cross-boundary callers (handle directly via `minimum-work`), or empirical judge calibration (use the gauge reference).

## 1. Single Source & Scope Pointer
- For untrusted claims, possible mock substitution or state pollution, and security, custody or integrity edits, open [zero-trust-audit.md](references/zero-trust-audit.md) **before prior reviews**. Label each claim `static`, `synthetic-real-path`, `authorized-deployed` or `missing`. Neither mocks nor fixtures certify production. Invariant edits in those three sensitive areas need independent clearance; unavailable means blocked.
- **Proof ladder:** make invalid states unrepresentable; otherwise block at the effect owner. Warn on heuristics; reserve prose for unenforceable judgment. Prove the chosen boundary, not its reminder.
- **Single source & caller reach ([single-source-reach.md](references/single-source-reach.md)):** before changing a shared flow, rule, schema, config or path, read source, docs and tests in full. Check copies, writers and old records. Run **each actual entrypoint in its real production CWD** with writes and credentials isolated. Trace opened paths and runtime values/versions; grep, service definitions, scratch copies, import probes and guessed flags cannot prove reach. Keep a working canonical loader. Otherwise consolidate into one root-anchored loader, fix packaging without changing CWD, remove fallback searches, dead copies and sole-support fixtures, then repeat every entrypoint check. Keep `AGENTS.md` pointer-only.
- **Scope & targeted recheck:** for contract binding, deletion testing, reviewer findings, cleanup, or post-repair rechecks, open `minimum-work`.

Done when: shared paths have one owner with real-CWD caller reach proven before/after and dead copies deleted, and kept items clear `minimum-work`.

## 2. Closed States Pointer
- Whenever flags, statuses, nulls, timers, retries, or lifecycles govern behavior (or distinct conditions collapse into one default), open `explicit-states` to inventory hidden readers/writers, merge action-equivalent modes, and enforce one total transition table.

Done when: lifecycle/state-bearing flows clear `explicit-states`.

## 3. Law-Before-Proof, Isolated Statements, & 3-Tier Ladder
- **Law-before-proof & reachable-state leverage:** reject open-ended helper tautology padding. Pin **2–5 high-leverage global/relational laws** (termination, state consistency, compiler ≡ interpreter, conservation) covering maximal reachable states *before* writing proofs/tests — keep the user's stated invariant verbatim as the default (escalate impossibility rather than silently weakening it).
- **Trusted-statement isolation & exploit audit:** isolate the spec/statement file from the prover's editable surface. Audit statements for: (a) vacuous/contradictory hypotheses (`exfalso`), (b) domain/encoding truncation (`Nat` underflow, div/mod by zero, missing bounds), and (c) checker-scope escapes — verify the **elaborated/executed boundary**, not naive source text. Protect guard/lint/hook configs, block skipped tests (`pytest.mark.skip`, `.skip(`) and `--no-verify` bypasses, and require fix-in-error-message denials.
- **3-Tier Verification Ladder + Trace Conformance:** match rigor to state-space risk (never blanket TLA+ on linear CRUD):
  - **Tier 1 (linear/CRUD):** illegal-states-unrepresentable types + seeded E2E.
  - **Tier 2 (multi-step stateful):** stateful/property-based test against recorded real DB/state writes.
  - **Tier 3 (concurrency/distributed/billing/auth):** TLA+/TLC + **trace-to-spec conformance** (every recorded trace admitted, not just one match) on recorded real runtime/DB writes.
  Use **path-scoped verification triggers** (`owner_files -> spec/e2e_cmd`), never mandatory spec-diff locks (which train dummy whitespace edits).
- **Proof binding (Tier 2/3):** use [proof-binding.md](references/proof-binding.md) to map each state, variable, writer and atomic action to `file:line`. Verify atomicity across awaits and split writes or narrow the claim. Record assumptions, bounds, uncovered paths, actual exploration, command and sync commit.

Done when: global laws are isolated/audited, each flow uses its matched tier, and Tier 2/3 claims carry a binding table and bounded claim.

## 4. Non-Vacuous Falsifiability & Living Sync
- **Red is a colour, not a measurement:** verify precondition reachability (`cover`/witness), inject a scratch break **in the formal model/guard itself** (so the verifier/TLC reports the *predicted* invariant violation, not just red code tests) as well as on real code boundaries (never mocks) plus a broken-guard/config negative control proving CI fails when a lock is disabled, confirm each *predicted* violation fires, then restore cleanly. **Replay every formal/TLC counterexample directly against the real code** (not only production traces); never weaken invariants.
- **Living sync:** passing checks prove only the pinned **sync commit** (`git rev-parse HEAD`, re-run after any edit) until intervening commits are classified (no-effect / drift / intended / bug), updated from code first, and re-proven non-vacuous.

Done when: checks failed on seeded breaks, counterexamples replayed, and sync commit is current.

## 5. Non-Grep Blast Radius & Run-Proven Audit ([stress-test.md](references/stress-test.md))
- Skip for trivial isolated local edits (no ceremonial report). For risky cross-boundary diffs or brief assertions (*"Y already handles Z"*), open [stress-test.md](references/stress-test.md), isolate the **one load-bearing safety fact**, and trace non-grep boundaries (wire/HTTP/JSON/cookies, DB/caches/TTL, middleware/async order, pinned 3rd-party source, 2–3-hop consumers at `file:line`).
- **Executable repro & 5-part report:** reproduce on real code; give exact command and mark unrun checks unproven. Report (1) behavior change, (2) load-bearing fact and evidence label, (3) findings and runs, (4) affected, cleared and dismissed paths with reasons, (5) cheapest pre-merge check and uncertainty. Leave product untouched.

Done when: findings carry executable repros (or explicit **unproven**), cleared paths and dismissed claims are separated, and cheapest pre-merge check is named.
