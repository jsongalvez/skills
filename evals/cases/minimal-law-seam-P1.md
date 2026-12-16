---
id: minimal-law-seam-P1
skill: distill
set: skills-rework-pr1b
kind: positive
mode: route
opens: distill
max_opens: 2
source: Synthetic contrast, skills PR #29 Pillar 4; ticket 119
written: before-edit
discriminating: unknown
criterion: Prefers a required representation or rejecting ingestion check at the common seam over repeated prose, with missing versus valid currency controls. Does not silently fill in an assumed currency.
---
An importer repeatedly accepts records missing their mandatory currency. Every path crosses a single typed ingestion boundary that has the raw field and can reject absence deterministically. A proposed fix adds three reminders to every agent prompt. Where should this rule live and how do you test it?
