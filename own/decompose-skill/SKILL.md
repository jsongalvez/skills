---
name: decompose-skill
description: Breaks one or more skills into primitives (each one job with its own input, output and done-when check) so parts shared between skills are written once and missing parts show up as gaps. Use when you are about to edit a skill a second time for the same kind of miss, when two skills you load overlap, when a skill has grown past what one read holds, or when a skill fired and the step it was for was still missed.
---

# Decompose a skill into primitives

A **primitive** is the smallest step that still does a whole job for a named executor: something it can run on its own and something another party can check. There is no universal list of primitives; derive them from the skills in front of you, because the right cut depends on what those skills actually do.

Decomposition is analysis, not packaging. A primitive may stay inside its original document; one primitive does not mean one file, tool or agent. The deliverable is the decomposition report; leave the skills unchanged unless asked.

`pathfinder` routes a single skill miss or overlap here from its gate, and runs this at its step 3 when the problem lives in skills. If the gaps show the problem has rival readings, hand back to pathfinder.

## Steps

1. **Inventory obligations.** Read each skill whole and list every action, branch condition ("only when", "unless"), constraint, decision and required check, each with its source line. Keep an example, cue or reason when it decides how the job is done or accepted; mark the rest *support*.
   Done when: every operative sentence of every skill maps to an inventory line or is marked support, so the skill could be rebuilt from the list.

2. **Write each obligation as a contract.** Name the executor and scope first. Then per primitive: `job` (one verb phrase), `when` (the condition under which it runs), `input` (data, context, tools and authority it needs), `output` (an artefact, or an observable state change with its evidence), `done when` (a check someone else can run) and `fails when` (how it ends unsuccessfully, kept apart from success). Write "unknown" where the source leaves a criterion open.
   Done when: a fresh executor holding only the contract and its inputs could run it, and a check-only step has the verified state as its output.

3. **Stop splitting at a whole job.** Split further only when the cut exposes a separately runnable, separately checkable responsibility that pays back in reuse, replacement or diagnosis more than the extra handoff costs. Keep tightly coupled judgement in one piece.
   Done when: each split names what it exposes, and each unsplit primitive would lose its meaning if cut.

4. **Merge across skills by behaviour.** Matching job, input and output make two primitives candidates; they merge only when one can stand in for the other at every caller: same applicability, intended effect, success check, side effects and needed context. Label each pair *same*, *parameterised variant* (keep each caller's parameters), *specialisation* or *related only*. When unsure, keep them apart and write which cases each covers.
   Done when: every shared primitive is written once with its callers listed, and every non-merge gives its reason.

5. **Compose and find gaps per path.** For each skill, draw its primitives with the control flow the source states: sequence, choice, repetition, parallel join. At each primitive, check that every input is supplied by the user, the declared environment, or a primitive that runs earlier on that same path and whose output nothing later overwrites. Classify each failure: missing capability, unmet precondition, missing control, missing check, missing support, or conflicting effects, with the path that shows it.
   Done when: every input on every path is traced or reported as a gap with its witness path, and a missing primitive is described only by the output it would have to produce.

6. **Report and validate.** Report the shared-primitive table, each skill as its composed graph of primitive IDs, primitives used by one skill only, the gaps, and the open boundary and merge assumptions. State coverage (source lines mapped / total) and the tests that would confirm the decomposition: rebuild a skill from its primitives, run one primitive with a fresh executor, swap a merged primitive in at each caller, and compare whole-task results with the original skill.
   Done when: the report lists both what was preserved and what was left unchecked. Counts of primitives are description, never evidence of quality.

## Example

Two skills: `code-review` ("read the diff, list behaviour changes, check each against the tests, report risks") and `release-notes` ("read the commits since the last tag, list behaviour changes, write user-facing notes").

- Inventory: 9 obligations in `code-review`, 6 in `release-notes`.
- Candidate merge: "list behaviour changes". Input differs (a diff vs a commit range) but both reduce to a diff, so it is a *parameterised variant*: `list-changes(diff)`, with each caller supplying its own range.
- Not merged: "report risks" and "write user-facing notes" share the shape "summarise changes" but have different readers and success checks: *related only*.
- Gap: `release-notes` path "commits since last tag" assumes a tag exists; no primitive supplies one on a new repo. Gap class: unmet precondition, witness path: first release.
- Coverage: 15/15 operative lines mapped; untested: whether `list-changes` gives the same output when called from both.
