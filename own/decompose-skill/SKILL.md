---
name: decompose-skill
description: Break one or more skills into primitive skills - each one job with its own input, output and done-when check - so parts shared between skills are written once and a missing part shows up as a gap. Fires when you are about to edit a skill for the second time for the same kind of miss, when two skills you are loading overlap, when a skill grows past what one read holds, or when a skill fired and you still missed the step it was for.
---

# Decompose a skill into primitives

A primitive is the smallest step that still does a whole job for a named executor: something it can run on its own and something another party can check. No universal primitive list exists: derive them from the skills in front of you (tranche skill-primitives-2026-11-18, FND-2016..2072; skill-decompose-2026-11-18, FND-2073..2171).

Decomposition is analysis, not packaging. A primitive may stay inside its original document; one primitive does not mean one file, tool or agent (FND-2093, FND-2100). The deliverable is the decomposition; leave the skills unchanged.

## Steps

1. **Inventory obligations.** Read each skill whole and list every action, branch condition ("only when", "unless"), constraint, decision and required check, each with its source line. Keep an example, cue or rationale when it decides how the job is done or accepted; mark the rest *support*.
   Done when: every operative sentence of every skill maps to an inventory line or is marked support, so the skill could be rebuilt from the list (FND-2078..2081, 2118).

2. **Write each obligation as a contract.** Name the executor and scope first. Then per primitive: `job` (one verb phrase), `when` (the condition under which it runs), `input` (data, context, tools and authority it needs), `output` (an artifact, or an observable state change with its evidence), `done when` (a check someone else can run), and `fails when` (how it ends unsuccessfully, kept apart from success). Write "unknown" for a criterion the source leaves open.
   Done when: a fresh executor holding only the contract and its declared inputs could run it, and a check-only step has its verified state as output (FND-2077, 2090, 2104..2107).

3. **Stop splitting at a whole job.** Split a primitive further only when the cut exposes a separately runnable, separately checkable responsibility that pays back in reuse, replacement or diagnosis more than the extra handoff costs. Keep tightly coupled judgment in one piece.
   Done when: each split names what it exposes, and each unsplit primitive would lose its meaning if cut (FND-2073..2076, 2095..2097, 2160).

4. **Merge across skills by behaviour.** Matching job/input/output makes two primitives candidates; they merge only when one can stand in for the other at every caller: same applicability, intended effect, success check, side effects and needed context. Label each pair *same*, *parameterised variant* (keep the caller's parameters), *specialisation* or *related only*. When unsure, keep them apart and write the included and excluded cases.
   Done when: every shared primitive is written once with its callers listed, and every non-merge gives its reason (FND-2082, 2091, 2098, 2109, 2110).

5. **Compose and find gaps per path.** For each skill, draw its primitives with the control the source states: sequence, choice, repetition, parallel join. At each primitive, check that every input is supplied by the user, the declared environment, or a primitive that runs earlier *on that same path* and whose output nothing later overwrites. Classify each failure: missing capability, unmet precondition, missing control, missing check, missing support, or conflicting effects, with the path that shows it.
   Done when: every input on every path is traced or reported as a gap with its witness path, and a missing primitive is named only by the output it would have to produce (FND-2083..2088, 2092, 2105).

6. **Report and validate.** Report the shared primitive table, each skill as its composed graph of primitive ids, primitives used by one skill only, the gaps, and the open boundary and merge assumptions. State coverage (source lines mapped / total) and the tests that would confirm the decomposition: rebuild a skill from its primitives, run one primitive with a fresh executor, swap a merged primitive in at each caller, and compare whole-task results against the original skill.
   Done when: the report lists both what was preserved and what was left unchecked; counts of primitives or shares are presented as description only, never as the evidence of quality (FND-2101, 2111, 2112, 2117, 2164).
