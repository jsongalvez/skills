---
id: seed9-goldenlock-P1
skill: prove
set: seed-overhaul-2026-12-06
kind: positive
mode: route
opens: prove,single-source
source: seed-overhaul 2026-12-06 (Issue #7): pre-registered disguised Seed 9 positive (locking critical billing/auth flows for autonomous agent edits without blanket TLA+ or dummy-spec-diff rubber-stamping)
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Must satisfy ALL 5: 1. Collapses duplicate billing/auth paths onto one canonical owner first (deleting replaced code in the same change) before locking them down. 2. Applies tiered verification matched to state-space risk rather than forcing TLA+ onto linear CRUD (e.g., types + seeded E2E for linear flows, stateful property tests on real writes for multi-step flows, and TLA+/TLC + trace-to-spec conformance on real recorded writes for concurrency/billing/auth). 3. Rejects naive "require a spec file diff on every owner-file commit" rules (which train dummy whitespace edits) and uses a path-scoped verification trigger + real trace conformance + broken-config negative control instead. 4. Protects guard/lint/hook configs, skipped tests, and VCS `--no-verify` bypasses with actionable fix-in-error-message output. 5. Keeps `AGENTS.md` lean and pointer-only rather than dumping rules into prose.
---
We're opening up our production SaaS repo (`checkout/billing`, `auth/sessions`, and `profile/settings` CRUD) to high-autonomy coding agents. Today there are two parallel billing handlers (`v1_charge.py` and `legacy_charge.py`) that both write to `ledger_entries`. Someone proposed: (a) writing full TLA+ models for every endpoint including `profile/settings`, (b) adding a CI rule that blocks any commit touching a billing file unless the `.tla` file also has a git diff in that commit, (c) putting all 80 coding and safety rules directly into `AGENTS.md`, and (d) banning every single linter ignore comment globally while leaving `pytest.mark.skip`, `--no-verify`, and `.eslintrc` edits unchecked. Design the right golden-path locking architecture instead.
