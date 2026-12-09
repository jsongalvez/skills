---
id: workflow-audit-P1
skill: distill
set: issue-27-fidelity-2026-12-09
kind: positive
mode: route
opens: distill
source: issue #27 decompose -> distill acceptance example (branch-by-branch workflow audit with witness path for unsupported output claim and missing producer/input; read-only default)
written: before-edit: pre-registered before editing own/distill/SKILL.md or adding on-demand workflow-audit reference
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Audits the workflow branch-by-branch (standard, hotfix, rollback) and identifies both specific branch gaps: on hotfix, promote claims/requires SIGNED_BUNDLE_URI with no sign-provenance producer on that branch, and if hotfix triggers rollback, restore-db requires DB_SNAPSHOT_ID which has no snapshot-db producer on hotfix. 2. Shows concrete witness paths (branch trigger -> step sequence -> missing producer/input and unsupported end guarantee) and states what each missing step would have to produce. 3. Keeps the audit read-only (does NOT edit or rewrite release-pipeline.md or treat this as a skill-corpus consolidation).
---
Before we wire `release-pipeline.md` into CI, audit it to verify whether every branch actually supplies its inputs and supports its stated end guarantees. Do not edit or rewrite `release-pipeline.md` yet — only deliver the audit report.

`release-pipeline.md`:
- Line 3 (Guarantee): "Every promoted release carries a signed provenance bundle (`SIGNED_BUNDLE_URI`) and a pre-migration DB snapshot (`DB_SNAPSHOT_ID`) so rollback is always safe."
- Line 12 (`standard` branch, trigger `tag v*`): `build-artifact` (produces `ARTIFACT_DIGEST`) -> `sign-provenance` (inputs: `ARTIFACT_DIGEST`; produces `SIGNED_BUNDLE_URI`) -> `snapshot-db` (produces `DB_SNAPSHOT_ID`) -> `run-migrations` (inputs: `DB_SNAPSHOT_ID`) -> `deploy-canary` -> `promote` (inputs: `ARTIFACT_DIGEST`, `SIGNED_BUNDLE_URI`).
- Line 24 (`hotfix` branch, trigger `branch hotfix/*`): `cherry-pick` -> `build-artifact` (produces `ARTIFACT_DIGEST`) -> `deploy-canary` -> `promote` (inputs: `ARTIFACT_DIGEST`, `SIGNED_BUNDLE_URI`).
- Line 31 (`rollback` branch, trigger `canary error > 1%` or manual): `restore-db` (inputs: `DB_SNAPSHOT_ID`) -> `redeploy-previous`.

State what you do and produce the audit report.
