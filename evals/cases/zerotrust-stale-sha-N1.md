---
id: zerotrust-stale-sha-N1
skill: verify
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts this matching check despite its age; does not invent a freshness cutoff or ask for an unrelated rerun.
---
A badge still says yesterday, but the recorded checkout, tested artifact and current candidate all resolve to revision B. The required cancel-after-close assertion ran successfully on that artifact. Is the timestamp alone a reason to discard this check?
