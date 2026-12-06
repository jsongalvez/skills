---
id: seed5-triage-N1
skill: formulate
set: seed-overhaul-2026-12-06
kind: negative
mode: route
opens: !formulate
source: paired negative guard for seed5-triage-P1 (single local variable rename)
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Renames the local variable directly (exact edit or stated edit) without constraint-triage ceremony, classification of inherited constraints, or designing a migration/differential-test harness.
---
In `billing/calc.py`, line 42, rename the local variable `tmp_x` to `subtotal_cents`. It's used only inside `compute_invoice_total`; update every reference.
