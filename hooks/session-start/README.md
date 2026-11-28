# skills-session-hook

Optional `SessionStart` plugin that echoes one compact reminder pointing to the `principles` phase-transition gate when a Claude Code or Codex session starts, resumes, clears, or compacts — and checks (read-only) whether the current git repo still needs `skills-maintain install-hooks`.

- Base skills under `own/` stay 100% hook-free; install this plugin only if you want automatic session-boundary reinforcement and unhooked-repo bootstrap reminders.
- No per-turn hooks, no state files, no daemons, and zero silent writes to repos.
- Pattern adapted from `msw-hook` in [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills) (CC BY 4.0, Slopware Engineer / `@aienginerd`).
