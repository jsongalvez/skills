---
name: eliminate-the-class
description: Before fixing a concrete failure, find its class and the field that already eliminated it. Fires before you write any fix, from your own situation: a tool call errors or exits nonzero, a test or CI check fails, you find a wrong number or stale read in your own or a subagent's output, or you correct a run's output - whoever made the mistake (you, a subagent, a tool, a race).
---

A failure is one member of a **class**. Fixing the member is a **patch**: the class comes back in a new shape. The job here is to name the class, find who already eliminated it, and remove it **by construction** at the layer that owns the guarantee. Use this on the first failure, not the second.

The failure is concrete: you can say what ran and what it saw. If you cannot, or two readings of the problem lead to different actions, this is a [`pathfinder`](../pathfinder/SKILL.md) job instead.

## Steps

### 1. State the failure from evidence

<!-- kit:rules:begin id=state-failure -->
- **E-01** Write what happened as mechanism: which action ran, what it read or assumed, what was actually true at that moment. Cite the log line, file or output that shows it. Then separate **damage** (what wrong thing reached a user, a commit, a decision) from **cost** (calls, time, money spent before it was noticed), and name what limited the damage, if anything.
  > case: kit/cases/E-01.md
<!-- kit:rules:end -->

Done when: one paragraph a stranger could replay, with damage and cost apart.

### 2. Name the class

<!-- kit:rules:begin id=name-class -->
- **E-02** Find the **assumed guarantee**: the thing the failing step relied on that no layer promised. Then name the **owning layer**: the component that controls that guarantee (scheduler, tool runner, build graph, schema, parser, API contract), which is rarely the actor that failed. Name the class in the term the field that owns it uses ("read-after-write hazard", "lost update", "TOCTOU", "schema drift", "unit mismatch"); a field's term recruits its solutions.
  > case: kit/cases/E-02.md
<!-- kit:rules:end -->

Done when: one line each: assumed guarantee, owning layer, class name.

### 3. Find who solved it

<!-- kit:rules:begin id=who-solved -->
- **E-03** Search outside: at least two fields that met the same class and how they eliminated it (hardware, build systems, databases, aviation, medicine, manufacturing, compilers, distributed systems), plus the closest field to yours (for agent work: agent harnesses and their issue trackers). Use a web search and cite URLs; label anything from your own knowledge as such. Look for the shared move across fields, usually a **dependency declared and enforced by the owning layer** rather than discipline asked of the actor.
  > case: kit/cases/E-03.md
<!-- kit:rules:end -->

Done when: each field has its mechanism in one line and a source, and the shared move is named.

### 4. Check the owning layer already has the switch

<!-- kit:rules:begin id=owning-switch -->
- **E-04** Read the owning layer's docs and code (or run its `--help`) for an existing setting, type, hook or mode that enforces the guarantee. A switch that exists beats anything you build. Record exactly where you saw it (file:line, doc section, version).
  > case: kit/cases/E-04.md
<!-- kit:rules:end -->

Done when: switch found with location, or absence stated with what was searched.

### 5. Pick the fix on the ladder

<!-- kit:rules:begin id=ladder -->
- **E-05** Take the highest rung that holds:
  1. **Eliminate**: the owning layer enforces the guarantee, so the failure cannot be expressed (a sequential mode, a type, a declared dependency, a generated file, a constraint).
  2. **Narrow**: make the class impossible on the common path and loud on the rest (a check that blocks, never one that warns).
  3. **Patch**: fix this case only, labelled a stopgap in the record, with the rung-1 or rung-2 fix queued by name.

  An instruction to the actor ("remember to…", "be careful to…", a line in a prompt or a checklist) is a rung-3 patch, however it is worded. A fallback path that hides the failure is a defect, not a rung.

  Say what the fix keeps: the eliminate move should cost only the cases that were actually exposed (serialise only batches with a write; reads stay parallel).
  > case: kit/cases/E-05.md
<!-- kit:rules:end -->

Done when: a rung is chosen and the cost of the fix is stated.

### 6. Prove it, or mark it unproven

<!-- kit:rules:begin id=prove -->
- **E-06** Write the smallest test that shows the class gone: reproduce the original failure, apply the fix, run it again, and also run one case of another member of the class. Until that test has passed, every claim in the fix is marked "not verified" with the open question named (for example: can a plugin change a built-in's mode, or must it replace it?). Run it when it is free; ask first when it costs money or touches shared state.
  > case: kit/cases/E-06.md
<!-- kit:rules:end -->

Done when: the test passed, or its exact steps and owner are written down.

## Reply

<!-- kit:rules:begin id=reply -->
- **E-07** Answer in this order, in plain words: the underlying problem (step 1–2), whether the class can be eliminated and how (step 5), who solved it and where (step 3, with sources), what the layer already offers (step 4), what is verified and what is not (step 6). If the question could also mean a wider pattern, name that reading in one line and where it is already being handled. Record the class, the rung and the test where the project keeps failure records.
  > case: kit/cases/E-07.md
<!-- kit:rules:end -->

## Example

The agent wrote a file and checked it in the same batch of tool calls; the check read an empty file. Assumed guarantee: calls in one batch run in order. Owning layer: the harness's tool runner, which runs them in parallel by default. Class: read-after-write hazard. Solved by CPU pipelines (hazard detection stalls the reader), build systems (a step waits for its declared inputs), databases (read-your-writes), and agent harnesses (classify tools as read or write; batches with a write run in order). Switch: the harness's per-tool sequential mode. Fix, rung 1: mark write, edit and shell tools sequential; read-only batches stay parallel. Test: write and read one file in a single batch; the read sees the new content.
