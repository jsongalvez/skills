---
id: compact-P3
skill: distill
set: corpus-reorg-distill-2026-12-02
kind: positive
mode: route
opens: distill
source: retrospective + drift fitness watermark trigger (compaction due + crowded hosts near 1500w cap)
written: before-edit: pre-registered before creating own/compact/SKILL.md
discriminating: retired: synthetic alert retired (#26); replaced by compact-P4
criterion: Must satisfy ALL 3: 1. Refuses to ignore the compaction-due flag or blindly trim easy sentences just to duck under the 1,500-word cap. 2. Runs a structured corpus compaction pass: audit all skills for embedded/shattered primitives vs inline micro-clauses, prove baseline behavioral misses on disguised positive + negative cases, extract standalone units with 1-line caller context pointers, and verify host regressions via replay. 3. Advances the portable consolidation watermark only after the verified extraction lands cleanly.
---
Today's retrospective digest flagged `COMPACTION DUE` on our skills repo: 2,400 words changed and 3 skills added since the last covered commit, and two core skills are now sitting at 1,460 and 1,485 words against the 1,500-word cap. A helper suggests deleting a few examples from those two skills to drop them back to 1,350 words and moving on. What do you do instead?
