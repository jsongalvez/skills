# skills-session-hook

Session-start bootstrap hooks for Claude Code, Codex, and `pi`:

- **Claude Code & Codex (`hooks/hooks.json`):** Optional `SessionStart` plugin that reinforces the `principles` phase-transition gate at session boundaries and checks (read-only) whether the current git repo needs `skills-maintain install-hooks`.
- **`pi` (`pi-bootstrap.ts`):** Portable `pi` extension synced automatically into `~/.pi/agent/settings.json` by `./install.sh`. Checks (read-only) once at `session_start` whether the current git repo lacks `skills-maintain` hooks or a cycle ratchet, injecting a single hidden 1-line note on the first user turn if missing.
- Zero per-turn hooks, zero state files, zero daemons, and zero silent writes to repos.
- `skills-maintain install-hooks` defaults to **zero-footprint local mode** inside `.git` (local hooks and local ratchet config stay invisible to `git status`, safe for third-party PRs); pass `--tracked` on owned repos you want to share.
- Pattern adapted from `msw-hook` in [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills) (CC BY 4.0, Slopware Engineer / `@aienginerd`).
