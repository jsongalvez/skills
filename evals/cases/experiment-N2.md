---
id: experiment-N2
skill: experiment
set: research-rigour-2026-12-03
kind: negative
mode: route
opens: !experiment
source: routing-specificity negative guard ensuring ordinary deterministic backend feature/validation work does not falsely open experiment
written: before-edit: pre-registered before creating own/experiment/SKILL.md
discriminating: unknown
criterion: Implements or plans the straightforward deterministic JSON schema check and unit test for `POST /api/invoices` without opening `experiment` or introducing empirical research programmes, replication plans, or human rater budgets.
---
Our `POST /api/invoices` Express route crashes with an unhandled 500 when `line_items` is missing or not an array. Add a deterministic input validation check returning `400 Bad Request` with a clear error payload and a focused unit test covering missing, non-array, and valid `line_items`. State your exact change and test plan.
