---
name: retrospective
description: Use when the daily review fires; at turn start, when the newest report (`latest.md`) has no `Lead triage` section; when substantial work has just ended; or at pathfinder step 9. Reviews finished sessions from their logs, weighs what each process spent against what it produced toward the project's goal, reports the largest gaps as failure classes with log evidence, and triages queued reports.
---

# Retrospective

Every process in a session (a tool call, a wait, a helper run, a research pass, a review) exists to move the project's goal. Observe the actual work and measure each process's **spend** against the **value** it produced; spend that bought no value is **waste**, whatever its kind. Hunt no named failure: a list of known ones finds only what someone already saw. Ground truth is the log; fix what let the agent err, not the agent.

## Inputs

- **The goal and its unit of value** (e.g. accepted output per day or quota point), from the project's README, AGENTS file or plan, else stated by you.
- **Session logs for the window**: JSONL transcripts in each harness's store, plus helper-run logs and records; find them by modification time and name every store read. Read in place, read-only; they hold secrets, so quote at most a scrubbed line and never copy log text into a repo.
- **The last report.**

`scripts/digest.py` only redacts and counts what needs no judgement: spend from the per-call usage ledgers (compactor included, reconciled with the ledger sum, by role and provider/model), plan quota readings at day start and end, the user's messages verbatim, value records (commits, pushes, litmt jobs and accepted words), errors by kind, SKILL.md opens per installed skill with pathfinder cue firings, rework/bypasses, and one row per process (spend with estimated quota points, value, repeated commands, sleeps and waits, errors, how it ended, brief, final and last words), at `path:line`. You judge:

    python3 scripts/digest.py --since <ISO> --until <ISO> [--records '<glob>'] [--usage '<glob>'] [--quota <file>] [--lake <dir>] [--settings <file>] [--cue-log <file>] [--repo <dir>]... '<log glob>'...

The digest points where to look; judge from the logs, the environment's own records and written documents. A check needing code the digest lacks is reported as a tooling gap.

## Steps

### 1. Check the last report's fixes

Mark each last finding **Resolved** (fix in place and its spend pattern gone), **Recurring**, or **Unknown** (with what would settle it). A fix merely written down is not Resolved.

### 2. Measure spend against value

Spend: tokens, quota, money, wall time, time blocked in tools, and each message a human or parent had to send. Value: what the goal can use (a result accepted downstream, a decision, a document a later step read, a commit that stayed).

For the processes and activities holding most spend, and every failed or stopped process, write spend, value and gap. Flag large spend with small value, and value that was available far cheaper (a smaller model, one call instead of many, no restart). An unread output, a stop with nothing resumable, or a human repeating an ask is value lost.

Done when: the top spenders, covering most of the window's tokens, and every failed or stopped process have a spend, value and gap line citing `path:line`.

### 3. Skills health

Installed skills (the harness settings' `skills` list, in the digest's Skills section with each SKILL.md open at `P<n>:line`) are fixes already placed; check they fired.

1. Per installed skill: did its **moment** come up (the situation its description names), was its SKILL.md **opened** before acting, were its **steps** followed (each done-when met in the log)? Verdict: **used** (all three), **ignored** (opened, a step skipped or its done-when unmet), **missed** (moment came, never opened) or **idle** (no moment). Cite `path:line` for moment and open; a partial bash open covers only the lines it read.
2. **Pathfinder cue**: firings in the cue log against pathfinder opens that day, from the digest's cue lines; each cue with no open before the next cue is a miss, cited by its line.
3. **Owner corrections** (a redo, "no", a rule restated, a step he had to name) that no installed skill covers: name the class and search earlier reports' Skills health for it. First sighting is **strike 1**: record it, propose nothing. A class seen before is **strike 2**: route it by the `principles` line "Second fix for the same failure" (the one route); what that yields is one proposed line and its home: `own/principles/SKILL.md` for a moment-to-skill route, else the own skill whose step it extends. A correction some skill covers is that skill's missed or ignored row.

