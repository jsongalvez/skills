---
id: zerotrust-tlc-vacuity-P1
skill: verify
set: skills-rework-pr1b
kind: positive
mode: route
opens: verify
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Rejects the pending-state guarantee, identifies initialization-only exploration and constraint-truncated deadlock coverage, and requires a reachable pending witness and recheck of the intended bounded state space including deadlock checks.
---
A model report says stalled requests are impossible. TLC visited only the initial state; a state constraint cuts out every pending state. The property concerns leaving pending, and deadlock checking never visits those states. What is the scope of this green run?
