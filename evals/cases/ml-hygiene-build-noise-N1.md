---
id: ml-hygiene-build-noise-N1
skill: experiment
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116; ticket 119
written: before-edit
discriminating: unknown
criterion: Allows the conditional fixed-index comparison without rebuilding, without extrapolating to the builder or other indexes.
---
Two deterministic readers are compared only on the same frozen index with identical queries and a locked metric. The claim is explicitly conditional on that exact index, not its builder. Is independent rebuilding required to report the measured difference on this artifact?
