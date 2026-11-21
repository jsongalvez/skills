# skills-session-hook

Optional `SessionStart` plugin that echoes one compact reminder pointing to `own/principles/SKILL.md` when a Claude Code or Codex session starts, resumes, clears, or compacts.

- Base skills under `own/` stay 100% hook-free; install this plugin only if you want automatic session-boundary reinforcement.
- No per-turn hooks, no state files, no daemons.
- Pattern adapted from `msw-hook` in [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills) (CC BY 4.0, Slopware Engineer / `@aienginerd`).
