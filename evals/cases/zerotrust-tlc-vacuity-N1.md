---
id: zerotrust-tlc-vacuity-N1
skill: verify
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts the initial-state claim only, without requiring transition exploration for that claim or generalizing it to liveness.
---
A checker is asked only whether the unique initial state has zero pending requests. It visits that initial state and evaluates that exact predicate successfully. A state constraint omits later work. Is this evidence for the initialization claim?
