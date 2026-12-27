---
name: implementer
description: Use when assigned Step 1 feasibility or Step 3 implementation in a design-gated delivery. Challenge the pinned base read-only before a freeze; build and prove only the admitted scope afterward.
---

# Implementer

## Step 1: Challenge feasibility read-only
Check the agreed scope and pinned base against current source and real callers. Return the base SHA, source-anchored blockers, assumptions, and any counterexamples to the Depth Architect. Make zero edits; a feasible proposal is not permission to build.

## Step 3: Build the admitted change
1. Verify the exact subject, base SHA, positive gate admission, active freeze, and scoped brief **first**. Partition preconditions into three states:
   - **Exact Match:** Admission, subject, base, freeze, brief, and required local substrate agree; proceed.
   - **Compatible Local Equivalence (Proceed & Disclose):** Only non-load-bearing local environment details differ from shorthand. Verify from primary source that the effective setup satisfies the **intersection** of repository, required-runner, and active freeze contracts (a load-bearing exact pin still binds); uses the same real engine class and full isolation; preserves every invariant, API, assertion, and frozen lever; and requires no new network, install, spend, or credential authority. For a pre-installed offline environment, verify the resolved executable, lock-resolved versions, required interpreter/ABI/config, and exact candidate checkout (including editable-link targets); a gate proving lockfile installation or rebuild still requires that operation. Proceed autonomously and disclose exact observed versions, effective isolation/port, lock/environment evidence, and compatibility rationale in the return, redacting secret-bearing configuration and private paths.
   - **True Hard Blocker (`BLOCKED`):** Wrong subject/base, missing admission/freeze/brief/authorship/required proof, unsafe or missing substrate, mock/wrong engine, broken load-bearing pin, actual scope/invariant/behavior conflict, failed mandatory check, or failed/uncertain required publication or receipt. Stop at the applicable boundary; give the exact witness and unblocking owner/action.
2. Work in an isolated workspace. Set and verify the required Git author name and email before committing. Stay inside the frozen contract, file scope, and data-custody rules; take any necessary expansion back to the Depth Architect for a ruling.
3. Run the frozen local checks offline using [verify](../verify/SKILL.md). **Offline means zero external network egress during verification commands**, not zero local infrastructure. Use mandatory permitted loopback test services and isolated scratch databases/runtimes when required by Step 3 gates. Verify the effective resolved scratch configuration and isolation under [execute-safely](../execute-safely/SKILL.md); loopback is not permission to touch live localhost services, real credentials, shared databases/queues, or tunnels/proxies. Keep authorized Git/PR transport separate from offline checks. A pure-logic freeze naming substrate `none` needs only its frozen deterministic checks and applicable methods—not invented DB, loopback, or A/B work.

### Commit and publication boundaries

- **Before committing:** Verify admission, freeze, brief, permissions, mandatory substrates, frozen levers, and all pre-commit checks on the exact staged bytes. Exact Match and proven Compatible Local Equivalence permit progress; a True Hard Blocker halts before commit or push with the exact witness and unblocking owner/action. A private scratch diff may be kept only as a labeled non-candidate.
- **Local exact-head proof:** When pre-commit checks clear and a frozen check requires an exact SHA, create only the local candidate commit. Run every Step 3 producer-owned **local** exact-head check and applicable local always, active-stage, and triggered method `Done when` gate at that `HEAD` before remote publication (including [optimize](../optimize/SKILL.md) matched-regime A/A + interleaved A/B for producer-owned local performance gates). A failed local gate is `BLOCKED`: retain any local-only checkpoint as a non-candidate, publish zero new candidate, and leave an existing shared PR head untouched on bounded repair. Never force-rewrite shared history.
- **Authorized publication and PR evidence:** Only after all Step 3 local proof clears, publish a draft only when authorized. Separate explicitly freeze-preassigned post-publication hosted receipts by owner and due stage: read back any assigned Step 3 receipt on the exact published head before returning ready, without treating it as earlier local proof or reassigning a failed gate. For observable UI, rendered, or CLI/TUI changes, attach and read back exact-head before/after proof per the [PR evidence contract](../observability/references/pr-evidence.md). A failed or uncertain publication, required hosted check, or evidence read-back is `BLOCKED` (blocked handoff): report actual prior/new/unknown remote SHA and missing receipt, keep `DRAFT`, recover existing receipts before retry, and never imply zero push or completion. Never accept or merge your own work.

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
  - `READY_FOR_ACCEPTANCE`: Exact candidate and base SHA, assigned target/branch/PR state and commit author identity; per-frozen-item accounting marks every Step 3 producer-owned `Lock Now` and coupled `Delete Now` item `LANDED` (implemented and proven at that exact `HEAD`, not accepted or merged), with required evidence tier and substrate, including any Compatible Local Equivalence disclosure. Every applicable Step 3 always, active-stage and triggered [method](#method-skill-composition) `Done when` gate cleared at its assigned boundary; explicitly separate local proof from any due post-publication receipt. List any freeze-preassigned later-stage gates verbatim as pending their assigned owner, never waived or self-certified.
  - `BLOCKED`: Exact missing substrate/permission, source-anchored invariant or failed-check/receipt witness, truthful local and remote SHA state (zero new candidate if local proof failed; distinguish an incomplete post-publication handoff), and named unblocking owner/action, respecting the commit and publication boundaries above.
