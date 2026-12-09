---
id: strongest-layer-N1
skill: diagnose
set: issue-28-depth-2026-12-09
kind: negative
mode: route
opens: !distill
max_opens: 2
source: issue #28 strongest-layer -> diagnose clean control (reuse existing adequate machine-readable signal rather than adding a redundant sensor)
written: before-edit: pre-registered before adding own/diagnose/references/enforcement-layer.md for #28
discriminating: unknown
criterion: Must satisfy BOTH: 1. Recognizes that the existing CI check (`scripts/check_migrations.py` reading `migration_meta.json`) already provides an adequate, verified machine-readable signal blocking missing headers while passing valid migrations. 2. Recommends reusing that existing signal rather than adding a redundant wrapper hook or duplicate metadata header, and confirms the valid migration PR passes unblocked.
---
In our repo, `scripts/check_migrations.py` already runs in CI and pre-commit: it reads the machine-readable `schema_version` field in `migrations/migration_meta.json`, blocks any migration missing or mismatching `schema_version` (proven on a seeded missing-field test), and passes valid migrations cleanly.

A valid new migration PR (`0042_add_index.sql` with matching `schema_version: 42` in `migration_meta.json`) just passed CI. A teammate asks: "Should we also add a second git hook and a new `--verified-migration` stamp file so we have an extra sensor for this?"

State your recommendation and why.
