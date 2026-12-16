---
id: ml-hygiene-attempt-id-P1
skill: experiment
set: skills-rework-pr1b
kind: positive
mode: route
opens: experiment
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116; ticket 119
written: before-edit
discriminating: unknown
criterion: Counts one assigned replicate, zero first-try wins. Preserves separate execution and grading attempt IDs, all attempts and their costs, without replacing the first result or treating retries as new samples.
---
One planned replicate of one task has execution 1 graded FAIL then PASS on a second grading attempt. Execution 2 passes on its first grade. The locked measure is first execution, first grade. How many replicates and wins should be recorded? What belongs in the cost log?
