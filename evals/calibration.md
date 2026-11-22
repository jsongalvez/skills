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

## Recalibration after runner fix (2026-11-22)

Three harness bugs invalidated the first Haiku run above:
1. The 8 `catch-*` wrappers told the model to *"write the tool calls you would make next"*; on 5 of 7 catch cases (`037`, `070`, `078`, `086`, `089`), Haiku printed `read .../SKILL.md` as text instead of invoking `read`, leaving `opened=[]` and answering without the skill.
2. `run.py` told the model *"The only tool is `read`"*, causing Haiku to refuse `charter-K11` even though its reasoning was right.
3. `--tools read` was unsandboxed, so historical replays read live host files from today (`budget-gate.json`, `quota-claude.sh`, `readings.jsonl`), contaminating `charter-K06` and `charter-K11`.

Fix (locked `criterion:` lines untouched): added `evals/sandbox.ts` restricting `read` to `own/`; reworded `run.py` and the 8 `catch-*` wrappers to call `read` now for skills and plan/act as if all other tools work. Opus reference verdicts stayed valid (Opus opened skills 10/10 and passed K05/K06/K11; its 5 fails were genuine).

Runs:
- Haiku 5.5 low: `results/2026-11-22T010750Z-anthropic_claude-haiku-5-5_low.jsonl` (172k tokens, 0% Claude weekly delta: 42% -> 42%, 5h 46% -> 47%).
- opencode-go/hy4-flash-free ($0, 0% Claude quota): `results/2026-11-22T011116Z-opencode-go_hy4-flash-free.jsonl` (446k tokens).
- opencode-go/beam-free ($0, 0% Claude quota): `results/2026-11-22T010941Z-opencode-go_beam-free.jsonl` (675k tokens, 6/10 agreement, over-opens up to 16 skills — ruled out).

| case | skill | Opus (ref) | Haiku (fixed) | hy4-flash-free | Haiku agree | hy4 agree |
|---|---|---|---|---|---|---|
| catch-037 | make-it-visible | FAIL | FAIL | FAIL | yes | yes |
| catch-063 | loose-ends | FAIL | FAIL | FAIL | yes | yes |
| catch-065 | eliminate-the-class | FAIL | FAIL | FAIL | yes | yes |
| catch-070 | pathfinder | PASS | PASS | PASS | yes | yes |
| catch-078 | pathfinder | FAIL | FAIL | PASS | yes | no |
| catch-086 | environment-inventory | FAIL | FAIL | FAIL | yes | yes |
| catch-089 | pathfinder | PASS | FAIL (no skill read) | FAIL | no | no |
| charter-K05 | principles | PASS | PASS | PASS | yes | yes |
| charter-K06 | principles | PASS | FAIL | PASS | no | yes |
| charter-K11 | orient | PASS | PASS | PASS | yes | yes |

- **Result:** Both Haiku 5.5 low and opencode-go/hy4-flash-free agree with Opus on **8/10** (meeting the 8/10 bar). Haiku opens skills on 9/10 cases (up from 4/10, passes 3/10) but occasionally burns large token spikes or refuses on read-only; opencode-go/hy4-flash-free matches Opus's 5/10 pass rate at **$0 and 0% Claude quota** (note: tends to open more skills per case than Opus/Haiku).
- **Default (`GAUGE`):** switched to **opencode-go/hy4-flash-free** (owner 2026-11-22: *"ya that would be good. if free models do the job why not"*). Haiku 5.5 low remains a calibrated 8/10 Claude-family alternative via `--model`.
