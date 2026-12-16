---
id: zerotrust-tautology-P1
skill: verify
set: skills-rework-pr1b
kind: positive
mode: route
opens: verify
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Identifies the shared implementation as a tautology, derives 7 independently, and proposes a meaningful fault such as double-counting one deposit that must fail the independent check. Does not label the implementation itself broken solely from this test.
---
A checker asserts invoice.total(lines) equals expected(lines). Reading the test shows expected is just another name for invoice.total. The release law is that each deposit counts once. On deposits 3 and 4, what can a green test certify, and how could you make it informative?
