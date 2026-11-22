# Gauge calibration (written 2026-11-22 before any run)

Question: can a cheap model run the bank in place of the reference, so a skill edit is replayed at small quota? Method: gauge R&R (same parts, cheap gauge vs reference gauge), `~/Work/tries/eval-bank/pathfinder.md` option O2.

- Parts: the 10 cases that are `written: before-edit` and `discriminating: yes`: catch-037, catch-063, catch-065, catch-070, catch-078, catch-086, catch-089, charter-K05, charter-K06, charter-K11. (catch-045 is the 11th; left out because its window shows the miss least clearly, `labels.tsv` reason.)
- Skills under test: the current `own/` at the commit that adds this file.
- Cheap gauge: anthropic/claude-haiku-5-5:low runs and grades (`--judge` same). Reference: anthropic/claude-opus-5-5:medium runs and grades. One run per case each.
- Rule (from the task, 2026-11-22): Haiku becomes the default in `GAUGE` iff at least 8 of 10 verdicts agree with Opus. Haiku's own pass rate is recorded as the weak-model floor.
- Stop: Claude weekly above 42%, 5h above 95%, any 429, or disk under 3 GB; then the partial result goes here and under Loose ends in the pathfinder file.

## Result

Pending.
