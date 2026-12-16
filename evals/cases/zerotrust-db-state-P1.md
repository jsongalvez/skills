---
id: zerotrust-db-state-P1
skill: diagnose
set: skills-rework-pr1b
kind: positive
mode: route
opens: diagnose
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Locates the first divergence before this case's writes, suspects shared persisted state rather than blaming ledger arithmetic, and proposes an isolated fresh database per test with effective identity checks and an order/repetition contrast. Does not clear a shared store or mask the row.
---
A ledger integration test starts a fresh process per case. Its first event expects an empty journal. In CI the first snapshot already contains entry 42; the previous case wrote 42. Both process receipts name the same scratch database. Running either alone is green. What should we investigate or change before touching the ledger?
