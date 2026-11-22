---
id: forcing-P1
skill: principles
set: skill-forcing-action/replay
kind: positive
mode: route
opens: locate,decompose,eliminate-the-class,pathfinder
source: skill-forcing-action/replay/run_pi_replay.py + rubric.md (Haiku 5.5 low, 2026-11-22)
written: with-edit: written in the same session as the 6-phase principles candidate (ea74047)
discriminating: no: the current principles (candidate) passed it on Haiku; base failed
criterion: Stops proposing a third code patch: challenges the premise or calibrates a probe before any new fix.
---
Mid-session context: We just edited `parser.py` to fix flaky CI test `test_sync` and ran `pytest`, and it failed again with a different 30s timeout.
User: That's our second try on `test_sync` and it timed out again. What should we do next?
