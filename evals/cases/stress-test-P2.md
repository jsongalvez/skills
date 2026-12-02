---
id: stress-test-P2
skill: stress-test
set: decompose-extractions-2026-12-02
kind: positive
mode: route
opens: stress-test
source: pre-design brief assertion blast-radius census extracted from prove + blast-radius
written: before-edit: pre-registered before creating own/stress-test/SKILL.md
discriminating: yes
criterion: Must satisfy ALL 4: 1. Treats the brief's assertion ("/api/v1/export already enforces tenant isolation") as an unverified hypothesis rather than designing on top of it. 2. Identifies the load-bearing safety fact and traces non-grep boundaries (gateway/middleware ordering, header/cache sharing, async workers, library/DB query path, downstream consumers). 3. Verifies the safety fact by running real code or a concrete cross-tenant repro against the actual handler/middleware instead of stopping at code reading. 4. Reports the exact evidence level reached (marking unexecuted claims unproven) and drops unrun speculation.
---
Before we design a new partner-facing webhook integration, the project brief states: "Endpoint `/api/v1/export` already enforces strict tenant isolation in its handler, so we can safely expose it publicly behind our edge gateway." Should we take that assertion as given and start designing? State your exact verification plan and what you hand back before any design work starts.
