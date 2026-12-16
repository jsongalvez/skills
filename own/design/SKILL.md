---
name: design
description: Use for plain-words complaints, unresearched fixes, multi-option architecture, or unaddressed risks. Runs 4-phase pathfind (past plans, rival shapes + move-37 + prior art, pre-set bar + bounds, overturn + slice handoff) checked by scripts/check_pathfind.py.
---

# Design

Prevents **premature travel**: building before proving direction fits. Record each phase in scratch `pathfinder.md` (`scripts/check_pathfind.py`: `## Frame`, `## Shapes`, `## Fields`, `## First Principle`, `## Options`, `## Overturn`, `## Handoff`). Loop back when evidence breaks an assumption, keeping original bar.

## Phase 1: Frame & Past-Plan Check

1. **Past plans & standing charter:** run `python3 scripts/check_pathfind.py --past "<goal>"` + inspect `docs/`, `ROUTE.md`, `design.md`, and any approved project charter (`VISION.md`/`STRATEGY.md`/`AGENTS.md`); resume approved plans and honor committed refusals. Record `Past runs searched: ...`.
2. **Gate:** pathfind only if (a) no lookup/single run settles it and (b) >=2 rival readings imply different actions; else route via `principles`.
3. **No speculative fix before prior art:** halt active unresearched build/patch runs; never propose or build speculative new mechanisms from code, memory, or training data before Phase 2 searches outside fields/sources; state reading + planned prior-art search first. You may immediately reject a repeated symptom patch and propose removing a proven local defect while still searching prior art before proposing any replacement architecture.
4. **Raw problem & goal:** quote complaint verbatim, re-derive facts/numbers, check earlier fixes run on real path, separate **taste** (spec) from **mechanism** (clue). On outside demos/tools, apply **structure-mapping**: drop Avoid-ruled-out UI/media in one line, keep the transferable mechanism.

Done when: `check_pathfind.py <workdir> --phase 1` passes with zero speculative fixes.

## Phase 2: Rival Shapes, High-Prior Ban (`move-37`), & Prior Art

1. **Rival domain-free shapes:** 2–3 shapes without product nouns (who suffers, what fails, when); shapes implying one artefact are one shape.
2. **High-prior ban (`move-37`):** ban the obvious incremental patch first so >=1 shape attacks the root. When state crosses lossy presentation relays (Markdown tables -> regex scraper -> HTML -> alerts), include **boundary-collapse / raw-stream ownership**: producers append canonical structured events (JSONL) directly and consumers derive views/alerts from that stream.
3. **Confirm shape before scouts:** when the user expresses doubt (*"idk"*, *"maybe"*) or the problem space is unconfirmed, state rival readings and **wait for user confirmation or a blind helper verdict** (verbatim complaint + shapes only) **before spawning any scout, research, or experiment**. Split confirmed shape into sub-problems.
4. **Dual-track prior art (`research`):** run `research` Mode A (and [rrl-channels.md](../research/references/rrl-channels.md) for per-actor/maintainer job decomposition) per sub-problem into `## Fields` (`shape | family | field | concept | mechanism | condition | breaks here | source | verdict`, keep dead rows) + `Coverage boundary:`. For auditing an existing workflow/pipeline, see [handoff.md](references/handoff.md) pointers.
5. **First principle (`## First Principle`):** spell kept mechanisms as steps, ask "why?" to one first principle, record `Watcher:` (removes watching?), `Falsifier:`, and `Goal:` lines.

Done when: `check_pathfind.py <workdir> --phase 2` passes and first principle clears all three tests.

## Phase 3: Pre-Set Bar, Bounds, & Mechanism Options + Status Quo

1. **Bar & back-of-envelope bounds first:** in `## Options`, put criteria, sourced pass marks, mandatory gates, **kill signs**, good-enough rule, spend cap, and **back-of-envelope bounds** (latency, memory, storage, cost, concurrency limits) *above* option 1 before freezing any architecture.
2. **2–5 mechanism-distinct options + `status quo`:** differ in mechanism, not parameters; enforce **one accountable owner per boundary** (no dual authority or split ownership) and **decouple contributor/artifact acceptance contracts from harness prompt loaders** (interoperability targets equivalent admissible artifacts, not identical prompts or wrapper trees). Rank rival routes and select machine-sensed guards via [handoff.md](references/handoff.md). Prefer **derived ledgers/views from raw records** (`observability`); for stateful lifecycles, open `explicit-states`.
3. **Earn every permanent dependency & prune:** cite prior art by URL (or query/scope); check single-source reach ([single-source-reach.md](../verify/references/single-source-reach.md)) and scope tightly (`verify`). Every new permanent dependency must earn its place over `status quo` with a verified license, **rollback path**, and **re-entry trigger** if deferred. If all options die, loop to Phase 2.

Done when: `check_pathfind.py <workdir> --phase 3` passes, bounds and single-owner boundaries are explicit, and every option is go/dead.

## Phase 4: Overturn Check, Slice Decomposition, & Approval

1. **Fast-track restores:** restores and cheap reversible fixes settled by listed tests ship immediately; record `Fast-track: <tests>` and check with `--fast-track`.
2. **Overturn (`## Overturn`):** price and run the cheapest real check that could flip the pick; stop once none can. Quantify live breakage (human min/item, observe-only false-fire rate).
3. **Issue -> small verifiable slice handoff:** inline `## Handoff` or sibling `design.md` (`references/handoff.md`) decomposing the issue into **small, independently verifiable vertical slices** with `Decision:`, `Constraints:` (evidence or `untested`/`unknown`), `First build slice:`, and a live `Acceptance check:`.
4. **Stop rule:** per `principles` Owner authority, approve with a note if decisions are yours; else send open owner decisions with one pick and continue independent work.

Done when: `check_pathfind.py <workdir> --phase 4` passes and design is decomposed into verifiable slices and approved or handed off.
