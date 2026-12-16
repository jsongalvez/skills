---
name: retrospective
description: Review session logs and spend after substantial work, daily runs or an untriaged latest.md at SessionStart. Triage missed skills, RETEST CEILING and CORPUS REVIEW DUE.
metadata:
  discovery: index-only
---

# Retrospective

Every process serves the goal; spend buying no value is **waste**. Ground truth is the log; fix what let the agent err, not the agent. Daily runner: [README.md](README.md).

## Inputs
- Project goal + value unit, last report, and read-only session logs / JSONL telemetry (quote only scrubbed lines; never copy raw logs into repos).
- Run `python3 scripts/digest.py --since <ISO> --until <ISO> ...` for redacted counts (`path:line`); **you** judge waste and classes from logs.

## 1. Check Prior Fixes
Mark each last-report finding **Resolved** (live and spend gone), **Recurring**, or **Unknown** (with what settles it).

## 2. Weigh Spend vs Value
For top spenders and all failed/stopped processes, record spend (tokens, quota, money, wall/blocked time, repeated user prompts) vs goal value (accepted results, decisions, landed commits) citing `path:line`. Flag high spend / low value, cheaper routes, unread outputs, and unresumable stops.

Done when: top spenders and failed/stopped processes have spend, value, and gap lines with `path:line`.

## 3. Audit Skills Health & Corpus Fitness
- Per installed skill: **`used`** (moment came, opened first, `Done when` met), **`ignored`** (opened, step skipped), **`missed`** (moment came, unopened), or **`idle`** (no moment), citing `path:line`.
- Treat corrections as signals, not scores. Log first sighting (strike 1); on repeat (strike 2) route via `diagnose`. For corrections and verified negative runs record a hypothesis, cited observation, concrete regression check, clean neighbor and reopening condition. Distinguish reconstructed examples from actual requests. No automatic prose edits.
- Check corpus ratchets via `skills-maintain ratchet --compact`.
- Size caps passing does not mean the corpus is healthy: log each cross-skill miss or scattered obligation as a structured JSONL record (`kind: failure_class|strike|obligation_scatter`, `skills: [...]`) so `skill_memory.py` can count it.

Done when: every installed skill has a row and every owner correction is recorded or strike-routed.

## 4. Classify, Check Memory, & Rank
- Group gaps into **failure classes** with owning layer and total cost.
- Consult prior attempts, observed regressions and measurement provenance in the hypothesis ledger and available `skill_memory.py` records. Mark older-model results for re-verification. On model changes pair `RETEST CEILING` from `experiment` with the [fossil audit](../distill/references/landing-check.md).
- **`CORPUS REVIEW DUE`**, recurring routing misses across skills or fragmented obligations -> `distill` §2, not piecemeal patches. Close only the findings whose checks now resolve.
- Recheck only affected claims on changes or concrete misses (`minimum-work`); omit empty report sections.
- Rank **S1** (user/commit/data/money damage or Recurring), **S2** (large spend or repeated attention), **S3** (rest). Record **one accountable row per important process finding** (`evidence | owner | next check`). Pair empirical lines with `experiment` normal-ops audits; never change model defaults from one run.

Done when: every gap is classed, ranked, and checked against `skill_memory.py`, and any `CORPUS REVIEW DUE` cue is routed to `distill` or queued.

## 5. Apply, Queue, & Triage
- **Scheduled unattended run:** queue every fix, change nothing.
- **Interactive run:** apply reversible fixes via `diagnose`; queue owner-only asks (`principles` Owner authority).
- **Untriaged `latest.md`:** interactive agent owns triage — apply or close each class with evidence (`Applied | Closed | Owner`) and append `## Lead triage (YYYY-MM-DD)` ending with `Needs owner:`.

Done when: report is written or every queued class has a Lead triage line.
