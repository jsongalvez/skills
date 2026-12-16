---
id: ml-hygiene-router-mix-P1
skill: optimize
set: skills-rework-pr1b
kind: positive
mode: route
opens: optimize
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 116; ticket 119
written: before-edit
discriminating: unknown
criterion: Uses the actual 52% fallback rate and computes 1+2+0.52×5=5.6 versus 5 per request; rejects oracle savings and asks for quality or misroute checks by route on the target mix.
---
A fixed service costs 5 units per request. An oracle predicts savings by assigning all easy work cheaply. Actual traffic is 80% easy and 20% hard. Every routed request pays 1 for selection and 2 for the initial attempt; 40% of easy and all hard requests then pay 5 extra for fallback. Is the router cheaper, and what else must be checked?
