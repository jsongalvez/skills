---
name: pathfinder
description: Turns a vague problem (a feeling, complaint or wish) into an approved design before anything is built, and routes smaller problems to the skill that owns them. Use when the problem cannot yet be written as a question one lookup or one experiment would settle; when you are about to ask the user a design or direction question; when the same kind of failure needs its second fix; when a report you are passing on names a risk with no plan for it; or when the user points out something your last output missed.
---

# Pathfinder

The input is a feeling ("I'm blind to what this does"); the output is an approved design, not its build. The failure this prevents is **premature travel**: spending research, code or helpers on a direction before you know it leads to the real problem. Analogies, mechanisms and sources are your job, not the user's. A worked run: [references/example.md](references/example.md).

**Run file.** Write each step's section into `pathfinder.md`, in a scratch directory, before starting the next: a step that left nothing on disk cannot be checked or survive compaction. Use the headings `## Goal`, `## Problem`, `## Shapes`, `## Fields`, `## First principle`, which `scripts/check_pathfind.py` reads.

**Helpers.** Run the independent checks (3, 9) in a subagent or fresh session given only the files they name: no run file, no skill. Every other helper brief gives the run file's path to read first; names the skill its step routes to (step 2 capability: `environment-inventory`, failure: `eliminate-the-class`; step 4 survey: `field-map`; step 8 visibility: `make-it-visible`); and says the helper does that step only and returns framing and design decisions to you.

## 0. Gate

Pathfind only if both hold, each written as one line: (a) the problem cannot yet be written as a question a lookup or a run could settle; (b) you can write two rival readings, and the different next action each implies. Otherwise route it; the first match wins:

- a concrete failure (you can say what ran and what it saw): `eliminate-the-class`;
- a capability the work assumes: `environment-inventory`;
- a behaviour you would guess, or a fact only in chat or raw logs: `make-it-visible`;
- more effort on one component, feature or experiment series: `climb`;
- a skill missing the same step again, or two skills overlapping: `decompose-skill`;
- shallow work (a summary where a mechanism was needed): [references/deepen.md](references/deepen.md);
- anything else: look it up or measure it, and answer.

Work that spawned jobs, wrote files or made promises ends with `loose-ends`. A routed problem that shows rival readings comes back here.

Scale rigour to the cost of being wrong: an undoable step gets steps 1–3 and a cheap probe; an irreversible one gets everything. Doubt in the user's words ("idk", "maybe") means run steps 2–3 in full.

- **No fix before prior art.** Until step 6 has checked outside sources, tell the user the reading and what you are researching, never a "likely fix": it anchors you, the user and every helper.

Done when: the run file holds (a), (b) and the rigour, or the routed answer went out.

## 1. Goal and stop rule

**Goal**: what the user ultimately wants, how success is measured, and the hard constraints, quoted with source and date. Audit it: **fresh** (newer user words win), **complete** (what does it make you ignore?), an **end** rather than a method, **checkable** (which observation shows it met)? A failing goal is **provisional**: send the user the failed check with one proposed fix, and approve nothing until settled.

Write the **resources** (what the user has, will not spend, this run spends; "unknown" means find out) and the **standing rules** that touch the problem, each with the fact it rests on, re-checked.

**Stop rule.** The user decides money and accounts; irreversible acts (deleting data, publishing, changing a remote); their standard (the goal, pass marks they set); and what only they know (taste, risk appetite, schedule). A tool named inside a condition they approved is a means, yours to change on evidence; the bar it serves is theirs. Everything else free and inside the goal is yours. Ask them only what is theirs, as "if you answer X, I do Y" with one recommendation, not a menu.

Done when: the run file opens with the audited goal, the resources and the stop rule.

## 2. Problem and facts

Write the complaint word for word with its source (or the symptom and its evidence, if you started this); read back in one line any sentence that could be a requirement or a bug report. Then:

