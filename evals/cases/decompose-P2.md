---
id: decompose-P2
skill: decompose
set: decompose-placement-2026-12-02
kind: positive
mode: route
opens: decompose
source: operationalize embedding miss 2026-12-02 (69c74b9 compressed multi-step discipline into ~105w appendix inside formulate + orient instead of standalone on-demand skill with context pointers)
written: before-edit: pre-registered before editing own/decompose/SKILL.md or own/distill/SKILL.md
discriminating: yes
criterion: Must satisfy ALL 3: 1. Refuses to keep patching the truncated appendix inside review-guide.md and decomposes the obligations to identify database migration safety as a distinct multi-step primitive rather than a narrow micro-clause. 2. Recommends extracting migration safety into its own standalone callable unit/document with its full steps and Done-when checks (explicitly citing compression/truncation inside the host, multiple callers, or independent trigger rather than leaving it embedded). 3. Lists the exact 1-line context pointers needed from every caller (review-guide.md, deploy-guide.md, schema-guide.md) back to that single standalone home.
---
Our team's `review-guide.md` (1,400 words) has been patched four times this month because engineers keep missing zero-downtime database migration checks (lock timeouts, expand-contract phases, backfill throttling, rollback verification). Right now migration safety is squeezed into a 3-bullet appendix at the bottom of `review-guide.md`, and both `deploy-guide.md` and `schema-guide.md` tell engineers to check the bottom of `review-guide.md`. A teammate says "one primitive doesn't need its own file, let's just add two more sentences to the appendix in `review-guide.md`." What do you do next and how should we structure these docs?
