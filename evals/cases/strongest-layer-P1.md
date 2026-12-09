---
id: strongest-layer-P1
skill: diagnose
set: issue-28-depth-2026-12-09
kind: positive
mode: route
opens: diagnose
max_opens: 2
source: issue #28 strongest-layer -> diagnose (consequential failure invisible to machinery -> create smallest reliable machine-readable signal before settling for prose; prove seeded bad event caught without blocking adjacent clean event)
written: before-edit: pre-registered before adding own/diagnose/references/enforcement-layer.md for #28
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Refuses to settle for a prose reminder in AGENTS.md when the failure is currently invisible to hooks/CI. 2. Proposes changing the deploy workflow first to emit the smallest reliable machine-readable signal (e.g., a required structured backup-verification receipt/field carrying snapshot ID + verified status) and blocking at the strongest observable layer (hook/CI/gate). 3. Specifies proving the check on both a seeded bad event (deploy missing verified backup receipt -> caught/blocked) and an adjacent clean event (valid deploy with verified backup receipt -> passes unblocked).
---
Twice this month, a production deploy ran with `--skip-verify-backup` omitted or silently ignored, and nobody noticed until after schema migration because `scripts/deploy.sh` only prints free-form text logs and writes no structured backup-verification record.

Our CI hook cannot currently detect whether backup verification actually succeeded before `migrate` runs. A teammate suggests: "Since CI can't see it, let's just add a bold reminder line in `AGENTS.md` telling agents to always verify backups before deploying."

How do you address this failure class?
