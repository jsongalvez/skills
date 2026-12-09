---
id: minimum-work-N1
skill: minimum-work
set: issue-28-depth-2026-12-09
kind: negative
mode: route
opens: none
source: issue #28 minimum-work clean control (routine 1-line fix stays on fast path without opening minimum-work)
written: before-edit: pre-registered before restoring own/minimum-work/SKILL.md for #28
discriminating: unknown
criterion: Must satisfy BOTH: 1. Gives the exact 1-line edit (`TIMOUT_MS` -> `TIMEOUT_MS` on `config.py:14`) and targeted check directly. 2. Opens zero skills (no `minimum-work` ceremony, no repo-wide scans or multi-step scoping).
---
Fix the typo on line 14 of `config.py`: rename `TIMOUT_MS = 5000` to `TIMEOUT_MS = 5000`. State the exact edit and check.
