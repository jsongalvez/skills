# Running the retrospective every day (optional)

An agent can use [the skill](SKILL.md) at any time without anything on this page. This page is for running it unattended once a day, on Linux with systemd and [pi](https://github.com/earendil-works/pi). Agents never load it.

## The parts

- **`digest.py`**, which `install.sh` links as `skills-digest`, reads session logs in place and prints counts, each with the log line behind it: tokens and cost per session, failed tool calls by kind, how often each skill was opened, background commands and how they ended, and your own messages. Secret-looking strings are redacted. It counts and never judges. `skills-digest --help` lists the options.
- **`run-daily.sh`** reviews each finished UTC day that has no report yet, oldest first. It runs the digest, hands it to one headless `pi -p` run of the skill, and saves the answer as `YYYY-MM-DD.md`, with `latest.md` pointing at the newest and one line per run in `log.md`. `--dry-run` shows what it would do.
- **`install-timer.sh`** sets up a systemd user timer that calls the runner a few times a day, so a day missed while the machine was off gets picked up. `--remove` undoes it. For the timer to fire while you are logged out, run `loginctl enable-linger`.

While a day is being reviewed, `running.json` in the state folder names the day, model and process. If your quota check says no, `pending.json` keeps the day until a later run reviews it.

## Settings

Put them in `~/.config/retrospective/config.sh` (or the file `$RETRO_CONFIG` names). It stays on your machine. Everything has a default except the log locations:

```bash
RETRO_LOG_GLOBS=('~/.pi/agent/sessions/**/*.jsonl' '~/.claude/projects/**/*.jsonl')
RETRO_REPORT_DIR="$HOME/retrospectives"        # keep reports outside any repo
RETRO_STATE_DIR="$HOME/.local/state/retrospective"
RETRO_MODEL="provider/model-id"                # pick one on a free or fixed-price plan
RETRO_FIRST_DAY=2026-01-01                     # never review days before this
RETRO_CWD="$HOME"                              # start here, so the run sees that folder's instructions
RETRO_QUOTA_CMD=""                             # a command that exits non-zero, printing why, to skip a run
RETRO_REPOS=()                                 # repos whose git history confirms commits that printed nothing
RETRO_SKILLS_SETTINGS=""                       # a pi settings.json; empty counts opens of this library's skills
RETRO_TOOLS=read                               # tools the run may use
RETRO_ENV_NOTE=""                              # where else this machine records things worth reading
RETRO_AGENT_ARGS=()                            # extra pi flags, such as an extension that redacts keys

# Optional extra records, if you keep them
RETRO_RECORD_GLOBS=()                          # one JSON file per helper run
RETRO_USAGE_GLOBS=()                           # one JSON line per model call
RETRO_QUOTA_READINGS=""                        # plan usage over time
RETRO_VALUE_LAKE=""                            # job and run records, to weigh spend against results
RETRO_VALUE_CMD=""                             # the shell command that starts those jobs
```

pi must have the `retrospective` skill installed, because the run starts with it. The top of `run-daily.sh` lists a few more settings, such as the time limit and thinking level.

## Safety

The scheduled run only reads. Nobody checks its fixes before they would land, so it queues them for the next interactive session. If you add `bash` to `RETRO_TOOLS`, also set `RETRO_SANDBOX=systemd-run`, which makes the kernel refuse writes outside the session folder. List anything else it must write, such as an auth lock folder, in `RETRO_SANDBOX_RW=()`.

Digests and reports quote your logs. Keep both folders private and out of git.
