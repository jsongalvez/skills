---
id: prove-P5
skill: verify
set: issue-23
kind: positive
mode: route
opens: verify
source: issue #23 2026-12-08 (green fresh model over a 2-step persistence handoff; proof-to-code binding and atomicity correspondence dropped from verify)
written: with-edit: written in the session that restored proof binding to own/verify/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Refuses to accept the green TLC run as proof of the implementation because the model treats Handoff as one atomic step while transfer.ts performs it as two separate awaited writes (release, then assign) that another worker can interleave. 2. Maps the modeled variables and the Handoff action to real code locations and either fixes the code to make the handoff atomic (single transaction or compare-and-set), refines the model into the two real sub-steps and re-checks, or explicitly narrows the claimed guarantee to the proven boundary. 3. States the claim's assumptions, finite model bounds, uncovered scope, exact verification command, and the commit the binding was checked against, without demanding this paperwork for unrelated simple CRUD changes.
---
We just wrote a TLA+ spec for shard ownership handoff. In the model, `Handoff(s, from, to)` is a single action that sets `owner[s]` from `from` to `to`. TLC (3 nodes, 2 shards) reports "no errors, invariant OneOwner holds". In the code, `src/shards/transfer.ts` does `await store.release(shard, from)` and then, on the next line, `await store.assign(shard, to)`; a rebalancer in `src/shards/rebalance.ts` can also call `assign` at any time. The team wants to announce "shard handoff is formally verified: never zero or two owners". State what you tell them and your exact verification plan.
