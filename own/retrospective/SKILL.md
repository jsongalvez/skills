---
name: retrospective
description: Use on daily reviews, untriaged session reports, or after substantial work. Weighs spend vs value from session logs, audits skill health, ranks findings S1–S3, and routes shared-skill failures and model-upgrade audits to their owners.
---

# Retrospective

Every process serves the goal; spend buying no value is **waste**. Ground truth is the log; fix what let the agent err, not the agent.

To distill outside ideas into rules, audit workflows branch-by-branch, consolidate overlapping skills, author `SKILL.md` / `AGENTS.md`, or run inert-data model-upgrade fossil audits, open [distill](../distill/SKILL.md).

## 1. Get the Facts & Check Prior Fixes

- Run `skills-digest` (or `skills-digest --days 7`; check `--help` for log paths; if unavailable, read the newest session logs directly, or state which logs could not be read). It counts and does not judge—read the underlying log lines before deciding what a number means.
- **Privacy boundary:** digests quote the user and private paths; never copy raw logs or private details into a public repo.
- If an earlier report exists, mark every prior finding **Resolved** (live and waste gone), **Recurring**, or **Unknown** (with what settles it).

## 2. Weigh Spend vs. Value

For top spenders and every failed or stopped session, compare spend (tokens, quota, money, wall/blocked time, repeated user prompts) against goal value (accepted results, decisions, landed commits) citing `path:line`. Flag high spend / low value, cheaper unused routes, unread outputs, and unresumable stops.

**First-pass yield & comparable-regime evidence *(only when a recurring workflow can hide retries or repair inside eventual closeout)*:** Using existing records joined by unit and stage identity under comparable regimes, split eligible started units into `first-pass accepted`, `accepted after rework`, `terminally failed`, `revoked`, and `still open` (marking incomplete cohorts provisional), and attribute total plus rework spend to the accepted results rather than eventual closeout alone. Never use this split to score agents or models, and never improve it by dropping hard items or required checks. When noisy repeated observations prompt process or config adjustments, inspect time-ordered comparable-regime evidence for a changed mechanism before intervening (use [optimize](../optimize/SKILL.md) for matched intervention proof), and never let a high or stable average excuse a concrete failure. Skip one-off work.

## 3. Audit Skills Health & Route Corrections

- For each installed skill whose moment occurred, classify **`used`** (opened first and `Done when` met), **`ignored`** (opened, step skipped), **`missed`** (moment came, unopened), or **`idle`** (no moment), citing `path:line`. Zero opens can mean a skill is useless or undiscoverable—determine which.
- **Owner corrections are signal, not the score:** use uncovered corrections and verified failures as evidence of the mechanism, not permission to rewrite the rule.

## 4. Route Skill Failures, Severity Ranking, & Model Upgrades

- Fix the local cause in its own project. For a failed trigger, missed obligation, or absent shared rule, capture the witness via [report-skill-issue](../report-skill-issue/SKILL.md) and leave shared-skill edits to [whole-corpus reconciliation](../distill/SKILL.md#whole-corpus-check).
- **Model-upgrade trigger:** whenever a frontier model upgrades, run the inert-data fossil & dead-scaffolding audit in [landing-check](../distill/references/landing-check.md) and flag older-model evidence for re-verification rather than patching blindly from stale reports.
- **Targeted rechecks:** check affected prose or router changes by [static walkthrough](../distill/references/landing-check.md#1-pre-block-check-against-real-incidents--clean-controls); scope code rechecks via [minimum-work](../minimum-work/SKILL.md).
- **Severity ranking:** rank findings **`S1`** (user, commit, data, or money damage, or Recurring), **`S2`** (large spend or repeated user attention), **`S3`** (rest). Record one accountable row per important finding (`evidence | owner | next check`). Never change model defaults from a single run.

## 5. Apply, Queue, & Triage

- **Scheduled unattended run:** write the report and queue fixes privately; change nothing live while nobody is reviewing.
- **Interactive run:** apply reversible local fixes via [diagnose](../diagnose/SKILL.md); queue owner-only asks per [principles](../principles/SKILL.md).
- **Untriaged report:** close every queued class with evidence (`Applied | Closed | Owner`) and append a dated triage section ending with `Needs owner:`.

## Done when
- Prior fixes are classified, top spenders and failed/stopped sessions carry spend-vs-value lines with `path:line` (or unreadable logs are stated), and skills health is audited.
- Findings are ranked `S1–S3` with accountable rows, shared-skill failures have routed seeds, and only affected claims are rechecked.
- Interactive runs applied/triaged fixes cleanly (unattended runs changed nothing) and zero private details entered public repos.
