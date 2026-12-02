---
name: decompose
description: Use when a process, pipeline, brief, plan, skill or rule set has parts that overlap, has outgrown one read, needs a second fix for the same kind of miss, ran and its step was still missed, or embeds a distinct capability inside a host where it gets compressed or shared across callers. Breaks it into primitives (one job, input, output and done-when check each) and places each as an inline clause or a standalone unit with caller context pointers.
---

# Decompose into primitives

The subject is any set of instructions something executes: a process, a pipeline, a brief, an experiment plan, a skill or a rule set (one or several). A **primitive** is the smallest step in it that still does a whole job for a named executor: something it can run on its own and something another party can check. There is no universal list of primitives; derive them from the subject in front of you, because the right cut depends on what it actually does.

Decomposition is analysis, not automatic file-splitting: a narrow micro-clause may stay inline at its single owner, while a distinct multi-step primitive that embedding would compress, split across hosts or couple to unrelated callers belongs in its own standalone callable unit reached by context pointers. The deliverable is the decomposition report; leave the subject unchanged unless asked (to execute a whole-corpus extraction, pointer-rewiring, and replay-verified reorganization from the report, open `compact`).

If the gaps show the problem has rival readings, hand back to pathfinder.

## Steps

1. **Inventory obligations.** Read each source whole (documents, manifests, the code paths that enforce them) and list every action, branch condition ("only when", "unless"), constraint, decision and required check, each with its source line. Keep an example, cue or reason when it decides how the job is done or accepted; mark the rest *support*.
   Done when: every operative sentence maps to an inventory line or is marked support, so the subject could be rebuilt from the list.

2. **Write each obligation as a contract.** Name the executor (person, agent, model, script, service) and scope first. Then per primitive: `job` (one verb phrase), `when` (the condition under which it runs), `input` (data, context, tools and authority it needs), `output` (an artefact, or an observable state change with its evidence), `done when` (a check someone else can run) and `fails when` (how it ends unsuccessfully, kept apart from success). A check primitive (judge, test, gate, filter, review) also names the error class it must catch and the evidence that it catches it; with no such evidence, write "unverified". Write "unknown" where the source leaves a criterion open.
   Done when: a fresh executor holding only the contract and its inputs could run it, and a check-only step has the verified state as its output.

3. **Stop splitting at a whole job.** Split further only when the cut exposes a separately runnable, separately checkable responsibility that pays back in reuse, replacement or diagnosis more than the extra handoff costs. Keep tightly coupled judgement in one piece.
   Done when: each split names what it exposes, and each unsplit primitive would lose its meaning if cut.

4. **Merge by behaviour, per caller.** Matching job, input and output make two primitives candidates; they merge only when one can stand in for the other at every caller: same applicability, intended effect, success check, side effects and needed context. A rule applied at many call sites (one filter, one prompt line, one gate) is the same test in reverse: list each caller and what it needs, and mark the callers the shared version does not fit. Label each pair *same*, *parameterised variant* (keep each caller's parameters), *specialisation* or *related only*. When unsure, keep them apart and write which cases each covers.
   Done when: every shared primitive is written once with its callers listed, every non-merge gives its reason, and every caller a shared rule does not fit is named.

5. **Place each primitive: inline clause vs. standalone unit + context pointers.** Decide where each primitive belongs so packaging neither fragments tiny rules nor gimps whole disciplines (Parnas independent change axes; DITA standalone topics vs. fragment references):
   - **Standalone callable unit + 1-line caller context pointers** (e.g., an on-demand skill or standalone module with zero always-on bloat): required whenever **any** holds — (a) embedding inside a host's scope or length budget compresses it into a truncated appendix missing its own steps, failure modes or `Done when` check; (b) two or more callers or phases need it, so leaving it in Host A forces Caller B to load Host A's unrelated workflow or shatters fragments across multiple hosts; or (c) it has an independent trigger and must be directly invocable without running the host. Write the exact 1-line context pointer (trigger condition -> standalone target) for **every** caller back to that single home (`single-source`).
   - **Inline clause at its single owner (pointed to by callers):** keep inline only when the primitive is a narrow micro-clause or binary gate (a few sentences, no independent multi-step workflow) that loses nothing by living inside its owner's procedure; do not split tiny single-clause rules into standalone files.
   Done when: every primitive is classified *standalone unit* (with an explicit 1-line trigger->target pointer written for every caller) or *inline clause* (with its single owner named), and no distinct multi-step discipline is left truncated inside an unrelated host.

6. **Compose and find gaps per path.** For each path through the subject, draw its primitives with the control flow the source states: sequence, choice, repetition, parallel join. At each primitive, check that every input is supplied by the user, the declared environment, or a primitive that runs earlier on that same path and whose output nothing later overwrites. Check that each property the path claims at its end (accepted, better, safe, done) is produced by some primitive's verified output on that path. Classify each failure: missing capability, unmet precondition, missing control, missing check, unverified check, missing support, truncated/embedded primitive, or conflicting effects, with the path that shows it.
   When paths branch on scattered flags, collapsed statuses or implicit lifecycle phases, run `explicit-states` to make the states and transitions closed.
   Done when: every input and every end claim on every path is traced or reported as a gap with its witness path, and a missing primitive is described only by the output it would have to produce.

7. **Report and validate.** Report the shared-primitive table, each primitive's placement (standalone unit + caller context pointers vs. inline clause), each path as its composed graph of primitive IDs, primitives used by one path only, the gaps, and the open boundary and merge assumptions. State coverage (source lines mapped / total) and the tests that would confirm the decomposition: rebuild the subject from its primitives, run one primitive with a fresh executor, swap a merged primitive in at each caller, and compare whole-task results with the original.
   Done when: the report lists both what was preserved and what was left unchecked. Counts of primitives are description, never evidence of quality.

## Example

Subject: the 13 own skills plus the machine AGENTS.md, decomposed on 2026-11-21.

- Inventory: 382/382 operative lines mapped; example blocks and "signs it is not working" lists marked support.
- Shared primitive P-ask (which questions are the owner's; its owner is `principles`, "Asking him anything"): 9 callers, labelled *parameterised variant*.
- Gap G3, conflicting effects: two callers (environment-inventory, eliminate-the-class) told the agent to ask about shared state, which the one ask list in principles and the grants ledger rule out. Witness path: an agent adding an inventory directory in a shared repo asks the owner a question he said not to be asked.
- Gap G4, conflicting control: a second fix for the same miss had three routes (principles, climb, retrospective strike 2).
- Outcome: one owner per shared topic, listed in `own/principles/references/owners.tsv` and enforced at commit by `tools/owners/owners.py`. Untested by that report: whether a rebuild from the primitives acts like the original skills.
