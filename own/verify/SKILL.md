---
name: verify
description: Use when proving high-stakes invariants (concurrency, retries, parsers, compilers, billing/auth), auditing diff/PR blast radius beyond grep or verifying code assertions, modeling flags/statuses/lifecycles, editing shared rules/paths/schemas, or scoping edits/tests/findings to minimum work. Enforces single-source ownership, closed 1-to-1 states, law-before-proof with isolated statements, 3-tier verification + trace conformance, non-vacuous controls, and run-proven audits.
---

# Verify

**Skip when:** isolated copy/styling edits with zero cross-boundary callers or empirical judge calibration.

## 1. Single Source & Minimum-Work Scope
- **Single source:** before editing a shared rule, schema, constant, path, or handler, grep all copies and readers. Collapse duplicates onto one canonical owner and **delete replaced code, dead copies, and sole-support fixtures in the same change**. Keep `AGENTS.md` lean and pointer-only.
- **Deletion test & selective recheck:** bind contract outcome and smallest proof before viewing fixes. Admit an edit, guard, test, or finding only if deleting it leaves the contract or a guarantee broken/unproven on real inputs; drop speculative extras without follow-up tickets. After a repair, recheck only affected claims.

Done when: shared facts/paths have one owner with dead copies deleted, and kept items pass deletion.

## 2. Explicit 1-to-1 Closed States
- Replace loose flags, nulls, and sentinels with **one closed, mutually exclusive representation** (tagged union/enum with per-state payload) parsed once at the boundary.
- Give `unknown`, `pending`, `stale`, `undecided`, and terminal states distinct variants so none collapses into clean, failed, or retryable; never map a proxy/stale reading to a direct-observation state.
- Put total `(state × event) -> next` transitions in one place, with explicit no-ops on terminal states and handling of unknown variants.

Done when: illegal states are unrepresentable and one place owns transitions.

## 3. Law-Before-Proof, Isolated Statements, & 3-Tier Ladder
- **Law-before-proof & reachable-state leverage:** reject open-ended helper tautology padding. Pin **2–5 high-leverage global/relational laws** (termination, state consistency, compiler ≡ interpreter, conservation) covering maximal reachable states *before* writing proofs/tests.
- **Trusted-statement isolation & exploit audit:** isolate the spec/statement file from the prover's editable surface. Audit statements for: (a) vacuous/contradictory hypotheses (`exfalso`), (b) domain/encoding truncation (`Nat` underflow, div/mod by zero, missing bounds), and (c) checker-scope escapes — verify the **elaborated/executed boundary**, not naive source text. Protect guard/lint/hook configs, block skipped tests (`pytest.mark.skip`, `.skip(`) and `--no-verify` bypasses, and require fix-in-error-message denials.
- **3-Tier Verification Ladder + Trace Conformance:** match rigor to state-space risk (never blanket TLA+ on linear CRUD):
  - **Tier 1 (linear/CRUD):** illegal-states-unrepresentable types + seeded E2E.
  - **Tier 2 (multi-step stateful):** stateful/property-based test against recorded real DB/state writes.
  - **Tier 3 (concurrency/distributed/billing/auth):** TLA+/TLC + **trace-to-spec conformance** (`S ∩ T ≠ ∅`) on recorded real runtime/DB writes.
  Use **path-scoped verification triggers** (`owner_files -> spec/e2e_cmd`), never mandatory spec-diff locks (which train dummy whitespace edits).

Done when: global laws are isolated/audited and each flow uses its matched tier.

## 4. Non-Vacuous Falsifiability & Living Sync
- **Red is a colour, not a measurement:** verify precondition reachability (`cover`/witness), inject a scratch break or broken-config negative control on real public boundaries (never mocks), confirm the *predicted* violation fires, then restore cleanly. Replay formal counterexamples on real code; never weaken invariants.
- **Living sync:** treat passing checks over changed code as proof of the pinned **sync commit** until intervening commits are classified (no-effect / drift / intended contract / bug), updated from code first, and re-proven non-vacuous.

Done when: checks failed on seeded breaks, counterexamples replayed, and sync commit is current.

## 5. Non-Grep Blast Radius & Run-Proven Audit
- Treat diffs and assertions (*"Y already handles Z"*) as hypotheses; isolate the **one load-bearing safety fact**.
- Trace non-grep boundaries: wire/HTTP/JSON/cookies, DB migrations/caches/TTL, async/middleware ordering, pinned 3rd-party source, 2–3-hop consumers (`file:line`).
- **Drop unrun findings:** prove every defect with an executable run; grade on `claimed < cited < walked < executed code < live system`.

Done when: load-bearing fact and findings carry executable runs (or explicit **unproven**) with cleared paths listed.
