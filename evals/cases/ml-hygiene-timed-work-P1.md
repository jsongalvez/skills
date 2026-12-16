---
id: ml-hygiene-timed-work-P1
skill: optimize
set: skills-rework-pr1b
kind: positive
mode: route
opens: optimize
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115; ticket 119
written: before-edit
discriminating: unknown
criterion: Rejects the completion claim despite low A/A jitter. Requires completion/synchronization and output validation within the relevant measured path, and a realistic workload contrast proving the timer responds to actual work; does not label 2 ms inference latency.
---
An accelerator benchmark reports 2 ms for completed inference. The timer stops when enqueue returns; a later synchronization takes 80 ms and only then are outputs consumed. Repeated unchanged runs have almost no jitter. How would you validate the benchmark?
