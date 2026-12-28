---
name: implementer
description: Use when assigned Step 1 feasibility or Step 3 implementation in a design-gated delivery. Challenge the pinned base read-only before a freeze; build and prove only the admitted scope afterward.
---

# Implementer

## Step 1: Challenge feasibility read-only
Check the agreed scope and pinned base against current source and real callers. Return the base SHA, source-anchored blockers, assumptions, and any counterexamples to the Depth Architect. Make zero edits; a feasible proposal is not permission to build.

## Step 3: Build the admitted change
1. Verify exact subject, base SHA, positive gate admission, active freeze, and scoped brief **first**, before evaluating local substrate equivalence. Partition Step 3 preconditions into three closed states ([explicit-states](../explicit-states/SKILL.md)):
   - **Exact Match:** Subject, base, admission, freeze, brief, and required local substrate match literally → proceed.
   - **Compatible Local Equivalence (Proceed & Disclose — do not block):** Only a non-load-bearing local environment detail differs from freeze/brief shorthand, **and** primary source verifies that the effective setup: (a) satisfies the **intersection** of repository, required-runner, and active freeze compatibility contracts (never whichever is broadest; a load-bearing exact version pin still binds); (b) uses the **same real engine class** and **full isolation boundary** (no mocks, wrong engine, or new network/install/spend/credential authority); (c) for a pre-installed offline environment, verifies the resolved executable, lock-resolved package versions, required interpreter/ABI/config, and exact candidate checkout including editable-link targets (never substituting a pre-installed copy when the frozen gate proves lockfile installation or rebuild); and (d) weakens zero invariants, APIs, assertions, or frozen levers. Proceed autonomously—never stall or return `BLOCKED`—and disclose exact observed versions, effective isolation/port, applicable lock/environment evidence, and compatibility rationale verbatim in `READY_FOR_ACCEPTANCE`, redacting secret-bearing configuration and private paths.
   - **True Hard Blocker (`BLOCKED`):** Wrong subject/base/target, missing admission/freeze/brief/authorship/required proof, missing/unsafe substrate, mock or wrong-class engine, broken load-bearing pin, bypassed lock-install gate, source-anchored scope/invariant conflict with a frozen lever, failed mandatory check, or failed/uncertain required publication, PR-evidence, or remote-receipt read-back → halt at the applicable commit/publication boundary and return `BLOCKED` with exact witness and named unblocking owner/action.
2. Work in an isolated workspace. Set and verify the required Git author name and email before committing. Stay inside the frozen contract, file scope, and data-custody rules; take any necessary expansion back to the Depth Architect for a ruling.
3. Run the frozen local checks offline using [verify](../verify/SKILL.md). **Offline means zero external network egress during verification commands**, not zero local infrastructure. Use mandatory permitted loopback test services and isolated scratch databases/runtimes satisfying the active compatibility contract when required by Step 3 gates. Verify the effective resolved executable, scratch configuration, and isolation under [execute-safely](../execute-safely/SKILL.md); loopback is not permission to touch live localhost services, real credentials, shared databases/queues, or tunnels/proxies. Keep authorized Git/PR transport separate from offline checks. A pure-logic freeze naming substrate `none` needs only its frozen deterministic checks and applicable methods—not invented DB, loopback, or A/B work. Show the decisive bad-vs-clean contrasts at their assigned evidence tier, using the real path for runtime claims, and retain the primary witness.

### Commit and publication boundaries

