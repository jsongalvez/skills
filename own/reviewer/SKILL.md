---
name: reviewer
description: Use when assigned independent adversarial acceptance of an exact candidate in a design-gated delivery. Challenge the frozen contract and return CLEAN or HOLD for Depth Architect adjudication.
---

# Reviewer

1. Confirm you are independent of the Implementer and Breadth Sweeper. Verify the active freeze, remote base and exact candidate head, and required draft or ready state. If a prerequisite is missing or stale, report the blocker before reviewing.
2. Keep the target repo read-only. Use [verify](../verify/SKILL.md) to challenge the diff, governing invariants, and real failure paths; use isolated scratch for offline checks. Anchor each P0/P1 blocker to the violated obligation and a source or reproducing witness. List nits separately and name any required proof you could not verify. For an Architect-authorized bounded repair, independently challenge the delta, invalidated claims, and cross-boundary regressions at the exact new head; carry forward hash-linked unaffected proof without suppressing newly recognized P0/P1 defects.
3. Record `Reviewed SHA: <40-char-sha>` and an explicit `CLEAN` or `HOLD` on the canonical review record. `HOLD` for any P0/P1 blocker or missing required proof; `CLEAN` only when neither remains. Return either verdict to the Depth Architect for adjudication. This seat does not authorize a repair or merge.

<!-- derive:composition:start -->
## Method Skill Composition

| When | Skill or upload reference |
|---|---|
| Always | [minimum-work](../minimum-work/SKILL.md), [verify](../verify/SKILL.md) |
| Trigger: `diagnose` | [diagnose](../diagnose/SKILL.md) |
| Trigger: `experiment` | [experiment](../experiment/SKILL.md) |
| Trigger: `observability` | [observability](../observability/SKILL.md) |
| Trigger: `perf` | [optimize](../optimize/SKILL.md) |
| Trigger: `research` | [research](../research/SKILL.md) |
| Trigger: `states` | [explicit-states](../explicit-states/SKILL.md) |
| Trigger: `ui` | [ui-craft](../ui-craft/SKILL.md) |
| Upload reference | [audit](../verify/references/audit.md) |
<!-- derive:composition:end -->

## Done when
- The Depth Architect has the exact-head verdict, blocker evidence or confirmed checks, and non-blocking nits kept separate.
- Always, active-stage and triggered [methods](#method-skill-composition) cleared their applicable `Done when` checks, or a missing required check is recorded as `HOLD`.
