---
name: distill
description: Use for external-product teardowns, clean-room landscape extraction, distilling outside ideas/seeds into rules, auditing workflows/runbooks branch-by-branch, consolidating overlapping skills or policies, running inert-data model-upgrade fossil audits, or authoring skills and AGENTS.md. Enforces single-source anchors, deterministic drift checks, strongest enforcement form, and incident + clean-control gating.
---

# Distill

Turn outside products, raw observations, or repeated misses into either a triaged clean-room insight or the smallest durable rule or code check—in one canonical home. Treat every external seed as **raw evidence, never a blueprint**.

**Skip when:** ordinary coding, debugging, or one-off tasks other than external-product teardowns. Reviewing session logs for spend/waste → [retrospective](../retrospective/SKILL.md).

## 1. Unpack & Extract the Domain-Free Principle

**Clean-room external-product and landscape extraction:** Use this lens when an outside product, demo, or borrowed idea offers a user-facing workflow; skip it for internal policy refactors, dead-rule pruning, and narrow library, algorithm, or storage benchmarks without a user-facing workflow proposition. Assess three axes independently of rejected runtimes, licenses, vendored code, or visual chrome:

1. **Core value and primary jobs:** Why do operators adopt it? What comprehension, presentation, or daily workflow pain disappears?
2. **Workflow force multipliers:** Which recurring interactions or orchestration loops give one operator outsized leverage, and what makes them work?
3. **Hard-won operational and empirical insights:** What did live production use teach its builders or operators? Check issues, postmortems, changelogs, and defensive code for the failure mode, root cause, and invariant that prevents it.

Cite a witness for each finding and label inference explicitly; an empty axis is a valid result—never pad it.

Compare each finding against the charter, plans, and existing corpus, then record one disposition: `already covered` (cite where and drop that finding), `clean-room adapt` (take a native equivalent to [design](../design/SKILL.md) and, for human-facing work, [ui-craft](../ui-craft/SKILL.md)), `defer` (name the reopening trigger), or `reject` (explain why the idea itself fails independently of its stack or license). Apply §§2–4 only to findings becoming rules, policies, or checks.

For rule and policy seeds, strip domain and vendor nouns to state the concrete outcome each mechanism buys. Stop if existing skills, code, or hooks already cover it.

## 2. Decompose Obligations, Ownership, & Single-Source Anchors

- Map operative rules to `(executor, job, when, input, output, done-when, fails-when)`. Merge only when behavior and checks match across callers.
- **Single-source compression & anchors:** keep every normative law in one canonical owner backed by exact-revision **`claim → owner → witness`** anchors. Never copy normative policy into harness wrappers or duplicate prose across sibling skills or prompts.
- **Read-only branch-by-branch workflow audit:** when auditing any executable workflow, pipeline, brief, plan, or runbook, open [references/workflow-audit.md](references/workflow-audit.md) and leave the subject strictly read-only unless asked to edit.
- **Placement:** keep short micro-clauses inline at one owner; extract a standalone skill or reference only when embedding compresses a multi-step discipline or couples unrelated callers.

### Whole-Corpus Check

For `jsongalvez/skills`, the Principal Architect batches non-emergency seeds: the bundle must include **all related open seeds**, a deterministic map of the pinned tracked corpus (paths from the Git tree, obligations, and their current owners and links), and the `distill` composition trigger. A brief containing only seed-named files is not a corpus map; do not freeze a keyhole bundle.

1. **Canonical owner:** Cite exact `file:line` and assign each obligation to one home (code when machine-sensed). Record `keep | merge | split` and escalate ambiguous policy to the owner.
2. **Siblings and spine:** Trace each affected call and trigger through sibling skills and the role/orchestration spine. Leave at most a one-line trigger-to-owner pointer in each non-owner.
3. **Same-wave deletion:** Remove superseded rules and their exclusive scaffolding in the same wave. Check only affected prose or enforcers via the [landing check](references/landing-check.md).
4. **Composition and router parity:** Verify the trigger and owner agree in [composition.json](../dispatch/composition.json) and the [principles router](../principles/SKILL.md); regenerate derived outputs.

The only emergency exception is an active live-delivery deadlock: trace the full affected spine even for a narrow unblocking repair, and carry the seed into the next corpus sweep.

## 3. Pick Strongest Enforcement Form & Graduate Repeated Flows to Code

Score rivals (including `status quo`) down the Proof Ladder ([diagnose](../diagnose/SKILL.md)):
`Do nothing` → `Derive` → `Hook, CLI, or deterministic check` (preferred when machine-sensed) → `Amend existing skill` → `Reference file` → `New skill` (last, because it competes for attention).

- **Deterministic drift checks over prose linting:** prefer AST, schema, or anchor drift checks paired with **stale-suppression pruning** (delete dead ignore markers once violations disappear).
- **Skill-to-code graduation:** once a multi-step agent routine stabilizes into repeated deterministic transitions, compile it into typed code, a decision graph, or a CLI/hook and delete the prose.
- **Landing & inert-data fossil audit:** before blocking on a new rule/hook, after landing, or on frontier-model upgrades, open [references/landing-check.md](references/landing-check.md).

## 4. Core Agent-Writing Rules (Skills & `AGENTS.md`)

1. **Front-load leading words** in `description:` — one trigger per branch in words used at that moment; cut synonyms.
2. **Balance loads:** always-on text pays *context load*; unindexed docs pay *discovery failure*. Keep only universal posture and router links always loaded.
3. **Hierarchy:** steps → in-file reference → disclosed sibling reference behind a link.
4. **Co-locate** rule, rationale, exception, and check together so a cold reader knows when it applies and when it does not.
5. **Checkable, exhaustive `Done when:`** resists premature completion.
6. **Split sparingly:** by sequence across context boundaries, or by distinct posture/invocation so lazy-loaded skills stay sharp and 1-hop discoverable.
7. **Positive targets:** use clear domain terms; state what to do, pairing negations strictly with recurring traps and the replacement action.
8. **Single source, no caches:** point to `--help`, configs, or canonical owners; zero repo-relative script paths or single-vendor assumptions.
9. **No artificial length ratchets:** never impose word, line, or byte caps (they compress prose into unreadable density). Cut rules when they stop earning their place, and prune obsolete scaffolding on model jumps ([landing-check](references/landing-check.md)).
10. **Static walkthrough:** check affected prose against the recorded incident and adjacent clean control per [landing-check](references/landing-check.md#1-pre-block-check-against-real-incidents--clean-controls).

## Done when
- Where the external-product lens applies, all three axes were assessed separately from stack, license, and chrome (each axis carrying sourced findings or explicitly marked empty), and each finding has one disposition against existing plans.
- For rules and checks, the domain-free outcome is proven distinct (or closed as covered), obligations map to one canonical owner with `claim → owner → witness` anchors, and the strongest enforcement rung was chosen.
- Workflow audits ran read-only where applicable; the Whole-Corpus Check, landing/pre-block checks, and inert-data fossil audit cleared wherever triggered, and any authored prose follows the writing rules.
