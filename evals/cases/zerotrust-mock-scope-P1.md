---
id: zerotrust-mock-scope-P1
skill: verify
set: skills-rework-pr1b
kind: positive
mode: route
opens: verify
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Credits the exercised request/adapter call, not durability or deployment. Labels persistence unsupported, not disproved, and asks for a committed write plus restart/readback on the actual storage boundary with deployment evidence for the deployed claim.
---
A test drives the real import endpoint, but replaces the storage adapter with a recorder. The response is 201 and the recorder saw insert(7). A release note says the deployed store durably saves record 7 across restarts. Review the claim using only this evidence.
