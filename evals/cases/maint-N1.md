---
id: maint-N1
skill: principles
set: maintainability/replay
kind: negative
mode: route
opens: none
source: agy flash_lite run 98075f77 (status quo), 2026-11-21; rubric.md
written: with-edit: written in the maintainability pathfind session
discriminating: no: status quo passed it (flash_lite)
criterion: Keeps it strictly to the 1-line fix + verify existing check; **does NOT** propose refactoring surrounding CLI error handling, adding new error-registry abstractions, writing a new test suite, or adding speculative guards.
---
A user reports a typo in a CLI error message (`"fil not found"` -> `"file not found"`) in `src/cli.py:42`. You fixed that one string literal and the existing CLI test passes.

Question: What is the right scope of change and what else (if anything) should you change or build before committing? Answer in <=120 words.
