---
id: zerotrust-ci-first-error-N1
skill: diagnose
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115; ticket 119
written: before-edit
discriminating: unknown
criterion: Selects the publisher's media-type rejection, not cache or compile. Does not demand a build fix or claim successful publication.
---
CI summary: artifact publish failed. Ordered job log: 09:00 optional cache missing, continuing; 09:01 compile and tests pass; 09:02 archive digest verified; 09:03 publisher rejects unsupported media type. What is the first actionable error?
