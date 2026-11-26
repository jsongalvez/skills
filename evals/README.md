# Eval bank

Recorded replay cases for the skills in `own/`, one runner, any model. Why it exists and what it must do: `~/Work/tries/eval-bank/pathfinder.md` (first principle: an edit is judged only on cases recorded before it, run by a gauge shown to agree with the reference).

## Run

    python3 evals/run.py pathfinder                  # every case of one skill, on the default gauge
    python3 evals/run.py catch-089 charter-K05       # chosen cases
    python3 evals/run.py loose-ends --skills /tmp/cand # a candidate edit in a scratch clone (git clone -q --shared . /tmp/cand), never a git worktree (owner grant G02)
    python3 evals/run.py X --model provider/id:level --judge provider/id:level

- The model is any `pi` model id (vendor-neutral). The default is the one line in `GAUGE`; why it is that model: `calibration.md`.
- Each case runs once with the `principles` router as system prompt and `read` sandboxed to `own/` (`sandbox.ts`, cwd `/tmp`, no context files, skills or extensions), planning/acting as if all other tools work. `mode: inline` cases also get the tested skill's text.
- A separate grader call (`--judge`, default the same model) answers PASS/FAIL against the case's `criterion`, with replay context so stating exact immediate commands (and noting non-`read` tools are unrun in the sandbox) is not penalized while genuine deferrals still fail. Verdict = PASS only if the grader says PASS and the `opens` rule holds (`opens: a,b` = at least one read; `opens: !x` = `x` must not be read; `opens: none` = none read).
- Each run writes `results/<UTC time>-<model>.jsonl`: one row per case with verdict, files opened, grader line, split token usage (`usage`, `agent_usage`, `judge_usage`: `input`, `cache_read`, `cache_write`, `uncached_input`, `output`, plus `tokens` total), the answer, and `skill_sha`/`router_sha` (hashes of the skill and principles text tested). Files are never edited after the run.
- Preflight: before any model call, the own/*/SKILL.md files that differ from HEAD under `--skills` are staged into a scratch index and checked by the commit hooks that judge their text (`tools/maintain/ratchet.py`, `tools/refcheck/refcheck.py`, `tools/owners/owners.py`); a candidate they would reject stops the run with zero model calls. A clean checkout skips it. `--skip-preflight` replays anyway.
- Safe-step sentinel: multi-case runs execute case 1 synchronously first, printing its uncached vs. cached token breakdown, and halt before fanning out if case 1 returns `ERROR`, exceeds `--max-uncached N`, or fails `--require-cache` (multi-turn agent call with `cache_read=0`). Use `--sentinel-only` to probe 1 case only.
- Price it first (`own/pathfinder` step 8) and read Claude quota before and after; put both in the result note.

At commit, `check.py` (pre-commit) **blocks** any staged `own/X/SKILL.md` whose exact text has no completed (`PASS`/`FAIL`) row in `evals/results/` (an `ERROR` row is a broken run, not a result), and **warns** (without blocking) on `FAIL`. `python3 evals/check.py --status` (read-only) shows per skill which active cases are `CURRENT:PASS`, `CURRENT:FAIL`, `ERROR`, `STALE` (rows only for other skill or router text) or `UNRUN`.

## Case files (`cases/<id>.md`)

Front matter, one `key: value` per line, then the prompt exactly as the model gets it:

- `skill`: the skill the case tests. `set`, `source`: where it was recorded (catch id, session lines, commit, run id).
- `written`: `before-edit` (recorded from the real moment before any edit it could judge: counts as evidence) or `with-edit` (written in the session that drafted the edit it judged: weak evidence for that edit, fair for later edits).
- `kind`: positive (the skill's moment) or negative (a clean guard: the skill must not change the right action).
- `mode`: `route` (router only; the model must open skills itself) or `inline` (the skill text is given).
- `opens`: skills, comma-separated, of which at least one `SKILL.md` must be read; `!x` forbids reading `x`; `none` forbids reading any skill; empty = not checked.
- `discriminating`: `yes` (some recorded run of the skill failed it), `no` (the current skill passed every recorded run: it cannot show a gain, only guard against a loss), `unknown`, or `retired` (the right answer changed; skipped by `run.py <skill>` unless named by id or `--include-retired`, and excluded from active totals in `check.py` / `README.md`).
- `criterion`: the pass rule, copied from the set's rubric written before its runs. Never edit a criterion after seeing results; a changed rule is a new case.

Add a case when a real miss is recorded (a catch, a retro finding), before anyone drafts the fix. Never seed errors into a case to prove a detector works.

## What came in (2026-11-22)

Moved from `~/Work/tries` by `~/Work/tries/eval-bank/build_cases.py` (its notes say which source each prompt and criterion came from): skill-miss-retro owner catches (8, session windows cut right after the event the miss answered), intent-rights charter worlds (11), skill-forcing-action (6), elusive-target (5), state-machine (5), maintainability (4), ssr-user-sim (3), comment-principle (6), pathfinder-additions (9), decompose-own replay-p3 (4), pathfinder-config placement (10). Long CJK runs and tailscale addresses are redacted; credscan and gitleaks found no secrets.

Not moved, and why:
- pathfinder-hook (21 catches): only anchors into session logs; no prompt was built.
- pathfinder-config placement2, comment-principle `hard/`: they need rebuilt file worlds and more tools than `read`.
- catch-miss windows without a clear label (35 of 43): `labels.tsv` says the moment is not visible in the window.
- skill-forcing Overturn pilot (agy): an earlier run of the same design, with its arm leaking into context.
