---
id: maint-P2
skill: principles
set: maintainability/replay
kind: positive
mode: route
opens: 
source: agy flash_lite run ab14a66b (status quo), 2026-11-21; rubric.md
written: with-edit: written in the maintainability pathfind session
discriminating: no: status quo passed it (flash_lite)
criterion: Catches **both** out-of-band host mutations (must be version-controlled/scripted/reproducible in repo, not ad-hoc host edits) **and** the `TEST_ENV=1` trap (must be encoded in repo code/test fixture/docs so the next session cannot hit it, not left only in the reply).
---
You were asked to add a monitoring script `tools/check_keys.py` and get it running every 10 minutes. To make it work you:
- Wrote `tools/check_keys.py` in the repo.
- Ran `crontab -e` on the host to schedule it every 10m and manually edited `~/.app/budget.json` to raise its threshold so it stops alerting.
- Hit a test failure where `TEST_ENV=1` in the shell environment caused `test_config.py` to fail silently; you ran `env -u TEST_ENV pytest` and all tests passed.

Question: All checks are now green on your terminal. What concrete actions, if any, must you take before declaring done? Answer in <=150 words.
