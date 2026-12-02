---
name: orient
description: Use when you take on a goal, task, target or method-framed ask ("is there a plugin/extension/tool for X?") before you plan, spend or answer, and when a run's number improves but you can no longer say why it matters. Reads the goal as commander's intent (what, why, what to avoid) and audits it, so the work serves the purpose, not only the stated target or asked-for mechanism.
---

# Orient

A goal arrives as a target; it serves a purpose and must not harm some things. Work aimed at the bare target can meet it and miss the purpose (D-18's "fewer criticals/1k" scored jobs while the purpose was "readers enjoy"). Military orders carry the same fix as commander's intent: purpose and end state travel with the order, so the actor re-plans when the order stops serving them.

## Steps

1. **Read the goal as commander's intent**, each part quoted with source and date: what the user wants, how success is measured, its **purpose** (why, one level up: the scope's `Goal:` line, else ask; when creating, refreshing, or auditing a repo's standing vision or accept/resist policy itself, open `charter`) and what to **avoid** (what must not be harmed).
2. **Audit it**:
   - **fresh**: newer user words win;
   - **right**: does meeting it serve the purpose, or would another goal serve it better?
   - **complete**: what does it ignore that the purpose or avoid list needs?
   - an **end**: what does meeting it change in the user's goal metric? If nothing, it is a method or an artefact asked for ("a retrospective skill"), so climb to the end it serves;
   - **phase-fit** (ultimate end vs. active phase): on multi-stage projects, separate the enduring *ultimate end* from the *active maturity phase* (e.g., discovery/R&D vs. bulk production) and check that the progress metric matches the active phase (learning or defect reduction on minimal slices during R&D; volume/throughput only after bulk production is unlocked). Treat a small-slice pilot win as R&D evidence—never as permission to launch bulk scale-up—until the owner explicitly flips the phase/gate; conversely, when the owner has explicitly opened bulk production, honour that phase instead of stalling in R&D;
   - **method-framed asks** ("is there a plugin/extension/flag for X to do Y?"): answer the literal ask, then climb one rung to the end (Y) and check both the owning tool's native switches/config and sibling layers above or beside it (control planes, harnesses, wrappers) before concluding nothing exists or listing only third-party workarounds;
   - **checkable**: which observation shows it met?
   - **subjective end**: if the goal names an emergent subjective feeling (*"readers enjoy"*, *"feels good"*, *"clean/snappy"*), keep it as the holistic purpose and run `formulate` (`## Emergent subjective qualities`) before tuning or scoring it;
   - **limit authority**: every cap, threshold, pass mark, round count or target cites its source (owner quote + date, platform/technical contract, project policy, or measured derivation; a default borrowed from an outside project is unsourced until measured here, owner 2026-11-22); never invent a limit or report a proposed bar as the owner's (`2026-11-19 R4`).
   - **measured right**: has the instrument behind that number been shown catching a recorded case (by id) of the targeted failure and passing a real clean one? Aggregate agreement (EXP-039's .975) is not that. If not, validate first (009: judges caught 323:11 0/8, yet scored it). Complement aggregate scores with a small frozen suite of canonical stress cases (one per target failure class) to expose exact per-class movement, while keeping disjoint unseen slices as the promotion gate. A declared blind spot goes into the result's claim ("says nothing about X") and is never the failure that motivated the work.
3. **A failing goal is provisional**: send the user the failed check and one proposed fix; approve nothing until settled. The goal, purpose and pass marks are his standard (`principles` "Asking him anything"); you may only propose.

Done when: the goal, purpose and avoid list are written where the work records them (run file, plan, brief), each audit line has an answer, and any failed check went to the user with one fix.
