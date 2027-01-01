---
name: design
description: Use for plain-words complaints, unresearched fixes, borrowed ideas/demos, external-product teardowns, or multi-option feature/system direction. Checks past plans, separates core user value propositions from ruled-out stacks/mechanics, searches outside prior art before proposing mechanisms, defines rival shapes and boundary collapse, compares mechanism-distinct options against a pre-set bar, and hands off verifiable vertical slices.
---

# Design

Prevent **premature travel**: building before proving the direction fits, or proposing a fix from memory before checking how others solved the problem.

**Skip when:** a single lookup or clear small fix settles it, or a plan is already approved. For initial intake, method-framed asks, subjective craft, or task cards → [frame](../frame/SKILL.md); standing repo policy → [charter](../charter/SKILL.md); boundaries, schemas, or pre-milestone architecture reviews → [principal-architect](../principal-architect/SKILL.md).

## 1. Anchor to Past Plans & Problem Shape

- **Check earlier plans first:** search `docs/`, `ROUTE.md`, `design.md`, decision records, issues, closed PRs, and any approved project charter ([charter](../charter/SKILL.md)). Resume approved plans and honor committed refusals; record which past plans were searched.
- **Quote complaint verbatim & separate taste from mechanism:** re-derive facts/numbers from raw sources; check earlier fixes ran on the real path.
- **Borrowed ideas, outside demos and external-product teardowns:**
  1. **Product first:** Name the core user value proposition and primary user jobs. Why do people adopt it? What comprehension, presentation or workflow pain does it remove? Decide whether a clean-room native equivalent belongs on our substrate; use [ui-craft](../ui-craft/SKILL.md) for human-facing work. Skip this pass only for purely internal infrastructure, storage or library comparisons with no distinct end-user proposition (e.g. locking protocols or sandbox filters).
  2. **Stack and mechanics second:** Reject incompatible runtimes, licenses, vendored code and ruled-out media or chrome separately from the user value. Extract only transferable mechanisms and defensive invariants.
- **Gate:** pathfind only when (a) no single lookup/run settles it and (b) >=2 rival readings imply different actions. If unsure which problem reading applies, confirm it with the user (or a blind second opinion seeing only the verbatim complaint and readings) **before** launching scouts.

## 2. Rival Shapes, High-Prior Ban, & Outside Prior Art

- **No speculative mechanism before prior art:** halt active unresearched build/patch runs; never propose or build a new replacement mechanism from memory before searching outside sources. (You may immediately reject a repeated symptom patch and remove a proven local defect while searching.)
- **2–3 domain-free rival shapes:** describe who suffers, what fails, and when—without product nouns. Shapes implying one artefact are one shape.
- **Ban the obvious incremental patch first** so >=1 shape attacks the root cause. For lossy presentation relays, include the [observability](../observability/SKILL.md) raw-stream ownership option.
- **Search outside prior art ([research](../research/SKILL.md) Mode A):** run dual-track prior art per sub-problem, keeping dead rows and split coverage logs.
- **One first principle:** spell kept mechanisms as concrete steps, ask "why?" to one first principle, and check: (1) removes manual watching? (2) falsifier? (3) serves the goal?

## 3. Pre-Set Bar, Bounds, & Mechanism-Distinct Options

1. **Bar and back-of-envelope bounds above option 1:** write criteria, sourced pass marks, mandatory gates, **kill signs**, good-enough rule, spend cap, and rough bounds (latency, memory, storage, cost, concurrency) *before* listing options. Bind pre-set mandatory gates strictly to **hard outcome invariants**, **explicit authorization, custody, safety, format, and spend boundaries** (including exact authorized path scopes), and **real physical/runtime bounds**—never arbitrary structural ratchets. Apply the [Artificial Ratchet Retirement Test](../principal-architect/references/boundaries-and-deletions.md#4-artificial-ratchet-retirement-test) to shape constraints and [performance & harness](../principal-architect/references/performance-and-harness.md) to suite ceilings.
2. **2–5 mechanism-distinct options + `status quo`:** options must differ in mechanism, not parameters. Enforce **one accountable owner per boundary** (no split authority) and **decouple contributor/artifact acceptance contracts from harness prompt loaders** (interoperability targets equivalent admissible artifacts, not identical prompt wrappers). For general adoption, run the day-one non-author adopter check in the [Closed-Set Test](../principal-architect/references/boundaries-and-deletions.md#2-minimal-wire-contracts--structural-capability-advertisement). For stateful lifecycles, open [explicit-states](../explicit-states/SKILL.md).
3. For any material change to human-facing workflows, observable surfaces, auth/session persistence, default URLs, or approval/automation loops, use [ui-craft](../ui-craft/SKILL.md) to compare [complete routes](../ui-craft/references/user-journey.md) before selecting an option.
4. **Earn every permanent dependency:** cite prior art by URL (or query/scope), check verified license, **rollback path**, and **re-entry trigger** if deferred. If all options fail the bar, loop back to Step 2.

## 4. Overturn Check, Slice Decomposition, & Handoff

- **Fast-track restores:** restores and cheap reversible fixes settled by listed tests ship immediately.
- **Cheapest overturn check:** price and run the cheapest real check that could flip the pick; stop once none can. Quantify live breakage (human min/item, observe-only false-fire rate).
- **Staged multi-session decision index:** never slice downstream work while a choice it depends on is open. For designs spanning sessions or blocked on upstream choices, keep one compact index: **Settled decisions** (plain titles with links, not bare IDs), **Open decisions** (show which choice depends on which), **Unresolved in-scope areas** (keep coarse until dependencies settle), and **Ruled out of scope** (state the closed boundary). Skip the index for single-session designs without open dependencies or designs already settled.
- **Small verifiable vertical slices:** decompose into independently verifiable end-to-end slices recording: `Decision` (and why it beat `status quo`), `Constraints` (evidence or `untested` + cheapest check), `Rejected alternatives` (with kill evidence), `First build slice`, live `Acceptance check`, and rollback path. When build diverges from design, reconcile promised vs. executed checks from real run artifacts before closeout.
- **User-facing removal or substitution:** apply the [Architect user-journey sign-off](../principal-architect/references/ruling-and-owner-handoff.md#5-plain-language-explanation-for-the-owner) before implementation.
- **Stop rule:** settle means on evidence; send only owner-reserved choices ([principles](../principles/SKILL.md)) with one pick and keep independent work moving. Never re-interview already-approved work.

When deep in one approach and gains flatten, open [route choice](../experiment/references/route-choice.md).

## Done when
- Past plans, verbatim complaint and active reading are recorded. Teardowns assess user value, jobs and native fit before separating rejected stacks from transferable mechanisms, skipping the first pass only for internal comparisons without a product proposition.
- Outside prior art ran before proposing any new replacement mechanism, and the first principle passes watcher/falsifier/goal checks.
- Mechanism-distinct options (including `status quo`) clear a pre-set bar with bounds, single-owner boundaries, and earned dependencies, ending in vertical slices with live acceptance checks and overturn results for settled work. Where required, the decision index shows what still blocks slicing.
