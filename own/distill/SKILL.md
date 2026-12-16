---
name: distill
description: Distill posts, tools, recurring pain or overlapping rules into operational changes. Audit workflow branches for missing inputs or unsupported guarantees, write skills or AGENTS.md, and reassess obsolete scaffolding on model upgrades.
metadata:
  discovery: index-only
---

# Distill

**Skip when:** ordinary coding, debugging, or one-off tasks. Treat every seed as **raw evidence, never a blueprint**.

## 1. Unpack & Extract Principle
- Strip domain/vendor nouns to state the outcome each mechanism buys.
- Test novelty across fields (`design` Phases 1–2); "already covered" is a valid stop.

Done when: domain-free outcome is proven distinct (or closed as covered).

## 2. Decompose Obligations & Ownership
- Map operative rules to `(executor, job, when, input, output, done-when, fails-when)`. Merge only when behavior and checks match across callers.
- **Workflow branch-by-branch audit (read-only default):** when auditing any workflow, pipeline, brief, or runbook (not only skill-corpus consolidation), open [references/workflow-audit.md](references/workflow-audit.md). Trace every branch (and cross-branch trigger like rollback) as `trigger -> steps -> end guarantee`: verify each declared input comes from the trigger, declared environment, or an earlier unoverwritten step on that execution path, and each end guarantee is backed by a verified step on that path. Report gaps with concrete **witness paths** naming only each missing producer's required output, and leave the file **read-only** unless asked to edit; on a clean workflow, report **no gap** and stop strictly read-only without speculating about undeclared external details or proposing edits.
- Bind each claim to its owner and witness at the exact revision (file and span or observed result). Inspect callers, `owners.tsv`, hooks and CLIs; trace settled policy rather than copying it into harness wrappers.
- **Placement & consolidation:** inline short rules; extract only if compression would lose a procedure or couple unrelated jobs. For scattered obligations:
  1. Cite each occurrence at `file:line` and decide **keep**, **merge** or **split**. Resolve ambiguous policy via `principles` Owner authority.
  2. Identify a concrete baseline failure and adjacent clean example before editing. A real closeout still needs proof.
  3. Consolidate each obligation at one owner. Replace other copies with a trigger and pointer; sync ownership and manifests.
  4. Check the motivating failure and clean neighbor at each changed host. Bind the result to the exact revision. Leave stale, missing or failing evidence open.
- **Live trigger:** repeated documented misses across skills, scattered obligations or `CORPUS REVIEW DUE` start this review even under budget; isolated wording churn does not.

Done when: obligations, overlap, evidence, and placement are written.

## 3. Select Strongest Form & Landing Check
Score rivals (including `status quo`) down `diagnose`'s ladder ([enforcement-layer.md](../diagnose/references/enforcement-layer.md)):
`Do nothing` -> `Derive` -> `Hook, CLI, or ratchet` (preferred when machine-sensed) -> `Amend skill` -> `Reference` -> `Tool adapter` -> `Index-only skill` -> `Routed skill` (within router cap).

- **Skill-to-code graduation:** compile stable deterministic transitions into typed code or a CLI. Prefer structural or AST checks without model calls to prose lint. Baseline existing warnings by identity, ratchet new ones without hiding replacements behind falling totals, and prune suppressions whose witnesses disappeared.
- **Landing & pre-block check ([landing-check.md](references/landing-check.md)):** check any blocking form against real incidents and clean adjacent cases first; after landing, verify install/relink and every rewired caller, and record what actually shipped versus only watched or proposed.

Done when: rivals span enforcement forms, repeated deterministic flows graduate to code, winner clears `minimum-work`, and landing checks pass.

## 4. Core Agent-Writing Rules (Skills & `AGENTS.md`)
1. **Front-load leading words** in `description:` — one trigger per branch; cut synonyms.
2. **Balance loads:** always-on text pays *context load*; unindexed docs pay *cognitive load*.
3. **Hierarchy:** steps -> in-file reference -> disclosed sibling file behind a pointer.
4. **Co-locate** rule, caveat, check; disclose branch detail to stop sprawl.
5. **Checkable, exhaustive `Done when:`** resists premature completion.
6. **Split sparingly:** by sequence across context boundaries; by invocation (`index-only` vs routed) when reach earns load.
7. **Leading words & positive targets:** use pretrained concepts; state what to do over weak negations.
8. **Single source, no caches:** point to `--help`, configs, or owners.
9. **Prune obsolete scaffolding:** on model upgrades audit fossils via [landing-check.md](references/landing-check.md). Protect safeguards even when the model usually succeeds.
10. **Separate claims:** check links and concrete behavior independently. Measure disputed improvements via `experiment`; static correctness alone cannot establish lift.

Done when: each obligation has one reachable owner and each reported result names what was checked.
