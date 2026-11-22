---
name: minimum-work
description: Use when scoping or reviewing implementation, guards, tests, refactors, or reviewer findings where overwork, speculative extras, invented limits, or full re-review after a narrow repair threaten quota or clarity. Admits only work whose deletion leaves the contract unmet or unproven, cleans up without replacing, and rechecks only claims affected by a repair.
---

# Minimum work

Admit all necessary work and nothing beyond it. Every proposed step, guard, test, or reviewer finding enters as a **claim**, never as a verdict.

```text
contract <- requested outcome + smallest proof (derived before any fix)
while exists claim c: deleting c leaves contract unmet or unproven
    do c ; prove c
halt ; report
```

Fuses (when the evaluator loops): stop at `rounds = 3` (borrowed, unmeasured here: provisional until a replay sets it; caps per `field-map` "Budget and exit") and report open items; reject any claim raised in round `n+1` that was already visible in round `n`.

## Steps

1. **Bind the contract independently.** Derive the requested outcome, preserved guarantees, and smallest acceptance proof from the request before looking at any proposed fix. Omit mechanisms not required by the contract. Check every cap, threshold, or pass mark against `orient`'s limit-authority audit (cite authority or omit; never invent one).
   Done when: the outcome and smallest proof are written without naming the proposed mechanism.

2. **Apply the deletion test to every claim.** Test each planned edit, guard, helper test, or reviewer finding: does deleting it leave the contract or a preserved guarantee broken or unproven on actual inputs? A reproducible defect on real inputs in the feature or code you touched passes; drop speculative, *useful*, or *just in case* extras with at most one report line and zero follow-up tickets or separate-PR proposals. A contract proof may be a one-off run; any regression test kept permanently in the suite still follows `eliminate-the-class`'s keep-test bar (resources or record integrity). Derive finding severity from the contract, never from the reviewer's label.
   Done when: every admitted item names the contract requirement it settles, and every rejected item is dropped without creating follow-up work.

3. **Keep contract integrity.** Keep incidental build, debug, or environment workarounds separate from the shipped deliverable. Neither expand product scope to rescue one run nor weaken required behavior to hide a limitation; report capability and proof gaps plainly.
   Done when: no temporary run workaround leaks into delivered behavior or weakens acceptance proof.

4. **Clean up by deleting.** When existing code, guards, or tests fail the deletion test, delete them along with fixtures and assertions that existed only to support them. Removing code creates zero obligation to add replacement code or inverted assertions.
   Done when: rejected code and its sole support are gone, and the contract still proves out.

5. **Recheck only belonging claims after a repair.** Evidence belongs to the candidate it observed. After a repair, invalidate and recheck only acceptance claims the edit could affect; preserve still-valid proof for untouched parts.
   Done when: every claim affected by the repair has fresh proof, and unrelated settled checks were not rerun for show.

6. **Halt at the fixed point.** Stop as soon as the contract is proven and no remaining claim passes the deletion test.

*Adapted from the MSW kernel and CODER Loop review kernel in [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills) (CC BY 4.0, Slopware Engineer / `@aienginerd`).*
