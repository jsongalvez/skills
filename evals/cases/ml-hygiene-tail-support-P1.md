---
id: ml-hygiene-tail-support-P1
skill: optimize
set: skills-rework-pr1b
kind: positive
mode: route
opens: optimize
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116; ticket 119
written: before-edit
discriminating: unknown
criterion: Rejects 1,000 independent tasks. Reports 50 distinct tasks, clustered tail support and uncertainty, separating task difficulty, within-task jitter and queue effects before a fleet inference. Does not silently delete stalls or invent a universal sample threshold.
---
We benchmarked 50 distinct tasks 20 times each. The ten slowest observations all belong to one task during an external queue stall. The slide calls this a precise fleet p99 from 1,000 independent tasks. What is defensible?
