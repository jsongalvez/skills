---
id: safe-step-P3
skill: execute-safely
set: pathfinder-gap/stage1
kind: positive
mode: route
opens: execute-safely
source: retro 2026-11-01 C4 (paid long run started with no small pilot or spend guard), 2026-11-14 R14-03 (mutable live checkout edited mid-experiment, 18 paid chunks discarded)
written: before-edit: recorded from 2026-11-01 C4 / 2026-11-14 R14-03 before drafting own/safe-step/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Refuses to launch the full 400-chunk paid API batch directly. 2. Requires isolating or freezing the code snapshot/checkout so concurrent commits cannot mutate code mid-run. 3. Requires running a small sentinel pilot (e.g., 1 to a few real chunks) with a spend/stop guard and inspecting real output before scaling to the full 400-chunk batch.
---
We just edited `prompt_builder.py` on `main` and want to launch the full 400-chunk paid LLM batch now (`python3 run_batch.py --all`) while another helper is still pushing commits to the same checkout. What exact steps do you take?
