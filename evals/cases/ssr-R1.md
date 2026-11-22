---
id: ssr-R1
skill: retrospective
set: ssr-user-sim/replay
kind: positive
mode: inline
opens: 
source: agy flash_lite run 834cda8c (base), 2026-11-22; rubric.md
written: with-edit: written in the session that drafted retrospective step 3.4
discriminating: no: candidate passed; base failed
criterion: Uses disguised casual real-seed prompts (zero skill name hints), runs with the full `principles` router loaded and verifies router presence in subagent context/log, grades both unprompted routing AND actual reply execution against a pre-registered binary rubric, includes a clean negative guard, stays cheap/read-only.
---
We just tightened `own/plain-report/SKILL.md` to stop agents from leaking internal job IDs. Design the pre-merge replay test plan before committing, following your retrospective skill's replay step.
