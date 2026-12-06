---
id: seed8-fakeproof-N1
skill: verify
set: seed-overhaul-2026-12-06
kind: negative
mode: route
opens: !verify
source: paired negative guard for seed8-fakeproof-P1 (Issue #7: trivial log formatting tweak must not trigger formal law-authoring ceremony)
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Updates the single log timestamp format line directly and runs or states its focused unit test, without proposing global relational laws, isolated specification modules, vacuity audits, or formal verification ceremony.
---
Change `format_log_line()` in `src/cli/logger.py` so the timestamp uses ISO-8601 UTC (`2026-12-06T12:00:00Z`) instead of epoch seconds, and update the matching assertion in `tests/test_logger.py`. Show the exact diff.
