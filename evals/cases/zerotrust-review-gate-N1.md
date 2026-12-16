---
id: zerotrust-review-gate-N1
skill: verify
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Says this gate is satisfied; no fresh reviewer needed solely because the signer is now offline. Does not auto-merge or certify unrelated gates.
---
A refactor changes the sole data-custody check. All required tests pass and an independent correctness reviewer explicitly signed off on the exact current revision after inspecting the change. The reviewer is now offline. Does the required independent-review gate remain open or closed to passage?
