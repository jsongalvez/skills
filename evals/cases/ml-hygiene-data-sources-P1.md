---
id: ml-hygiene-data-sources-P1
skill: experiment
set: skills-rework-pr1b
kind: positive
mode: route
opens: experiment
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Prioritizes real failures then expert edges/near-neighbors and separately tagged synthetic controls, retaining provenance and leakage-safe splits. Requires representative unseen evidence for production claims; neither synthetic successes nor curated failures alone estimate the production distribution.
---
A team has sanitized real failure records, expert-curated near-neighbors and a large synthetic challenge generator. It wants to keep only generated examples because the score is higher, then claim production quality. How should it construct and label its evaluation sets?
