---
name: retrospective
description: Reviews finished agent sessions from their logs (a day's, a run's or one session's), measures what each process spent against what it produced toward the project's goal, reports the largest gaps as failure classes with log-line evidence and a fix at the owning layer, and triages queued reports. Use when a scheduled daily review fires; at turn start, when the newest report (`latest.md`) has no `Lead triage` section; when substantial work has just ended; when the user corrected you or a failure came back after a fix; or at pathfinder step 9.
---

# Retrospective

Every process in a session (a tool call, a wait, a helper run, a research pass, a review) exists to move the project's goal. Observe the actual work and measure each process's **spend** against the **value** it produced; spend that bought no value is **waste**, whatever its kind. Hunt no named failure: a list of known ones finds only what someone already saw. Ground truth is the log; fix what let the agent err, not the agent.

## Inputs

- **The goal and its unit of value** (e.g. accepted output per day or quota point), from the project's README, AGENTS file or plan, else stated by you.
- **Session logs for the window**: JSONL transcripts in each harness's store, plus helper-run logs and records; find them by modification time and name every store read. Read in place, read-only; they hold secrets, so quote at most a scrubbed line and never copy log text into a repo.
- **The last report.**

`scripts/digest.py` only redacts and counts what needs no judgement: spend from the per-call usage ledgers (compactor included, reconciled with the ledger sum, by role and provider/model), plan quota readings at day start and end, the user's messages verbatim, value records (commits, pushes, litmt jobs and accepted words), errors by kind, and one row per process (spend with estimated quota points, value, repeated commands, sleeps and waits, errors, how it ended, brief, final and last words), at `path:line`. You judge:

    python3 scripts/digest.py --since <ISO> --until <ISO> [--records '<glob>'] [--usage '<glob>'] [--quota <file>] [--lake <dir>] '<log glob>'...

The digest points where to look; judge from the logs, the environment's own records and written documents. A check needing code the digest lacks is reported as a tooling gap.

## Steps

### 1. Check the last report's fixes

Mark each last finding **Resolved** (fix in place and its spend pattern gone), **Recurring**, or **Unknown** (with what would settle it). A fix merely written down is not Resolved.

### 2. Measure spend against value

Spend: tokens, quota, money, wall time, time blocked in tools, and each message a human or parent had to send. Value: what the goal can use (a result accepted downstream, a decision, a document a later step read, a commit that stayed).

For the processes and activities holding most spend, and every failed or stopped process, write spend, value and gap. Flag large spend with small value, and value that was available far cheaper (a smaller model, one call instead of many, no restart). An unread output, a stop with nothing resumable, or a human repeating an ask is value lost.

Done when: the top spenders, covering most of the window's tokens, and every failed or stopped process have a spend, value and gap line citing `path:line`.

### 3. Name the class

For each gap, name the **class**: the mechanism that let the spend happen, stated so other members would share it. Group members across processes; a class costs the sum of its members. Name the **owning layer** and any capability there that should already prevent it, and check whether the class continued after it existed.

Done when: every gap has a class with members, total cost and owning layer.

### 4. Place the fix

Fix each class at its owning layer: a **check** (test, hook, gate), a **tool** (script, flag, setting), a **skill**, or **AGENTS.md** (pointers and judgement calls only). An instruction to the actor that already failed is a patch (`eliminate-the-class` has the ladder). Each fix gets a **done-when** the next retrospective checks. A class with rival readings or no clear layer goes to `pathfinder`.

### 5. Rank

**S1**: damage reached the user, a commit, data or money, or Recurring. **S2**: a big share of the window's spend, or repeated human attention. **S3**: the rest. Highest cost first within a level.

### 6. Apply or queue

- **No reviewer** (a scheduled run whose report no agent reads before it lands): queue every fix, change nothing. A retro's fixes land in skills and rules every later session loads, so a second agent checks each one first, as a lead checks a helper's work.
- **Reviewed** (an agent or the user reads your result): apply reversible fixes inside your authority through `eliminate-the-class`; queue the rest with the question the user must answer.

### 7. Write the report

`YYYY-MM-DD.md` in the setup's single report home, outside any repo:

1. Window, goal and unit, stores read, total spend, this retrospective's own spend.
2. Last report's fixes: finding, status, evidence.
3. Classes, most severe first: `id | severity | class | members (path:line) | cost | value lost | owning layer | fix | done-when | status`.
4. Gaps judged acceptable, a line each.

Interactive runs end with `loose-ends`.

Done when: every gap sits in section 3 or 4.

## Triage a queued report

A scheduled report only queues; the interactive agent that finds it without `Lead triage` owns it, not the owner.

1. Per class, **apply** its fix (step 6, Interactive) or **close** it with evidence: already fixed (commit or `path:line`), covered elsewhere, or not worth its cost.
2. Append `## Lead triage (YYYY-MM-DD)` to the dated report: `id: disposition, evidence. Applied | Closed | Owner` per class, then `Needs owner:` with his questions or `nothing`.

Done when: every class has a line.

Daily schedule: [README.md](README.md).
