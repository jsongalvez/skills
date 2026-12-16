---
name: distill
description: Use when distilling seeds into rules, auditing workflows branch-by-branch, consolidating overlapping skills/policies, running fossil audits, or authoring skills and AGENTS.md. Enforces single-source anchors, structural drift checks, strongest form, and empirical gating.
metadata:
  discovery: index-only
---

# Distill

**Skip when:** ordinary coding, debugging, or one-off tasks. Treat every seed as **raw evidence, never a blueprint**.

## 1. Unpack & Extract Principle
- Strip domain/vendor nouns to state the outcome each mechanism buys.
- Test novelty across fields (`design` Phases 1–2); "already covered" is a valid stop.

Done when: domain-free outcome is proven distinct (or closed as covered).

## 2. Decompose Obligations, Ownership, & Single-Source Anchors
- Map operative rules to `(executor, job, when, input, output, done-when, fails-when)`. Merge only when behavior and checks match across callers.
- **Single-source compression & anchors:** keep every normative law in one canonical owner backed by exact-revision **`claim -> owner -> witness`** anchors. **Never copy normative policy into harness wrappers** or duplicate prose across skills/prompts.
- **Workflow branch-by-branch audit (read-only default):** when auditing any workflow, pipeline, brief, or runbook, open [references/workflow-audit.md](references/workflow-audit.md). Trace every branch (and cross-branch trigger like rollback) as `trigger -> steps -> end guarantee`: verify each declared input comes from the trigger, declared environment, or an earlier unoverwritten step on that path, and each end guarantee is backed by a verified step on that path. Report gaps with concrete **witness paths** naming only each missing producer's required output, and leave the file **read-only** unless asked to edit; on a clean workflow, report **no gap** and stop strictly read-only.
- **Placement & 4-step corpus consolidation:** keep 1–4 sentence micro-clauses inline at one owner; extract a standalone unit only when embedding compresses a multi-step discipline or couples unrelated callers. On scattered obligations, run all 4 gated steps: (1) audit with exact `file:line` citations and assign per-finding dispositions (**`keep`** | **`merge`** | **`split`**), getting owner approval on ambiguous policy choices (`principles` Owner authority), (2) pre-register disguised positive and clean negative contrast cases and require a demonstrated baseline miss on the unedited hosts before editing, (3) consolidate onto one canonical owner (backed by a hook/CLI when machine-sensed), delete every duplicate fragment in other hosts, leave only a 1-line `trigger -> target` pointer where needed, and update `owners.tsv` and derived manifests, and (4) close the review only on verified regression checks matching `--review-rev` across every affected skill and rewired caller (zero host regressions), recording via `python3 tools/memory/skill_memory.py --record-review --review-rev <rev> --review-scope <scope>`.
- **Live trigger:** a `CORPUS REVIEW DUE` cue from `skill_memory.py` (repeated documented cross-skill misses or scattered obligations, even with size caps passing) starts this consolidation; word-only churn or a single isolated miss does not.

Done when: obligations, anchors, overlap, evidence, and placement are written.

## 3. Select Strongest Form, Structural Drift Checks, & Landing Check
Score rivals (including `status quo`) down `diagnose`'s Proof Ladder ([enforcement-layer.md](../diagnose/references/enforcement-layer.md)):
`Do nothing` -> `Derive` -> `Hook, CLI, or ratchet` (preferred when machine-sensed) -> `Amend skill` -> `Reference` -> `Tool adapter` -> `Index-only skill` -> `Routed skill` (within router cap).

- **No-LLM structural drift checks:** prefer deterministic AST, schema, or anchor drift checks over prose linting, paired with a **new-warning baseline ratchet** and **stale-suppression pruning** (delete dead ignore markers once violations disappear).
- **Skill-to-code graduation:** once a multi-step agent routine stabilizes into repeated deterministic transitions, compile it into typed code, a decision graph, or a CLI/hook and delete the prose.
- **Landing & fossil audit ([landing-check.md](references/landing-check.md)):** check blocking forms against real incidents and clean adjacent cases first; after landing, verify install/relink and every rewired caller, record shipped vs watched/proposed states, and run the model-upgrade fossil & dead-scaffolding audit on model jumps.

Done when: rivals span enforcement forms, structural drift/ratchet checks are preferred over prose lint, repeated deterministic flows graduate to code, winner clears `minimum-work`, and landing checks pass.

## 4. Core Agent-Writing Rules (Skills & `AGENTS.md`)
1. **Front-load leading words** in `description:` — one trigger per branch; cut synonyms.
2. **Balance loads:** always-on text pays *context load*; unindexed docs pay *cognitive load*.
3. **Hierarchy:** steps -> in-file reference -> disclosed sibling file behind a pointer.
4. **Co-locate** rule, caveat, check; disclose branch detail to stop sprawl.
5. **Checkable, exhaustive `Done when:`** resists premature completion.
6. **Split sparingly:** by sequence across context boundaries; by invocation (`index-only` vs routed) when reach earns load.
7. **Leading words & positive targets:** use pretrained concepts; state what to do over weak negations.
8. **Single source, no caches:** point to `--help`, configs, or owners; never duplicate policy into harness wrappers.
9. **Delete whole no-ops & Bitter Lesson prune:** periodically ablate skills against zero-skill baselines on new frontier models (`landing-check.md` §4); prune sediment and dead scaffolding that frontier models match without help.
10. **Prove prose (`experiment`):** require baseline-vs-candidate lift on concrete positive + clean contrast checks with zero host regressions; kill prose that ties baseline.

Done when: authored skills obey all 10 rules and clear empirical + static gates.
