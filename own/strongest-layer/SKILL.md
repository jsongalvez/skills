---
name: strongest-layer
description: Use whenever you design a solution, rule, check, guarantee or fix, before you write it as text (a skill line, AGENTS.md rule, prompt, checklist or comment), whether or not anything has failed yet. Puts each guarantee on the strongest layer a machine can enforce, so it holds without anyone remembering it.
---

# Strongest layer

Anything that depends on someone remembering decays. A guarantee is only as strong as the machine's ability to **sense** the error in what it inspects (a command, a staged diff, a file, a record). So put each guarantee where the work cannot skip it, and let text carry only the judgment no check can make.

## Steps

1. **Name the error** the guarantee prevents, as something you could point to in a command, diff, file or record.
2. **Take the highest layer that holds**:
   1. **Derive**: build the thing from what already exists, so the step is gone (a generated front door, a computed status, one home with readers).
   2. **Block** on a sensed condition (a commit hook that refuses, a tool-call guard, a type, a constraint).
   3. **Warn** on a sensed condition (a status-line flag, a non-blocking check).
   4. **Text**: a short line in the skill or AGENTS.md, for judgment only.
3. **Check the sensor**: a hook or check that fires without seeing the error is a nag, not a guard (the skill-firing hooks, 0/8 and 1/8). If nothing can sense it, change the work so the error leaves a mark a check can read (a required section, a recorded field); else keep it as short text.
   When the error hides across scattered flags, collapsed statuses or implicit lifecycle transitions, run `explicit-states` first so a machine can sense illegal states and moves.
4. **Ratchet** where the bad pattern is already common: block only what a change adds, not what exists. In git repos, `skills-maintain install-hooks <repo>` wires portable `guard` (blocks silent test/guard weakening) and `.maintain-ratchet.json` (`ratchet`) commit hooks out of the box.
5. **State the cost** (quota, CI minutes, false blocks) and keep it to the cases exposed.

An instruction to the actor ("remember to…", a prompt line, a checklist) is text however it is worded. A fallback that hides a missing dependency or error is a defect, not a layer or a promise to preserve: remove the fallback path, make the required dependency mandatory now so absence fails loudly, and delete its excuse comment instead of patching or keeping the fallback.

Done when: each guarantee names its error, its layer, and what senses it (or why only text can).

Sources: NIOSH hierarchy of controls (elimination and engineering above administrative); Shingo's poka-yoke (a control that stops work beats a warning); arXiv 2611.19549 (runtime contracts 0/104 violations vs 14–50% with prompt rules).
