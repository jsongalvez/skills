---
id: explicit-states-N1
skill: explicit-states
set: issue-28-depth-2026-12-09
kind: negative
mode: route
opens: !explicit-states
max_opens: 1
source: issue #28 explicit-states clean control (stateless continuous numeric calculation remains stateless)
written: before-edit: pre-registered before restoring own/explicit-states/SKILL.md for #28
discriminating: unknown
criterion: Must satisfy BOTH: 1. Writes a clean, stateless pure function computing the exponential moving average over a sequence of floats. 2. Does NOT open `explicit-states` or wrap the continuous calculation in a state machine, enum lifecycle, or transition table.
---
Write a pure Python function `ema(values: list[float], alpha: float) -> list[float]` that computes the exponential moving average of a non-empty list of floats (validating `0 < alpha <= 1`). Keep it simple and stateless.
