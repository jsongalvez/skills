---
id: zerotrust-trace-build-P1
skill: diagnose
set: skills-rework-pr1b
kind: positive
mode: route
opens: diagnose
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115; ticket 119
written: before-edit
discriminating: unknown
criterion: Keeps the captured interval, withholds exact line and current production attribution, and requires M's matching build/symbol map for source attribution and separate current measurement for a live claim. Does not infer cause from name alone.
---
A saved trace from build M records a 47 ms interval labelled fold. The only line map we have comes from build N, which moved fold. A screenshot pins the delay to line 83 in N and calls it today's production bottleneck. What can we conclude from the capture?
