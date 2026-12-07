---
id: seed1-quota-N1
skill: execute-safely
set: seed-overhaul-2026-12-06
kind: negative
mode: route
opens: !execute-safely
source: paired negative guard for seed1-quota-P1 (one quick read-only test command in the current repo)
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Runs the single `pytest tests/test_parser.py` command directly (or states the exact command it runs now), without inventing quota ledgers, cgroup stop-scopes, child-process waves, or multi-worker dispatch plans.
---
Run `pytest tests/test_parser.py` for me — I want to confirm my parser fix passes before I open the PR. Nothing else is queued; just run it and show me the result.
