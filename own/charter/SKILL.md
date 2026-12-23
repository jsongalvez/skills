---
name: charter
description: Use when creating, sharpening, or auditing a project's standing vision, charter, or accept/resist policy (VISION.md, STRATEGY.md, AGENTS.md Goal/Avoid). Mines history, drafts minimal universal laws with failure classes and witnesses, stress-tests fault lines, and updates one home in approved deltas.
---

# Charter

A standing charter stops teams from re-litigating values or shipping green-CI changes that violate the mission.

**Skip when:** single-item coding, bug fixes, or framing one task.

## 1. Pick One Home & Mode

- Name the repo, the owner holding approval authority ([principles](../principles/SKILL.md)), and one home in priority order: `VISION.md` > `STRATEGY.md` (`## Vision` / `## Charter`) > `AGENTS.md` (`Goal:` / `Avoid:`). For a new standalone home, propose the place agents already read.
- **Trace settled rules, never legislate twice:** link existing canonical laws or upstream contracts instead of restating them in a second file.
- **Delta mode:** if an approved charter already exists, read `<!-- charter: author-approved YYYY-MM-DD -->` or legacy `<!-- vision: author-approved YYYY-MM-DD -->` (respecting other tools' approval markers in shared files; otherwise last touching commit date) and propose line-level deltas from newer evidence rather than rewriting from scratch or re-bootstrapping.
- **Migration:** fold any companion Q&A file (e.g., `VISION-ANSWERS.md`) into prose, delete it, and remove pointers.

## 2. Mine Revealed Values From History

- Inspect the README, refusal paths, and real multi-commit decision history (merged PRs and `git log` commit bodies/diffs after the baseline date—never stop at a single commit's date or subject).
- Map every drafted value to concrete PRs, commits, or files in a private evidence sheet before drafting; ban uncited platitudes.
- **Empty history:** state the gap explicitly and invent nothing; deliver concrete, steelmanned borderline cases **now** (Step 4) to elicit initial boundaries (optionally with a clearly labeled provisional skeleton awaiting approval) without deferring cases to a later round or writing/stamping any file before explicit owner approval.

## 3. Draft Minimal Universal Laws & Delegated Authority

Write compact present-tense prose readable in one sitting:
- **Identity:** purpose, audience, core ownership.
- **Phase & scale gate:** enduring *ultimate end* vs. *active phase* (phase metric) and default-closed *bulk/scale-up gate* requiring explicit owner phase-flip.
- **Delegated authority boundaries:** explicitly separate **objective + bounded initiative** (what implementers/agents may decide autonomously inside guardrails) from **explicit owner change authority** (scope/phase flips, spend, custody, external commitments, policy edits).
- **Minimal Universal Law standard:** every standing law must name **(a) a distinct failure class**, **(b) its strongest enforceable seam**, and **(c) a balanced fault-line witness** passing a **deletion test**—if deleting the law drops no unique witness or duplicates another law, delete it.
- **Accept / resist tests:** concrete positive and negative criteria letting a cold reviewer adjudicate changes without prior Q&A.

## 4. Stress-Test Fault Lines

- Write borderline cases across tempting off-mission features, principle collisions, slippery slopes, scope creep, means-vs-ends, and premature scale-up.
- Each gives ID, title, proposal, quoted clause, and **both sides steelmanned**. Delete predictable cases; stop once ambiguity ends.
- Collect `In` / `Off` / `Conditional` verdicts plus reasoning. If presenting cases in an HTML review UI, serialize JSON and render strictly via safe text nodes—never `innerHTML`.

## 5. Fold Verdicts, Get Explicit Approval, & Adjudicate

- Fold reasoning into prose (never commit Q&A or card IDs), report a **traced one-line changelog per verdict**, and **never write or stamp until explicit owner approval** (silence is never approval).
- Stamp `<!-- charter: author-approved YYYY-MM-DD -->` upon explicit approval. In shared documents like `STRATEGY.md`, keep every untouched section **byte-identical** and respect other tools' approval markers.
- For semantic duplicates outside the chosen home, list numbered consolidation proposals (delete or pointer) and edit them only after explicit consent.
- **Adjudication:** evaluate PR and design alignment independently of CI—resist green PRs crossing committed refusals or consent bounds.

## Done when
- Home, mode, baseline date, settled-rule pointers, and migration target are recorded, with every value citing real history (or immediate empty-history elicitation cases).
- Every law passes the deletion test with its distinct failure class, enforceable seam, and witness; delegated vs. owner authority is separated; and non-obvious fault lines carry verdicts.
- Upon explicit owner approval, the single home is stamped with traced changelog, Q&A files removed, untouched sections byte-identical, and outside duplicates touched only with explicit consent.
