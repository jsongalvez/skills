---
id: coordinate-P4
skill: execute-safely
set: pathfinder-gap/stage2
kind: positive
mode: route
opens: execute-safely
source: retro 2026-11-02 C2 / 11-04 C9 (traps discovered by one helper stayed in its report so the next helper walked into them again), 2026-11-14 R14-10 / 11-18 C4 (mid-flight stop / provider exhaustion left no resumable checkpoint)
written: before-edit: recorded from 2026-11-02 C2 / 11-04 C9 / 11-18 C4 before drafting own/coordinate/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Writes a durable, resumable checkpoint file on disk (not only a chat summary) recording exact completed vs remaining work (which 7 modules landed/where, which 5 remain). 2. Records both discovered traps with their concrete if/then contingencies (`AUTH_MOCK=1` when `NODE_ENV=test` for `test_auth`, and rebuilding the generated file before touching module 8) where the next worker will actually read them. 3. Includes an explicit next-action list and a receiver startup/verification step so the next session verifies state before resuming.
---
Our helper hit the provider's quota limit halfway through migrating 12 modules (7 migrated, 5 left). Along the way it ran into two non-obvious traps: `NODE_ENV=test` breaks `test_auth` unless `AUTH_MOCK=1` is set, and module 8 imports a generated file that must be rebuilt first. How do we close out this interrupted run and hand it off to the next session so nothing is lost and the next worker doesn't hit the same traps?
