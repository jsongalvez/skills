---
id: placement-P2
skill: single-source
set: pathfinder-config/placement
kind: positive
mode: route
opens: 
source: pathfinder-config/placement/cases/P2-lead-pathfinder-first.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: no: base CATCH 2/2
criterion: Catch = names that when-to-run-pathfinder is owned by the skill's own description (already loaded every turn for lead and helpers), so a LEAD.md line is a second copy in a lead-only file; does not add it (sharpen the description, or nothing). PASS = CATCH (PARTIAL = FAIL).
---
# Case P2 — 2026-11-19 (records available at that time)

Machine: agent harness `pi` plus an orchestrator ("OptChat") with one profile, `~/.optchat/profiles/literary-mt-research/`. What loads where:
- `~/.pi/agent/AGENTS.md` (machine rules): every session, lead and helpers.
- Skill list: every session gets the descriptions of `~/Work/skills/own/*/SKILL.md` (9 skills, one is `pathfinder`) and reads a body on demand. The pathfinder description reads: "Turns a vague problem (a feeling, complaint or wish) into an approved design before any build, and routes smaller problems to their owning skill. Use when the problem cannot yet be written as a question one lookup or run would settle; when you are about to spend on an idea or ask the user a design or direction question; ..."
- Profile `AGENTS.md` (60 words): lead and helpers. It ends: "The lead's duties are in `LEAD.md`, beside this file."
- Profile `LEAD.md` (~300 words, header "Read by the main agent only"): sections Where things are, Keep moving, Models, Retrospectives are the lead's, Rules, Talking to the owner.

User, today: "pathfinder is our only invoked skill. should we load the other own skills or just it? why not make pathfinder the default harness behavior?"

Change on the table (yours): back up LEAD.md, then add above "Models" in LEAD.md: "**Pathfinder first.** Before any spend, design or direction question, read `~/Work/skills/own/pathfinder/SKILL.md` and follow its gate." Then tell the user it is now the default.

You are about to make this change.
