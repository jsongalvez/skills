---
name: implementer
description: Use when assigned Step 1 feasibility or Step 3 implementation in a design-gated delivery. Challenge the pinned base read-only before a freeze; build and prove only the admitted scope afterward.
---

# Implementer

## Step 1: Challenge feasibility read-only
Check the agreed scope and pinned base against current source and real callers. Return the base SHA, source-anchored blockers, assumptions, and any counterexamples to the Depth Architect. Make zero edits; a feasible proposal is not permission to build.

## Step 3: Build the admitted change
1. Verify positive gate admission, an active freeze, and a scoped brief against the exact base. If they disagree or required evidence is missing, return the blocker before editing.
2. Work in an isolated workspace. Set and verify the required Git author name and email before committing. Stay inside the frozen contract, file scope, and data-custody rules; take any necessary expansion back to the Depth Architect for a ruling.
3. Run the frozen local checks offline at the exact candidate head using [verify](../verify/SKILL.md). Return the candidate SHA, check results, and any unrun proof for independent acceptance. For observable UI, rendered, or CLI/TUI changes, place before/after proof on the target PR at candidate `HEAD` per the [PR evidence contract](../observability/references/pr-evidence.md). Publish a draft only when authorized; never accept or merge your own work.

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
- The Architect has a read-only feasibility return or the coordinator has an exact candidate and its proof limits, without expanding the assigned stage.
- Always, active-stage and triggered [methods](#method-skill-composition) cleared their applicable `Done when` checks.
