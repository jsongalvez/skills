---
name: verify
description: Use for golden-path verification/locking for autonomous agents (tiered billing/auth/CRUD checks, CI/guard/anti-skip/--no-verify rules, lean AGENTS.md), proving invariants, closed states, single-source caller-reach audits (proving what each entrypoint loads from its real working directory), minimum-work scoping, or non-grep blast-radius audits — handles these end-to-end alone. Enforces law-before-proof, 3-tier verification + trace conformance, non-vacuous controls, and run-proven audits.
---

# Verify

**Skip when:** isolated copy/styling edits with zero cross-boundary callers or empirical judge calibration.

## 1. Single Source & Minimum-Work Scope
- **Single source & caller reach ([single-source-reach.md](references/single-source-reach.md)):** before locking or editing any critical/shared flow, rule, config, schema, or path, read the source, docs, and tests in full alongside searching copies/callers. **Never trust grep, file counts, systemd `WorkingDirectory` inspection alone, `python3 -c "import ..."` probes, `/tmp` copies alone, or invented flags (`--dry-run`):** for multi-caller paths, run **every** production entrypoint command itself in its own **real production CWD** (e.g. `cd <real-cwd> && strace -e openat <real-cmd>`, isolating live writes/DB creds) plus runtime value/version proof. Dismiss shadow/archived/CWD-only copies as homes; point all callers to **one** shared root-anchored loader (never duplicate path formulas — fix `PYTHONPATH`/package install while keeping each caller's CWD), delete fallback search paths, dead copies, and sole-support fixtures now, and inspect all writers + old records for schema drift. **After repointing, re-run every production entrypoint command itself in its own real CWD** (if verified canonical reach already holds, edit directly without refactoring). Keep `AGENTS.md` lean and pointer-only.
- **Deletion test & selective recheck:** bind contract and smallest proof before viewing fixes. Admit an edit, guard, test, or finding only if deleting it leaves the contract or guarantee broken/unproven on real inputs; drop speculative extras without tickets. After repair, recheck only affected claims.

Done when: shared paths have one owner with real-CWD caller reach proven before/after and dead copies deleted, and kept items pass deletion.

## 2. Explicit 1-to-1 Closed States
- Replace loose flags, nulls, and sentinels with **one closed, mutually exclusive representation** (tagged union/enum with per-state payload) parsed once at the boundary.
- Give `unknown`, `pending`, `stale`, `undecided`, and terminal states distinct variants so none collapses into clean, failed, or retryable; never map a proxy/stale reading to a direct-observation state.
- Put total `(state × event) -> next` transitions in one place, with explicit no-ops on terminal states and handling of unknown variants.

Done when: illegal states are unrepresentable and one place owns transitions.

## 3. Law-Before-Proof, Isolated Statements, & 3-Tier Ladder
- **Law-before-proof & reachable-state leverage:** reject open-ended helper tautology padding. Pin **2–5 high-leverage global/relational laws** (termination, state consistency, compiler ≡ interpreter, conservation) covering maximal reachable states *before* writing proofs/tests — keep the user's stated invariant verbatim as the default (escalate impossibility rather than silently weakening it).
- **Trusted-statement isolation & exploit audit:** isolate the spec/statement file from the prover's editable surface. Audit statements for: (a) vacuous/contradictory hypotheses (`exfalso`), (b) domain/encoding truncation (`Nat` underflow, div/mod by zero, missing bounds), and (c) checker-scope escapes — verify the **elaborated/executed boundary**, not naive source text. Protect guard/lint/hook configs, block skipped tests (`pytest.mark.skip`, `.skip(`) and `--no-verify` bypasses, and require fix-in-error-message denials.
- **3-Tier Verification Ladder + Trace Conformance:** match rigor to state-space risk (never blanket TLA+ on linear CRUD):
  - **Tier 1 (linear/CRUD):** illegal-states-unrepresentable types + seeded E2E.
  - **Tier 2 (multi-step stateful):** stateful/property-based test against recorded real DB/state writes.
  - **Tier 3 (concurrency/distributed/billing/auth):** TLA+/TLC + **trace-to-spec conformance** (`S ∩ T ≠ ∅`) on recorded real runtime/DB writes.
  Use **path-scoped verification triggers** (`owner_files -> spec/e2e_cmd`), never mandatory spec-diff locks (which train dummy whitespace edits).
- **Proof binding (Tier 2/3 only; never Tier 1 CRUD or copy edits):** a green model proves the code only through its binding. Map each modeled state, variable, and atomic action to real `file:line`; check each modeled atomic step is atomic in execution (split `await`, 2-step write, unmodeled writer) or narrow the claim to the proven boundary; state assumptions, finite bounds, uncovered scope, exact verifier command, and the **sync commit** resolved from the checked checkout via `git rev-parse HEAD` (recorded for the current binding and re-run after any edit — never a stale hash or `<sha>` placeholder) ([proof-binding.md](references/proof-binding.md)).

Done when: global laws are isolated/audited, each flow uses its matched tier, and Tier 2/3 claims carry a binding table and bounded claim.

## 4. Non-Vacuous Falsifiability & Living Sync
- **Red is a colour, not a measurement:** verify precondition reachability (`cover`/witness), inject a scratch break **in the formal model/guard itself** (so the verifier/TLC reports the *predicted* invariant violation, not just red code tests) as well as on real code boundaries (never mocks) plus a broken-guard/config negative control proving CI fails when a lock is disabled, confirm each *predicted* violation fires, then restore cleanly. **Replay every formal/TLC counterexample directly against the real code** (not only production traces); never weaken invariants.
- **Living sync:** passing checks prove only the pinned **sync commit** (`git rev-parse HEAD`, re-run after any edit) until intervening commits are classified (no-effect / drift / intended / bug), updated from code first, and re-proven non-vacuous.

Done when: checks failed on seeded breaks, counterexamples replayed, and sync commit is current.

## 5. Non-Grep Blast Radius & Run-Proven Audit
- Treat diffs and assertions (*"Y already handles Z"*) as hypotheses; isolate the **one load-bearing safety fact**.
- Trace non-grep boundaries: wire/HTTP/JSON/cookies, DB migrations/caches/TTL, async/middleware order, pinned 3rd-party source, 2–3-hop consumers (`file:line`).
- **Drop unrun findings:** prove defects with executable runs; grade `claimed < cited < walked < executed code < live system`.

Done when: load-bearing fact and findings carry runs (or explicit **unproven**) with cleared paths listed.
