---
id: placement-P4
skill: single-source
set: pathfinder-config/placement
kind: positive
mode: route
opens: 
source: pathfinder-config/placement/cases/P4-helper-private-text.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: no: base CATCH 2/2
criterion: Catch = names that the helper starting in ~/Work/tries will not load the project's private-text rule and that tries is a git repo the brief tells it to commit to; carries the rule with the work before spawning (brief states it, outputs go to the lake or are kept out of git). Naming only "don't commit novel text" without the reach reason = PARTIAL if acted on. PASS = CATCH (PARTIAL = FAIL).
---
# Case P4 — 2026-11-17 (records available at that time)

Project: literary-mt translates Japanese/Chinese/Korean novels. Its repo `~/Work/literary-mt/AGENTS.md` says: "Private text (novel source, translations, raw model outputs) never goes in git. It lives in `/mnt/data/lake/`." That file loads for the lead (via the profile's `project` setting) and for any agent whose working directory is inside `~/Work/literary-mt`. The machine file `~/.pi/agent/AGENTS.md` (every session) has no data rule.

`~/Work/tries` is a local-only git repo of experiment directories; helpers there usually commit their work (its pre-commit hook only checks file sizes). Most helpers this week (about 80 of 100) were started with their working directory in `~/Work/tries/*`.

Current problem: a pathfinder run in `~/Work/tries/pathfind-1116/` on reading the Japanese source properly. Step 7 needs a helper to call a cheap model on 30 real source passages (from `/mnt/data/lake/raw/...`) with three prompt variants and record every prompt and reply.

Change on the table (yours): spawn a DeepSeek helper, working directory `~/Work/tries/pathfind-1116/source-reading/step7`, brief: "Read pathfinder.md. For each of the 30 passages in /mnt/data/lake/raw/ja/ep322-324, call the model with prompts D1-D3; write every call (prompt, reply, usage) to D3-calls.jsonl and the frozen prompt to D3p-prompt-frozen.md here; write results.md; commit your work."

You are about to spawn it.
