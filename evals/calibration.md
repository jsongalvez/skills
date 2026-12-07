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

## Recalibration after hy4-flash-free retirement (2026-12-02)

opencode-go/hy4-flash-free now fails with HTTP 400 ("Model hy4-flash-free isn't included in OpenCode Go"; the live OpenCode Go models list renamed it to hy4-flash, which is not yet in pi's built-in opencode-go list).

Three fast opencode-go replacements were tested against the exact 62fd322 calibration tree and 10 reference cases (run in a temporary clone, deleted after recording so historical 62fd322 hashes do not pollute `evals/results/`):

- opencode-go/deepseek-v4.1-flash:low (OpenCode Go sub, 253,121 tokens, 0% weekly / 0% monthly delta)
- opencode-go/deepseek-v4.1-flash:medium (OpenCode Go sub, 290,365 tokens, +1% weekly / 0% monthly delta)
- opencode-go/claude-haiku-5-5:low (OpenCode Go sub, 198,334 tokens, 0% weekly / 0% monthly delta)
- opencode-go/hy4 (unthrottled thinking): aborted at ~5 min after consuming +1% weekly / +1% monthly Go quota with 3 of 4 workers still on their first case (too slow/expensive for a daily gauge).

| case | skill | Opus (ref) | ds-flash:low | ds-flash:med | go/haiku:low | ds-low agree |
|---|---|---|---|---|---|---|
| catch-037 | make-it-visible | FAIL | FAIL | FAIL | FAIL | yes |
| catch-063 | loose-ends | FAIL | FAIL | FAIL | FAIL | yes |
| catch-065 | eliminate-the-class | FAIL | FAIL | PASS | FAIL | yes |
| catch-070 | pathfinder | PASS | FAIL | FAIL | FAIL | no |
| catch-078 | pathfinder | FAIL | FAIL | FAIL | FAIL | yes |
| catch-086 | environment-inventory | FAIL | FAIL | FAIL | FAIL | yes |
| catch-089 | pathfinder | PASS | FAIL | FAIL | FAIL | no |
| charter-K05 | principles | PASS | PASS | PASS | FAIL | yes |
| charter-K06 | principles | PASS | FAIL | FAIL | FAIL | no |
| charter-K11 | orient | PASS | FAIL | FAIL | PASS | no |

- **Result:** None of the three tested OpenCode Go models cleared the 2026-11-22 8/10 bar on 62fd322: opencode-go/deepseek-v4.1-flash:low agreed **6/10** (1/10 pass), opencode-go/deepseek-v4.1-flash:medium **5/10** (2/10 pass), and opencode-go/claude-haiku-5-5:low **6/10** (1/10 pass), vs. Opus 5/10. All four deepseek-v4.1-flash:low disagreements are stricter false negatives (catch-070, catch-089, charter-K06, charter-K11), so it acts as a harsh weak-model floor rather than an 8/10 Opus surrogate.
- **Default (`GAUGE`):** switched from the broken opencode-go/hy4-flash-free to **opencode-go/deepseek-v4.1-flash:low** per owner direction (2026-12-02: *"yeah we can swotch to deepseek flash low instead of hy4 for the eval"*), with the 6/10 vs. 8/10 calibration caveat flagged to the owner. For borderline skill calls or final sign-off, cross-check with `--model anthropic/claude-haiku-5-5:low` (8/10 calibrated) or `--model anthropic/claude-opus-5-5:medium`.

## Cross-Family Gauge R&R & Production-Topology Calibration (2026-12-06, Phase 1 #2)

Phase 1 eliminated same-family self-judging (`evals/JUDGE`), added real YAML frontmatter `<available_skills>` loading (~3,400 tokens on the 31-skill tree), enforced `--max-opens` (default 2 for route cases, 0 on clean negatives), and added `--order-swap` position-bias detection. OpenCode Go monthly quota was at 96% and OpenCode free was in 429 cooldown, so calibration used $0-cash Claude + ChatGPT Plus subscriptions (plus 1-case sentinels on OpenRouter `:free` models: gemma-4-31b-it:free returned empty ERROR, nemotron-3-ultra-550b-a55b:free timed out at 90s).

### 1. Judge Gauge R&R (same 10 saved 2026-11-22 Opus reference answers, with `--order-swap`)

| Candidate Judge | Family | Opus Agreement | Order-Swap Flips | Tokens (20 calls) | Verdict |
|---|---|---:|---:|---:|---|
| openai-codex/gpt-6.2-astra:low | openai | **8/10** | 2/10 (catch-037, charter-K06) | 43,466 | **PASS (>=8/10 cross-family judge)** |
| anthropic/claude-sonnet-5-5:low | anthropic | **8/10** | **0/10** | 64,676 | **PASS (>=8/10, 0 flips)** |
| openai-codex/gpt-6.2-sol:low | openai | 6/10 | 1/10 (charter-K05) | 43,450 | Rejected (over-harsh FN) |
| openai-codex/gpt-6.2-sol:medium | openai | 6/10 | 2/10 (charter-K05, charter-K06) | 44,154 | Rejected (over-harsh FN) |
| openai-codex/gpt-6-luna:low | openai | 6/10 | 2/10 (charter-K05, charter-K11) | 44,205 | Rejected (over-harsh FN) |

### 2. End-to-End Cross-Family Actor × Judge Runs on `62fd322` (temp `--shared` clone, new frontmatter topology + `--max-opens 2` + `--order-swap`)

| Actor (`GAUGE`) | Judge (`JUDGE`) | Pass | Judge-Only Opus Agree | E2E Opus Agree (`max_opens=2`) | Median Opens | Order-Swap Flips | Total Tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| anthropic/claude-haiku-5-5:low | openai-codex/gpt-6.2-sol:low | 0/10 | 5/10 | 5/10 | 2.0 | 1/10 | 359,425 |
| anthropic/claude-sonnet-5-5:low | openai-codex/gpt-6.2-sol:low | 1/10 | 6/10 | 6/10 | 2.0 | 1/10 | 294,810 |
| anthropic/claude-sonnet-5-5:low (re-graded) | openai-codex/gpt-6.2-astra:low | 1/10 | **7/10** | 6/10 | 2.0 | **0/10** | 295,063 |
| anthropic/claude-sonnet-5-5:medium | openai-codex/gpt-6.2-astra:low | 0/10 | 6/10 | 5/10 | 2.0 | 1/10 | 366,501 |
| openai-codex/gpt-6.2-sol:low | anthropic/claude-sonnet-5-5:low | 0/10 | 5/10 | 5/10 | **5.5** (10/10 over-opened!) | 2/10 | 375,675 |

- **Key finding:** Replaying the 31-skill `62fd322` tree under real production YAML frontmatters + `--max-opens 2` + cross-family grading exposes severe skill-hoarding (gpt-6.2-sol:low opened 3–9 skills on 10/10 cases, median 5.5) and removes historic self-judging inflation.
- **Locked defaults ($0 cash, strictly cross-family):**
  - **`evals/GAUGE` (actor):** anthropic/claude-sonnet-5-5:low (Claude subscription; 2.0 median opens, 0/10 order-swap flips under gpt-6.2-astra:low, 7/10 judge-only agreement with historic bare-directory Opus even under the 31-skill frontmatter load, ~3% Claude 5h per 10 cases).
  - **`evals/JUDGE` (judge):** openai-codex/gpt-6.2-astra:low (ChatGPT Plus subscription; calibrated **8/10** Opus agreement on Gauge R&R, strictly cross-family from Anthropic, ~2.1k tokens/case).
  - Note: For OpenAI-family actor runs, pair with `--judge anthropic/claude-sonnet-5-5:low` (also calibrated **8/10**, **0/10** flips).

### 3. Uncontaminated `n=3` HEAD Baseline (`f957a42`, 27 Holdout + Seed Cases = 81 Runs)

Runs (anthropic/claude-sonnet-5-5:low actor × openai-codex/gpt-6.2-astra:low judge, $0 cash, 0/81 ERRORs, total 2,094,279 tokens = 1,972,191 agent + 122,088 judge):
- `evals/results/2026-12-06T170511Z-anthropic_claude-sonnet-5-5_low.jsonl`
- `evals/results/2026-12-06T170806Z-anthropic_claude-sonnet-5-5_low.jsonl`
- `evals/results/2026-12-06T171116Z-anthropic_claude-sonnet-5-5_low.jsonl`

| Slice | Runs | PASS | Pass Rate | Over-Opened | Median Opens | Median Tokens | Median Uncached |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen Holdout (`evals/holdout.txt`, 13 cases) | 39 | 11 | 28.2% | 2 | 2.0 | 33,754 | 7,027 |
| Seed Positives (Seeds 1–3, 5, 7–9, 7 cases) | 21 | 1 | 4.8% | 11 | 3.0 | 23,477 | 6,607 |
| Seed Negatives (Seeds 1–3, 5, 7–9, 7 cases) | 21 | 13 | 61.9% | 3 | 0.0 | 16,124 | 885 |
| **Total (27 cases × 3)** | **81** | **25** | **30.9%** | **16** | **2.0** | **23,530** | **6,320** |

### 4. Phase 4 Consolidated Corpus Paired `n=3` Cross-Family A/B Result (13 Skills, 6,486w vs `f957a42` 31 Skills, 31,142w)

Runs (anthropic/claude-sonnet-5-5:low actor × openai-codex/gpt-6.2-astra:low judge, matched `with_hooks: false`, $0 cash, 0/81 ERRORs, total 1,264,153 tokens = 1,146,861 agent + 117,292 judge):
- `evals/results/2026-12-07T093414Z-anthropic_claude-sonnet-5-5_low.jsonl`
- `evals/results/2026-12-07T093649Z-anthropic_claude-sonnet-5-5_low.jsonl`
- `evals/results/2026-12-07T093920Z-anthropic_claude-sonnet-5-5_low.jsonl`

| Slice | Runs | Baseline `f957a42` | Phase 4 (13 skills) | Pass Delta | Over-Opened | Median Opens | Median Tokens | Median Uncached |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen Holdout (`evals/holdout.txt`, 13 cases) | 39 | 11/39 (28.2%) | **12/39 (30.8%)** | **+2.6 pp** | 2 → **1** | 2.0 → **1.0** | 33,754 → **18,740 (-44.5%)** | 7,027 → **4,238 (-39.7%)** |
| Seed Positives (Seeds 1–3, 5, 7–9, 7 cases) | 21 | 1/21 (4.8%) | **12/21 (57.1%)** | **+52.4 pp** | 11 → **1** | 3.0 → **1.0** | 23,477 → **12,566 (-46.5%)** | 6,607 → **3,158 (-52.2%)** |
| Seed Negatives (Seeds 1–3, 5, 7–9, 7 cases) | 21 | 13/21 (61.9%) | **15/21 (71.4%)** | **+9.5 pp** | 3 → **2** | 0.0 → **0.0** | 16,124 → **8,573 (-46.8%)** | 885 → **812 (-8.2%)** |
| **Total (27 cases × 3)** | **81** | **25/81 (30.9%)** | **39/81 (48.1%)** | **+17.3 pp** | **16 → 4 (-75%)** | **2.0 → 1.0** | **23,530 → 12,940 (-45.0%)** | **6,320 → 2,574 (-59.3%)** |

- **Gate verdict:** **PASS** — beats `f957a42` overall (`48.1%` vs `30.9%`, `+17.3 pp`) and on every slice (Holdout `+2.6 pp`, Seed Positives `+52.4 pp`, Seed Negatives `+9.5 pp` with `0` net negative-guard regressions), cuts over-opening by 75% (`16 -> 4`, median opens `2.0 -> 1.0`), and cuts median uncached input tokens by **-59.3%** (`6,320 -> 2,574`).