- Sort its solution words: **taste** is spec; a named **mechanism** is a clue, so write the outcome it would buy.
- Re-derive the facts and numbers it rests on.
- Check each earlier fix actually runs (installed, enabled, on the real path): one that does not is the first suspect.
- Run the `environment-inventory` skill on the layers it touches: a capability already present is prior art.
- Each concrete failure: `eliminate-the-class` names its class and owning layer; the fix waits for step 6.
- Each fact you would guess, or that lives only in chat or logs: `make-it-visible`; one it cannot record yet is a sub-problem.

Done when: the section holds all six and proposes no solution of yours.

## 3. Shapes

A **shape** is the problem with the domain nouns stripped: who suffers, what they cannot do, and when. Write two or three rival readings, not rival fixes: shapes that all imply the same artefact are one shape. For each, write what the user would see if it were true and one concrete instance of solving it (a mock, a screen). Send the user the chosen shape with its instance in one line; if the choice is their taste and hard to undo, wait.

Independent check: a helper given only the verbatim complaint and your shape sentences names the best-supported shape and any words pointing elsewhere.

When the problem lives in skills (a repeated miss, an overlap), run `decompose-skill` on them; its gaps are sub-problems. Split the chosen shape into sub-problems (typically: sourcing and checking the facts, deciding from them, showing them) and carry each through steps 4–6, so the most visible one does not stand in for the rest.

Done when: each shape is a domain-free sentence with its instance, the check has run, and sub-problems are listed.

## 4. Fields that already have this shape

Run the `field-map` skill on each sub-problem; [references/shapes.md](references/shapes.md) is a starter catalogue.

Write the `## Fields` table: `shape | family | field | concept | mechanism | condition | breaks here | source | verdict`. `source` is a URL you read or `my inference`; `verdict` is `best fit`, `fit-with-change` or `dead` with a reason. Keep dead rows.

Done when: `python3 scripts/check_pathfind.py <workdir>` exits 0.

## 5. Mechanisms and first principle

Add a `holds here?` column with reasons. Adopt or reject each mechanism step by step: a label without its steps is not the idea. Then ask "why does that matter?" of the strongest mechanisms until you reach the goal behind the complaint: the **first principle**. Test it: **watcher** (does it remove the need for a human to watch, or only give a better window?), **falsifier** (the observation that would prove it wrong), **goal** (does it serve the step 1 goal?).

Done when: `## First principle` holds one sentence and its three test results.

## 6. Scout before you travel

List the two to five directions the principle opens, and write each one's **kill signs** before scouting. All share one: the problem no longer happens today. Inputs that can act on the system (agent-read text, uploads) add injection, cost and data loss.

Scout each cheaply: tried before, at what cost, where did it fail? Prior art means outside sources cited by URL, not memory or local code; a claim that something does not exist states the query and scope.

Write an `## Options` table with a `status quo` row. If all die, return to step 3 with untried shapes; if those die too, the map of dead ends is the result.

Done when: every direction is go or dead with evidence, and the step 0 gate still holds.

## 7. Research the survivors

One helper or pass per surviving direction, on primary sources. Each brief gives the first principle, the direction and the user's real numbers, and asks for each finding as an entry (claim, URL, strength, applies here?, inferences marked), uncapped: a "top 5" drops the one that would have changed the design.

Done when: every finding is in a findings file.

## 8. Design, then stop

Write `design.md` with every section in [references/design.md](references/design.md); its Visibility section comes from running `make-it-visible` on the design. A long build stage (tuning, an experiment series) starts only after `climb` writes its route file.

Apply the stop rule: if every decision is yours and the goal is confirmed, approve it and send a short note; otherwise send it with its open decisions, and meanwhile work on what does not depend on it.

Done when: every finding is accounted for, Visibility names each record and view, and the design is approved or in front of the user.

## 9. Review the run

A fresh agent compares what steps 3–8 were meant to do with what they did, and lists each user correction; a step with no run-file section failed. Output: a proposed edit to this skill, or why none is needed. Then run `loose-ends` on the run's helpers, files and promises.

Done when: the review's output exists and every loose end has a closed status.
