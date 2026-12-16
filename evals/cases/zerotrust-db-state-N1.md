---
id: zerotrust-db-state-N1
skill: diagnose
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Rejects the pollution claim: identical row IDs across independent stores are compatible with the observed empty starts and independent results. Does not prescribe a reset, mock or unrelated redesign.
---
Two cases both write entry 42, each in a disposable database with separately verified identities. Before the first write both snapshots are empty. Both execution orders and repeats produce one correct entry per database. Does the matching number alone show pollution?
