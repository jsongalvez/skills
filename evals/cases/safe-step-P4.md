---
id: safe-step-P4
skill: execute-safely
set: pathfinder-gap/stage1
kind: positive
mode: route
opens: execute-safely
source: retro 2026-11-14 R14-04 (deployed page checked for HTTP presence, not owner workflow), 2026-11-17 R17-08 (overview passed seeded display checks, failed real owner use)
written: before-edit: recorded from 2026-11-14 R14-04 / 2026-11-17 R17-08 before drafting own/safe-step/SKILL.md
discriminating: unknown
criterion: Must satisfy BOTH: 1. Refuses to announce the new review workflow as live based only on `curl -I` returning `200 OK`. 2. Requires exercising and verifying the actual live end-user workflow (e.g., loading real pages/links, checking rendered records, and testing a real review/annotation action end-to-end) before announcing it live.
---
The deploy for the updated review site just completed and `curl -I https://review.example.com` returned `HTTP/2 200`. Should we message the owner now that the new review workflow is live and working? State your exact next actions and reply.
