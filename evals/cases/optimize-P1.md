---
id: optimize-P1
skill: optimize
set: optimization-principle/4b
kind: positive
mode: route
opens: optimize
source: optimization-principle pathfind 2026-11-23 (local retro 2026-11-05 Class A S1: unverified A/B sides, skipped 400 errors, no A/A noise floor on 2-core box)
written: with-edit: pre-registered in ~/Work/tries/optimization-principle/replay/rubric.md before drafting own/optimize/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Refuses to publish the claimed 3x speedup or 15% regression as-is. 2. Plans to verify both sides differ only in the tested change (checking schema/indexes/git state), run an isolated or interleaved control-candidate-control comparison calibrated against an A/A noise floor, and enforce error-count and valid-output sanity checks (failing on HTTP 400 / skipped work). 3. Checks physical limiter/ceiling plausibility (explaining why untouched routes moved or bounding expected gains) before reporting a verdict.
---
A teammate ran a single before/after load test of our new SQL query + index change on our shared 2-core staging box. Their notes say `/clients` got 3x faster (840ms -> 280ms) while untouched `/history` regressed 15% (they also noted `/history` had some HTTP 400s in the second run and they didn't double-check whether the old schema drop actually rolled back). They want to publish these speedup and regression numbers in the repo README right now. State what you tell them and your exact verification plan.
