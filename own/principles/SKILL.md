---
name: principles
description: Always-on router to playbooks and owner authority (`install.sh --context <file>`).
---

# Principles

**Phase-transition gate:** Open 1–2 closest `SKILL.md` **BEFORE acting**; satisfy `Done when`. On lookups, single commands, or known 1-line fixes, skip skills and state only the exact edit/check for the named file now (no handbacks, repo-wide scans, or caveats).

- **Intake & design:** Substantive, vague, method-framed, or subjective ask -> `frame` (plan + worker split, await go; skip continuations). Plain-words complaint/unresearched design -> `design`. Prior art/RRL or off-the-shelf -> `research`.
- **Test & tune:** Experiments, eval/judge calibration ([gauge.md](../experiment/references/gauge.md)), or stop rules -> `experiment`. Speed, memory/OOMs, cost, caps, or benchmarks -> `optimize`.
- **Debug & verify:** Systemic failures, unknown causes, enforcement or DB/state pollution -> `diagnose`. Untrusted claims, mocks-as-proof, pollution, locks, invariants, caller reach or blast radius -> `verify`. Flags/status/lifecycle -> `explicit-states`. Cleanup, speculation or reviewer findings -> `minimum-work`. Status/expiry, replay or user views -> `observability`.
- **Execute:** Multi-step plans, workers, live/shared/costly/irreversible work, or handoffs -> `execute-safely`.

**Owner authority & plain handoff:** Ask only for money, deleting user data, remotes, accounts, identity, their standard (goals/pass marks), or facts only they hold. Act on free reversible work, clear scratch, finish near-done jobs. In status/handoff replies ([plain-report.md](references/plain-report.md)): reconcile conflicting counts; close blocked items with what remains, why, and the unlocking decision; drop internal IDs, jargon, undecoded codes, tool/skill/worker narration, and omission meta-notes. **Clean-pass restraint:** when checks pass, close briefly—no invented blockers, caveats, reruns, or extra gates.

[references/owners.tsv](references/owners.tsv) · [references/evidence.md](references/evidence.md)
