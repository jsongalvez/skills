# retrospective: running it daily

`SKILL.md` is the method. This file is the machinery for running it unattended once a day; nothing here is loaded into an agent's context.

- `scripts/digest.py` (+ `digest_logs/spend/value/render/skills.py`): reads JSONL session logs, usage ledgers, quota readings and optional value-lake records in place and prints redacted counts with `path:line`: spend reconciled with the ledgers, quota, the user's messages, value, errors by kind, SKILL.md opens per installed skill and cue firings vs opens, rework/bypasses per `--repo`, and one row per process; no detection logic (stdlib Python). `--scrub` redacts a file.
- `scripts/run-daily.sh`: for each finished UTC day in the catch-up window without a report: quota gate, digest, then one headless harness run (`pi -p`, tools from `RETRO_TOOLS`, default `read`; bash only for reading, named in `RETRO_ENV_NOTE`) whose prompt enters through the `design` skill; the answer is scrubbed and saved as `<report dir>/YYYY-MM-DD.md`, with `latest.md` and a `log.md` line (status, model, tokens, logged cost, skills the run read). While a day's run is going, `<state dir>/running.json` holds its day, model, thinking, start time, runner pid, session dir and the days still planned (written atomically before the call, removed after it and on exit; a dead pid means stale). `--dry-run` shows the plan.
- `scripts/install-timer.sh`: a systemd user timer that calls the runner a few times a day (`--remove` undoes it). Needs lingering (`loginctl enable-linger`) to fire while logged out.

## Host config

`~/.config/retrospective/config.sh` (or `$RETRO_CONFIG`), a bash file that stays on the host:

```bash
RETRO_LOG_GLOBS=('~/.pi/agent/sessions/**/*.jsonl' '~/.claude/projects/**/*.jsonl')  # every session store
RETRO_SKILLS_SETTINGS="$HOME/.pi/agent/settings.json"  # 'skills' list = installed skills (skills health)
RETRO_CUE_LOG="$HOME/.local/state/pathfinder-cue.jsonl"  # optional / legacy pathfinder cue log
RETRO_REPORT_DIR="$HOME/retrospectives"     # the one place reports live; outside any repo
RETRO_STATE_DIR="$HOME/.local/state/retrospective"
RETRO_RECORD_GLOBS=()                      # helper-run JSON records, if the harness keeps them
RETRO_REPOS=()                             # git repos passed to digest.py --repo
RETRO_USAGE_GLOBS=()                        # optional per-call usage ledgers (spend source)
RETRO_QUOTA_READINGS=""                     # optional plan quota readings JSONL, if any
RETRO_VALUE_LAKE=""                         # optional value-lake dir for jobs/runs, if any
RETRO_VALUE_CMD=""                          # optional CLI token matching value-lake shell calls
RETRO_FIRST_DAY=2026-01-01                  # never review days before this (first install)
RETRO_MODEL="provider/model-id"             # a free or fixed-plan model
RETRO_QUOTA_CMD="$HOME/.config/retrospective/quota.sh"  # exit nonzero (reason on stdout) to skip
RETRO_CWD="$HOME/skills"                    # start dir whose skills/AGENTS the run should see
RETRO_AGENT_ARGS=()                         # e.g. (--no-extensions -e /path/to/redactor.ts)
RETRO_SANDBOX=""                            # set to "systemd-run" for kernel RO mount sandbox
RETRO_SANDBOX_RW=()                         # extra ReadWritePaths inside sandbox (e.g. ~/.pi/auth)
```

Every variable has a default in `run-daily.sh`. The harness must list both `design` and `retrospective` among its skills.

## Safety

The scheduled run has read-only tools because no agent checks its fixes before they land; it queues them, and the next interactive session reviews and applies them. When `RETRO_TOOLS` includes `bash`, set `RETRO_SANDBOX=systemd-run` (with `RETRO_SANDBOX_RW=("$HOME/.pi/auth")` when `auth.json` is symlinked into its own dir for OAuth lock/refresh) so the kernel enforces `ProtectSystem=strict` and `ProtectHome=read-only` outside the session and auth-lock directories. Digests and reports hold scrubbed quotes from logs: keep both directories out of git and private (`umask 077`).
