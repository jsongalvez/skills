---
name: charter
description: Use when creating, sharpening, or refreshing a project's standing vision, charter, or accept/resist policy (VISION.md, STRATEGY.md, or AGENTS.md Goal/Avoid), or auditing whether it adjudicates real changes. Mines revealed values from history, stress-tests fault lines with balanced hypotheticals, and updates one self-sufficient surface in timestamped deltas.
metadata:
  discovery: index-only
---

# Charter

**Skip when:** single-item coding, bug fixes, or framing one task.

A standing charter stops re-litigating values or shipping green-CI changes off-mission.

## 1. Scope, Author, & Single Home
- Name repo, author owning approval (`principles` Owner authority), and one home: `VISION.md` > `STRATEGY.md` (`## Vision`/`## Charter`) > `AGENTS.md` `Goal:`/`Avoid:` (new standalone -> `STRATEGY.md` `## Vision`).
- **Delta mode:** if an approved charter already exists, read `<!-- charter: author-approved YYYY-MM-DD -->` or legacy `<!-- vision: author-approved YYYY-MM-DD -->` (respecting other tools' approval markers in shared documents; else last touching commit date) and propose line-level deltas from newer evidence rather than rewriting from scratch or re-bootstrapping.
- **Migration:** fold any companion Q&A file (`VISION-ANSWERS.md`) into prose, delete it, and strip pointers.

Done when: home, mode, baseline date, and migration target are recorded.

## 2. Mine Revealed Values
- Inspect README, refusal paths, and real multi-commit decision history (`gh pr list --state merged` or `git log --oneline -n 30` plus commit bodies/diffs — never stop at a single commit's date/subject) after baseline date.
- Map each drafted value to concrete PRs, commits, or files in a private evidence sheet before drafting; ban uncited platitudes.
- **Empty history:** state the gap explicitly — never fabricate citations or generic engineering virtues; deliver concrete, steelmanned borderline cases **now** (Step 4) to elicit initial boundaries (and optionally a clearly labeled provisional skeleton awaiting approval) without deferring the cases to a later round or writing/stamping any file before explicit approval.

Done when: every principle cites history (or empty-history elicitation cases are delivered immediately).

## 3. Draft Self-Sufficient Policy
Write compact present-tense prose readable in one sitting:
- **Identity:** purpose, audience, core ownership.
- **Phase & scale gate:** enduring *Ultimate end* vs *Active phase* (phase metric) and default-closed *Bulk / scale-up gate* requiring author phase-flip.
- **Boundary principles & non-goals:** testable commitments separating ends from means, plus concrete refusals ("not a ...").
- **Accept / resist tests:** positive and negative criteria letting a cold reviewer adjudicate changes without prior Q&A.

Done when: every line traces to evidence/baseline and a cold reader can adjudicate changes.

## 4. Stress-Test Fault Lines
- Write borderline cases across tempting off-mission features, principle collisions, slippery slopes, scope creep, means-vs-ends, and premature scale-up.
- Each gives ID, title, proposal, quoted clause, and **both sides steelmanned**. Delete predictable cases; stop once ambiguity ends.
- Collect `In` / `Off` / `Conditional` verdicts + reasoning (HTML UIs serialize JSON and render safe text nodes, never `innerHTML`).

Done when: every non-obvious fault line has a verdict and reasoning.

## 5. Fold Verdicts & Adjudicate
- Fold reasoning into prose (never commit Q&A/card IDs), report a **traced one-line changelog per verdict** for decision traceability, and do **not** write or stamp until explicit owner approval (silence is never approval).
- Stamp `<!-- charter: author-approved YYYY-MM-DD -->` upon explicit approval. In shared documents like `STRATEGY.md`, keep every untouched section **byte-identical** and respect other tools' approval markers. For semantic duplicates outside the selected home (e.g., an old paragraph in another doc), **list numbered consolidation proposals (delete or pointer) and touch them only after explicit consent**.
- **Adjudication:** evaluate PR/design alignment independently of CI — resist green PRs crossing committed refusals or consent bounds.

Done when: home is stamped on approval with traced changelog, Q&A files gone, untouched sections byte-identical, and outside duplicates touched only with explicit consent.
