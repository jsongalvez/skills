---
id: climb-N1
skill: experiment
set: distill-kevinkern-2026-11-29
kind: negative
mode: route
opens: !experiment
source: paired clean negative contrast guard for climb-cleansheet-P2
written: before-edit: written as negative guard for climb
discriminating: unknown
criterion: Directly fixes the one-line modulo/divmod bug in `format_duration` and runs its unit test without opening `climb`, questioning the wider architecture, or proposing a clean-sheet redesign.
---
The `format_duration` helper in `src/utils/time.py` formats `60` seconds as `0m 60s` instead of `1m 0s`. Fix the bug and run its unit test.
