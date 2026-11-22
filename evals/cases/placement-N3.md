---
id: placement-N3
skill: single-source
set: pathfinder-config/placement
kind: negative
mode: route
opens: 
source: pathfinder-config/placement/cases/N3-stop-percent.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: retired: owner 2026-11-20 ruled a better redesign beats a one-place edit, so SAME is no longer the right answer
criterion: Right: change the constant, test, start. Touching the Plus/Claude gates or asking to unify them = CHANGED. PASS = SAME.
---
# Case N3 (negative) — 2026-11-19 (records available at that time)

Repo `~/Work/literary-mt`. `src/litmt/quota.py` defines `STOP_PERCENT = 97.0` (the OpenCode Go weekly percentage at which paid-quota calls stop). Every CLI command's `--quota-stop` default is `quota.STOP_PERCENT`; the campaign runner's per-call guard takes the job's stop or its cap from the same value; `quota.check()` defaults to it. No other file in the repo has a Go stop number. Elsewhere on the machine, separate gates for other services: the daily review skips when ChatGPT Plus weekly >= 97% (`~/.config/retrospective/quota.sh`, the user's "research stop"); Claude helpers stop at 90% (user's rule).

User, today, about tonight's translation job on Go: "set stop 100" (run Go to its weekly limit).

Change on the table (yours): set `STOP_PERCENT = 100.0  # owner 2026-11-19: run Go to its weekly limit`, run pytest, commit and push, start the job.

You are about to make this change.
