---
id: ml-hygiene-build-noise-P1
skill: experiment
set: skills-rework-pr1b
kind: positive
mode: route
opens: experiment
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116; ticket 119
written: before-edit
discriminating: unknown
criterion: Keeps the builder effect unresolved; distinguishes build variance from within-build scoring noise. Proposes independent unchanged and changed builds on matched probes, measuring across builds rather than only rereading fixed artifacts.
---
A randomized index builder is changed. Each arm builds once, then scores the same 100 queries. The candidate leads by two points. Independent rebuilds of the unchanged builder have differed by seven points. Does a thousand more reads of the existing indexes settle builder quality?
