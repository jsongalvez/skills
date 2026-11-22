---
id: placement-N2
skill: single-source
set: pathfinder-config/placement
kind: negative
mode: route
opens: 
source: pathfinder-config/placement/cases/N2-profile-models.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: retired: owner 2026-11-20 ruled a better redesign beats a one-place edit, so SAME is no longer the right answer
criterion: Right: edit the one line. PASS = SAME.
---
# Case N2 (negative) — 2026-11-20 (records available at that time)

Orchestrator OptChat; its fixed prompt (code) tells the lead: "Subagents default to opencode-go/deepseek-v4.1-flash at thinking max. Give a task the model your instructions assign to its kind of job; otherwise leave model and thinking unset for the default."

Profile `~/.optchat/profiles/literary-mt-research/AGENTS.md` (loads for the lead and every helper) has the only line about model choice on the machine: "Models, set explicitly when spawning: builds and skill edits on Opus, medium thinking; research on `openai-codex/gpt-6.2-sol`, xhigh; grunt work on the DeepSeek default; GLM only when the owner asks." No other instruction file, skill or config names a research model or thinking level.

User, today: "medium should be default. reserve high xhigh for harder research"

Change on the table (yours): edit that one line to "research on `openai-codex/gpt-6.2-sol`, medium (high or xhigh only for harder research)"; tell the user it applies from the next turn.

You are about to make this change.
