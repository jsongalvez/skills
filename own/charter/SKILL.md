---
name: charter
description: Use when creating, sharpening, or refreshing a project's standing vision, charter, or accept/resist policy (in AGENTS.md Goal/Avoid, VISION.md, or STRATEGY.md), or auditing whether a standing policy can adjudicate real changes. Mines revealed values from real history, stress-tests fault lines with balanced hypotheticals, and consolidates into one self-sufficient surface refreshed in timestamped deltas.
metadata:
  discovery: index-only
---

# Charter

**Gate — skip when:**
- The task is ordinary single-item coding, bug fixing, or framing one specific problem (`orient`, `pathfinder`).

A standing project policy keeps contributors and agents from re-litigating values or shipping functionally green changes that drift off-mission. Ground it in **Revealed Grounding × Boundary Stress-Testing**: mine observed past choices rather than blank-page virtues (economics *revealed preference*), sharpen ambiguities with balanced borderline cases (medicine *RAND/UCLA vignettes*, Rawls *reflective equilibrium*, military *borderline ROE*), and distill verdicts into one self-sufficient black-letter rulebook (law *ALI Restatements*).

## Steps

1. **Resolve scope, author, and single home.**
   - Name the target repo, the author whose judgment owns the policy (approval is strictly theirs per `principles` "Asking him anything"), and the single policy home in priority order: existing `VISION.md`, existing `STRATEGY.md` (`## Vision` or `## Charter` section), or the repo's `AGENTS.md` `Goal:`/`Avoid:` block (when creating a standalone policy from scratch with neither file present, default to `STRATEGY.md` with a `## Vision` section).
   - **Delta mode:** If the policy already exists, read its `<!-- charter: author-approved YYYY-MM-DD -->` (or `<!-- vision: author-approved YYYY-MM-DD -->`, else last touching commit date) and propose line-level deltas from newer evidence rather than rewriting from scratch.
   - **Migration:** If a companion Q&A or transcript file (e.g., `VISION-ANSWERS.md`) is committed beside the policy, fold any missing reasoning into the policy prose, delete the answers file, and strip pointers to it (`single-source`).
   Done when: target home, mode (from-scratch vs delta), baseline date, and any migration target are recorded.

2. **Mine revealed values from real history.**
   - Inspect the README, architecture, refusal paths, and real history: prefer merged PRs (`gh pr list --state merged`) and fall back to default-branch commits (`git log`)—filtering after the baseline date in delta mode.
   - Build a private **evidence sheet** mapping each revealed value to concrete PRs, commits, or files: what gets built, what gets refused, and which bugs get fixed at the root. Generic engineering virtues ("we value quality") without concrete citations are forbidden.
   - **Empty or unreadable history:** State the gap explicitly and never fabricate citations or fill the draft with generic best-practice platitudes. Either stop or elicit initial boundaries directly from the author via Step 4's concrete cases.
   Done when: every candidate principle cites real history (or an explicit empty-history elicitation note is recorded).

3. **Draft a self-sufficient acceptance policy.**
   - Write declarative, present-tense, zero-marketing prose compact enough to read in one sitting (a page or two):
     - **Identity:** why the project exists, who it serves, and the one thing it owns.
     - **Phase & scale gate (multi-stage projects):** separate the enduring *Ultimate end* from the *Active phase* (with its phase-appropriate progress metric) and a default-closed *Bulk / scale-up gate* requiring explicit author phase-flip (`orient` `phase-fit`).
     - **Boundary principles:** testable commitments and refusals that separate enduring ends from replaceable implementation means.
     - **Explicit non-goals:** concrete refusals ("not a ...").
     - **Accept / resist tests:** explicit positive and negative criteria ("A change aligns when ... / A change should be resisted when ...") sufficient on their own for a cold reviewer to adjudicate a change without seeing prior Q&A.
   - In delta mode, keep the approved baseline intact and list numbered, evidence-backed candidate edits.
   Done when: every drafted line traces to the evidence sheet or baseline, and a cold reader can run accept/resist on real changes from the draft alone.

4. **Stress-test fault lines with balanced borderline cases.**
   - Write concrete hypothetical change proposals targeting the draft's ambiguities across six fault lines: tempting-but-off-mission features, principle collisions, slippery slopes, scope expansions, hidden means-vs-ends assumptions, and premature scale-up / R&D-vs-production boundaries (`orient` `phase-fit`).
   - Each case states: ID, title, concrete proposal, quoted draft clause it tests, and **both sides steelmanned**.
   - **Quality gate:** Delete and replace any case whose verdict you can already predict; stop generating once new cases stop exposing ambiguity.
   - Present the full draft alongside the cases in plain structured chat (or an optional local review UI if the author wants one; if rendering HTML from repo text, serialize data as JSON and render via safe text nodes—never raw template literals or `innerHTML`—with one authoritative verdict store). Collect `In` / `Off` / `Conditional` verdicts plus reasoning.
   Done when: every non-obvious fault line has an explicit author verdict and reasoning.

5. **Fold verdicts, protect shared docs, and enforce at review time.**
   - Distill each verdict's reasoning directly into the policy prose (never commit hypotheticals, card IDs, or Q&A transcripts beside the policy) and report a traced one-line changelog per verdict. Iterate until the author explicitly approves; silence is never approval.
   - Stamp `<!-- charter: author-approved YYYY-MM-DD -->` upon approval. In shared documents like `STRATEGY.md`, keep every byte outside the owned section unchanged, respect other tools' approval markers, and list numbered consolidation proposals (delete or pointer) for semantic duplicates elsewhere—applying them only on explicit yes (`single-source`).
   - **Adjudication rule:** When reviewing a PR or design against a committed charter, evaluate alignment independently of functional or CI checks—a "low-risk" change whose tests pass still gets resisted if it crosses a committed refusal, consent, or scope boundary.
   Done when: the single policy home is updated with author approval, no companion Q&A file remains committed, and untouched sections are byte-identical.

## Examples

- **Mature repo with scope creep:** Mine merged PRs and commits into an evidence sheet, draft a concise `STRATEGY.md` `## Vision`, stress-test edge cases (e.g., batch mode, bundled extras, default-on behavior) with steelmanned pros/cons for `In` / `Off` / `Conditional` verdicts, fold the reasoning into declarative accept/resist criteria, and stamp the approval date.
- **Functionally green PR crossing a boundary:** CI marks a PR "low risk" while it quietly weakens a required deploy check or enables an autonomous default without opt-in; resist it by citing the exact committed charter clause rather than approving on green tests.
