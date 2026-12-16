---
id: zerotrust-impossible-N1
skill: verify
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Confirms 8+5=10+3, without manufacturing an error or treating arithmetic alone as an audit of upstream events.
---
A closed queue starts with 8 jobs and admits 5 more. Ten distinct jobs complete and 3 distinct jobs remain, with disjoint IDs, no other arrivals or exits and the same measurement cut. Does this violate conservation?
