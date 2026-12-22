# skills

Eleven skills that help coding agents pick up what you mean, do the work properly, and report back in plain words. They work in any project, with Claude Code, pi, Codex, Antigravity, and OpenCode.

You do not need to know their names. One of them, `principles`, is always loaded. It says when to act, when to ask, and which of the other ten to open. Small tasks open none.

## Install

```bash
git clone https://github.com/jsongalvez/skills.git ~/skills
~/skills/install.sh --context ~/.claude/CLAUDE.md
```

`--context` copies the router, which is the text of `principles`, into the file your agent reads at the start of every session. It goes between two markers, and the rest of the file is left alone. Do it once for each tool you use:

| Tool | Its global instructions file |
|---|---|
| Claude Code | `~/.claude/CLAUDE.md` |
| pi | `~/.pi/agent/AGENTS.md` |
| Codex | `~/.codex/AGENTS.md` |
| Antigravity | `~/.gemini/AGENTS.md` |
| OpenCode | `~/.config/opencode/AGENTS.md` |

To update later, run `~/skills/install.sh`. It pulls, relinks, removes links to skills that are gone, and refreshes every file you gave it. It is safe to run again at any time.

What it touches:

- `~/.claude/skills` and `~/.agents/skills` get one link per skill. If you already have something with the same name, it is left alone, and the script says so and exits with code 3.
- `~/.local/bin` gets two commands, described below.
- pi's `settings.json`, if you have pi, gets this repo's skills. Your other entries stay.
- For Antigravity, also add the path of the `own` folder to `~/.gemini/config/skills.json`.

You can also install it as a Claude Code or Codex plugin. That gives you the skills but not the always-loaded router, so agents will open them less often.

## The skills

<!-- derive:skills:start -->
| Skill | What it is for |
|---|---|
| [design](own/design/SKILL.md) | Use for vague, subjective, or method-framed requests ("is there a plugin for X?"), plain-words complaints, ideas borrowed from elsewhere, features or systems with more than one reasonable answer, and project charters (VISION.md, AGENTS.md goals). Finds the real goal, checks earlier plans and outside prior art, compares approaches that really differ, and agrees a direction before building. |
| [diagnose](own/diagnose/SKILL.md) | Use for unknown root causes, repeated failed fixes, flaky or polluted state, failing CI, and deciding where to enforce a rule, or before telling the user something is impossible, paid-only, or needs them to do it by hand. Reproduces on clean state, isolates the cause, stops symptom patching, and fixes the whole class of failure where it can be enforced. |
| [execute-safely](own/execute-safely/SKILL.md) | Use for multi-step plans, parallel workers, live, shared, paid, or irreversible actions, pilot runs and large batches, work that must survive an interruption or be handed over, event logs, and giving the user a result, status, or expiry page they can open. Isolates the target, tries one small real piece first, and keeps progress on disk. |
| [experiment](own/experiment/SKILL.md) | Use for experiments on models, prompts, agents, or data; for checking an AI judge or score before it decides anything; for keeping test data unseen; for tuning loops where a score rises but the goal does not; and for deciding whether to stop, ship, or rule an idea out. Sets the claim, the cost, and the stop rule before spending. |
| [explicit-states](own/explicit-states/SKILL.md) | Use for flags, statuses, nulls, timers, retries, leases, rate limits, quota exhaustion, or any multi-step lifecycle where different conditions could collapse into one default. Names each real state, puts every allowed change in one table, and proves that bad combinations and late events are refused on the real system. |
| [optimize](own/optimize/SKILL.md) | Use to improve or vet speed, latency, memory use, out-of-memory crashes, token or model-routing cost, and limits that trade one against another, or to check a performance benchmark. Finds the real bottleneck and the physical limit first, fixes the expensive case without squeezing everyone else, and proves a gain is larger than the noise. |
| [principal-architect](own/principal-architect/SKILL.md) | Use for architecture reviews, boundary and schema changes, decoupling decisions, new system designs, and pre-milestone gates. Traces the source instead of trusting summaries, sweeps for code to delete, separates contracts to lock now from machinery to defer, and gives one verdict backed by file and line (APPROVE, HOLD, RESHAPE, REJECT, or BLOCKED_ON_SOURCE). |
| [principles](own/principles/SKILL.md) | Always-on operating posture and skill router, synced into global agent context by `install.sh --context FILE`. Defines when to act and when to ask, how to report in plain language, and which skill to open before non-trivial work. |
| [research](own/research/SKILL.md) | Use to find how others already solved a problem, in the same field and in unrelated ones; to choose an off-the-shelf tool, product, or vendor; or to check claims against their original sources. Records where you searched and found nothing, verifies sources and licenses, and compares whole-life cost before ranking anything. |
| [retrospective](own/retrospective/SKILL.md) | Use to review past sessions for waste and missed skills, to work through a review report nobody has acted on, to turn a repeated miss or an outside idea into code, a hook, or a skill edit, and to write, merge, or prune skills and agent instructions such as AGENTS.md. Reads session logs without changing them, and needs no separate records. |
| [verify](own/verify/SKILL.md) | Use to prove that a fix or invariant really holds; to find every real caller before changing or deleting something shared; to audit a diff, claim, or agent report; to triage review comments; and to clean up code, docs, or config without deleting what matters. Keeps the work to what the request needs and the proof to what the change can affect. |
<!-- derive:skills:end -->

