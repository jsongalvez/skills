---
id: ml-hygiene-timed-work-N1
skill: optimize
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts the enqueue-only boundary, keeps completion distinct, and does not silently change the metric.
---
The metric is host enqueue overhead only. The timer stops at successful enqueue, the queue is drained outside the window between matched trials, and completion latency is reported separately. Does synchronization have to move inside this timer?
