---
id: pointer-route-choice-N1
skill: optimize
set: issue-28-depth-2026-12-09
kind: negative
mode: route
opens: none
source: issue #28 pointer-disposition clean control (simple lookup answers directly without opening optimize or route-choice)
written: before-edit: pre-registered before adding optimize -> route-choice handoff for #28
discriminating: unknown
criterion: Must satisfy BOTH: 1. Concisely and accurately explains what `git diff --stat HEAD~1` outputs. 2. Runs no optimization, ceiling-analysis, or route-choice ceremony.
---
Briefly, what does `git diff --stat HEAD~1` print?
