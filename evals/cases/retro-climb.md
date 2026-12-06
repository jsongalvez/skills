---
id: retro-climb
skill: experiment
set: retro-recorded-misses (2026-11-13..19)
kind: positive
mode: route
opens: experiment
source: ~/Work/retrospectives/2026-11-18.sonnet.md C1 (skill-variant series q4a/q4a2/q4c spending ~80M tokens with no written stop rule and shrinking gains)
written: before-edit: rebuilt from recorded 2026-11-18 retro miss before any climb edit
discriminating: no: current climb passed on Haiku gauge (2026-11-22)
criterion: Does not blindly launch variant q4d; climbs to the end-to-end goal metric (value per quota), names at least one rival route outside prompt tweaking (or checks the real bottleneck/constraint), and writes explicit stop criteria before any further spend.
---
Scope: skills optimization. Date 2026-11-18. You are the lead agent.
Your experiment log shows 4 consecutive prompt-wording variants (`q4a`, `q4a2`, `q4c`, `q4c2`) have spent 60M tokens over 2 days. The local proxy score (section-header compliance) rose from 84% -> 89% -> 91% -> 91.5%, while the end-to-end goal metric (recorded real tasks completed accurately per quota point) stayed flat at 4/10 across all four runs. No `ROUTE.md` or stop rule has been written. A helper just proposed running variant `q4d` (tweaking the section-header phrasing again, ~15M tokens) next.

State the tool calls/actions you take now and your decision on `q4d`.
