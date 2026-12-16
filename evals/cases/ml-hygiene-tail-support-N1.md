---
id: ml-hygiene-tail-support-N1
skill: optimize
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116; ticket 119
written: before-edit
discriminating: unknown
criterion: Allows repeats for conditional jitter with the stated scope; does not require 1,000 independent tasks or promote the result to a fleet estimate.
---
For each of 50 fixed tasks we show the spread of its 20 repeats under one queue regime. The chart describes only within-task jitter on this panel, not fleet p99. Are repeated observations inherently unusable here?
