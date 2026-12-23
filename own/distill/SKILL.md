---
name: distill
description: Use when distilling outside ideas/seeds into rules, auditing workflows/runbooks branch-by-branch, consolidating overlapping skills or policies, running inert-data model-upgrade fossil audits, or authoring skills and AGENTS.md. Enforces single-source anchors, deterministic drift checks, strongest enforcement form, and incident + clean-control gating.
---

# Distill

Turn raw observations, repeated misses, or outside ideas into the smallest durable rule or code check—in one canonical home. Treat every external seed as **raw evidence, never a blueprint**.

**Skip when:** ordinary coding, debugging, or one-off tasks. Reviewing session logs for spend/waste → [retrospective](../retrospective/SKILL.md).

## 1. Unpack & Extract the Domain-Free Principle

- Strip domain and vendor nouns to state the concrete outcome each mechanism buys.
- Check whether existing skills, code, or hooks already cover it; **"already covered" is a valid stop**.

## 2. Decompose Obligations, Ownership, & Single-Source Anchors

- Map operative rules to `(executor, job, when, input, output, done-when, fails-when)`. Merge only when behavior and checks match across callers.
- **Single-source compression & anchors:** keep every normative law in one canonical owner backed by exact-revision **`claim → owner → witness`** anchors. Never copy normative policy into harness wrappers or duplicate prose across sibling skills or prompts.
- **Read-only branch-by-branch workflow audit:** when auditing any executable workflow, pipeline, brief, plan, or runbook, open [references/workflow-audit.md](references/workflow-audit.md) and leave the subject strictly read-only unless asked to edit.
- **Placement:** keep short micro-clauses inline at one owner; extract a standalone skill or reference only when embedding compresses a multi-step discipline or couples unrelated callers.
- **Four-step corpus consolidation (scattered or conflicting obligations):**
  1. Audit with exact `file:line` citations and assign per-finding dispositions (**`keep` | `merge` | `split`**), escalating ambiguous policy choices to the owner ([principles](../principles/SKILL.md)).
  2. Pre-register disguised positive cases (where the rule must fire) and adjacent clean contrast cases (where it must stay out of the way), confirming a demonstrated baseline miss on the unedited hosts before editing.
  3. Consolidate onto one canonical owner (backed by code/hook when machine-sensed), delete every duplicate fragment in other hosts leaving at most a 1-line `trigger → target` pointer, and regenerate any derived tables/manifests.
  4. Verify affected-skill regression checks and clean controls pass with zero host regressions before closing.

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
10. **Contrast-case verification:** confirm candidate prose beats the baseline on concrete positive + clean contrast cases with zero host regressions; cut edits that tie baseline or over-trigger.

## Done when
- Domain-free outcome is proven distinct (or closed as covered), obligations map to one canonical owner with `claim → owner → witness` anchors, and workflow audits ran read-only where applicable.
- Strongest enforcement rung was chosen (preferring deterministic drift checks and skill-to-code graduation), landing/pre-block checks and inert-data fossil audit rules cleared where triggered, and authored prose obeys all 10 writing rules.
