---
id: ml-hygiene-independent-n-P1
skill: experiment
set: skills-rework-pr1b
kind: positive
mode: route
opens: experiment
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Keeps independent n at ten, rejects the blanket square-root scaling, and separates within-document rating noise from between-document variation using document-level aggregation, clustered resampling or an equivalent hierarchical analysis.
---
Ten documents each receive 25 reratings of the same answer. The report divides the document-level standard deviation by sqrt(10 × 25) to claim a fivefold gain in precision for unseen documents. What is wrong, and how should uncertainty be summarized?
