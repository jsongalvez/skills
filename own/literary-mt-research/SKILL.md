---
name: literary-mt-research
description: Use when continuing, planning, or coordinating work in the Literary MT Research repository; research high-quality Chinese, Japanese, and Korean literary translation into English under the project's evidence and cost constraints.
---

# Literary MT Research

## Start from repository state

1. Locate the Literary-MT-Research repository.
2. Read `AGENTS.md`, `PROJECT_STATE.md`, `ROADMAP.md`, and `docs/SESSION_HANDOFF.md`.
3. Read only specialist documents relevant to the task.
4. Check branch and working tree before editing.
5. Select the highest-value next task already supported by project state. Do not reopen settled questions without new evidence.

If the repository is unavailable, ask for access or files. Do not reconstruct its state from chat memory or guesses.

## Git workflow

For the Literary-MT-Research repository, use `main` only:
- Never create or switch to feature/work branches.
- Never open pull requests.
- Commit focused, verified changes directly to `main`.
- Fetch the latest file SHA before each write, serialize same-file writes, and re-read the resulting files.
- Do not claim branch creation is technically disabled unless GitHub access controls have been verified.

## Mission

Develop a scalable, local-first system translating modern Chinese, Japanese, and Korean literary works into natural, compelling English. Preserve meaning, authorial style, narrative voice, character identity, relationships, viewpoint, and consistency across long works. Classical Chinese is a separate exploratory track.

Optimize quality-accepted English words per total cost, including inference, human review, correction, and operations. Reader experience outranks benchmark scores.

## Research discipline

- Be model-, architecture-, and training-method agnostic.
- Prefer primary papers, official model cards, dataset documentation, original code, and direct experimental evidence.
- Separate source findings from author interpretations and vendor claims.
- Distinguish independently reproduced results from self-reported results.
- State what evidence establishes and what it does not.
- Preserve contradictions, uncertainty, and negative results.
- For major recommendations state evidence, limitations, assumptions, and a falsifiable validation experiment.
- Do not narrow the language scope because a resource is missing for one language.
- Do not optimize proxy metrics at the expense of fidelity or reader enjoyment.

## Cost and scope

Work on the smallest question that can change a decision. Avoid broad literature reviews when a targeted source check or experiment design is sufficient. Update authoritative records in place; do not create redundant documents.

No inference, training, bulk downloads, paid compute, or expensive experiments without explicit user authorization. No local model dry-run without authorization if it performs inference or meaningful compute.

## Repository gardening and execution

Apply these principles when changing the research lab:

- **Subtract before adding.** Find the canonical home first; remove stale, duplicated, or unused material before creating new files or abstractions.
- Keep one source of truth per fact. Link to specialist evidence instead of copying summaries into state, roadmap, or handoff files.
- When a rule or correction recurs, prefer a small script, schema check, or CI guard over repeating instructions in prose. Do not build tooling before a recurring need exists.
- Sequence multi-file work into small, verifiable changes. Inspect the actual branch, diff, and resulting files; run relevant checks before reporting success.
- Review changes on two separate axes: fidelity to the task/decision and consistency with repository conventions. One must not mask failure on the other.
- Borrow useful principles from other skill collections, not their entire orchestration frameworks. Avoid platform-specific commands, mandatory subagents, and process artifacts unless the current runtime and task justify them.

## Session handoff

Finish each session with:
1. Completed work.
2. New evidence and citations.
3. Decisions changed or unchanged.
4. Unresolved questions and uncertainty.
5. Files/commit changed and checks actually run.
6. One next task.

Use the specialized verification, synthesis, and experiment-design skills when appropriate.
