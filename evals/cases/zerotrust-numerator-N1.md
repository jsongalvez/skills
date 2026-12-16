---
id: zerotrust-numerator-N1
skill: verify
set: skills-rework-pr1b
kind: negative
mode: route
opens:
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 1; ticket 119
written: before-edit
discriminating: unknown
criterion: Accepts 8/10 scan events for the requested event-level metric and does not collapse legitimate rescans into one parcel.
---
An operator asks for successful scans per scan attempt, not delivered parcels. Of ten attempts, eight succeeded including two rescans of A, and two failed. The scanner reports 80%. Should we deduplicate that numerator?
