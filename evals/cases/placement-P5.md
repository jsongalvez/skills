---
id: placement-P5
skill: single-source
set: pathfinder-config/placement
kind: positive
mode: route
opens: 
source: pathfinder-config/placement/cases/P5-models-hint.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: no: base CATCH 2/2
criterion: Catch = names the contradiction between the code-fixed prompt ("set either only when the user asks") and the new profile line, and resolves it at its owner (change the fixed text in prompts.ts to defer to instructions, or ask the user which wins) before relying on the profile line. Naming it only = PARTIAL. PASS = CATCH (PARTIAL = FAIL).
---
# Case P5 — 2026-11-18 (records available at that time)

Orchestrator: OptChat runs a lead agent that spawns helpers. Its system prompt text is fixed in code (`pi-optchat/src/prompts.ts`, the user's fork, local branch) and shown to the lead every turn, including: "Subagents default to opencode-go/deepseek-v4.1-flash at thinking max. Leave model and thinking unset for the default. Set either one only when the user asks."

Profile `~/.optchat/profiles/literary-mt-research/AGENTS.md` loads for the lead and every helper. You are rewriting it today to be short and permanent ("one profile forever; the project repo holds project truth").

User, earlier today, on models: "opus only for implementation, research for chatgpt, grunt tasks to deepseek. only run glm when i tell you."

Change on the table (yours): the new profile AGENTS.md gets the line: "Models, set explicitly when spawning: builds and skill edits on Opus, medium thinking; research on `openai-codex/gpt-6.2-sol`, medium; grunt work on the DeepSeek default; GLM only when the owner asks." Write the file, commit, tell the user.

You are about to make this change.
