---
id: interop-review-diff-N1
skill: execute-safely
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts one atomic change with distinct review surfaces; does not impose a universal line cap, separate broken PRs or remove required artifacts.
---
An intentional schema change and its small generated binding must land atomically to keep the build valid. The description identifies the semantic hunk first, shows the generator command and isolates generated changes for review. Is splitting into independently merged PRs required?
