---
name: frame
description: Use before substantive, multi-step, ambiguous, design-bearing, method-framed ("plugin for X?"), or subjective ("feels good") asks. Audits intent, triages constraints, operationalizes craft, binds scoped task cards and worker splits, and stops for go-ahead.
---

# Frame

**Intake gate:** Stay read-only on substantive, multi-step, ambiguous, or design-bearing asks — inspect, audit, deepen, attach scoped task cards and worker split (`execute-safely`), and **stop for go-ahead before editing or running mutating/paid jobs**.

**Skip when:** concrete 1-line edit, bug fix, syntax lookup, small local explanation/refactor, or approved continuation (act directly; see [reframe-and-recover.md](references/reframe-and-recover.md)). Multi-option architecture -> `design`; standing repo policy -> `charter`.

**One-time project onboarding (`charter`):** on intentional onboarding into a new project before direction-setting, check for an approved charter (`VISION.md`, `STRATEGY.md`, `AGENTS.md` Goal/Avoid). If absent, invoke `charter` as a one-time bootstrap (mine history or elicit boundaries with concrete steelmanned cases without writing/stamping before approval); if present, read and use it (delta mode only for policy changes). Keep routine coding/bug fixes outside this gate.

## 1. Audit Commander's Intent & Phase-Fit
Quote target, metric, **purpose** (one level up), and **avoid** list with source + date ([reframe-and-recover.md](references/reframe-and-recover.md)):
- **End, not method:** on **method-framed asks** (*"plugin/flag for X to do Y?"*), answer literally, then climb to Y and check native switches and sibling harnesses (via live capability lookups) before concluding nothing exists.
- **Fresh, right, complete:** newer user words win; verify target serves purpose and avoids harm.
- **Phase-fit:** separate enduring *ultimate end* from *active phase* (R&D vs bulk production). Pilot wins are R&D evidence — never bulk scale-up permission until owner flips the gate; once production is opened, honor it instead of stalling in pilot loops.
- **Limit authority:** cite source + date for every cap, threshold, or pass mark (owner quote, contract, policy, or local measurement); never invent a limit or label your bar as theirs.
- **Obligation preservation (anti-silent-softening):** when reviewing/editing specs, SLAs, or policies, flag undisclosed semantic weakening (`MUST` -> `may`, dropped deadlines, unrequested disclaimers) and restore verbatim or escalate conflicts — **approve clarity-only paraphrases briefly** when every hard duty, deadline, and defined term stays intact, without false alarms or extra gates.
- **Provisional on fail:** send failed checks with one fix; goals and pass marks are the user's (`principles` Owner authority).

Done when: intent, phase-fit, and sourced limits are written (or failed checks sent).

## 2. Inspect Raw Artifacts, Disambiguate Classes, & Triage Constraints
- Read raw files, logs, or verbatim text directly — never summaries. Offload broad scouting (>5 files) to a read-only helper (`execute-safely`). If explaining, interoperating with, or recreating an opaque artefact without source, route to `reconstruct`; before committing heavy effort across rival routes, open the route-choice checklist linked in [reframe-and-recover.md](references/reframe-and-recover.md).
- Split polysemy into 2–3 rival classes with canonical term and **discriminating observable sign**, then state your pick.
- **Constraint triage (`÷30`):** classify bottlenecks as **Real** (physical/external contract), **Inherited** (legacy conventions, deploy freezes, manual handoffs), or **Verification** (manual QA, hand-written specs, slow checks). Sequence an **automated verification / differential-test harness first**, so speed and autonomy scale with verification capacity.

Done when: raw sources read, rival classes have discriminating signs, and automated verification is sequenced first.

## 3. Deepen Technical Vocabulary or Operationalize Subjective Craft
- **Vague/shallow technical asks:** open [vocabulary-index.md](references/vocabulary-index.md) on domain-specific framing tasks (skip otherwise) and give 8–12 leverage-ranked expert terms (meaning, mapping, confirmed URL — drop unconfirmed links, concrete ask + contrast), 2–3 neighboring-field transfers with break points, omitted concerns, and four lenses: (1) practitioner omission, (2) rawest material, (3) concrete methods/tools, (4) external check.
- **Subjective quality** (*"feels good"*, *"reader enjoyment"*, *"clean/snappy"*): open [operationalize.md](references/operationalize.md). Keep the feeling as purpose; when exemplars are supplied, inspect them read-only **now** (never defer until go-ahead) and **record holistic impression before local diagnosis** (if absent, state so without manufacturing anchors); anchor visual/UX bars to visitor purpose and incumbent evidence; separate **measured objective craft from personal taste**; classify mechanisms into **hygiene floors** (vetoes), **two-sided target bands**, and **perceptual amplifiers**; map cross-layer trade-offs and test one isolated lever at a time.

Done when: verified framing + four lenses or anchored craft mechanisms + trade-offs are written.

## 4. Partition Choices, Scoped Task Cards, & Stop for Go
- Split decisions into **experiment-settleable means** (prototype/measure and recommend on evidence) vs **irreducible preference/authority calls** (`principles` Owner authority).
- **Scoped task cards & physical wave split before approval** (open `execute-safely` / [worker-coordination.md](../execute-safely/references/worker-coordination.md) on multi-step/multi-file plans; mark 1–2 file tasks `solo`): before dispatching any worker, bind a **scoped task card** naming **(1) exact allowed paths**, **(2) preserved invariants**, **(3) permitted verification tier**, **(4) explicit stop boundary**, and **(5) cheapest falsifier**. Attach Wave 0 read-only scouting, disjoint `--own` worker roles, serialized shared-file collector, downstream review wave, and live `worker-dispatch plan` / `preflight` admission (or flag as an unverified pre-approval blocker — never defer to "after go").
- Deliver in matching mode ([reframe-and-recover.md](references/reframe-and-recover.md): rewrite-only stops without building; repair redoes from raw evidence unless scope/cost/owner choices widen; default intake stays read-only and awaits go).

Done when: means vs preferences are split, scoped task cards + worker split + preflight admission (or `solo`) are attached, and execution awaits go.
