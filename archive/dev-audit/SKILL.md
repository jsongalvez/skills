---
name: dev-audit
description: Audit the user's development work over a time window (default the last 24h), find the bottlenecks that slowed velocity, and propose concrete improvements. Use when the user asks to audit their recent dev work, velocity, or what slowed them down.
---

# Dev audit

Goal: an honest account of where the time went in the window, what slowed
work down, and the few changes that would speed it up most.

## 1. Gather evidence (window: last 24h unless told otherwise)

Only facts you checked this run; mark anything inferred as inferred.

- **Commits**: for every repo under ~/Projects, `git log --since=24.hours --all
  --format='%h %ad %s' --date=iso --shortstat`. Note commits per repo, size,
  reverts, fix-ups of fix-ups.
- **CI**: `gh run list -L 30` per GitHub repo: failed runs, why (`gh run view
  <id> --log-failed`), time from push to green, reruns.
- **Deploys**: deploy times and failures (Coolify, health checks) if present.
- **The chat itself** (Opt only: use `search` and `date`, never grep chat files):
  what the user asked, when, how long until done, re-asks, corrections
  ("that's wrong", "again"), blocked/denied actions, waits on the user.
- **Test runs**: flaky tests (pass/fail on same code), suite durations, logs in
  /tmp (e2e*.log, gt*.log).
- **Machine**: load and contention (`uptime`, many concurrent claude/chromium/
  gradle processes), disk, slow builds.
- **Cost/usage** if logged (~/.opt-chat/usage/*.jsonl): spend by role.

## 2. Build a timeline

Group the window into work items (feature, fix, chore, side quest). For each:
asked at, finished at (or open), commits, test/CI cycles, and wall time.
Mark items that were never finished or never verified.

## 3. Find bottlenecks

Rank by time lost, with evidence (message ids, run ids, commit hashes):
- flaky or slow tests, red CI left red
- rework: bugs shipped then fixed, repeated attempts
- waiting: on permissions, on the user, on long runs, on overloaded hardware
- context switching: side quests interleaved with main work
- unclear asks that needed back-and-forth
- tooling gaps (missing scripts, manual steps)

## 4. Propose improvements

3-7 proposals, each: the problem (with evidence), the change, the expected
gain, the effort, and who does it (agent or user). Prefer changes the agent can
make itself; offer to do them. No generic advice without evidence from step 1.

## 5. Report

Short: headline numbers (commits, items done/open, CI red time, time lost per
bottleneck), the ranked bottlenecks, the proposals. Plain words, no jargon.
