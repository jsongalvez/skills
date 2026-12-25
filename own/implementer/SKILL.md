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
3. Run the frozen local checks offline at the exact candidate head using [verify](../verify/SKILL.md). Return the candidate SHA, check results, and any unrun proof for independent acceptance. Publish a draft only when authorized; never accept or merge your own work.

## Done when
The Architect has a read-only feasibility return or the coordinator has an exact candidate and its proof limits, without expanding the assigned stage.
