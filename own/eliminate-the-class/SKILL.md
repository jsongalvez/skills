---
name: eliminate-the-class
description: Use the moment something fails, before you write its fix or test (a tool call, test or CI check fails, or you find a wrong number or stale read in your own or a helper's output, whoever made it). Names the failure's class and the field that already eliminated it, then removes the class at the layer that owns the guarantee instead of patching the case.
---

# Eliminate the class

A failure is one member of a **class**. Fixing the member is a **patch**: the class comes back in a new form. The job here is to name the class, find who already eliminated it, and remove it **by construction** at the layer that owns the guarantee. Use this on the first failure, not the second.

The failure must be concrete: you can say what ran and what it saw. If the cause is unknown, intermittent or elusive, run `locate` first; if two readings of the problem lead to different actions, hand it back to the `pathfinder` skill.

## Steps

### 1. State the failure from evidence

Write what happened as mechanism: which action ran, what it read or assumed, what was actually true at that moment. Cite the log line, file or output that shows it. Separate **damage** (what wrong thing reached a user, a commit, a decision) from **cost** (calls, time, money spent before it was noticed), and name what limited the damage, if anything.

Done when: one paragraph a stranger could replay, with damage and cost apart.

### 2. Name the class

Find the **assumed guarantee**: what the failing step relied on that no layer promised. Group recurring symptoms and workarounds (false flags, retries, raised limits/allowances, case patches, pinning tests) into **one failure class** and immediately **stop or cancel any active run applying another patch or limit raise**. When multiple fixes sharing one assumption have failed the same gate (`principles`), write that shared premise down and run a crucial observation that would come out differently if it were false before attempting another fix — and if the repeated patches target a process, plan, skill or rule set, open `decompose` before writing another line. Then name the **owning layer**: the component that controls that guarantee (scheduler, tool runner, build graph, schema, parser, API contract), which is rarely the actor that failed. Name the class in the term of the field that owns it ("read-after-write hazard", "lost update", "TOCTOU", "schema drift", "unit mismatch"): a field's term leads to that field's solutions.

Done when: one line each for the assumed guarantee, the owning layer and the class name.

### 3. Find who solved it

Search outside: at least two fields that met the same class and how they eliminated it (hardware, build systems, databases, aviation, medicine, manufacturing, compilers, distributed systems), plus the field closest to yours (for agent work: agent harnesses and their issue trackers). Cite URLs; label anything from your own knowledge as such. Look for the move the fields share, usually a **dependency declared and enforced by the owning layer** rather than care asked of the actor. For unfamiliar domains or multi-job searches, run `field-map`.

Done when: each field has its mechanism in one line with a source, and the shared move is named.

### 4. Check whether the owning layer already has the switch

Read the owning layer's docs and code (or its `--help`) for an existing setting, type, hook or mode that enforces the guarantee. A switch that exists beats anything you build. Record exactly where you saw it (file and line, doc section, version).

Done when: the switch is found with its location, or its absence is stated with what was searched.

### 5. Pick the fix on the ladder

Which layer can hold a guarantee (derive > block > warn > text, and only where a machine senses the error) is the `strongest-layer` skill; here it maps onto three rungs. Take the highest that holds:

1. **Eliminate**: the owning layer enforces the guarantee, so the failure cannot be expressed (a sequential mode, a type, a declared dependency, a generated file, a constraint).
   For collapsed statuses, representable invalid combinations or illegal lifecycle transitions, use `explicit-states`.
2. **Narrow**: make the class impossible on the common path and loud on the rest (a check that blocks, not one that warns).
3. **Patch**: fix this case only, labelled as a stopgap, with the rung 1 or 2 fix recorded as a follow-up.

An instruction to the actor is a rung-3 patch however it is worded, because it depends on the actor that already failed. Any silent fallback hiding a missing dependency or failure is not a rung (`strongest-layer`: delete the fallback path and its excuse comment, and require the dependency now instead of patching, gating, or deferring it). Even when the user also asks to `pathfinder` the wider redesign, do not leave a patch/limit-raise run running or defer diagnosis: state the unified failure class now, halt active patching, and propose removing the class at its source (drop silent fallbacks and require the missing dependency, or narrow what an unfixable check may decide) before pathfinding the full design.

**Excuse text** is part of the failure: a comment, note or doc line that licenses the shortcut (a fallback, "temporary", "hack", "until X", "for robustness"). Fix the source, delete the excuse, and add a check that fails while the shortcut is still in use. Keep a dated owner decision or permission; correct it only from a newer dated source.

When scoping a repair, cleanup, or recheck, apply `minimum-work` (deleting bad code creates no obligation to add replacement code; recheck only claims the edit affects).

A test or check kept in the suite earns its place only when the failure costs resources (money, quota, paid compute, CI minutes) or record integrity (identity, order, append-only, complete scores) and no structure can make it impossible; it names what it protects. Otherwise prefer structure. For quality (prose, fluency, how a page reads), use an independent judge or reader, not a test.

**Guard against defect-driven over-correction (voice stripping / exaggerated safety):** whenever a fix adds a negative rule, filter, or ban to drive errors to zero, structurally pair it with an adjacent positive trait or contrast case that must survive (`XSTest` pattern) and verify before-vs-after on the exact changed items (Bypass A/B) — never declare victory from a defect count hitting zero alone.

Done when: a rung is chosen and its cost is stated as `strongest-layer`'s "State the cost" item asks (here: serialise only batches with a write).

### 6. Prove it, or mark it unproven

Write the smallest test that shows the class gone: reproduce the original failure, apply the fix, run it again, and also run one other member of the class. Until that test passes, mark every claim about the fix "not verified" and name the open question. Run the test when it is free; whether to ask first is the `principles` line "Asking him anything".

Done when: the test passed, or its exact steps and who will run it are written down.

## Reply

In plain words, in this order: the underlying problem (steps 1–2), whether the class can be eliminated and how (step 5), who solved it and where (step 3, with sources), what the layer already offers (step 4), what is verified and what is not (step 6). If the failure could also belong to a wider pattern, name that reading in one line. Record the class, the rung and the test wherever the project keeps failure notes.

Apply `plain-report` so internal machinery and unexplained IDs stay out of the reader's reply.

## Example

The agent wrote a file and checked it in the same batch of tool calls; the check read an empty file. Assumed guarantee: calls in one batch run in order. Owning layer: the harness's tool runner, which runs a batch in parallel. Class: read-after-write hazard. Solved by CPU pipelines (hazard detection stalls the reader), build systems (a step waits for its declared inputs), databases (read-your-writes consistency) and agent harnesses (tools marked read or write; batches with a write run in order). Switch: in pi, a tool registered with `executionMode: "sequential"` does not run concurrently with other calls (pi's `docs/extensions.md`). Fix, rung 1: mark write, edit and shell tools sequential; read-only batches stay parallel. Test: write and read one file in a single batch; the read sees the new content; then the same with an edit followed by a read.
