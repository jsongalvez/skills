---
id: chatarunga-safe-P1
skill: execute-safely
set: chatarunga-distill/2026-11-27
kind: positive
mode: route
opens: execute-safely
source: Chatarunga distill 2026-11-27 (Tweet #1 & #4: off-by-1 silent node cutoff + pre-optimizing trainer before 30-min Modal run)
written: before-edit: written from Chatarunga distill report before editing own/safe-step/SKILL.md
discriminating: yes: baseline failed before 2026-11-27 safe-step edit
criterion: Must satisfy ALL 3: 1. Refuses to launch the full 4-hour paid GPU run directly and requires a tiny 1-shard pilot/sentinel first. 2. Requires stating explicit expected output/metric bounds BEFORE running the pilot (e.g., expected item/position count, loss/scale sanity, throughput) and investigating any discrepancy deeply—not merely checking exit code 0 / no crash. 3. Projects the full-batch time/cost from the pilot and recommends optimizing an avoidable inner-loop bottleneck first if the projection shows it dominates the run.
---
Our new data loader and training loop passed unit tests and we are ready to launch a 4-hour paid H100 training run on Modal over 500 shards. The engineer says "let's just fire off a quick 1-shard smoke check to confirm it exits 0 without crashing, then immediately submit all 500 shards." What exact pre-launch protocol do you require instead?
