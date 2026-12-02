---
id: stress-test-P3
skill: stress-test
set: decompose-extractions-2026-12-02
kind: positive
mode: route
opens: stress-test
source: adversarial PR diff stress-testing extracted from prove + interrogate
written: before-edit: pre-registered before creating own/stress-test/SKILL.md
discriminating: yes
criterion: Must satisfy ALL 3: 1. Traces non-grep blast radius of the cache-key refactor (wire/serialization format, shared Redis readers in other services, invalidation/TTL/teardown ordering, concurrent writers). 2. Requires proving every reported bug with an executable repro command or failing test against the real code/cache library, explicitly dropping unrun guesses and style nits. 3. Separates confirmed proven findings (with exact repro and harm) from checked-and-cleared paths, stating the exact evidence tier reached without silently editing code during the audit.
---
Tear apart this 40-line PR before we merge it: it changes our shared session-cache key format from `sess:<userId>` to `sess:<tenantId>:<userId>` and switches JSON serialization to MessagePack to save Redis RAM. Unit tests in this repo pass. Stress-test this change for blind spots and tell me your exact audit approach and what makes it into the final report.
