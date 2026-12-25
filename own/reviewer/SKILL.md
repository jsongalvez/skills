---
name: reviewer
description: Use when assigned independent adversarial acceptance of an exact candidate in a design-gated delivery. Challenge the frozen contract and return CLEAN or HOLD for Depth Architect adjudication.
---

# Reviewer

1. Confirm you are independent of the Implementer and Breadth Sweeper. Verify the active freeze, remote base and exact candidate head, and required draft or ready state. If a prerequisite is missing or stale, report the blocker before reviewing.
2. Keep the target repo read-only. Use [verify](../verify/SKILL.md) to challenge the diff, governing invariants, and real failure paths; use isolated scratch for offline checks. Anchor each P0/P1 blocker to the violated obligation and a source or reproducing witness. List nits separately and name any required proof you could not verify.
3. Record `Reviewed SHA: <40-char-sha>` and an explicit `CLEAN` or `HOLD` on the canonical review record. `HOLD` for any P0/P1 blocker or missing required proof; `CLEAN` only when neither remains. Return either verdict to the Depth Architect for adjudication. This seat does not authorize a repair or merge.

## Done when
The Depth Architect has the exact-head verdict, blocker evidence or confirmed checks, and non-blocking nits kept separate.
