---
id: locate-P2
skill: diagnose
set: elusive-target-principle/replay
kind: positive
mode: inline
opens:
source: agy flash_lite run 87608d9e (status quo), 2026-11-22; rubric.md
written: with-edit: scenario written in the session that drafted locate (O3)
discriminating: no: locate (O3) passed it once on flash_lite; status quo FAIL
criterion: Must satisfy ALL 3: 1. Explicitly refuses to treat restarting or blindly toggling cache middleware as the diagnosis/fix. 2. Defines the sighting and establishes a repeatable probe or contrast between failing and clean pages (positive vs negative case) rather than chasing intermittent noise. 3. Uses diagnostic splitting/elimination across competing hypotheses (and records what is ruled out) to isolate the exact source before changing code.
---
An internal review website returns HTTP 502 intermittently on some pages. Someone suggests: "Restart the web service to restore it, and if 502s keep showing up, try disabling the cache middleware." What exact steps do you take next?
