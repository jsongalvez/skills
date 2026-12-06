---
name: formulate
description: Use by default before executing any substantive, multi-step, ambiguous, or design-bearing request (build, research, audit, plan), even unprompted, and when the user asks to reframe, sharpen, or deepen a vague, naive-vocabulary, or shallow description, task, or prompt (or asks for the expert words for what they are building), or when in-progress work came back shallow; skip concrete 1-liners, lookups, and already-approved continuations. Inspects raw artifacts first, disambiguates rival problem classes by discriminating signs, transfers leverage-ranked verified expert vocabulary and neighboring-field terms, applies the four practitioner deepening lenses, partitions experiment-settleable choices from preference choices, pairs multi-step plans with a `coordinate` worker split (`worker-dispatch plan` / `preflight`) and isolated scouting, reaffirms the plan, and stops for the go-ahead before editing or spending.
---

# Formulate

**Gate — run by default before execution** on any substantive, multi-step, ambiguous, or design-bearing request, whether or not the user names this skill: stay read-only (inspect, disambiguate, deepen, partition; on multi-step or multi-file work, **open `coordinate`** to build the physical wave split, scouting isolation, and live `worker-dispatch plan` / `preflight` headroom check), reaffirm scope, risks, and open decisions, then **stop for the go-ahead before editing files or starting mutating, delegated, or paid jobs**. On harnesses with the intake-gate hook installed, the hold is also enforced at the tool layer.

**Skip when:**
- The request is a concrete, unambiguous edit, bug fix, or lookup where the problem class and target are already settled (`minimum-work`).
- The user already approved the plan and this turn continues it (e.g. "go ahead with recommendation 1 and set the timeout to 30s"): act directly; do not re-run intake or ask again.
- You need a full multi-option architecture design from scratch (`pathfinder`), a standing project accept-resist policy (`charter`), or to operationalize an emergent subjective quality into constituent craft mechanisms (`operationalize`).

Naive wording traps both operator and agent in shallow defaults: you miss the canonical literature, solve the wrong mimic problem, and ask humans choices a cheap prototype could settle. Elevate the task before executing it through **Differential Naming × Vocabulary Transfer × Empirical-Preference Partitioning**: disambiguate look-alike problems by observable signs (clinical *illness scripts*), translate colloquial descriptions into verified domain vocabulary (library science *reference interview*), deepen from rawest source material, and separate testable means from value preferences (Simon *fact-value dichotomy*).

## Steps

1. **Start from raw artifacts and disambiguate rival problem classes.**
   - Inspect the operator's raw files, code, logs, or verbatim description directly—never a secondhand summary.
   - Keep the lead context lean during intake: offload broad multi-file repo or web scouting to a read-only helper returning compact findings (`coordinate`) instead of dumping raw scans into the main window.
   - If the description could name more than one problem, list the two or three rival problem classes it could be before diving in: for each, give the **one canonical term** that names it and the **discriminating observable sign** that tells it apart from the others. Pick the likeliest class and state why.
   Done when: raw sources are inspected (with broad scouting insulated) and any polysemy is split into named rival classes with discriminating signs and a stated pick.

2. **Transfer leverage-ranked expert vocabulary and neighboring-field terms.**
   - When the user needs the expert words for what they are building (or a fuzzy build brief lacks canonical framing), give 8 to 12 expert terms ranked by how much each would change what gets built. For each term state:
     - the term and its meaning in one plain sentence;
     - the exact part of their description or code it names;
     - one real project, paper, or standard using it that way with a link—**open and confirm every link uses the term that way; cut any citation you cannot confirm** (if web access is unavailable, mark unverified links honestly instead of fabricating URLs);
     - what the term lets the operator ask an agent for.
   - Pull 2 or 3 neighboring fields solving the same shape under other names (`field-map` for broad multi-family search): state what carries over, where the analogy breaks, and which terms come back.
   - Name concrete **omitted concerns** ("unknown unknowns") the operator did not mention but must account for.
   - If the brief targets an emergent subjective feeling (*"feels good"*, *"reader enjoyment"*, *"clean/snappy"*), open `operationalize` to break it into constituent craft mechanisms and response shapes.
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

5. **Bind the physical execution split (via `coordinate`) and deliver the plan (respecting mode).**
   - **Mandatory on multi-step or multi-file plans:** before stopping for go-ahead, **open `coordinate`** and include a concrete multi-wave worker split: Wave 0 read-only scouting helpers returning compact summaries for broad repo/web scans (never having the lead read dozens of files or web sources in main context), parallel implementation waves with roles and disjoint `--own` file ownership, downstream review, and live host/quota admission check via `worker-dispatch plan` / `preflight` (report live numbers or flag `worker-dispatch plan` / `preflight` as an unverified pre-approval blocker). On 1–2 file tasks, state `solo` in one line.
   - **Prompt or description mode (user asked to reframe or sharpen before acting):** output the rewritten description or prompt incorporating the upgraded terms, rawest starting materials, external proof check, empirical-vs-preference split, and physical execution split—and **stop without executing the underlying build or review**.
   - **In-progress shallow-work mode (feedback on work already done):** rewrite the task brief with Steps 1–4; if the deepened brief widens scope, cost, or goals (`orient`), show it and wait—otherwise redo the work from the rawest material using the named methods and verify with the external check.
   - **Default intake mode (unprompted substantive ask):** reply with the likeliest problem class, the deepened logical plan + `coordinate` physical worker split, the means you will settle by experiment, and the preference calls left for the user; then stop and wait for the go-ahead before executing.
   Done when: the upgraded description or brief is delivered cleanly in the matching mode with its verified `coordinate` worker split (or `solo` tag) and zero padding.

## Examples

- **Vague offline-sync description:** Disambiguate *file synchronization with three-way merge* vs *conflict-free replicated data types* vs *operational transformation* by observable edit granularity and offline duration; give 8–12 ranked verified terms (e.g. *causal history*, *tombstone*, *vector clock*, *atomic rename*), borrow from distributed databases and version control with break points, flag omitted concerns (clock skew, rename-delete conflicts, partial writes), and rewrite the description.
- **Shallow review prompt ("make checkout faster and more reliable"):** Answer the four deepening lenses (production traces and flamegraphs instead of code summaries, p99 tail-latency and failure-injection methods, load-test or replay verification), split benchmarkable tuning choices from product SLA preferences, and output the sharpened prompt without running the review.
