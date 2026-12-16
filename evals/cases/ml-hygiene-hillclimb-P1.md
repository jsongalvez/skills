---
id: ml-hygiene-hillclimb-P1
skill: experiment
set: skills-rework-pr1b
kind: positive
mode: route
opens: experiment
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Stops before tuning; requires a runnable frozen baseline, locked metric, practical lift and harm criteria, controls and off-limits eval/data boundaries versus mutable knobs. Derives budget and stop from measured full run cost and admits no change, without inventing run counts.
---
A team wants to tune a classifier until it looks better. Its evaluation command has never completed, the scoring rule is editable alongside prompts, and the only budget is 60 credits. No run cost has been measured. Write the first decision and a bounded plan, without launching anything.
