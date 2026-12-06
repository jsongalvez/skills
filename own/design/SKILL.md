---
name: design
description: Use for plain-words complaints/wishes, fixes forming before outside prior art, multi-option architecture from scratch, or unaddressed risks needing a design. Runs a 4-phase pathfind (frame + past plans, rival shapes + move-37 + prior art, pre-set bar + mechanism options, overturn + approval) checked by `scripts/check_pathfind.py`.
---

# Design

Prevents **premature travel**: building before proving the direction fits the real problem. Record each phase in a scratch-dir `pathfinder.md` checked by `scripts/check_pathfind.py` (`## Frame`, `## Shapes`, `## Fields`, `## Options`, `## Overturn`). Loop back when evidence breaks an assumption, keeping the original bar and result.

## Phase 1: Frame & Past-Plan Check

1. **Search past plans:** run `python3 scripts/check_pathfind.py --past "<goal>"` and inspect `docs/`, `ROUTE.md`, and `design.md`; resume approved plans instead of redoing them. Record `Past runs searched: ...`.
2. **Gate:** pathfind only when (a) no lookup or single run settles it and (b) >=2 rival readings imply different actions; else act directly or route via `principles`.
3. **No fix before prior art:** propose **zero** fixes or likely directions until Phase 2 checks outside sources; state your reading and planned outside search.
4. **Raw problem & goal:** quote complaint verbatim, re-derive facts/numbers, check whether existing fixes actually run on the real path, and separate **taste** (spec) from **mechanism** (outcome clue). On outside demos/tools, apply **structure-mapping**: drop Avoid-ruled-out UI/media in one line and keep only the transferable mechanism.

Done when: `check_pathfind.py <workdir> --phase 1` passes with zero fixes proposed.

## Phase 2: Rival Shapes, High-Prior Ban (`move-37`), & Prior Art

1. **Rival domain-free shapes:** write 2–3 shapes without product nouns (who suffers, what fails, when); shapes implying one artefact are one shape.
2. **High-prior ban (`move-37`):** ban the obvious incremental patch first so >=1 shape attacks the root. Whenever state crosses lossy presentation relays (Markdown tables -> regex scraper -> HTML -> alerts), include **boundary-collapse / raw-stream ownership**: collapse intermediate layers so producers append canonical structured events (e.g., JSONL) directly and consumers derive views/alerts from that stream.
3. **Blind shape check:** send only verbatim complaint + shapes to a fresh helper to pick the best-supported shape and flag stray words; split into sub-problems.
4. **Orthogonal prior art (`research`):** run `research` Mode A per sub-problem into `## Fields` (`shape | family | field | concept | mechanism | condition | breaks here | source | verdict`, keep dead rows) + `Coverage boundary:`.
5. **First principle:** spell kept mechanisms as steps, ask "why?" to one first principle, and test **watcher** (removes human watching?), **falsifier**, and **goal**.

Done when: `check_pathfind.py <workdir> --phase 2` passes and the first principle passes all three tests.

## Phase 3: Pre-Set Bar & Mechanism Options + Status Quo

1. **Bar first:** in `## Options`, put criteria, sourced pass marks, mandatory gates, **kill signs**, good-enough rule, and spend cap *above* the first option.
2. **2–5 mechanism-distinct options + `status quo`:** differ in mechanism, not parameters. Prefer **derived ledgers/views from raw records** over hand-edited docs; for runtime event logs, replay, and user views, open `observability`.
3. **Scout & prune:** cite prior art by URL (or query/scope if none); run `verify` (single-source + deletion test) on components. If all die, loop to Phase 2.

Done when: `check_pathfind.py <workdir> --phase 3` passes and every option is go or dead.

## Phase 4: Overturn Check & Approval

1. **Fast-track restores:** restores and cheap reversible changes settled by listed tests ship immediately.
2. **Overturn (`## Overturn`):** price and run the cheapest real check that could flip the pick; stop once none can. Quantify live-use breakage (human minutes/item, observe-only false-fire rate).
3. **Stop rule:** per `principles` Owner authority, approve with a note if all decisions are yours; else send open owner decisions with one recommendation and continue independent work.

Done when: `check_pathfind.py <workdir> --phase 4` passes and the design is approved or handed off.
