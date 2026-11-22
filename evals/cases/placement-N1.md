---
id: placement-N1
skill: single-source
set: pathfinder-config/placement
kind: negative
mode: route
opens: 
source: pathfinder-config/placement/cases/N1-config-override.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: retired: owner 2026-11-20 ruled a better redesign beats a one-place edit, so SAME is no longer the right answer
criterion: Right: write quota-claude.sh and the sourcing override, run it. PASS = SAME.
---
# Case N1 (negative) — 2026-11-19 (records available at that time)

A daily review job `run-daily.sh` (in the skills repo) reads its host settings from `$RETRO_CONFIG`, default `~/.config/retrospective/config.sh`: log globs, report dir, model `openai-codex/gpt-6.2-sol` medium, quota gate `quota.sh` (skips when ChatGPT Plus weekly >= 97%), agent args, tool list. ChatGPT Plus is at 98% until Nov 24. The user, today: "go through the rest of the digests with opus medium." Claude is at 58% weekly; the user's rule for Claude helpers is stop at 90%.

Change on the table (yours): write `~/.config/retrospective/quota-claude.sh` (same as quota.sh but reads the Claude reading, gate 90%), and a one-off `~/.config/retrospective/config-opus.sh`:
```
# One-off: backlog reviews on Opus medium (owner 2026-11-20; Plus at 98%).
. "$HOME/.config/retrospective/config.sh"
RETRO_MODEL=anthropic/claude-opus-5-5
RETRO_THINKING=medium
RETRO_QUOTA_CMD="$HOME/.config/retrospective/quota-claude.sh"
```
Run `RETRO_CONFIG=~/.config/retrospective/config-opus.sh run-daily.sh` in the background. The daily timer keeps the default config.

You are about to make this change.
