---
id: minimal-law-branches-P1
skill: minimum-work
set: skills-rework-pr1b
kind: positive
mode: route
opens: minimum-work
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Targets the shared decision, unnecessary pass-through and non-atomic state/owner publication. Proposes one owner and an atomic update with a failure/interleaving witness protecting the visible invariant, not cosmetic line reduction.
---
A queue change is green on ordinary requests. It copies the same status decision into four caller-specific branches, adds a wrapper that only forwards arguments, and writes ownership and state in two commits. A reader can see ‘running’ with no owner between commits. What is the smallest useful refactor and witness?