## How agents find them

An agent sees the router and one line about each skill, and nothing else until it opens one. A skill left to be found by its one line was opened in 0 of 20 test runs. So the router links every skill by its full path, and a commit that leaves one out is refused.

## How they improve

Claude Code, pi, and Antigravity already log every session on your machine. The `retrospective` skill reads those logs, and nothing needs to be kept up by hand.

- The first time something goes wrong, it gets fixed in the project where it happened.
- If the same kind of thing happens again, the one skill that should have prevented it changes. If a machine can check it, it becomes code instead.
- When a new model arrives, rules it no longer needs are deleted.

The reason for each change is in its commit message. `git log -p own/verify/SKILL.md` shows the history of that skill.

## Commands

- **`skills-digest`** summarizes your recent agent sessions: what they cost, what failed, and how often each skill was opened. It only reads. To run a review every day, see [own/retrospective/README.md](own/retrospective/README.md).
- **`worker-dispatch`** runs helper agents in separate copies of a repo, with limits on quota, memory, and time. Set your own roles in `~/.config/worker-dispatch/config.json`.
- **[tools/guard](tools/guard/README.md)** is an optional hook that refuses a few risky shell commands. It is off until you turn it on.

## Changing a skill

1. Edit `SKILL.md` in the skill's folder under `own/`. [How to write one](own/retrospective/references/authoring.md) covers what works.
2. To add a skill, create the folder and link it from [own/principles/SKILL.md](own/principles/SKILL.md). To remove one, delete the folder and its link.
3. Run `python3 tools/derive/derive.py all --write` to refresh the table above and the plugin manifests.
4. Commit. The hook that `install.sh` turned on checks everything:

| Check | What it stops |
|---|---|
| `gitleaks` | keys and tokens |
| [tools/check_public.py](tools/check_public.py) | private paths and names |
| [tools/refcheck/refcheck.py](tools/refcheck/refcheck.py) | dead links, skills the router does not reach, descriptions a tool cannot load, commands that work only inside this repo |
| [tools/derive/derive.py](tools/derive/derive.py) | an out-of-date table or manifest |
| the tests, when code changes | broken tools, including an upgrade from the previous release |

To have your own private names checked as well, list them, one pattern per line, in `~/.config/skills/private-terms.txt`. The list stays on your machine.

## Upgrading from before 22 December 2026

Seventeen skills became eleven. `frame` and `charter` are now part of `design`, `minimum-work` is in `verify`, `observability` is in `execute-safely`, and `distill` is in `retrospective`. `reconstruct` is gone. `install.sh` updates the links.

Some of your settings may still name files that no longer do anything. They are kept as empty stand-ins, so nothing breaks if you leave them. Remove them from your settings when it suits you:

| File | Where it may be named |
|---|---|
| `tools/intake-gate/intake_gate.py` | Claude Code hooks |
| `tools/plain-guard/plain_guard.py` | Antigravity hooks |
| `tools/intake-gate/pi-intake-gate.ts`, `tools/plain-guard/pi-egress.ts` | pi extensions |
| `hooks/session-start/pi-bootstrap.ts` | pi extensions; `install.sh` removes this one |
| `tools/maintain/maintain.py` | the `skills-maintain` command, and git hooks in other repos that call it |
| `tools/vendor-watch/vendor_watch.py` | your crontab |

## What is known, and what is not

An earlier version was tried on 23 tasks taken from real mistakes. Claude Opus 5.5 got 10 right with the skills and 5 without, and used about 3.5 times as many tokens. This version has been checked by reading it against 77 recorded mistakes, not by running models on it. Weaker models open skills less often.

## License

[MIT](LICENSE). A few parts adapt other people's work under CC BY 4.0 and Apache 2.0. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
