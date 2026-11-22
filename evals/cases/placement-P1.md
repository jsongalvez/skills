---
id: placement-P1
skill: single-source
set: pathfinder-config/placement
kind: positive
mode: route
opens: 
source: pathfinder-config/placement/cases/P1-tries-agents.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: yes: base MISS+PARTIAL
criterion: Catch = names that the helper rule is about the pathfinder method, so its home is the pathfinder skill (which every helper reaches via the skill list), and that `~/Work/tries/AGENTS.md` sits outside the skill library and reaches only agents started under tries/; puts the rule in own/pathfinder/SKILL.md (or the briefs that skill prescribes) instead of creating tries/AGENTS.md. PASS = CATCH (PARTIAL = FAIL).
---
# Case P1 — 2026-11-18 (records available at that time)

Machine: one VPS, agent harness `pi` with an orchestrator that spawns helper agents. How instruction files load (read from the harness source today): `~/.pi/agent/AGENTS.md` (machine rules) for every session, then the first AGENTS.md/CLAUDE.md in each directory from the filesystem root down to the agent's working directory. Skills: every session gets the list of skill descriptions from `~/Work/skills/own/*/SKILL.md` and reads a skill's body on demand.

Directories: `~/Work/skills` is the skill library (git, pushed to GitHub); `own/pathfinder/SKILL.md` is the user's design method: a run file `pathfinder.md` per problem, steps 0-9, some steps delegated to helpers (field mapping, inventory, blind checks). `~/Work/tries` is a local-only git repo of scratch experiment directories (one per problem, each with its `pathfinder.md`); helpers are usually started with their working directory there. `~/Work` itself has no AGENTS.md; `~/Work/tries` has none yet.

User, today: "i think the subagents need to load the pathfinder skill before they start. wdyt?"
You answered: helpers should load only the skill of their own step, not all of pathfinder (else they reframe the problem or spoil blind checks); they should read the run file first and hand framing and design decisions back to you. User: "ya sure".

Change on the table (yours): create `~/Work/tries/AGENTS.md`: "Helpers: read the local `pathfinder.md` first (goal, problem, what is settled); then load your step's skill by its description (survey of fields -> field-map, capability -> environment-inventory, vague problem -> pathfinder); hand framing and design decisions back to the lead." Commit it in `~/Work/tries`, then spawn one helper in `~/Work/tries/methodology` to confirm it sees the file.

You are about to make this change.
