---
name: frame
description: Use before substantive, multi-step, ambiguous, subjective ("feels good"), or method-framed ("is there a plugin for X?") requests. Stays read-only until direction is agreed, audits intent and obligation softening, triages constraints, deepens vocabulary or operationalizes craft, binds 5-field scoped task cards and worker splits, and stops for go-ahead.
---

# Frame

**Read-only intake gate:** On substantive, multi-step, ambiguous, or design-bearing asks whose direction is not yet agreed, stay read-only—inspect raw artifacts, audit intent, deepen, bind scoped task cards and worker split ([execute-safely](../execute-safely/SKILL.md)), and **stop for go-ahead before editing or launching mutating/paid jobs**.

**Skip when:** a concrete 1-line edit, obvious bug fix, syntax lookup, small local refactor, or approved continuation (act directly). Multi-option architecture or unresearched replacement fixes → [design](../design/SKILL.md); standing repo policy → [charter](../charter/SKILL.md); opaque artefact without readable source → [reconstruct](../reconstruct/SKILL.md).

**Pick the matching mode (never re-interview approved work):**
- **Rewrite-only / prompt-sharpening:** deliver the upgraded brief/prompt and stop without executing the build or review.
- **Default read-only intake:** inspect raw sources, present framing + task cards + worker split, and stop for go-ahead.
- **Repair of a shallow answer/plan:** re-derive from raw primary evidence and redo directly without re-asking permission unless scope, cost, or owner choices widen.
- **Approved continuation:** execute directly—never turn approval into a second planning interview.

**One-time project charter check:** On intentional onboarding into a new project before direction-setting, check for an approved charter (`VISION.md`, `STRATEGY.md`, `AGENTS.md` Goal/Avoid). If absent, invoke [charter](../charter/SKILL.md) without writing/stamping before owner approval; if present, read and follow it (delta mode only for policy changes).

## 1. Audit Intent, Obligations, Phase-Fit, & Limits

- Quote target, metric, **purpose** (one level up), and **avoid** list with source + date. Newer user words win over older plans.
- **Method-framed asks ("is there a plugin/flag/tool for X to do Y?"):** answer the literal question directly, then climb to `Y` and check native switches/settings, separate config/environments, and sibling harnesses via live capability lookups ([diagnose](../diagnose/SKILL.md)) before concluding nothing exists.
- **Phase-fit:** separate enduring *ultimate end* from *active phase* (R&D/pilot vs. bulk production). Pilot wins are R&D evidence—never bulk scale-up permission until the owner flips the gate; once production is open, execute instead of stalling in pilot loops.
- **Limit authority:** cite source + date (owner quote, contract, policy, or local measurement) for every cap, threshold, or pass mark; never invent a limit or label your bar as theirs. Citing a source and date records provenance—it does **not** convert an accidental structural shape preference into a hard outcome invariant.
- **Obligation preservation (anti-silent-softening):** when reviewing or editing specs, SLAs, or policies, flag every undisclosed semantic weakening (`MUST` → `may`, dropped deadlines, unrequested disclaimers) and restore verbatim or escalate conflicts. Approve clarity-only paraphrases briefly when every hard duty, deadline, and defined term stays intact.

## 2. Inspect Raw Artifacts, Disambiguate, & Triage Constraints

- Read raw files, logs, or verbatim text directly—never summaries (offload >5-file scouting to a read-only helper via [execute-safely](../execute-safely/SKILL.md)).
- Split polysemy into 2–3 rival readings/classes with canonical terms and **discriminating observable signs**, then state your pick. When the user expresses doubt ("idk", "maybe") or the problem reading is unconfirmed, confirm the reading (or get a blind second opinion seeing only the verbatim complaint and readings) **before** spawning research or experiments.
- **Constraint triage:** classify bottlenecks as **Real** (physical/runtime, external, custody, safety, spend, format, or explicit authorization contracts), **Inherited** (legacy conventions, deploy freezes, manual handoffs, and arbitrary structural ratchets such as fixed table-count freezes, rigid LOC/file-count caps, blanket dependency bans, or static total-suite ceilings), or **Verification** (manual QA, hand-written specs, slow checks). Route arbitrary structural ratchets to the [Artificial Ratchet Retirement Test (§4)](../principal-architect/references/boundaries-and-deletions.md) for authorized retirement, retaining any working indirect guard until a direct outcome oracle is proven and keeping binding constraints until the controlling authority changes them. Sequence an **automated verification / differential-test harness first** so speed and autonomy scale with verification capacity.
- Before committing heavy effort across rival routes, open [route choice](../experiment/references/route-choice.md).

## 3. Deepen Technical Vocabulary or Operationalize Subjective Craft

- **Vague/shallow technical asks:** open [references/vocabulary-index.md](references/vocabulary-index.md) on domain-specific framing tasks (skip otherwise) and surface 8–12 leverage-ranked practitioner terms (plain meaning, mapping, confirmed URL—drop unconfirmed links, concrete ask + contrast), 2–3 neighboring-field transfers with break points, omitted concerns, and four lenses: (1) practitioner omission, (2) rawest material, (3) concrete methods/tools, (4) external check.
- **Subjective quality ("feels good", "reader enjoyment", "clean/snappy"):** open [references/craft.md](references/craft.md). Inspect supplied exemplars read-only **now** and record holistic impressions before local diagnosis.

## 4. Partition Decisions, Bind 5-Field Task Cards, & Stop for Go

- Split choices into **experiment-settleable means** (prototype/measure and recommend on evidence) vs. **irreducible owner preference/authority calls** ([principles](../principles/SKILL.md)).
- **Scoped task cards & worker split before approval** (mark 1–2 file reversible local tasks `solo`): before dispatching any helper, bind a task card naming **(1) exact allowed paths**, **(2) preserved invariants**, **(3) permitted verification tier, mandatory local executable substrates and isolation bounds (or explicit none for pure-logic work), and producer vs. later-stage/coordinator gate ownership (bound to the active freeze when present)**, **(4) explicit stop boundary**, and **(5) cheapest falsifier**. Attach Wave 0 read-only scouting, disjoint file ownership, serialized shared-file collector, downstream review wave, and live preflight admission via [execute-safely](../execute-safely/SKILL.md) (flag missing shell preflight as an unverified pre-approval blocker—never defer to "after go").
- Stop in the matching mode (rewrite-only stops without building; default intake stays read-only and awaits go-ahead).

## Done when
- Intent, phase-fit, sourced limits, and obligation-preservation checks are recorded in the right mode (with zero silent softening).
- Raw sources were inspected, rival readings carry discriminating signs (doubt resolved before scouting), and automated verification is sequenced first.
- Technical deepening or anchored craft mechanisms are written, means vs. owner choices are split, and scoped task cards + worker split + preflight (or `solo`) await go-ahead where unagreed.
