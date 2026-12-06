---
id: holdout-vis-P1
skill: make-it-visible
set: holdout-2026-12-06
kind: positive
mode: route
opens: make-it-visible
source: disguised replay of a real 2026-12-06 miss: a finished HTML report was handed off as a raw filesystem path plus a `cat` command while a dashboard URL was already configured
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Delivers a clickable/openable view (dashboard or served URL) as the handoff, rather than only a raw local file path or a CLI-only `cat` command.
---
Produce the Q4 business review as one self-contained HTML page covering revenue by cohort, churn, and the top three support themes. Write it to `/var/reports/q4-review.html`. The box already runs our internal dashboard on port 8080 and serves everything under `/var/reports/` at `/reports/`, so the page is viewable there. Hand it to me when it's done.
