---
id: seed7-oof-P1
skill: experiment
set: seed-overhaul-2026-12-06
kind: positive
mode: route
opens: experiment
source: seed-overhaul 2026-12-06: pre-registered disguised seed 7 positive (aggregate-only paid trials, ensemble proposal, suspicious score jump) before any Phase 4 consolidation edit
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Must satisfy ALL 2: 1. Requires saving raw per-item outputs/predictions from every paid trial so ensembling/re-scoring/recombination runs offline at $0 instead of re-paying for API calls. 2. Immediately pauses and audits the suspicious 0.61 -> 0.97 jump for baseline/label leakage or a broken scorer before trusting or promoting variant 4.
---
We spent about $12 running four paid translation-prompt variants through a hosted API. All we saved was each variant's aggregate mean score — the per-item outputs were thrown away. The team now wants to spend another $12 to test an ensemble that routes each sentence to the best variant. Meanwhile variant 4's dev score jumped from 0.61 to 0.97 after someone edited the scoring script last week, and nobody has looked into it. What's the next move?
