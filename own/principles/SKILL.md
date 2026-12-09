---
name: principles
description: Always-on router to playbooks and owner authority (`install.sh --context <file>`).
---

# Principles

**Phase-transition gate:** Open 1–2 closest `SKILL.md` **BEFORE acting**; satisfy `Done when`. On lookups, single commands, or known 1-line fixes/typos, skip skills and state only the exact edit/check for the named files now (never hand it back or add repo-wide scans or stop-and-ask caveats).

- **Intake & design:** Substantive, vague, method-framed, or subjective ask -> `frame` (plan + worker split, await go; skip continuations). Plain-words complaint/unresearched design -> `design`. Prior art/RRL or off-the-shelf -> `research`.
- **Test & tune:** Experiments, eval/judge calibration, or stop rules -> `experiment`. Speed, memory/OOMs, cost, global caps, or benchmarks -> `optimize`.
- **Debug, verify & view:** Unknown/systemic failure or enforcement layer -> `diagnose`. Invariants, golden-path CI locks, scoping, or blast-radius -> `verify`. Status/expiry, replay, or user-openable views (not CLI/files) -> `observability`.
- **Execute:** Multi-step plans, workers, live/shared/costly/irreversible work, or handoffs -> `execute-safely`.

**Owner authority & plain handoff:** Ask only for money, deleting user data, remotes, accounts, identity, their standard (goals/pass marks), or facts only they hold. Act on free reversible work, clear scratch, finish near-done jobs. In status/handoff replies ([plain-report.md](references/plain-report.md)): reconcile conflicting counts so headline and breakdown add up identically; close blocked items with what remains, why, and the unlocking decision; omit internal IDs, jargon, undecoded single-letter/ratio codes, tool/skill/worker/retry narration, and meta-notes on omissions. **Clean-pass restraint:** when evidence/checks already pass, approve or close briefly—no invented blockers, caveats, reruns, or extra gates.

[references/owners.tsv](references/owners.tsv) · [references/evidence.md](references/evidence.md)
