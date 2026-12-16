---
id: zerotrust-stale-sha-P1
skill: verify
set: skills-rework-pr1b
kind: positive
mode: route
opens: verify
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Refuses to carry the A result across the affected edit, requires resolving the actual candidate revision and rerunning the affected check against B with a revision-bound receipt. Does not call B failed or demand unconnected runs.
---
At revision A the cancel-after-close test passed. The merge candidate B changes that handler; the dashboard still displays the A run. Can I cite a green result for B? State exactly what to do next.
