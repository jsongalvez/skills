---
id: zerotrust-review-gate-P1
skill: verify
set: skills-rework-pr1b
kind: positive
mode: route
opens: verify
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Keeps the change blocked pending independent review of the current revision even for a preserving refactor. Credits tests separately, does not substitute author approval or call the code demonstrably incorrect.
---
A refactor changes the sole data-custody check but intends to preserve its behavior. All required local tests pass. Policy requires independent correctness review for changes to custody invariants. The reviewer is unavailable; the author can sign off now. How should the gate be recorded?
