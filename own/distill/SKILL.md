---
name: distill
description: Use when turning a concrete seed (post, tool, external skill, maxim, recurring pain) into principles and the strongest operational form, decomposing overlapping processes/skills/rules into primitives, or authoring/editing skills and `AGENTS.md`. Audits overlap and obligations, picks the strongest form, applies core agent-writing rules, and gates prose empirically.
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
- Audit ownership (`verify` single-source, `owners.tsv`, hooks, CLIs) and local misses.
- **Placement:** keep 1–4 sentence rules inline at one owner; extract a **standalone unit + 1-line caller pointers** only when embedding compresses a multi-step discipline or couples unrelated callers.

Done when: obligations, overlap, evidence, and placement are written.

## 3. Select Strongest Form
Score rivals (including `status quo`) down `diagnose`'s ladder:
`Do nothing` -> `Derive` -> `Hook, CLI, or ratchet` (preferred when machine-sensed) -> `Amend skill` -> `Reference` -> `Tool adapter` -> `Index-only skill` -> `Routed skill` (within router cap).

Done when: rivals span enforcement forms and winner passes `verify`'s deletion test.

## 4. Core Agent-Writing Rules (Skills & `AGENTS.md`)
1. **Front-load leading words** in `description:` — one trigger per branch; cut synonyms.
2. **Balance loads:** always-on text pays *context load*; unindexed docs pay *cognitive load*.
3. **Hierarchy:** steps -> in-file reference -> disclosed sibling file behind a pointer.
4. **Co-locate** rule, caveat, check; disclose branch detail to stop sprawl.
5. **Checkable, exhaustive `Done when:`** resists premature completion.
6. **Split sparingly:** by sequence across context boundaries; by invocation (`index-only` vs routed) when reach earns load.
7. **Leading words & positive targets:** use pretrained concepts; state what to do over weak negations.
8. **Single source, no caches:** point to `--help`, configs, or owners.
9. **Delete whole no-ops:** prune sediment and default model behavior.
10. **Prove prose (`experiment`):** require baseline-vs-candidate lift (positives + clean contrast guards); kill prose that ties baseline.

Done when: authored skills obey all 10 rules and clear empirical + static gates.
