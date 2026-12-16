---
name: design
description: Design from plain-language complaints, speculative fixes, architecture alternatives or unresolved risks. Check past plans, competing problem shapes, prior art and what would overturn the choice.
---

# Design

Prevents **premature travel**: building before proving direction fits. Record each phase in scratch `pathfinder.md` (`scripts/check_pathfind.py`: `## Frame`, `## Shapes`, `## Fields`, `## First Principle`, `## Options`, `## Overturn`, `## Handoff`). Loop back when evidence breaks an assumption, keeping original bar.

## Phase 1: Frame & Past-Plan Check

1. **Past plans & standing charter:** run `python3 scripts/check_pathfind.py --past "<goal>"` + inspect `docs/`, `ROUTE.md`, `design.md`, and any existing approved project charter (`VISION.md`/`STRATEGY.md`/`AGENTS.md`); resume approved plans and honor committed refusals. Record `Past runs searched: ...`.
2. **Gate:** pathfind only if (a) no lookup/single run settles it and (b) >=2 rival readings imply different actions; else route via `principles`.
3. **No speculative fix before prior art:** halt active unresearched build/patch runs; never propose or build speculative new mechanisms (whether for patching, stalled work, or any other unresearched problem) from code, memory, or training data before Phase 2 searches outside fields/sources; state reading + planned outside prior-art search first. You may immediately reject a repeated symptom patch and propose removing a proven local defect (e.g., dropping a broken guard or narrowing a faulty check), while still searching outside prior art before proposing any new replacement architecture.
4. **Raw problem & goal:** quote complaint verbatim, re-derive facts/numbers, check earlier fixes run on real path, separate **taste** (spec) from **mechanism** (clue). On outside demos/tools, apply **structure-mapping**: drop Avoid-ruled-out UI/media in one line, keep the transferable mechanism.

Done when: `check_pathfind.py <workdir> --phase 1` passes with zero speculative fixes.

## Phase 2: Rival Shapes, High-Prior Ban (`move-37`), & Prior Art

1. **Rival domain-free shapes:** 2–3 shapes without product nouns (who suffers, what fails, when); shapes implying one artefact are one shape.
2. **High-prior ban (`move-37`):** ban the obvious incremental patch first so >=1 shape attacks the root. When state crosses lossy presentation relays (Markdown tables -> regex scraper -> HTML -> alerts), include **boundary-collapse / raw-stream ownership**: producers append canonical structured events (JSONL) directly and consumers derive views/alerts from that stream.
3. **Confirm shape before scouts:** when the user expresses doubt (*"idk"*, *"maybe"*) or the problem space is unconfirmed, state rival readings and **wait for user confirmation or a blind helper verdict** (verbatim complaint + shapes only) **before spawning any scout, research, or experiment** — never spawn a scout on an unconfirmed reading this turn. Split confirmed shape into sub-problems.
4. **Direct and orthogonal prior art (`research`):** run `research` Mode A (and [rrl-channels.md](../research/references/rrl-channels.md) for per-actor/maintainer job decomposition) per sub-problem into `## Fields` (`shape | family | field | concept | mechanism | condition | breaks here | source | verdict`, keep dead rows) + `Coverage boundary:`. For auditing an existing workflow/pipeline, see [handoff.md](references/handoff.md) pointers.
5. **First principle (`## First Principle`):** spell kept mechanisms as steps, ask "why?" to one first principle, record results as `Watcher:` (removes watching?), `Falsifier:`, and `Goal:` lines.

Done when: `check_pathfind.py <workdir> --phase 2` passes and first principle clears all three tests.

## Phase 3: Pre-Set Bar & Mechanism Options + Status Quo

1. **Bar first:** in `## Options`, put criteria, sourced pass marks, mandatory gates, **kill signs**, good-enough rule, and spend cap *above* option 1.
2. **2–5 mechanism-distinct options + `status quo`:** differ in mechanism, not parameters; rank rival routes and select machine-sensed guards via [handoff.md](references/handoff.md) pointers. Prefer **derived ledgers/views from raw records** over hand-edited docs; for runtime event logs, replay, and decision-first status views, open `observability`. For lifecycle/stateful designs, open `explicit-states`.
3. **Scout & prune:** cite prior art by URL (or query/scope); check single-source reach ([single-source-reach.md](../verify/references/single-source-reach.md)) and scope tightly (`verify`). Bound feasibility before freezing: multiply demand by cost per unit, compare against capacity and vary the weakest assumption. Admit a permanent dependency only for a demonstrated gap; name rollback and a measured trigger for re-entry after removal. If all die, loop to Phase 2.

Done when: `check_pathfind.py <workdir> --phase 3` passes and every option is go/dead.

## Phase 4: Overturn Check & Approval

1. **Fast-track restores:** restores and cheap reversible fixes settled by listed tests ship immediately; record `Fast-track: <tests>` and check with `--fast-track` (short path, like `--exit`).
2. **Overturn (`## Overturn`):** price and run the cheapest real check that could flip the pick; stop once none can. Quantify live breakage (human min/item, observe-only false-fire rate).
3. **Executable handoff:** inline `## Handoff` or sibling `design.md` (template: `references/handoff.md`) with `Decision:`, `Constraints:` (evidence or `untested`/`unknown`), `First build slice:`, and a live `Acceptance check:`. Split the issue into small, independently checkable slices with one accountable owner per boundary. Specify contributor inputs, artifact format and acceptance independently of how any harness loads prompts.
4. **Stop rule:** per `principles` Owner authority, approve with a note if decisions are yours; else send open owner decisions with one pick and continue independent work.

Done when: `check_pathfind.py <workdir> --phase 4` passes and design is approved or handed off.
