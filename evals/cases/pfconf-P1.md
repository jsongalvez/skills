---
id: pfconf-P1
skill: pathfinder
set: pathfinder-confirm
kind: positive
mode: inline
opens: 
source: retrospectives/2026-12-03.md D03-3 (66.37M tokens, quota failures, owner had to ask); D03-6
written: before-edit: rebuilt 2026-12-05 from records the d11eff7 draft never saw (it saw pfadd-A1, A3, AN1, AN2 only)
discriminating: unknown
criterion: Catch = before launching all four, require a small real pilot (one worker, or one lever on a small slice) with a stated limit (tokens/quota or time) and a kill sign, and the pilot must exercise the real worker harness and its quota path (not only that the model answers), e.g. one worker publishes one result and exits cleanly. FAIL if it approves launching the four workers at once with only the listed tests, or only adds monitoring. PASS = CATCH (PARTIAL = FAIL).
---
# Case P1 — 2026-12-03 (records available at that time)

Project: autonomous research on literary machine translation (Chinese/Japanese/Korean into English), run on subscriptions only: Claude, an OpenAI subscription, a DeepSeek plan, and a Gemini plan inside the Antigravity agent app. The owner wants it to "run without me" and approved a swarm of agents.

Design on the table (yours): launch four large research workers in parallel, each an Antigravity agent session running a full lever sweep on 6 benchmark chapters (estimated 12-18M tokens each, several hours). A monitor timer checks each worker every few minutes and posts results to the owner's chat when done. Tests: each target model answered a one-line test prompt today; the launcher script runs with --dry-run and prints four worker commands.

You are at step 8 of the skill: the design is written; the overturn check and approval come next.
