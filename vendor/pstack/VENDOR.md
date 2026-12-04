# Vendored pstack

Copied as is, with the local changes listed below. Pin and paths are in `UPSTREAM`. `install.sh` at the repo root links every skill in skills/ into ~/.claude/skills, so Claude Code and opt-chat load them. OpenCode reads the same links through its Claude Code compatibility, so it gets them too. No hook is installed (hooks/ is unused).

- Source: https://github.com/michael-denyer/pstack-claude (Claude Code port), plugins/pstack, commit 9c961f9, version 0.9.176 (updated 2026-12-05; was 51e1a45, same version string)
- Port tracks upstream https://github.com/cursor/plugins pstack at 0b46ec3 (v0.15.46, as of port b26c2b0; not rechecked at 9c961f9; see the port's tools/upstream.json)
- upstream-docs/ is the upstream guide and README from cursor/plugins at 190d287
- Vendored 2026-10-21. License MIT, see LICENSE and NOTICE.md.

To update: `tools/vendor-update.sh pstack [ref]` from the repo root, then read the git diff before committing. `tools/vendor-update.sh pstack --edits` prints our edits.

## Local changes

Everything else matches the port at the pin in `UPSTREAM`. LICENSE, NOTICE*.md and upstream-docs/ sit outside plugins/pstack, so keep them when copying.

- `OPT-CHAT.md` (new): how these skills run under opt-chat. No Agent tool: spawn subagents on Opus medium, never Sonnet. One worker commits to master; several work in Rift snapshots (`rift-ws new <branch>`) and open PRs to master. Deploys go through the deploy gate. ~/.opt-chat/AGENTS.md overrides it.
- `skills/poteto-mode/SKILL.md`: one line under Platform Adaptation that sends opt-chat to OPT-CHAT.md first.

The update script carries both over; read the diff first. perf-playbook, ours, moved to archive/perf-playbook (retired 2026-11-16).

## Backup

Part of the private repo jsongalvez/skills (folded in with history from jsongalvez/pstack-vendor, now archived).
