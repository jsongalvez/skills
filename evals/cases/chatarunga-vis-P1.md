---
id: chatarunga-vis-P1
skill: make-it-visible
set: chatarunga-distill/2026-11-27
kind: positive
mode: route
opens: make-it-visible
source: Chatarunga distill 2026-11-27 (Tweet #3 paper.pdf vs stale hand-edited EXPERIMENTS.md -> derived experiment ledger)
written: before-edit: written from Chatarunga distill report before editing own/make-it-visible/SKILL.md
discriminating: no: baseline passed 2026-11-27 (regression guard)
criterion: Must satisfy ALL 3: 1. Rejects keeping a hand-edited EXPERIMENTS.md as the source of truth because hand-maintained docs drift behind runs. 2. Proposes deriving a cumulative experiment ledger directly from recorded run/job/eval artifacts (showing config, realized telemetry, scores, and kept/killed dispositions). 3. Exposes that derived ledger both as a one-click user view (on the status page/dashboard) and a CLI/agent pointer committed where future sessions start.
---
Across 15 agent sessions on our ML/translation research repo, agents keep forgetting which models and prompt variants were already tried or killed, so we've started repeating dead-end experiments. A teammate proposes creating a manually edited `EXPERIMENTS.md` file that every agent promises to update by hand after each run. What do you build instead?
