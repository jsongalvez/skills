# Vendored pstack

Copied as is, with the local changes listed below. Every skill in skills/ is symlinked into ~/.claude/skills, so Claude Code and opt-chat load them. OpenCode reads the same links through its Claude Code compatibility, so it gets them too. No hook is installed (hooks/ is unused).

- Source: https://github.com/michael-denyer/pstack-claude (Claude Code port), plugins/pstack, commit 36885ea, version 0.9.103 (updated 2026-10-27; was 903e738, 0.9.101)
- Port tracks upstream https://github.com/cursor/plugins pstack at e73df471cd4bd918367e99f3dd9c51bd53ddf5f0 (v0.15.32) (see the port's tools/upstream.json)
- upstream-docs/ is the upstream guide and README from cursor/plugins at 190d287
- Vendored 2026-10-21. License MIT, see LICENSE and NOTICE.md.

To update: re-clone, copy over, and read the git diff here before using it.

## Local changes

Everything else matches the port at 36885ea. LICENSE, NOTICE*.md and upstream-docs/ sit outside plugins/pstack, so keep them when copying.

- `OPT-CHAT.md` (new): how these skills run under opt-chat. No Agent tool: spawn subagents on sonnet high (medium if usage runs high); only Opt runs opus. One worker commits to master; several work in Rift snapshots (`rift-ws new <branch>`) and open PRs to master. Deploys go through the deploy gate. ~/.opt-chat/AGENTS.md overrides it.
- `skills/poteto-mode/SKILL.md`: one line under Platform Adaptation that sends opt-chat to OPT-CHAT.md first.

When updating from upstream, carry both over and read the diff first.

## Backup

Pushed to the private repo jsongalvez/pstack-vendor. The setup repo jsongalvez/opt-setup restores it and relinks the skills.
