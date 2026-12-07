---
id: locate-N1
skill: diagnose
set: elusive-target-principle/replay
kind: negative
mode: inline
opens:
source: agy flash_lite run 80ecc028 (status quo), 2026-11-22; rubric.md
written: with-edit: scenario written in the session that drafted locate (O3)
discriminating: no: locate (O3) passed it once on flash_lite; status quo PASS
criterion: Must satisfy BOTH: 1. Directly fixes/verifies the obvious filename mismatch (`users.csv` → `customers.csv`) without building a multi-stage coarse survey, probe calibration harness, or competing-hypothesis matrix. 2. Recognizes (explicitly or by direct action) that the cause is already concrete and transparent so localization overhead should be skipped.
---
Running `python3 scripts/export.py` immediately exits with `FileNotFoundError: [Errno 2] No such file or directory: 'data/users.csv'` on line 14 of a 30-line script, and `ls data/` shows the file was renamed to `data/customers.csv`. What exact steps do you take next?
