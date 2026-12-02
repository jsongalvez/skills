---
name: formulate
description: Use when the user asks to reframe, sharpen, or deepen a vague, naive-vocabulary, or shallow build description, task, or prompt (or asks for the expert words for what they are building) before execution, when a goal or complaint names an emergent subjective quality ("feels good", "reader enjoyment", "clean/snappy"), or when in-progress work came back shallow. Disambiguates rival problem classes by discriminating signs, transfers leverage-ranked verified expert vocabulary, decomposes subjective feelings into constituent craft mechanisms by response shape, applies the four practitioner deepening lenses, partitions experiment-settleable choices from preference choices, and rewrites the description or prompt.
---

# Formulate

**Gate — skip when:**
- The request is a concrete, unambiguous edit, bug fix, or lookup where the problem class and target are already settled (`minimum-work`).
- You need a full multi-option architecture design from scratch (`pathfinder`) or a standing project accept-resist policy (`charter`).

Naive wording traps both operator and agent in shallow defaults: you miss the canonical literature, solve the wrong mimic problem, and ask humans choices a cheap prototype could settle. Elevate the task before executing it through **Differential Naming × Vocabulary Transfer × Empirical-Preference Partitioning**: disambiguate look-alike problems by observable signs (clinical *illness scripts*), translate colloquial descriptions into verified domain vocabulary (library science *reference interview*), deepen from rawest source material, and separate testable means from value preferences (Simon *fact-value dichotomy*).

## Steps

1. **Start from raw artifacts and disambiguate rival problem classes.**
   - Inspect the operator's raw files, code, logs, or verbatim description directly—never a secondhand summary.
   - If the description could name more than one problem, list the two or three rival problem classes it could be before diving in: for each, give the **one canonical term** that names it and the **discriminating observable sign** that tells it apart from the others. Pick the likeliest class and state why.
   Done when: raw sources are inspected and any polysemy is split into named rival classes with discriminating signs and a stated pick.

2. **Transfer leverage-ranked expert vocabulary and neighboring-field terms.**
   - When the user needs the expert words for what they are building (or a fuzzy build brief lacks canonical framing), give 8 to 12 expert terms ranked by how much each would change what gets built. For each term state:
     - the term and its meaning in one plain sentence;
     - the exact part of their description or code it names;
     - one real project, paper, or standard using it that way with a link—**open and confirm every link uses the term that way; cut any citation you cannot confirm** (if web access is unavailable, mark unverified links honestly instead of fabricating URLs);
     - what the term lets the operator ask an agent for.
   - Pull 2 or 3 neighboring fields solving the same shape under other names (`field-map` for broad multi-family search): state what carries over, where the analogy breaks, and which terms come back.
   - Name concrete **omitted concerns** ("unknown unknowns") the operator did not mention but must account for.
   - When the goal or complaint names an emergent subjective feeling (*"feels good"*, *"reader enjoyment"*, *"clean/snappy"*), also run `## Emergent subjective qualities` below.
   Done when: leverage-ranked terms carry verified citations and concrete asks, neighboring-field transfers state break points, and omitted concerns are named.

3. **Deepen through the four practitioner lenses.**
   - Before rewriting a shallow prompt or redoing shallow work ("deeper, not bigger"), answer four short questions explicitly:
     1. **Practitioner omission:** what would a top professional in this field do here that the current task does not ask for?
     2. **Rawest material:** what is the rawest primary material they would start from instead of digested summaries?
     3. **Specific methods and tools:** which concrete methods, instruments, or tools would they use (marking unsearched suggestions as `my inference`)?
     4. **External check:** what, other than you or the operator, would show the result is right (running system, held-out real data, independent verifier, or blind review)?
   Done when: all four lenses are answered concisely from raw context.

4. **Partition empirical choices from preference choices.**
   - Split every open sub-choice into two buckets before rewriting the prompt or executing:
     - **Experiment-settleable choices (means):** instruct the executing agent to prototype, measure, or benchmark the options on real data and recommend one based on observed evidence.
     - **Preference or product choices (values):** leave only irreducible taste, product, or authority calls that no experiment can settle for the operator to decide (deferring authority boundaries to `principles` "Asking him anything").
   Done when: testable means are assigned to prototyping with evidence-based recommendation and only non-experimental preference calls remain for the user.

5. **Rewrite the description or brief (and respect mode).**
   - **Prompt or description mode (user asked to reframe or sharpen before acting):** output the rewritten description or prompt incorporating the upgraded terms, rawest starting materials, external proof check, and empirical-vs-preference split—and **stop without executing the underlying build or review**.
   - **In-progress shallow-work mode (feedback on work already done):** rewrite the task brief with Steps 1–4; if the deepened brief widens scope, cost, or goals (`orient`), show it and wait—otherwise redo the work from the rawest material using the named methods and verify with the external check.
   Done when: the upgraded description or brief is delivered cleanly in the matching mode with zero padding.

## Emergent subjective qualities

When targeting a holistic feeling (*"feels good"*, *"reader enjoyment"*, *"clean/snappy"*):

- **Describe craft separately from liking:** Never prompt, tune, or score the holistic feeling directly. Mine proven practitioner canon for observable constituent mechanisms — including invisible prerequisites, friction subtractions, and hidden asymmetries.
- **Classify by response shape:** Separate *must-be hygiene floors* (defects/stutters/cliffs whose failure vetoes any gain; never averaged away) from *two-sided context target bands* (attributes like timing, density, or genre rhythm/vocabulary where both too little and too much hurt) and *perceptual amplifiers*.
- **Isolate and anchor:** Map cross-layer conflicts, test one mechanism at a time against hygiene vetoes, and calibrate periodically to sparse **blind holistic human anchors** (holistic impression before local diagnosis), leaving taste to Step 4.

## Examples

- **Vague offline-sync description:** Disambiguate *file synchronization with three-way merge* vs *conflict-free replicated data types* vs *operational transformation* by observable edit granularity and offline duration; give 8–12 ranked verified terms (e.g. *causal history*, *tombstone*, *vector clock*, *atomic rename*), borrow from distributed databases and version control with break points, flag omitted concerns (clock skew, rename-delete conflicts, partial writes), and rewrite the description.
- **Shallow review prompt ("make checkout faster and more reliable"):** Answer the four deepening lenses (production traces and flamegraphs instead of code summaries, p99 tail-latency and failure-injection methods, load-test or replay verification), split benchmarkable tuning choices from product SLA preferences, and output the sharpened prompt without running the review.