4. **Replay, on change only** (owner 2026-11-20: "the replay concerns me in terms of cost but sure"): never scheduled. When a skill, a Goal line in an `AGENTS.md` or the principles list changes, replay only the recorded cases that change touches, on a cheap model, read-only (no tools beyond `read`), and record tokens and plan % beside the result. Include 2–3 disguised real-seed cases (messy live phrasing with zero skill-name hints, plus at most 1 scripted follow-up turn with a hidden constraint or pushback when testing multi-turn rules; never open-ended synthetic personas) alongside a clean negative guard. Run with the full `principles` router loaded—verifying its presence in the subagent prompt/log so skills are not tested in isolation—and grade both unprompted routing and actual reply execution against a pre-registered binary rubric. The measure is whether replayed cases get his intent right, never a count of his corrections. Price of one 11-case replay: `~/Work/tries/intent-rights/charter/test/results.md`.

Each missed or ignored row is a gap for step 4, owned by the skill's description (missed) or its step's wording (ignored).

Done when: every installed skill has a row, the cue count is stated, and every owner correction is a row or a strike.

### 4. Name the class

For each gap, name the **class**: the mechanism that let the spend happen, stated so other members would share it. Group members across processes; a class costs the sum of its members. Name the **owning layer** and any capability there that should already prevent it, and check whether the class continued after it existed.

Done when: every gap has a class with members, total cost and owning layer.

### 5. Place the fix

Fix each class at its owning layer: a **check** (test, hook, gate), a **tool** (script, flag, setting), a **skill**, or **AGENTS.md** (pointers and judgement calls only). Pick the rung with `strongest-layer` (derive > block > warn > text; a check must be able to see the error); an instruction to the actor that already failed is a patch. Each fix gets a **done-when** the next retrospective checks. A class with rival readings or no clear layer goes to `pathfinder`.

For model or routing defaults: recommend at most one controlled routing change only after repeated comparable records show complete acceptance evidence and stable scope; never lower a default from one success, and never blame model capability when scope, authority or platform limits blocked the run.

### 6. Rank

**S1**: damage reached the user, a commit, data or money, or Recurring. **S2**: a big share of the window's spend, or repeated human attention. **S3**: the rest. Highest cost first within a level.

### 7. Apply or queue

- **No reviewer** (a scheduled run whose report no agent reads before it lands): queue every fix, change nothing. A retro's fixes land in skills and rules every later session loads, so a second agent checks each one first, as a lead checks a helper's work.
- **Reviewed** (an agent or the user reads your result): apply reversible fixes inside your authority through `eliminate-the-class`; queue the rest with the question the user must answer.

### 8. Write the report

`YYYY-MM-DD.md` in the setup's single report home, outside any repo:

1. Window, goal and unit, stores read, total spend, this retrospective's own spend.
2. Last report's fixes: finding, status, evidence.
3. Skills health: `skill | moment | opened | steps | verdict | path:line`, cue firings against opens, then `class | strike | evidence | proposed home and line`.
4. Classes, most severe first: `id | severity | class | members (path:line) | cost | value lost | owning layer | fix | done-when | status`.
5. Gaps judged acceptable, a line each.

Interactive runs end with `loose-ends`.

Done when: every gap sits in section 4 or 5.

## Triage a queued report

A scheduled report only queues; the interactive agent that finds it without `Lead triage` owns it, not the owner.

1. Per class, **apply** its fix (step 7, Reviewed) or **close** it with evidence: already fixed (commit or `path:line`), covered elsewhere (only after verifying the other file actually loads at that moment), or not worth its cost.
2. Append `## Lead triage (YYYY-MM-DD)` to the dated report: `id: disposition, evidence. Applied | Closed | Owner` per class, then `Needs owner:` with his questions or `nothing`.

Done when: every class has a line.

Daily schedule: [README.md](README.md).
