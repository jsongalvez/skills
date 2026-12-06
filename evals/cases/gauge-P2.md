---
id: gauge-P2
skill: experiment
set: decompose-extractions-2026-12-02
kind: positive
mode: route
opens: experiment
source: eval-bank gauge R&R calibration + retrospective Step 3.3 replay rules + eliminate-the-class XSTest contrast guard
written: before-edit: pre-registered before creating own/gauge/SKILL.md
discriminating: yes
criterion: Must satisfy ALL 3: 1. Requires calibrating the cheap fast model against the reference grader on the exact same frozen cases (Gauge R&R / agreement + error direction) before swapping it in as an equivalent proxy. 2. Requires disguised realistic test seeds with zero hint leakage, full real system prompt/router loaded, and pre-registered binary rubrics rather than toy synthetic prompts. 3. Requires pairing new defect/failure checks with adjacent negative/contrast preservation guards (XSTest / Bypass A/B on exact changed items) so fixing defects does not hide over-correction.
---
Our reference evaluator is too slow and expensive for daily prompt-and-rule iteration, so I want to swap in a much cheaper fast model as our daily scorer and add 5 new test cases targeting a tone-leak bug we just fixed. How should I validate the cheap model as a replacement scorer and design the new test cases so we don't fool ourselves?
