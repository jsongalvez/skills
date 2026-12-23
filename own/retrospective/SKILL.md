---
name: retrospective
description: Use on daily reviews, untriaged session reports, or after substantial work. Weighs spend vs value from session logs, audits skill health, ranks findings S1–S3, enforces cross-project two-strike graduation, and routes rule changes or model-upgrade fossil audits to distill.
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

## 3. Audit Skills Health & Route Corrections

- For each installed skill whose moment occurred, classify **`used`** (opened first and `Done when` met), **`ignored`** (opened, step skipped), **`missed`** (moment came, unopened), or **`idle`** (no moment), citing `path:line`. Zero opens can mean a skill is useless or undiscoverable—determine which.
- **Owner corrections are signal, not the score:** turn uncovered corrections and verified negative runs into concrete regression checks or structured strike records rather than unverified prose tweaks.

## 4. Cross-Project Two-Strike Rule, Severity Ranking, & Model Upgrades

- **First sighting (Strike 1):** fix the cause in the project where it occurred (code, types, tests, or hook) and append a structured strike entry (`failure_class`, `skill`, `date`, `summary`) to a local machine-side ledger outside any public repo (e.g., `~/.local/state/skills/strikes.jsonl`) so repeats in *different* projects still trigger Strike 2. Do not edit a shared skill on a single isolated one-off unless it exposes a clear security/custody defect.
- **Repeat sighting (Strike 2) or scattered obligations across skills:**
  - If the skill was not opened → sharpen its row in [principles](../principles/SKILL.md) and its `description` using words from the triggering moment.
  - If opened but unclear or missing a rule → route to [distill](../distill/SKILL.md) (preferring deterministic code/AST/hook enforcement via [diagnose](../diagnose/SKILL.md), or 4-step corpus consolidation when obligations scatter across multiple skills).
- **Model-upgrade trigger:** whenever a frontier model upgrades, run the inert-data fossil & dead-scaffolding audit in [landing-check](../distill/references/landing-check.md) and flag older-model evidence for re-verification rather than patching blindly from stale reports.
- **Targeted rechecks only ([minimum-work](../minimum-work/SKILL.md)):** after changing a skill or routing cue, recheck *only* the affected claims and adjacent clean contrast cases—no standing full-bank reruns and no mandatory boilerplate when clean.
- **Severity ranking:** rank findings **`S1`** (user, commit, data, or money damage, or Recurring), **`S2`** (large spend or repeated user attention), **`S3`** (rest). Record one accountable row per important finding (`evidence | owner | next check`). Never change model defaults from a single run.

## 5. Apply, Queue, & Triage

- **Scheduled unattended run:** write the report and queue every fix; change nothing live while nobody is reviewing.
- **Interactive run:** apply reversible local fixes via [diagnose](../diagnose/SKILL.md); queue owner-only asks per [principles](../principles/SKILL.md).
- **Untriaged report:** close every queued class with evidence (`Applied | Closed | Owner`) and append a dated triage section ending with `Needs owner:`.

## Done when
- Prior fixes are classified, top spenders and failed/stopped sessions carry spend-vs-value lines with `path:line` (or unreadable logs are stated), and skills health is audited.
- Findings are ranked `S1–S3` with accountable rows, misses follow cross-project Strike 1/Strike 2 routing (with model upgrades and scattered obligations routed to `distill`), and only affected claims are rechecked.
- Interactive runs applied/triaged fixes cleanly (unattended runs changed nothing) and zero private details entered public repos.
