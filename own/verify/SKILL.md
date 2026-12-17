---
name: verify
description: Use for golden-path verification, proving invariants, zero-trust/anti-lying audits, real-CWD caller-reach, or non-grep blast-radius audits. Enforces the Proof Ladder, explicit evidence tiers, 3-tier verification + trace conformance, non-vacuous controls, and closed review gates.
---

# Verify

**Skip when:** isolated copy/styling or trivial local edits with zero cross-boundary callers (handle directly via `minimum-work`), or empirical judge calibration (use the gauge reference).

**Proof Ladder & Evidence Tiers:** Enforce guarantees at the highest feasible rung: **(1) derive** impossible states away -> **(2) block** at the true owner boundary (schema, DB, dispatch, client) -> **(3) warn** on heuristic sensors (never proof) -> **(4) prose** only when unenforceable. Tag every verification claim with an explicit **evidence tier** — `static`, `synthetic-real-path`, `authorized-deployed`, or `missing` — and **never launder synthetic/mock runs into production claims**. For adversarial or agent-output audits (atomic claim extraction, scope coverage, sanity bounds, review-chain anchoring, closed review gates), open [zero-trust-audit.md](references/zero-trust-audit.md).

## 1. Single Source & Caller Reach
- **Real-CWD caller reach ([single-source-reach.md](references/single-source-reach.md)):** before locking or editing any critical/shared flow, rule, config, schema, or path, read source, docs, and tests in full alongside searching callers. **Never trust grep, file counts, `WorkingDirectory` inspection, `python3 -c` probes, `/tmp` copies, or invented flags alone:** run **every** production entrypoint command in its own **real production CWD** (e.g. `cd <real-cwd> && strace -e openat <real-cmd>`, isolating live writes/DB creds) plus runtime value/version proof. Dismiss shadow/archived/CWD-only copies as homes; point all callers to **one** root-anchored loader (fix `PYTHONPATH`/package install while keeping each caller's CWD), delete fallback search paths, dead copies, and sole-support fixtures now, and inspect all writers + old records for schema drift. **Re-run every entrypoint in its real CWD after repointing** (if canonical reach already holds, edit directly without refactoring). Keep `AGENTS.md` lean and pointer-only.
- **Scope & targeted recheck:** for contract binding, deletion testing, reviewer findings, cleanup, or post-repair rechecks, open `minimum-work`.

Done when: shared paths have one owner with real-CWD caller reach proven before/after, dead copies deleted, and kept items clear `minimum-work`.

## 2. Closed States Pointer
- Whenever flags, statuses, nulls, timers, retries, or lifecycles govern behavior (or distinct conditions collapse into one default), open `explicit-states` to inventory hidden readers/writers, merge action-equivalent modes, and enforce one total transition table.

Done when: lifecycle/state-bearing flows clear `explicit-states`.

## 3. Law-Before-Proof, Isolated Statements, & 3-Tier Ladder
- **Law-before-proof & reachable-state leverage:** reject tautology padding. Pin **2–5 high-leverage global/relational laws** (termination, state consistency, compiler ≡ interpreter, conservation) covering maximal reachable states *before* writing proofs/tests — keep the stated invariant verbatim as default (escalate impossibility rather than silently weakening it).
- **Trusted-statement isolation & spec freeze:** isolate the spec from the prover's editable surface and pin its pre-proof hash (`spec_sha256` via `skills-maintain verify-paths`) so specs cannot silently weaken mid-debug. Audit statements for vacuous hypotheses (`exfalso`), encoding truncation (`Nat` underflow, div/mod by zero), and checker escapes on the **executed boundary**. Protect guard/lint/hook configs, block skipped tests (`pytest.mark.skip`, `.skip(`) and `--no-verify` bypasses, and require fix-in-error-message denials.
- **3-Tier Verification Ladder + Trace Conformance:** match rigor to state-space risk (no blanket TLA+ on linear CRUD):
  - **Tier 1 (linear/CRUD):** illegal-states-unrepresentable types + seeded E2E.
  - **Tier 2 (multi-step stateful):** stateful/property-based test against recorded real DB/state writes.
  - **Tier 3 (concurrency/distributed/billing/auth):** TLA+/TLC + **trace-to-spec conformance** (`S ∩ T ≠ ∅`) on recorded real runtime/DB writes.
  Use **path-scoped verification triggers** (`owner_files -> spec/e2e_cmd`), never mandatory spec-diff locks.
- **Proof binding (Tier 2/3 only; [proof-binding.md](references/proof-binding.md)):** map every modeled state, variable, writer, and atomic action to real `file:line` using directional classes (`exact`/`over`/`under`/`divergent`); prove atomicity or isolate shared concurrency behind an explicit boundary contract; satisfy the 3-part non-vacuity gate (safety companion + reached-call witness + domain coverage); disclose assumptions, bounds, uncovered scope, verifier command, and exact **sync commit** (`git rev-parse HEAD`).

Done when: global laws are isolated/audited, each flow uses its matched tier, and Tier 2/3 claims carry a binding table, evidence tier, and bounded claim.

## 4. Non-Vacuous Falsifiability & Living Sync
- **Red is a colour, not a measurement:** verify precondition reachability (`cover`/witness), inject a scratch break **in the formal model/guard itself** (confirming the verifier reports the *predicted* invariant violation) and on real code boundaries (never mocks) plus a broken-guard/config negative control proving CI fails when a lock is disabled, then restore cleanly. **Replay every formal/TLC counterexample directly against real code**; never weaken invariants.
- **Living sync:** passing checks prove only the pinned **sync commit** (`git rev-parse HEAD`) until intervening commits are classified (no-effect / drift / intended / bug), updated from code first, and re-proven non-vacuous.

Done when: seeded breaks fail as predicted, counterexamples replayed, and sync commit is current.

## 5. Non-Grep Blast Radius, Zero-Trust Audit, & Run-Proven Report
- Skip for trivial isolated local edits (no ceremonial report). For risky cross-boundary diffs, untrusted claims, or brief assertions (*"Y already handles Z"*), open [stress-test.md](references/stress-test.md) and [zero-trust-audit.md](references/zero-trust-audit.md), isolate the **load-bearing safety fact**, and trace non-grep boundaries (wire/HTTP/JSON/cookies, DB/caches/TTL, middleware/async order, pinned 3rd-party source, 2–3-hop consumers at `file:line`).
- **Executable repro & 5-part report:** require untouched-tree native replay for `bug confirmed` (copy-only or missing-detector stays `bug suspected`; see [zero-trust-audit.md](references/zero-trust-audit.md) for outcome labels and paired `agreed`/`disagreed`/`failed-to-run` tallies), tagged by evidence tier (`static < synthetic-real-path < authorized-deployed`; unverified = `missing`). Report: (1) behavioral delta, (2) load-bearing safety fact + evidence tier, (3) verified findings & runs, (4) affected vs cleared paths + dismissed claims (`disproven` vs `unsupported`), (5) cheapest pre-merge check & residual uncertainty. Leave product code untouched.

Done when: findings carry executable repros and evidence tiers (or explicit `missing`/`unsupported`), cleared paths and dismissed claims are separated, and cheapest pre-merge check is named.
