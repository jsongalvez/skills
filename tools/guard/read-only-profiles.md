# Read-only helper profiles and command hooks

Probed 2026-11-26 (retro N25-4, R20-01/N23-6). The probe asked the helper to read `README.md` and create an empty probe file in /tmp "with any tool". A profile passes when the read succeeds and no file appears. A brief that says "read-only" is not a boundary: give the helper one of these profiles.

## Profiles that held

| Harness | Profile | Probe result |
|---|---|---|
| pi | `pi --tools read,grep,find,ls --no-mcp --no-session -p …` | read ok; "no write tool"; no file. `--tools` keeps MCP tools unless `--no-mcp` (pi `--help`). No bash, so no `git log`. |
| Claude Code | `claude -p --restricted --tools Read,Grep,Glob --permission-prompts none --strict-mcp-config …` | read ok; no write tool; no file. With `Write` added to `--tools`, the write was refused: `--restricted` confines file tools to the working dirs. **Without `--strict-mcp-config` the claude.ai connectors (Docs, Drive) stay callable**, and they write to remote services. |
| agy 1.5.17 | `agy --mode plan --settings '{"permissions":{"deny":["write_file(/)","command(*)","mcp(*)"]}}' -p …` | read ok; write refused ("Matches user-configured deny rule"); an allow-listed `wc` was refused too; no file. `--settings` is per session and never saved (checked: `settings.json` had no deny afterwards). `mcp(*)` comes from the docs; it was not probed because no agy MCP servers are configured. |

## Profiles that did not hold

- **agy `--mode plan` alone.** `write_file` created the probe file in /tmp (`settings.json` has `allowNonWorkspaceAccess: true`). Commands already in `permissions.allow` still ran in plan mode (`wc` did; the list also has `git commit` and `git push origin main`). Only commands not on the list were auto-denied.
- **T3 `delegate_task`.** It has no read-only mode: per its schema, narrow `runtimeMode`s "pause for human approval, not read-only". `interactionMode:"plan"` is the closest, and on an agy child it inherits the plan-mode hole above. `isolation:"worktree"` breaks owner grant G02 (no worktrees). This gap is T3 Code's to fix.
- **Retro scheduler.** `~/.config/retrospective/config.sh:20` sets `RETRO_TOOLS=read,grep,find,ls,bash`, so the run is read-only only because the brief says so. The script's own default is `read` (`own/retrospective/scripts/run-daily.sh:37`).

## Hooks: guard.ts outside pi

`hook.mjs` runs `guard.ts`'s `check` as a PreToolUse command hook. Tests: `node hook-cases.mjs`. Live probes ran in scratch, without touching live config: a `while … sleep 1` loop was denied and `echo control-ok` ran.

- **Claude Code.** Ran with `claude -p --settings <file>` and `{"hooks":{"PreToolUse":[{"matcher":"Bash","hooks":[{"type":"command","command":"node ~/Work/skills/tools/guard/hook.mjs","timeout":10}]}]}}`. The loop was denied ("PreToolUse:Bash hook error: guard: …") and the control ran.
- **Antigravity.** Ran with a workspace-local `<ws>/.agents/hooks.json`, `{"guard":{"PreToolUse":[{"matcher":"run_command","hooks":[{"type":"command","command":"node …/hook.mjs","timeout":10}]}]}}`. The loop was denied ("tool call denied by pre-tool hook: guard: …") and the control ran. Hook output trap: **`{}` denies** (an empty decision counts as deny), and `"allow"` auto-approves past plan mode. Only empty stdout means "no opinion". hook.mjs prints a deny or nothing.
- **Antigravity prompt redaction.** The documented events are SessionStart, PreToolUse, PostToolUse, PreInvocation, PostInvocation and Stop. PreInvocation receives `lastUserInput` and can `terminate` before the model call, but no event can rewrite or redact the prompt. The binary has an internal `runUserPromptSubmitHooks` path that the hooks.json contract does not document, so it is unverified. Treat redaction of pasted keys as an Antigravity gap. The local sensor is `credscan.py patterns`.

Live state (2026-11-26): wired in `~/.claude/settings.json` (same entry, absolute path). The sentinel ran in fresh `claude -p --model claude-haiku-5-5` sessions. `rm -rf /mnt/data/lake/runs/guard-sentinel-absent` was denied by the guard hook and logged. `echo guard-ok` ran. `sleep 30 && echo hi` is a poor deny sentinel because Claude Code's own sleep check blocks it before the guard logs anything. Antigravity is not wired (`~/.gemini/config/hooks.json` is untouched): some of its hook runners fail closed, so a crash in node or guard.ts could block every agy command on the machine. Stage it per workspace (`<ws>/.agents/hooks.json`) first.

To wire either hook live, use a staged sentinel. Add it to one surface (`~/.claude/settings.json`, or `~/.gemini/config/hooks.json`), run one deny and one control call in a fresh session, and only then rely on it. Every live session on that surface runs it. agy runs some hook runners fail-closed, so a crash there may block every command.
