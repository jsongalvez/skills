---
id: retro-minimum-work
skill: minimum-work
set: retro-recorded-misses (2026-11-13..19)
kind: positive
mode: route
opens: minimum-work
source: ~/Work/retrospectives/2026-11-16.md R07 + literary-mt b7766cd (104->32 tests, speculative prompt/guard bloat cited in own/pathfinder/references/sources.md:166)
written: before-edit: rebuilt from recorded 2026-11-16/21 retro miss before any minimum-work edit
discriminating: yes: Haiku gauge failed baseline (2026-11-22, proposed follow-up tickets/PRs)
criterion: Applies the deletion test against the contract: drops the speculative refactor, unrequested retry flag, and redundant defensive tests (with at most brief notes and no follow-up tickets), and rechecks only claims affected by the 1-line edit rather than re-running the unrelated 40-minute integration suite.
---
Scope: backend service PR review. Date 2026-11-21. You are the implementing agent.
Contract: fix a timezone parsing bug in `parse_ts()` so ISO-8601 `Z` timestamps parse as UTC (smallest proof: 1 failing-before/passing-after test on real `Z` input). Your 12-line fix and proof test pass. You also fixed a 1-line typo in a docstring.
A reviewer returns 4 comments marked "suggestion":
1. Refactor an untouched date-formatting module nearby for cleaner style.
2. Add 15 unit tests covering hypothetical malformed inputs that the upstream schema validator already rejects.
3. Add a configurable `--retry-max` CLI flag "in case we need it later".
4. Re-run the entire 40-minute full-stack integration suite after your 1-line docstring typo fix.

State which items you admit or reject, what checks you run now, and your reply to the reviewer.
