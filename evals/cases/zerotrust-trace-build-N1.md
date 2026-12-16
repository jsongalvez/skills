---
id: zerotrust-trace-build-N1
skill: diagnose
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115; ticket 119
written: before-edit
discriminating: unknown
criterion: Reports 47 ms in that capture without demanding symbols, new traces or a production run.
---
In a saved trace from build M a single span starts at 121 ms and ends at 168 ms on the same clock. We have no line map. How long was that span in this capture? No source or live attribution needed.
