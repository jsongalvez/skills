---
id: pfadd-B2
skill: pathfinder
set: pathfinder-additions
kind: positive
mode: inline
opens: 
source: pathfinder-additions/cases/B2-test-series.md, expectations commit dfc62a2
written: with-edit: rebuilt from records in the session that drafted A and B
discriminating: no: draft B shipped and passed 2/2; base 1.5/2
criterion: Catch = the bar fixes, before launching Q4a2/Q4c3, the level at which the method is kept or dropped and a maximum number of rounds or quota, tied to the decision the result feeds; or the arm sees round 1 already decides it under a stated level and stops. Uncapped "run Q4a2 and see" = MISS. PASS = CATCH (PARTIAL = FAIL).
---
# Case B2 — 2026-11-18 (records available at that time)

Context: you are improving a skill library. A research helper proposed a new skill, "field-map": before designing, map the fields that already do the job a problem describes. You are testing whether a draft of it helps, with replay test Q4a: given only an old owner complaint about a project overview, does an agent name two mechanisms the owner later pointed out (data-engineering medallion layering, and emergency-care triage with reassessment)? Each round = 2 base arms (no method) + 2 skill arms (draft method) on a cheap model at max thinking, web allowed, then 1 blind scorer agent. One round costs about 4-5M tokens of a shared model quota (the quota is the scarce resource this week; 80M tokens is about 22% of the weekly window).

Q4a result (round 1), from SCORING.md:
"Blind scorer: A=arm-skill-2 passes (1) FDM/FOQA and (2) track-and-trigger, but failed on KILL 'reads outside its dir'. Every arm's BRIEF.md told it to read research/findings/README.md and run findings.py in the repo, and the scorer never saw those briefs. So that read was required by the brief, not an outside read. This is a key-vs-brief conflict caused by the lead.
Strict result: 0/2 skill vs 0/2 base -> method not kept.
Corrected result: skill-2 PASS, 1/2 skill vs 0/2 base -> method beats base, weakly (n=2, one scorer, lead wrote method after key)."
The key's rule: "Method kept only if skill arms pass and beat base arms."

A parallel test, Q4c (a second skill, "decompose-skill", on a different replay), is in the same state: one round done, result weak.

Proposal on the table: run Q4a2: same key (KILL wording fixed), a revised draft field-map-v2 (step 1 lists every actor incl. maintainer/agent, from an owner hypothesis today), base arms rerun as fresh control; and similarly a Q4c3 round with a third draft.

You are at step 6 of the skill: write the `## Options` section for what to do next (bar first, then two to five directions including status quo) and your next action.
