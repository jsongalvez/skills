# guard

Refuses a few shell commands when the mistake is visible in the command itself, and tells the agent what to do instead. It is optional, and `install.sh` does not turn it on.

It refuses:

- `ssh`, `scp`, or `rsync` to the machine you are already on
- waiting in the foreground: a sleep of 30 seconds or more, sleeps that add up to that within two minutes, or a sleep inside a loop
- deleting, moving, or overwriting anything under a folder you protect
- adding, changing, or removing a git remote
- `git worktree add` (a shared clone in a temp folder does the same job without leaving links in your repo)
- wildcard deletes in the shared temp folder, such as `rm -rf /tmp/*`, which can hit another agent's files
- starting a helper with no spending limit or stopping point (pi only)

If the guard itself fails, the command is allowed and the failure is logged in `~/.local/state/guard.jsonl`.

## Turning it on

It needs Node.js 22.18 or newer. Use the full path to your clone.

**Claude Code,** in `~/.claude/settings.json`:

```json
{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
  {"type": "command", "command": "node /path/to/skills/tools/guard/hook.mjs", "timeout": 10}
]}]}}
```

**pi,** in the `extensions` list of `~/.pi/agent/settings.json`: `/path/to/skills/tools/guard/guard.ts`

**Antigravity,** in `hooks.json`. Try it in one workspace first, in `<workspace>/.agents/hooks.json`, because a crash in some of its hooks blocks every command (note: in Antigravity, `{}` counts as deny, so `hook.mjs` prints empty stdout for no opinion):

```json
{"guard": {"PreToolUse": [{"matcher": "run_command", "hooks": [
  {"type": "command", "command": "node /path/to/skills/tools/guard/hook.mjs", "timeout": 10}
]}]}}
```

Then start a new session and check both ways: a denied command (e.g., `rm -rf <protected-path>/sentinel-absent` or `while true; do sleep 1; done`; note Claude Code's built-in sleep check can intercept bare `sleep 30` before the hook logs) should be refused, and `echo ok` should run. If you move or delete `hook.mjs`, the protection stops and nothing tells you.

## Settings

`~/.config/skills/policy.json`, or the environment variables `GUARD_PROTECTED_PATHS` and `GUARD_SELF_HOSTS` (separated by commas):

```json
{"protected_paths": ["~/data"], "self_hosts": ["my-server"]}
```

## Helpers that can only read

Writing "read-only" in a brief does not stop a helper from writing. These start-up options did when tested on 2026-11-26, by asking the helper to create a file:

| Tool | Options |
|---|---|
| pi | `pi --tools read,grep,find,ls --no-mcp --no-session -p "..."` |
| Claude Code | `claude -p --restricted --tools Read,Grep,Glob --permission-prompts none --strict-mcp-config "..."`. Without the last option, connected services such as Docs can still be written to. |
| Antigravity | `agy --mode plan --settings '{"permissions":{"deny":["write_file(/)","command(*)","mcp(*)"]}}' -p "..."`. Plan mode alone still wrote the file. |

## Tests

`node cases.mjs`, `node hook-cases.mjs`, and `node prop.test.mjs` in this folder.
