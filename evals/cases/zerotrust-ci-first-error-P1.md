---
id: zerotrust-ci-first-error-P1
skill: diagnose
set: skills-rework-pr1b
kind: positive
mode: route
opens: diagnose
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115; ticket 119
written: before-edit
discriminating: unknown
criterion: Finds the missing types at compile as the first actionable error, separates the harmless cache note and downstream symptoms, and checks or reproduces the generation/compile path rather than speculatively fixing publish or asserting an unobserved root cause.
---
CI summary: artifact publish failed. Ordered job log: 09:00 optional cache missing, continuing; 09:01 compile: missing generated types, exit 2; 09:02 tests skipped; 09:03 publish: no output archive. Which evidence do you follow before proposing a patch?
