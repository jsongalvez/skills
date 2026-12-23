# Skills library

Goal (owner, 2026-11-20): agents pick up the owner's intent reliably and do a good job; anyone, or the owner on a new setup, can install the skills and get the same behaviour; and the agents improve themselves over time.

Avoid (owner, 2026-11-21): the owner having to point at a skill before it fires; anything he must maintain by hand; second copies of a fact; lock-in to one vendor. His corrections are a signal, not the score.

Also decided (owner, December 2026):
- No word limits, line limits, or ratchets of any kind, in this repo or as advice inside a skill.
- No evals: no test bank, replay runner, scorecard, or model benchmark.

## Where the work is

Sessions often start here while the work happens in another repo. Read that repo's `AGENTS.md` or `CLAUDE.md` and README before editing. Inside it, its rules win over this file.

## Changing this repo

- The skills in `own/` are read by agents in other projects that know nothing about this repo. How to land a skill change: [own/distill/references/landing-check.md](own/distill/references/landing-check.md).
- Every skill must be linked from [own/principles/SKILL.md](own/principles/SKILL.md). That is the only text agents always see.
- This repo is public. Never commit private paths, project names, session text, chat ids, or keys. If something private gets in, tell the owner. Do not rewrite history.
- After changing a skill's name or description, run `python3 tools/derive/derive.py all --write`. Never edit the skill table in the README or the plugin manifests by hand.
- `.githooks/pre-commit` runs the checks. If one fails, fix the cause. None of them has an exemption list.
- Other machines load some files here by path. The empty ones listed under "Upgrading" in the [README](README.md) exist only for that. Do not delete `tools/guard/hook.mjs` or any of those until nothing names them.
