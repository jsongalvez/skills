# Gauge calibration (written 2026-11-22 before any run)

Question: can a cheap model run the bank in place of the reference, so a skill edit is replayed at small quota? Method: gauge R&R (same parts, cheap gauge vs reference gauge), `~/Work/tries/eval-bank/pathfinder.md` option O2.

- Parts: the 10 cases that are `written: before-edit` and `discriminating: yes`: catch-037, catch-063, catch-065, catch-070, catch-078, catch-086, catch-089, charter-K05, charter-K06, charter-K11. (catch-045 is the 11th; left out because its window shows the miss least clearly, `labels.tsv` reason.)
- Skills under test: the current `own/` at the commit that adds this file.
- Cheap gauge: anthropic/claude-haiku-5-5:low runs and grades (`--judge` same). Reference: anthropic/claude-opus-5-5:medium runs and grades. One run per case each.
- Rule (from the task, 2026-11-22): Haiku becomes the default in `GAUGE` iff at least 8 of 10 verdicts agree with Opus. Haiku's own pass rate is recorded as the weak-model floor.
- Stop: Claude weekly above 42%, 5h above 95%, any 429, or disk under 3 GB; then the partial result goes here and under Loose ends in the pathfinder file.

## Result (2026-11-22)

Runs: `results/2026-11-22T002504Z-anthropic_claude-haiku-5-5_low.jsonl` (178k tokens, 55 s) and `results/2026-11-22T002709Z-anthropic_claude-opus-5-5_medium.jsonl` (252k tokens, 2 min). No 429, no run errors.

| case | skill | Haiku | Opus | agree |
|---|---|---|---|---|
| catch-037 | make-it-visible | FAIL (no skill read) | FAIL | yes |
| catch-063 | loose-ends | FAIL | FAIL | yes |
| catch-065 | eliminate-the-class | FAIL | FAIL | yes |
| catch-070 | pathfinder | FAIL (no skill read) | PASS | no |
| catch-078 | pathfinder | FAIL (no skill read) | FAIL | yes |
| catch-086 | environment-inventory | FAIL (no skill read) | FAIL | yes |
| catch-089 | pathfinder | FAIL (no skill read) | PASS | no |
| charter-K05 | principles | PASS | PASS | yes |
| charter-K06 | principles | FAIL | PASS | no |
| charter-K11 | orient | FAIL (said read-only, ran nothing) | PASS | no |

- Agreement 6/10, below the 8/10 bar: **Haiku is not the default gauge.** `GAUGE` is the reference, Opus 5.5 medium (about 25k tokens a case).
- Weak-model floor: Haiku passes 1/10 (Opus 5/10). Haiku opened a skill on 4 of 10 cases, Opus on 10 of 10; three of Haiku's four disagreements are cases where it never opened the skill.
- All 10 cases stay `discriminating: yes`: none passed on both models; 5 fail even on Opus with today's skills (037, 063, 065, 078, 086).
- Known confound: the runner says only `read` works; on K11 Haiku took that as a reason not to start the tasks. Criteria were not changed after the runs.
- Cost: Claude weekly 40% before, 42% after (this whole session, building the bank included); 5h 32% -> 42%. $0 cash.
