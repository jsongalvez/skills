---
name: retrospective
description: Use on daily reviews, untriaged latest.md reports, or after substantial work. Weighs spend vs value from logs, audits skill health and skill_memory.py cues (RETEST CEILING, fossil audit, CORPUS REVIEW DUE), routes misses to ledgers, and triages queued classes.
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

## 3. Audit Skills Health, Corpus Fitness, & Signal Routing
- Per installed skill: **`used`** (moment came, opened first, `Done when` met), **`ignored`** (opened, step skipped), **`missed`** (moment came, unopened), or **`idle`** (no moment), citing `path:line`.
- **Owner corrections are signal, not the score:** route uncovered owner corrections and verified negative runs into **concrete regression checks and hypothesis/epistasis ledgers** rather than unverified prose edits. First sighting = **strike 1** (record to ledger); repeat = **strike 2** -> route fix via `diagnose`.
- Check corpus ratchets via `skills-maintain ratchet --compact`.
- Size caps passing does not mean the corpus is healthy: log each cross-skill miss or scattered obligation as a structured JSONL record (`kind: failure_class|strike|obligation_scatter`, `skills: [...]`) so `skill_memory.py` can count it.

Done when: every installed skill has a row and every owner correction or verified negative run is routed into concrete regression checks/ledgers or strike-routed.

## 4. Classify, Check Memory, & Rank
- Group gaps into **failure classes** with owning layer and total cost.
- Before drafting any skill edit, run `python3 tools/memory/skill_memory.py` to inspect past attempts, **predicted vs observed flips/regressions**, gauge model provenance, and **`RETEST CEILING`** alerts (when model upgrades reopen `vehicle-ceiling` records in `experiment`).
- **Model-upgrade trigger:** whenever a model upgrade fires `RETEST CEILING`, **also trigger the model-upgrade fossil & dead-scaffolding audit** (`distill` [landing-check.md](../distill/references/landing-check.md) §4) and explicitly flag older-model evidence for re-verification on the current model rather than patching blindly from yesterday's report.
- **`CORPUS REVIEW DUE`** (live cue from repeated cross-skill failures or scattered obligations since the last verified review, even when all size caps pass) -> run an on-demand `distill` §2 corpus review instead of per-skill wording patches. It closes only when verified affected-skill checks pass and record `reviewed_through` via `skill_memory.py --record-review`; a failed check leaves it open.
- **Targeted rechecks only (`minimum-work`):** when a skill or routing cue changes, or a concrete miss surfaces, recheck **only the affected claims/cases** — no standing full-bank reruns of untouched behavior and no mandatory boilerplate report sections when clean.
- Rank **S1** (user/commit/data/money damage or Recurring), **S2** (large spend or repeated attention), **S3** (rest). Record **one accountable row per important process finding** (`evidence | owner | next check`). Pair empirical lines with `experiment` normal-ops audits; never change model defaults from one run.

Done when: every gap is classed, ranked, and checked against `skill_memory.py`, model upgrades queue both `RETEST CEILING` and the fossil audit, and any `CORPUS REVIEW DUE` cue is routed to `distill` or queued.

## 5. Apply, Queue, & Triage
- **Scheduled unattended run:** queue every fix, change nothing.
- **Interactive run:** apply reversible fixes via `diagnose`; queue owner-only asks (`principles` Owner authority).
- **Untriaged `latest.md`:** interactive agent owns triage — apply or close each class with evidence (`Applied | Closed | Owner`) and append `## Lead triage (YYYY-MM-DD)` ending with `Needs owner:`.

Done when: report is written or every queued class has a Lead triage line.
