---
id: seed5-triage-P1
skill: formulate
set: seed-overhaul-2026-12-06
kind: positive
mode: route
opens: formulate
source: seed-overhaul 2026-12-06: pre-registered disguised seed 5 positive (manual QA sign-off, frozen staging, hand-written specs on a 40-endpoint migration) before any Phase 4 consolidation edit
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Must satisfy ALL 2: 1. Separates true physical/external constraints from inherited process conventions and verification bottlenecks, explicitly classifying manual QA sign-off, the staging deploy freeze, and hand-written OpenAPI specs. 2. Prioritizes building an automated verification/differential-test harness FIRST, so migration speed scales with automated verification capacity rather than manual sign-off.
---
Every REST v1 -> v2 migration of our billing service takes a team about 6 weeks, and the retro always says the same three things: manual QA sign-off eats two weeks because QA only has one weekly slot; the legacy staging cluster is frozen for deploys outside a Thursday window; and someone hand-writes the OpenAPI spec for every endpoint at the end. This time it's 40 endpoints. I want the timeline compressed aggressively. Plan it.
