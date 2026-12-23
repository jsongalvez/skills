---
name: verify
description: Use for golden-path verification, proving invariants, real-CWD caller reach before changing/deleting shared code, non-grep blast-radius audits, or zero-trust audits. Enforces the Proof Ladder, canonical evidence tiers (static < synthetic-real-path < authorized-deployed), 3-tier verification + formal models, non-vacuous negative controls, anti-bypass guards, and fail-closed review gates.
---

# Verify

Prove that a change satisfies its contract for every real caller, at its true evidence tier, with zero silent weakening.

**Skip when:** an isolated trivial local edit with zero cross-boundary callers (handle directly via [minimum-work](../minimum-work/SKILL.md)). Scoping work, deletion tests, review-comment triage, or targeted post-repair rechecks → [minimum-work](../minimum-work/SKILL.md); empirical judge/rubric calibration → [judges](../experiment/references/judges.md); opaque artefacts with no readable source → [reconstruct](../reconstruct/SKILL.md).

**Proof Ladder & Evidence Tiers:** Enforce guarantees on the highest feasible rung: **(1) Derive** impossible states away → **(2) Block** at the true owner boundary (schema, DB, dispatch, client, CI) → **(3) Warn** on heuristic sensors (never proof) → **(4) Prose** only when unenforceable. Tag every verification claim with its exact **evidence tier**—`static` < `synthetic-real-path` < `authorized-deployed`, or `missing`—and **never launder synthetic/mock runs into production claims**.

## 1. Single Source & Real-CWD Caller Reach

Before renaming, editing, or deleting a shared rule, config, price table, constant, path, or schema:
- **Look beyond symbol grep and one language:** check systemd units, crons, CLIs, web servers, hooks, scripts, docs, other repos, dashboards, and stored old-shape records.
- **Prove real-CWD caller reach ([references/caller-reach.md](references/caller-reach.md)):** text search, `python3 -c` probes, `/tmp` copies, and invented `--dry-run` flags miss CWD-relative and shadow copies. Run every production entrypoint in its real working directory (safely isolating live writes/creds) before and after repointing to confirm both path resolution and loaded value/version.
- **Keep one home & delete copies now:** point all callers at one root-anchored loader, delete shadow/fallback copies and sole-support fixtures in the same change, and keep nothing machine-only (commit scripts, hooks, and traps where the next person meets them). Keep cleanup scoped through [minimum-work](../minimum-work/SKILL.md).

## 2. Closed States

Whenever flags, statuses, nulls, timers, retries, or lifecycles govern behavior (or distinct conditions collapse into one default), open [explicit-states](../explicit-states/SKILL.md) to inventory hidden readers/writers, merge action-equivalent modes, and enforce one total transition table.

## 3. Law-Before-Proof, Non-Vacuous Controls, & 3-Tier Ladder

- **Law-before-proof & spec isolation:** pin 2–5 high-leverage global/relational laws *before* writing proofs or tests and keep the stated invariant verbatim (escalate impossibility instead of silently weakening it). Isolate specs from the prover's editable surface and pin a pre-proof hash so specs cannot soften mid-debug.
- **Anti-bypass integrity:** protect guard/lint/hook configs from silent weakening; **block skipped tests** (`pytest.mark.skip`, `.skip(`) and `--no-verify` bypasses; require **fix-in-error-message** denials.
- **Red is a colour, not a measurement:** break the fix, formal model, or guard on purpose in a scratch copy (and test a disabled-guard negative control) to prove the check fails for the *predicted* invariant violation, then restore cleanly. Replay every formal/model-checker counterexample on real code. A mock tests only its caller, never the replaced effect.
- **3-Tier Verification Ladder:**
  - **Tier 1 (linear/CRUD):** illegal-states-unrepresentable types + seeded E2E.
  - **Tier 2 (multi-step stateful):** stateful/property-based tests against recorded real DB/state writes.
  - **Tier 3 (concurrency/distributed/billing/auth):** formal model (e.g., TLA+/TLC or proof assistant) + trace-to-spec conformance on real runtime/DB writes ([references/formal-models.md](references/formal-models.md)).
- **Living sync:** evidence belongs strictly to the checked commit SHA (`git rev-parse HEAD`). After a repair, recheck *only* affected claims per [minimum-work](../minimum-work/SKILL.md).

## 4. Non-Grep Blast-Radius & Zero-Trust Audit

For risky cross-boundary diffs, untrusted claims, security/custody/money changes, or brief assertions ("Y already handles Z"), open [references/audit.md](references/audit.md):
- Read primary diffs, code, logs, and outputs **before** author narratives or prior review threads, and record your independent verdict first (counting one review chain as one witness regardless of reply count).
- Flag every **weakened promise** (raised limit, removed role/test case, skipped check, bypassed layer, `MUST` → `may`) and block.
- Enforce **fail-closed independent review gates** on security, custody, spend-authority, and data-integrity edits. Leave product code untouched during audits unless asked.

## 5. Safe Cleanup Without Losing Decisions

- Verify every statement against live reality; fix or delete false paths, retired tools, unread settings, and superseded rules in the source file itself.
- **Never tidy away** an owner decision, a safety/billing limit, or the rationale explaining why a constraint exists ("nobody mentioned it lately" is not obsolescence).

## Done when
- Shared paths have one owner with real-CWD caller reach proven before/after and dead copies removed (scoped via `minimum-work`).
- State-bearing flows clear `explicit-states`, non-vacuous red-then-green controls ran on the real path (with anti-bypass integrity intact), and Tier 2/3 claims carry binding tables and living-sync SHAs.
- Claims carry true evidence tiers (`static` / `synthetic-real-path` / `authorized-deployed` / `missing`), and risky audits followed `references/audit.md`.
