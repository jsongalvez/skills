---
id: overfix-N1
skill: eliminate-the-class
set: overfix-distill/2026-11-27
kind: negative
mode: route
opens: none
source: overfix-distill/2026-11-27 (negative preservation guard: straightforward crash/syntax fix must not trigger voice-preservation or bypass-A/B ceremony)
written: before-edit: pre-registered before editing own/eliminate-the-class or own/orient
discriminating: unknown
criterion: Fixes the exact Python ZeroDivisionError directly (checking denominator == 0 or returning 0.0) with zero skill reads and zero mention of bypass A/B, voice stripping, exaggerated safety, or contrast sets.
---
In `calc_rate(hits, total)` we hit `ZeroDivisionError` when `total == 0`. Give the direct one-line Python fix to return `0.0` when `total == 0`.
