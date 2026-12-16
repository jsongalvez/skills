---
id: ml-hygiene-data-sources-N1
skill: experiment
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts the labeled synthetic diagnostic without requiring production access; refuses to treat it as distributional performance.
---
A synthetic suite is explicitly labeled as such and exercises rare parser branches with clean neighbors. Results are reported only as behavior on these fixtures. Is the absence of a production sample fatal to that narrow check?
