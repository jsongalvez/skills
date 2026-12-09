---
name: distill
description: Use when turning a concrete seed (post, tool, external skill, maxim, recurring pain) into principles and the strongest operational form, auditing a workflow/pipeline branch-by-branch for missing inputs or unsupported end claims, decomposing overlapping processes/skills/rules into primitives, or authoring/editing skills and `AGENTS.md`. Audits branch witness paths, overlap, and obligations, picks the strongest form, applies core agent-writing rules, and gates prose empirically.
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
- Audit ownership (single-source reach, `owners.tsv`, hooks, CLIs) and local misses.
- **Placement & 4-step corpus consolidation:** keep 1–4 sentence micro-clauses inline at one owner; extract a standalone unit only when embedding compresses a multi-step discipline or couples unrelated callers. On any scattered obligation, run all 4 gated steps: (1) audit the corpus with exact `file:line` citations and assign an explicit per-finding disposition (**`keep`** | **`merge`** | **`split`**), getting owner approval for ambiguous policy choices (`principles` Owner authority), (2) **pre-register disguised positive and negative contrast cases (negative controls are genuinely out-of-scope tasks, never exempting a real closeout from evidence) and require a demonstrated baseline failure on the unedited hosts before editing**, (3) **consolidate unconditionally onto one canonical owner** (inline or extracted, backed by a hook/CLI when machine-sensed — never leave duplicate prose across skills), delete every duplicate fragment in the other hosts, leave only a 1-line `trigger -> target` pointer in each other host, and update `owners.tsv`, derived manifests, and eval pointers, and (4) **close the review only on verified replay whose `skill_sha`/`router_sha` match the checked revision (`--review-rev`) and cover every affected skill and rewired caller (lift on new units, zero regressions), then record via `python3 tools/memory/skill_memory.py --record-review --review-rev <rev> --review-scope <scope> --replay-jsonl <results>`; any FAIL/ERROR, unattributed row, or stale hash is refused and leaves the cue open**.
- **Live trigger:** a `CORPUS REVIEW DUE` cue from `skill_memory.py` (repeated documented cross-skill misses or scattered obligations, even with all size caps passing) starts this corpus review; word-only churn or a single isolated miss does not.

Done when: obligations, overlap, evidence, and placement are written.

## 3. Select Strongest Form & Landing Check
Score rivals (including `status quo`) down `diagnose`'s ladder ([enforcement-layer.md](../diagnose/references/enforcement-layer.md)):
`Do nothing` -> `Derive` -> `Hook, CLI, or ratchet` (preferred when machine-sensed) -> `Amend skill` -> `Reference` -> `Tool adapter` -> `Index-only skill` -> `Routed skill` (within router cap).

- **Skill-to-code graduation:** once a multi-step agent routine stabilizes into repeated deterministic transitions, compile it into typed code, a decision graph, or a CLI/hook and delete the prose.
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
9. **Delete whole no-ops & Bitter Lesson prune:** periodically ablate skills against `--zero-skill` on new frontier models (`evals/compare_ablation.py`); prune sediment and scaffolding that frontier models match without help.
10. **Prove prose (`experiment`):** require baseline-vs-candidate lift (positives + clean contrast guards, zero host regressions); kill prose that ties baseline.

Done when: authored skills obey all 10 rules and clear empirical + static gates.
