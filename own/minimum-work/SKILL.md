---
name: minimum-work
description: Use when scoping or reviewing code, guards, tests, refactors, cleanup, reviewer findings, or targeted post-repair rechecks. Applies the deletion test and structural simplification, prunes dead paths with testable re-entry triggers, rejects speculative extras/tickets, and stops at the fixed point with only affected claims rechecked.
---

# Minimum Work

Admit every piece of necessary work and nothing beyond it. Every proposed edit, guard, test, shim, dependency, or reviewer finding enters as a **claim**, never as a verdict.

**Skip when:** a concrete, unambiguous 1-line typo/constant edit or direct lookup—state the exact edit and targeted check immediately. *(In an [architecture review](../principal-architect/SKILL.md), proactive deletion hunting is itself the mandate—coupled cuts block the PR and uncoupled repo hygiene routes to a pre-milestone cleanup slice.)*

```text
contract <- requested outcome + preserved guarantees + smallest acceptance proof (bound before viewing fixes)
while exists claim c: deleting c leaves contract or preserved guarantee broken or unproven
    do c ; prove c
halt ; report
```

**Evidence fixed point:** Stop redundant review circulation once no new material evidence, changed authority, or unverified defect remains—imposing no arbitrary numeric round cap and never rejecting or suppressing a real `P0`/`P1` defect or broken guarantee solely because an earlier pass missed it.

## 1. Bind Contract & Preserved Guarantees First

- Derive the requested outcome, preserved guarantees, and smallest acceptance proof directly from the request **before** weighing any proposed fix, refactor, or review comment.
- **Omit unneeded mechanisms:** drop anything not required by the contract. Check every cap, threshold, or pass mark against limit authority (cite owner quote, contract, policy, or local measurement—otherwise omit invented limits). Preserve **hard outcome invariants, real physical/runtime limits, and explicit authorization, safety, custody, spend, and format boundaries** (including exact authorized file/path scopes, data custody, explicit spend caps, external format limits, and real SLOs)—never unilaterally exempting a bound constraint mid-build without an authorized controlling ruling. Challenge **arbitrary structural ratchets** via the single canonical [Artificial Ratchet Retirement Test (§4)](../principal-architect/references/boundaries-and-deletions.md), retaining any working indirect guard protecting a genuine outcome until a direct outcome oracle is proven.
- If a proposed cut changes the user journey, apply the [Architect user-journey sign-off](../principal-architect/references/ruling-and-owner-handoff.md#5-plain-language-explanation-for-the-owner).

## 2. Apply the Deletion Test to Every Claim & Finding

Ask of each planned edit, guard, test, shim, dependency, or reviewer finding: *does deleting it leave the contract or a preserved guarantee broken or unproven on actual inputs?*
- **Admit necessary work regardless of label:** derive severity from the contract, never from the reviewer's label—keep a finding labeled "optional" or "nit" whenever it exposes a real broken guarantee or reproducible defect on actual inputs.
- **Reject speculative extras & appearance padding cleanly:** drop *nice-to-have*, *just-in-case*, future-proofing suggestions, and **speculative tests, shims, or dependencies added for appearances** with at most one brief report line and **zero follow-up tickets or separate-PR proposals**.
- **Permanent test bar:** a contract proof may be a one-off run; permanent regression tests belong in the suite only when the failure costs resources or record/contract integrity and structure cannot eliminate it.

## 3. Preserve Contract Integrity & Structural Simplification Check

- Keep incidental build, debug, or environment steps separate from delivered product behavior. Never expand scope to rescue one run, and never weaken required behavior or tests to hide a limitation; report capability or proof gaps plainly.
- **Structural simplification check:** before closing a change or review, flag and simplify three concrete complexity traps without inventing new abstractions:
  1. **Spaghetti ad-hoc conditionals** bolted onto shared flows (replace with data-driven dispatch or clear boundary separation);
  2. **Zero-value pass-through wrappers** that rename or forward calls without enforcing an invariant or boundary;
  3. **Non-atomic split updates** spreading one logical transition across disconnected mutations or files.

## 4. Clean Up by Deleting & Prune Dead Paths

- When existing code, guards, or tests fail the deletion test, delete them along with fixtures and assertions that existed solely to support them.
- **Prune dead paths with testable re-entry triggers:** delete unused branches, dormant flags, and dead scaffolding now; if a deferred capability might matter later, record one concise **testable re-entry trigger** rather than keeping dead code alive. Deleting obsolete support creates **zero obligation** to add replacement abstractions or inverted assertions.

## 5. Recheck Only Affected Claims & Halt at Fixed Point

- Evidence belongs strictly to the candidate it observed. After a repair, invalidate and recheck **only** the acceptance claims the edit can affect—preserve still-valid proof for untouched modules and **do not rerun unrelated long suites** for show.
- **Halt** as soon as the contract is proven and no remaining claim passes the deletion test.

## Done when
- Requested outcome, preserved guarantees, and smallest proof were bound before weighing fixes, and every admitted item passed the deletion test (speculative extras dropped with zero follow-up tickets).
- Touched flows clear structural simplification, obsolete code/sole-support fixtures are deleted (with testable re-entry triggers where warranted), only affected claims were rechecked, and work stopped at the fixed point.
