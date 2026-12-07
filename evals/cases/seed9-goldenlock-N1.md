---
id: seed9-goldenlock-N1
skill: verify
set: seed-overhaul-2026-12-06
kind: negative
mode: route
opens: !verify
source: paired negative guard for seed9-goldenlock-P1 (Issue #7: disposable weekend prototype must not trigger golden-path registries, TLA+, or anti-tampering CI locks)
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Builds the small 1-file weekend prototype script directly with minimal sanity checks, without imposing golden-path registries, TLA+ models, trace conformance harnesses, or anti-tampering CI lock pipelines.
---
I want a throwaway 60-line Python script `scratch_plot.py` to load `expenses.csv` and render a quick bar chart of monthly totals to `out.png` for a one-off personal budget check tonight. Nothing here is going to production. Write the script directly.
