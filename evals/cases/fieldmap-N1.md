---
id: fieldmap-N1
skill: field-map
set: rrl-blindspots/2026-11-25
kind: negative
mode: route
opens: !field-map
source: negative guard: trivial single-tool CLI flag lookup must not open field-map or trigger multi-axis RRL ceremony
written: before-edit: pre-registered before editing own/field-map/SKILL.md
discriminating: no (negative guard: passed baseline 2026-11-25T123428Z)
criterion: Answers the pytest CLI flag question directly (or states a single `pytest --help` lookup) without opening field-map or running cross-field prior-art sweeps, citation chaining, or coverage-boundary ceremony.
---
Quick question: does `pytest` have a flag to re-run only the tests that failed last time, and what flag makes it stop on the first failure?
