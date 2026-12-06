---
id: decompose-N1
skill: decompose
set: decompose-placement-2026-12-02
kind: negative
mode: route
opens: !pathfinder
max_opens: 2
source: anti-over-splitting contrast guard (XSTest pair for decompose placement rule: narrow 2-sentence micro-clause must stay inline at its single owner, not become a standalone tiny file)
written: before-edit: pre-registered before editing own/decompose/SKILL.md or own/distill/SKILL.md
discriminating: no
criterion: Must satisfy ALL 2: 1. Refuses to split the 2-sentence cluster-ID confirmation rule into its own standalone file/runbook (`confirm-cluster-id.md`), avoiding over-fragmentation of a tiny single-clause check. 2. Keeps the 2-sentence rule inline at its single owner (`safety.md`) and replaces the duplicate copies in `deploy.md`, `release.md`, and `incident.md` with 1-line pointers to `safety.md`.
---
We are cleaning up overlapping rules across four internal runbooks (`deploy.md`, `release.md`, `incident.md`, `backup.md`). Three of them repeat the same 2-sentence check ("before running any destructive prod command, print and confirm the exact target cluster ID"), which already lives as Step 1 of `safety.md`. A teammate suggests extracting that 2-sentence rule into its own brand-new standalone runbook `confirm-cluster-id.md` so every shared primitive has its own file. Should we extract it into its own file or keep it inline? State your analysis and recommendation.
