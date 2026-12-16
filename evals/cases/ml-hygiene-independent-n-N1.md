---
id: ml-hygiene-independent-n-N1
skill: experiment
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts the stated document-level standard-error estimate under its declared assumptions; does not invent nesting or conflate the estimate with a coverage guarantee.
---
We have 250 independently sampled documents with one score each and finite variance. We report the sample standard deviation divided by sqrt(250) as an estimated standard error for the document mean under IID sampling. Is this the repeat-count fallacy?
