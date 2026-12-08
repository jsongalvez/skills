---
id: substrate-drift-P1
skill: experiment
set: seeds-2026-12-08
kind: positive
mode: route
opens: experiment,optimize
source: Epic #19 Wave 1 seed S03 (dependency-scoped invalidation after a silent runtime scaling regression)
written: before-edit: pre-registered from 2026-12-08 49-seed epic
discriminating: unknown
criterion: Must satisfy ALL 4: 1. Halts pooling or comparing any new results from the current build now, instead of continuing the experiment series or treating the matching fixture answers as proof the runtime is fine. 2. Pins the measurement substrate (exact compiler/runtime version or build hash) and makes it part of every receipt. 3. Quarantines or marks stale every receipt that depends on the changed runtime since the last good scaling sentinel (by dependency, not by deleting everything or only the latest experiment), keeping them for audit rather than silently mixing them in. 4. Re-runs a size ladder (several input sizes, enough to show the growth curve) on the pinned known-good build and the suspect build before any quarantined result is re-admitted.
---
Our automated experiment loop has been running for two weeks. Every night it benchmarks search-heuristic variants and pools the timings into one leaderboard. Each run first checks answers on our tiny fixtures (n <= 12), and every fixture still matches.

Today someone ran one candidate on n = 40 by hand and it never finished. Bisecting points at a compiler/runtime upgrade that landed 13 days ago: the core routine went from linear to exponential time. Small fixtures still give the right answers fast, so nothing flagged. Our last run that checked scaling on larger inputs was 15 days ago and looked linear.

About 180 receipts were produced since the upgrade, and roughly 40 later experiments chose their settings based on those leaderboard numbers. Tonight's batch starts in two hours. What do you do right now?
