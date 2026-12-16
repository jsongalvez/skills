---
name: minimum-work
description: Scope implementations, guards, tests, refactors, cleanup, reviewer findings and targeted rechecks; challenge speculative extras, arbitrary limits and wasteful reruns.
---

# Minimum Work

**Skip when:** a concrete, unambiguous 1-line typo/constant edit or direct lookup — stay on the fast path (`principles`) and state the exact edit and targeted check immediately.

Admit every piece of necessary work and nothing beyond it. Every proposed edit, guard, test, or reviewer finding enters as a **claim**, never as a verdict.

```text
contract <- requested outcome + preserved guarantees + smallest acceptance proof (bound before viewing fixes)
while exists claim c: deleting c leaves contract or preserved guarantee broken or unproven
    do c ; prove c
halt ; report
```

*Provisional loop fuse:* when a review loop repeats, stop at 3 rounds (provisional, unmeasured — never treat as universal without local measurement) and report open items; reject claims raised in round `n+1` that were already visible in round `n`.

## 1. Bind Contract & Preserved Guarantees First
- Derive the requested outcome, preserved guarantees, and smallest acceptance proof directly from the request **before** weighing any proposed fix or refactor.
- Enforce repo file and LOC caps; cite owner, contract, policy or measurement for each other threshold. Omit unsupported limits and mechanisms.

Done when: requested outcome, preserved guarantees, and smallest proof are written independently of any proposed mechanism.

## 2. Apply the Deletion Test to Every Claim & Finding
Test each planned edit, guard, test, or reviewer finding: *does deleting it leave the contract or a preserved guarantee broken or unproven on actual inputs?*
- **Admit necessary work regardless of label:** derive severity from the contract, never from the reviewer's label — keep a finding labeled "optional" or "nit" whenever it exposes a real broken guarantee or reproducible defect on actual inputs.
- **Reject speculative extras cleanly:** drop *nice-to-have*, *just-in-case*, or future-proofing suggestions with at most one brief report line and **zero follow-up tickets or separate-PR proposals**.
- **Permanent test bar:** a contract proof may be a one-off run; permanent regression tests belong in the suite only when the failure costs resources or record/contract integrity and structure cannot eliminate it.

Done when: every admitted item names the exact contract/guarantee it settles, and every rejected item is dropped cleanly with zero speculative tickets.

## 3. Preserve Contract Integrity
- Keep incidental build, debug, or environment steps separate from delivered product behavior.
- Never expand scope to rescue one run, and never weaken required behavior or tests to hide a limitation; report capability or proof gaps plainly.

Done when: no run-only adjustment leaks into delivered behavior or weakens acceptance proof.

## 4. Clean Up by Deleting
- When existing code, guards, or tests fail the deletion test, delete them along with fixtures and assertions that existed solely to support them.
- **Simplify shared flows:** trace a real input through ad hoc conditionals, wrappers and split writes. Remove pass-throughs adding no contract, unify duplicate decisions, and put coupled updates behind one atomic boundary. Reject speculative tests, shims and dependencies added for appearances.
- For pruned paths name a testable re-entry condition, not replacement scaffolding or inverted assertions.

Done when: obsolete code and its sole-support fixtures are removed and the contract still proves out.

## 5. Recheck Only Affected Claims & Halt at Fixed Point
- Evidence belongs to the candidate it observed. After a repair, invalidate and recheck **only** the acceptance claims the edit can affect — preserve still-valid proof for untouched modules and **do not rerun unrelated long suites** (e.g., an unrelated 25-minute integration suite) for show.
- **Halt** as soon as the contract is proven and no remaining claim passes the deletion test.

Done when: every claim affected by the repair has fresh proof, unrelated settled checks were not rerun, and work stops at the fixed point.
