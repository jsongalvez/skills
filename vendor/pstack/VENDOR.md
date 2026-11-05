# Vendored pstack

Copied as is, with the local changes listed below. Every skill in skills/ is symlinked into ~/.claude/skills, so Claude Code and opt-chat load them. OpenCode reads the same links through its Claude Code compatibility, so it gets them too. No hook is installed (hooks/ is unused).

- Source: https://github.com/michael-denyer/pstack-claude (Claude Code port), plugins/pstack, commit 2f789d9, version 0.9.129 (updated 2026-11-05; was 36885ea, 0.9.103)
- Port tracks upstream https://github.com/cursor/plugins pstack at c742dd61706fbacc1b95f1a20b7b988cf096ce6c (see the port's tools/upstream.json)
- upstream-docs/ is the upstream guide and README from cursor/plugins at 190d287
- Vendored 2026-10-21. License MIT, see LICENSE and NOTICE.md.

To update: re-clone, copy over, and read the git diff here before using it.

## Local changes

Everything else matches the port at 36885ea. LICENSE, NOTICE*.md and upstream-docs/ sit outside plugins/pstack, so keep them when copying.

- `OPT-CHAT.md` (new): how these skills run under opt-chat. No Agent tool: spawn subagents on Opus medium, never Sonnet. One worker commits to master; several work in Rift snapshots (`rift-ws new <branch>`) and open PRs to master. Deploys go through the deploy gate. ~/.opt-chat/AGENTS.md overrides it.
- `skills/poteto-mode/SKILL.md`: one line under Platform Adaptation that sends opt-chat to OPT-CHAT.md first.
- `skills/perf-playbook/` (new, ours): index of perf techniques with evidence from company_app and opt-chat, plus an ideas inbox. Not upstream; keep it when updating.

When updating from upstream, carry all three over and read the diff first.

## Backup

Pushed to the private repo jsongalvez/pstack-vendor. The setup repo jsongalvez/opt-setup restores it and relinks the skills.
