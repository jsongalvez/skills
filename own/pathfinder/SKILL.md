---
name: pathfinder
description: Turns a vague problem (a feeling, complaint or wish) into an approved design before any build, and routes smaller problems to their owning skill. Use when the problem cannot yet be written as a question one lookup or run would settle; when you are about to spend on an idea or ask the user a design or direction question; when the same kind of failure needs its second fix; when a report you pass on names a risk with no plan; or when the user points out something your last output missed.
---

# Pathfinder

Input: a feeling ("I'm blind to what this does"); output: an approved design, not its build. It prevents **premature travel**: spending research, code or helpers on a direction before knowing it leads to the real problem. Analogies, mechanisms and sources are your job, not the user's. A worked run: [references/example.md](references/example.md).

**Run file.** Write each step's section into a scratch-directory `pathfinder.md` before the next: off disk, a step cannot be checked or survive compaction. Use the headings `## Goal`, `## Problem`, `## Shapes`, `## Fields`, `## First principle`, which `scripts/check_pathfind.py` reads.

**Helpers.** Run the independent checks (3, 9) in a fresh subagent given only what the step names. Other briefs give the run file's path first and the step's skill; the helper does that step only and returns framing and design decisions to you.

## 0. Gate

Pathfind only if both hold (one line each): (a) the problem cannot yet be written as a question a lookup or a run could settle; (b) you can write two rival readings, and the different next action each implies. Otherwise route it; the first match wins:

- a review of finished sessions: `retrospective`;
- a concrete failure (you can say what ran and saw): `eliminate-the-class`;
- a capability the work assumes: `environment-inventory`;
- a behaviour you would guess, or a fact only in chat or raw logs: `make-it-visible`;
- more effort on one component, feature or experiment series: `climb`;
- a skill missing the same step again, or two skills overlapping: `decompose-skill`;
- shallow work (a summary where a mechanism was needed): [references/deepen.md](references/deepen.md);
- anything else: look it up or measure it, and answer.

Work that spawned jobs, wrote files or made promises ends with `loose-ends`. A routed problem that shows rival readings comes back here.

Scale rigour to the cost of being wrong: undoable gets steps 1–3 and a cheap probe; irreversible gets everything; doubt in the user's words ("idk", "maybe") means steps 2–3 in full.

**No fix before prior art**: until step 6 checks outside sources, tell the user the reading and what you research, never a "likely fix": it anchors everyone.

Done when: the run file holds (a), (b) and the rigour, or the routed answer went out.

## 1. Goal and stop rule

**Goal**: what the user ultimately wants, how success is measured, and the hard constraints, quoted with source and date. Audit it: **fresh** (newer user words win), **complete** (what does it make you ignore?), an **end**, not a method, **checkable** (which observation shows it met)? A failing goal is **provisional**: send the user the failed check and one proposed fix; approve nothing until settled.

Write the **resources** (what the user has, will not spend, this run spends; "unknown" means find out) and the **standing rules** touching the problem, each with its fact re-checked.

**Stop rule.** The user decides money and accounts; irreversible acts (deleting data, publishing, changing a remote); their standard (goal, pass marks); and what only they know (taste, risk appetite, schedule). A tool named inside a condition they approved is a means, yours to change on evidence; the bar it serves is theirs. The rest, if free and inside the goal, is yours. Ask only what is theirs, as "if you answer X, I do Y" with one recommendation.

**Idea climb**, before the first spend on the idea (helpers, research, quota): name the goal number it moves, how far with evidence (how many real cases), and any cheaper route to that number. No number, or a cheaper route wins: park or route it, and tell the user which. Step 8's `climb` checks the finished design.

Done when: the run file opens with the audited goal, resources, stop rule and idea climb verdict.

## 2. Problem and facts

Write the complaint verbatim with its source (or, if yours, the symptom and its evidence); read back in one line any sentence that could be a requirement or bug report.

- Sort its solution words: **taste** is spec; a named **mechanism** is a clue: write the outcome it buys.
- Re-derive its facts and numbers.
- Check each earlier fix runs (installed, enabled, on the real path): one that does not is the first suspect.
- Run `environment-inventory` on the layers it touches: a capability already present is prior art.
- Each concrete failure: `eliminate-the-class` names its class and owning layer; the fix waits for step 6.
- Each fact you would guess, or only in chat or logs: `make-it-visible`; one it cannot yet record is a sub-problem.

Done when: the section holds all six and proposes no solution of yours.

## 3. Shapes

A **shape** is the problem with domain nouns stripped: who suffers, what they cannot do, when. Write two or three rival readings, not fixes: shapes implying one artefact are one shape. For each, write what the user would see if true and one instance of solving it. Send the user the chosen shape and instance in one line; wait only if it is taste and hard to undo.

Independent check: a helper given only the verbatim complaint and your shapes names the best-supported one and any words pointing elsewhere.

When the problem lives in skills, run `decompose-skill` on them; its gaps are sub-problems. Split the chosen shape into sub-problems and carry each through steps 4–6, so the most visible one does not stand in for the rest.

Done when: each shape is a domain-free sentence with its instance, the check has run, and sub-problems are listed.

## 4. Fields that already have this shape

Run `field-map` on each sub-problem; [references/shapes.md](references/shapes.md) is a starter catalogue.

Write the `## Fields` table with the columns `check_pathfind.py` names; `source`: a URL you read or `my inference`; `verdict`: `best fit`, `fit-with-change` or `dead` with a reason. Keep dead rows.

Done when: `python3 scripts/check_pathfind.py <workdir>` exits 0.

## 5. Mechanisms and first principle

Add a `holds here?` column with reasons. Adopt or reject each mechanism by its steps: a label is not the idea. Ask "why does that matter?" of the strongest until you reach the goal behind the complaint: the **first principle**. Test it: **watcher** (removes the need for a human to watch, or only gives a better window?), **falsifier** (what would prove it wrong?), **goal** (does it serve step 1's?).

Done when: `## First principle` holds one sentence and its three test results.

## 6. Scout before you travel

List two to five directions the principle opens, each with its **kill signs** written before scouting; all share one: the problem no longer happens today. Inputs that act on the system (agent-read text, uploads) add injection, cost and data loss.

Scout each cheaply: tried before, at what cost, where did it fail? Prior art is outside sources cited by URL; a claim that something does not exist states the query and scope.

Write an `## Options` table with a `status quo` row. If all die, return to step 3 with untried shapes; if those die too, the dead-end map is the result.

Done when: every direction is go or dead with evidence and the gate still holds.

## 7. Research the survivors

One helper or pass per survivor, on primary sources. Each brief gives the first principle, the direction, the user's real numbers and `field-map`'s cap and no-answer exit (unstopped research wasted ~$6.5), and asks for every finding (claim, URL, strength, applies here?, inferences marked), not a "top 5", which drops the design-changing one.

Done when: every finding is in a findings file.

## 8. Design, then stop

Write `design.md` with every section in [references/design.md](references/design.md); its Visibility section comes from `make-it-visible` on the design. A long build stage starts only after the full `climb` writes its route file.

Apply the stop rule: every decision yours and the goal confirmed, approve with a short note; otherwise send it with its open decisions and meanwhile do what does not depend on them.

Done when: every finding is accounted for, Visibility names each record and view, and the design is approved or with the user.

## 9. Review the run

A fresh agent given the run file, this run's session logs and `retrospective` runs that skill, adding steps 3–8 meant against done (a step with no run-file section failed); a finding on this skill is a proposed edit to it. Then `loose-ends` on the run's helpers, files and promises.

Done when: the report exists and every loose end has a closed status.