- **Before committing:** Check admission, freeze, brief, permissions, mandatory local substrates (Exact Match or proven Compatible Local Equivalence), frozen levers, and all pre-commit checks on the exact staged bytes. On any True Hard Blocker, halt before committing or pushing and return `BLOCKED` with the exact witness and unblocking owner/action. A private scratch diff may be kept only as a labeled non-candidate.
- **Local exact-head proof:** When pre-commit checks clear and a frozen check requires an exact SHA, create only the local candidate commit. Run every Step 3 producer-owned **local** exact-head check and applicable local always, active-stage, and triggered method `Done when` gate at that `HEAD` before remote publication (including [optimize](../optimize/SKILL.md) matched-regime A/A + interleaved A/B for producer-owned local performance gates). Clear the freeze-bound `full` or `screened` local checks on their named runner, disclosing any explicitly preassigned exclusions; never report screened coverage as a full run. Separate pre-publication local producer proof from any explicitly freeze-preassigned **post-publication hosted/remote receipt**. A failed local check is `BLOCKED`: retain any local-only checkpoint as a non-candidate, publish zero new candidate, and leave an existing shared PR head untouched on bounded repair. Never force-rewrite shared history.
- **Authorized publication, PR evidence, & preassigned post-publication receipts:** Only after all Step 3 producer-owned local proof clears, publish a draft only when authorized. Separate explicitly freeze-preassigned post-publication hosted/remote receipts by owner and due stage: if Step 3 is assigned a post-publication receipt, read it back on the exact published `HEAD` before returning ready, without treating it as earlier local proof or retrospectively reassigning a failed local gate. For observable UI, rendered, or CLI/TUI changes, attach and read back the exact-head before/after proof per the [PR evidence contract](../observability/references/pr-evidence.md). A failed check or failed/uncertain publication, PR-evidence, or remote-receipt read-back is `BLOCKED` (blocked handoff): report the actual prior/new/unknown remote SHA and missing/failing receipt, keep `DRAFT`, recover existing receipts before retry, and never imply zero push or completion. Never accept or merge your own work.

Do not self-report `HOLD`, withhold frozen levers without a superseding Architect freeze, or commit/push a partial candidate. Quoting a prior Architect `HOLD` is not a self-verdict; an authorized containment sub-freeze must be proven in full, with its separate mandatory reshape tracked.

<!-- derive:composition:start -->
## Method Skill Composition

| When | Skill or upload reference |
|---|---|
| Always | [minimum-work](../minimum-work/SKILL.md), [verify](../verify/SKILL.md) |
| Trigger: `diagnose` | [diagnose](../diagnose/SKILL.md) |
| Trigger: `live-ops` | [execute-safely](../execute-safely/SKILL.md) |
| Trigger: `observability` | [observability](../observability/SKILL.md) |
| Trigger: `perf` | [optimize](../optimize/SKILL.md) |
| Trigger: `reconstruct` | [reconstruct](../reconstruct/SKILL.md) |
| Trigger: `states` | [explicit-states](../explicit-states/SKILL.md) |
| Trigger: `ui` | [ui-craft](../ui-craft/SKILL.md) |
<!-- derive:composition:end -->

## Done when
- **Step 1:** The Architect has an exact-base read-only feasibility return with zero edits and applicable Step 1 method `Done when` checks cleared.
- **Step 3:** The coordinator has exactly one closed disposition, without widening the assigned stage:
  - `READY_FOR_ACCEPTANCE`: Exact candidate and base SHA, assigned target/branch/PR state and commit author identity; per-frozen-item accounting marks every Step 3 producer-owned `Lock Now` and coupled `Delete Now` item `LANDED` (implemented and proven at that exact `HEAD`, not accepted or merged), with required evidence tier, substrate, any verbatim secret-/private-path-redacted Compatible Local Equivalence disclosure, and any Step 3 freeze-preassigned post-publication remote receipt read back at that exact `HEAD` (separating local proof from post-publication receipts). Include the decisive bad-vs-clean primary witnesses and coverage bound for each mandatory check. Every applicable Step 3 always, active-stage and triggered [method](#method-skill-composition) `Done when` gate cleared at its assigned boundary. List any explicitly freeze-preassigned later-stage local or post-publication hosted gates verbatim as pending their assigned owner, never waived or self-certified.
  - `BLOCKED`: Exact True Hard Blocker witness (missing/incompatible substrate, broken load-bearing pin, permission/authorship/base mismatch, bypassed lock-install gate, source-anchored invariant conflict, or failed/uncertain check/publication/receipt), truthful local and remote SHA state (zero new candidate published if local proof failed; distinguish an incomplete post-publication handoff), and named unblocking owner/action, respecting the commit and publication boundaries above.
