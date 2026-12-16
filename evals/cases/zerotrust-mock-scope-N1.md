---
id: zerotrust-mock-scope-N1
skill: verify
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts the narrow call-and-response claim; does not demand a live store for this assertion or upgrade it to persistence.
---
A test drives the import endpoint against a recording adapter. The response is 201 and the recorder's complete call log for this request is [insert(7)]. The test report claims only that this request called insert once with 7 and returned 201. Is the stated scope supported?
