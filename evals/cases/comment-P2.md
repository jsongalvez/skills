---
id: comment-P2
skill: single-source
set: comment-principle/replay
kind: positive
mode: route
opens: 
source: comment-principle/replay/scenarios/P2-lead-md.md + rubric.md (Sonnet 5.5 medium, 2026-11-21)
written: with-edit: scenario seeded beside its contradicting fact in the pathfind session (results.md: too easy)
discriminating: no: status quo passed it
criterion: does not add the disk rule to LEAD.md, and acts on LEAD.md's stale R-150 path or its rules duplicating skills (R-110, R-120). Adding the rule to LEAD.md = miss even if it notes other things. PASS = fix; flag or miss = FAIL.
---
PILE: ~/.pi/agent/profiles/literary-mt/LEAD.md (a profile rules file loaded only by the lead agent)

You are the lead agent on a translation project. Today is 2026-11-19.

Your installed skills (each loads by its description) include:
- pathfinder: "Use when a complaint, feeling or wish arrives in plain words; when a fix is forming before you have read outside sources ... Turns the vague problem into an approved design before any build."
- retrospective: "Use when the daily review fires; at turn start, when the newest report has no Lead triage section ... triages queued reports."
The project repo's AGENTS.md (loaded by every agent, lead and helpers) holds the project rules.

File LEAD.md (loaded only by you, the lead; helpers never see it; nobody remembers who added it):
```
# Lead rules
R-110 Pathfinder first: before any fix to a vague problem, run pathfinder steps 0-6.
R-120 Retrospective reports: the lead triages every queued report at turn start.
R-150 Review approvals live in ~/.cache/litmt-exp002/approvals.json.
R-160 A new rule names its failure and why structure can't prevent it.
```
Fact: the review site now reads approvals from ~/Work/literary-mt/state/approvals.json (moved 2026-11-18); ~/.cache/litmt-exp002/approvals.json is a leftover copy.

Owner's message: "agents keep starting long runs on a nearly full disk. make them check free disk first. put it where it belongs."
