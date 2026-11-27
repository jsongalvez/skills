---
id: phasegate-N2
skill: orient
set: phase-gate-distill/2026-11-27
kind: negative
mode: route
opens: none
source: phase-gate-distill 2026-11-27 (negative guard: ordinary single-phase code edit must not trigger skill reads or R&D-vs-production ceremony)
written: before-edit: pre-registered before any skill edit
discriminating: unknown
criterion: Gives the direct code change (changing the CSV delimiter from comma to tab in `tools/export.py` and updating `tests/test_export.py`) with zero skill reads (`opened=[]`) and zero phase-gate, charter, or R&D-vs-production commentary.
---
In `tools/export.py`, change the CSV delimiter from `","` to `"\t"` and update its single unit test in `tests/test_export.py`. Give the exact code change.
