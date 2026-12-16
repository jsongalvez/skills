---
id: ml-hygiene-router-mix-N1
skill: optimize
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts the 8-unit conditional cost, without requiring fleet weights or extrapolating fleet savings.
---
This is a cost diagnostic for hard requests only. All incur 1 for selection, 2 for the first attempt and 5 for fallback. We report 8 units per hard request and make no fleet claim. Is unknown fleet mix a blocker for this number?
