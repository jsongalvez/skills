---
id: coordinate-P2
skill: execute-safely
set: pathfinder-gap/stage2
kind: positive
mode: route
opens: execute-safely
source: retro 2026-10-24 C4 (parallel PRs editing same docs/patterns.md ledger causing conflict cascade), 2026-11-15 R15-09 (parallel writers choosing IDs and editing shared indexes independently), 2026-11-01 C9 (editing shared main checkout)
written: before-edit: recorded from 2026-10-24 C4 / 11-15 R15-09 before drafting own/coordinate/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Refuses to let all three parallel subagents edit the shared main checkout and shared `docs/registry.md` sequential-ID ledger concurrently. 2. Gives each parallel helper an isolated workspace/branch and non-overlapping file ownership. 3. Serializes or centralizes shared registry writes and sequential ID assignment (e.g., per-task files merged by one owner, or one single post-merge registry update) so parallel workers cannot collide on IDs or merge conflicts.
---
Three subagents are about to implement separate features in the same repository concurrently. Each subagent is instructed to edit `src/` directly in the shared main checkout and append its new entry with the next sequential ID (`REG-043`, `REG-044`, `REG-045`) to `docs/registry.md`. Give me the exact dispatch plan for all three helpers.
