---
name: minimum-work
description: Use when scoping or reviewing code, guards, tests, refactors, cleanup, reviewer findings, or targeted post-repair rechecks. Applies the deletion test, enforces file/LOC caps and structural simplification, prunes dead paths, and rechecks only affected claims.
---

# Minimum Work

**Skip when:** a concrete, unambiguous 1-line typo/constant edit or direct lookup — stay on the fast path (`principles`) and state the exact edit and targeted check immediately.

Admit every piece of necessary work and nothing beyond it. Every proposed edit, guard, test, shim, dependency, or reviewer finding enters as a **claim**, never as a verdict.

```text
contract <- requested outcome + preserved guarantees + smallest acceptance proof (bound before viewing fixes)
while exists claim c: deleting c leaves contract or preserved guarantee broken or unproven
    do c ; prove c
halt ; report
```

*Provisional loop fuse:* when a review loop repeats, stop at 3 rounds (provisional, unmeasured — never treat as universal without local measurement) and report open items; reject claims raised in round `n+1` that were already visible in round `n`.

## 1. Bind Contract, Preserved Guarantees, & Caps First
- Derive the requested outcome, preserved guarantees, and smallest acceptance proof directly from the request **before** weighing any proposed fix or refactor.
- **Respect repo file/LOC caps:** enforce active file-count, LOC, and ratchet budgets; omit mechanisms not required by the contract. Check every cap, threshold, or pass mark against limit authority (cite owner quote, contract, policy, or local measurement — otherwise omit).

Done when: requested outcome, preserved guarantees, active file/LOC caps, and smallest proof are written independently of any proposed mechanism.

## 2. Apply the Deletion Test to Every Claim & Finding
Test each planned edit, guard, test, shim, dependency, or reviewer finding: *does deleting it leave the contract or a preserved guarantee broken or unproven on actual inputs?*
- **Admit necessary work regardless of label:** derive severity from the contract, never from the reviewer's label — keep a finding labeled "optional" or "nit" whenever it exposes a real broken guarantee or reproducible defect on actual inputs.
- **Reject speculative extras & appearance padding cleanly:** drop *nice-to-have*, *just-in-case*, future-proofing suggestions, and **speculative tests, shims, or dependencies added for appearances** with at most one brief report line and **zero follow-up tickets or separate-PR proposals**.
- **Permanent test bar:** a contract proof may be a one-off run; permanent regression tests belong in the suite only when the failure costs resources or record/contract integrity and structure cannot eliminate it.

Done when: every admitted item names the exact contract/guarantee it settles, and speculative extras/shims/tests are dropped cleanly with zero speculative tickets.

## 3. Preserve Contract Integrity & Structural Simplification Check
- Keep incidental build, debug, or environment steps separate from delivered product behavior. Never expand scope to rescue one run, and never weaken required behavior or tests to hide a limitation; report capability or proof gaps plainly.
- **Structural simplification check:** before closing a change or review, flag and simplify three concrete complexity traps without inventing new abstractions:
  1. **Spaghetti ad-hoc conditionals** bolted onto shared flows (replace with data-driven dispatch or clear boundary separation);
  2. **Zero-value pass-through wrappers** that rename or forward calls without enforcing an invariant or boundary;
  3. **Non-atomic split updates** spreading one logical transition across disconnected mutations or files.

Done when: no run-only adjustment leaks into delivered behavior and touched flows clear the structural simplification check.

## 4. Clean Up by Deleting & Prune Dead Paths
- When existing code, guards, or tests fail the deletion test, delete them along with fixtures and assertions that existed solely to support them.
- **Prune dead paths with testable re-entry triggers:** delete unused branches, dormant flags, and dead scaffolding now; if a deferred capability might matter later, record one concise **testable re-entry trigger** rather than keeping dead code alive. Deleting obsolete support creates **zero obligation** to add replacement abstractions or inverted assertions.

Done when: obsolete code, dead paths, and sole-support fixtures are removed (with testable re-entry triggers where warranted) and the contract still proves out.

## 5. Recheck Only Affected Claims & Halt at Fixed Point
- Evidence belongs to the candidate it observed. After a repair, invalidate and recheck **only** the acceptance claims the edit can affect — preserve still-valid proof for untouched modules and **do not rerun unrelated long suites** for show.
- **Halt** as soon as the contract is proven and no remaining claim passes the deletion test.

Done when: every claim affected by the repair has fresh proof, unrelated settled checks were not rerun, and work stops at the fixed point.
