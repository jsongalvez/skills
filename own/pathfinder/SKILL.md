---
name: pathfinder
description: Turns a vague problem (a feeling, complaint or wish) into an approved design before any build, and routes smaller problems to their owning skill. Use when the problem cannot yet be written as a question one lookup or run would settle; when you are about to spend on an idea or ask the user a design or direction question; when the same kind of failure needs its second fix; when a report you pass on names a risk with no plan; or when the user points out something your last output missed.
---

# Pathfinder

Pathfinder prevents **premature travel**: spending on a direction before knowing it leads to the real problem. A worked run: [references/example.md](references/example.md).

**Run file.** Write each step's section into a scratch-directory `pathfinder.md` before the next under the headings `scripts/check_pathfind.py --help` names. Every exit, routed or early, runs `loose-ends` and records its `Loose ends:` line.

**Helpers.** Run the independent checks (3, 9) in a fresh subagent given only what the step names. Other briefs give the run file's path first and the step's skill; the helper does that step only and returns framing and design decisions to you.

**Loop back.** When evidence breaks an assumption, return to the step that made it, revise it there, and keep the original bar and result on record: a downstream patch leaves later steps on the broken one.

## 0. Gate

Pathfind only if both hold: (a) the problem cannot yet be written as a question a lookup or a run could settle; (b) two rival readings exist, and the different next action each implies. Otherwise route it; the first match wins:

- a review of finished sessions: `retrospective`;
- a concrete failure (you can say what ran and saw): `eliminate-the-class`;
- a capability the work assumes: `environment-inventory`;
- a behaviour you would guess, or a fact only in chat or raw logs: `make-it-visible`;
- more effort on one component, feature or experiment series: `climb`;
- a skill missing the same step again, or two skills overlapping: `decompose-skill`;
- shallow work (a summary where a mechanism was needed): [references/deepen.md](references/deepen.md);
- anything else: look it up or measure it, and answer.

A routed problem that shows rival readings comes back here; a routed measurement still passes step 1's **measured right**.

Scale rigour to the cost of being wrong: undoable gets steps 1–3 and a cheap probe; irreversible gets everything; doubt in the user's words ("idk", "maybe") means steps 2–3 in full.

**No fix before prior art**: until step 6 checks outside sources, tell the user the reading and what you research, never a "likely fix": it anchors everyone.

Done when: the run file holds (a), (b) and the rigour, or the routed answer went out and `check_pathfind.py <workdir> --exit` exits 0.

## 1. Goal and stop rule

**Goal**: what the user wants, how success is measured, and the hard constraints, quoted with source and date. Audit it: **fresh** (newer user words win), **complete** (what does it make you ignore?), an **end**, not a method, **checkable** (which observation shows it met)? **Measured right**: has the instrument behind that number been shown catching a recorded case (by id) of the targeted failure and passing a real clean one? Aggregate agreement (EXP-039's .975) is not that. If not, validate first (009: judges caught the real 323:11 error 0/8, yet scored the job). A declared blind spot goes into the result's claim ("says nothing about X") and is never the failure that motivated the work. A failing goal is **provisional**: send the user the failed check and one proposed fix; approve nothing until settled.

Write the **resources** (what the user has, will not spend, this run spends; "unknown" means find out) and the **standing rules** touching the problem, each with its fact re-checked.

**Stop rule.** The user decides money and accounts; irreversible acts (deleting data, publishing, changing a remote); their standard (goal, pass marks); and what only they know (taste, risk appetite, schedule). A tool inside a condition they approved is a means, yours to change on evidence; its bar is theirs. The rest, if free and inside the goal, is yours. Ask only what is theirs, as "if you answer X, I do Y" with one recommendation.

**Idea climb**, before the first spend on the idea: name the goal number it moves, how far, on how many real cases, and any cheaper route. No number, or a cheaper route wins: park or route it, and tell the user which.

Done when: the run file opens with the audited goal, resources, stop rule and idea climb verdict.

## 2. Problem and facts

Write the complaint verbatim with its source (or, if yours, the symptom and its evidence); read back in one line any sentence that could be a requirement or bug report.

- Sort its solution words: **taste** is spec; a named **mechanism** is a clue: write the outcome it buys.
- Re-derive its facts and numbers.
- Check each earlier fix runs (installed, enabled, on the real path): one that does not is the first suspect.
- Run `environment-inventory` on the layers it touches: a capability already present is prior art.
- Each concrete failure: `eliminate-the-class` names its class and owning layer; the fix waits for step 6.
- Each fact you would guess, or only in chat or logs: `make-it-visible`; one it cannot yet record is a sub-problem.

Done when: the section holds all six.

## 3. Shapes

A **shape** is the problem with domain nouns stripped: who suffers, what they cannot do, when. Write two or three rival readings, not fixes: shapes implying one artefact are one shape. For each, write what the user would see if true and one instance of solving it. Send the user the chosen shape and instance in one line; wait only if it is taste and hard to undo.

Independent check: a helper given only the verbatim complaint and your shapes names the best-supported one and any words pointing elsewhere.

Split the chosen shape into sub-problems and carry each through steps 4–6, so the most visible does not hide the rest.

Done when: each shape is a domain-free sentence with its instance, the check has run, and sub-problems are listed.

## 4. Fields that already have this shape

Run `field-map` on each sub-problem; [references/shapes.md](references/shapes.md) is a starter catalogue.

Write the `## Fields` table with the columns and verdicts `check_pathfind.py --help` names. Keep dead rows.

Done when: `check_pathfind.py <workdir> --step 4` exits 0.

## 5. Mechanisms and first principle

Add a `holds here?` column with reasons. Adopt or reject each mechanism by its steps: a label is not the idea. Ask "why does that matter?" of the strongest until you reach the goal behind the complaint: the **first principle**. Test it: **watcher** (removes human watching, or only gives a better window?), **falsifier** (what would prove it wrong?), **goal** (does it serve step 1's?).

Done when: `## First principle` holds one sentence and its three test results.

## 6. Scout before you travel

List two to five directions the principle opens that differ in **mechanism**, not parameters.

In `## Options`, write the **bar** first (criteria, pass marks, mandatory ones, **kill signs**, and the shared one: the problem no longer happens today), before any score. Include `status quo`.

Scout each cheaply: tried before, at what cost, where did it fail? Prior art is outside sources cited by URL; a claim that nothing exists states the query and scope.

If all die, return to step 3 with untried shapes; if those die, the dead-end map is the result.

Done when: `--step 6` exits 0, every direction is go or dead with evidence, and the gate still holds.

## 7. Research the survivors

One helper or pass per survivor, on primary sources. Each brief gives the first principle, the direction, the user's real numbers and `field-map`'s cap and no-answer exit, and asks for every finding (claim, URL, strength, applies here?, inferences marked), not a "top 5", which drops the design-changing one.

Done when: every finding is in a findings file.

## 8. Design, then stop

Write `design.md` with every section in [references/design.md](references/design.md); a long build stage first runs the full `climb`.

**Overturn check**: before approval, test the choice against truth independent of what it checks, on real positive and negative cases. Seeded cases cannot prove coverage; one independently adjudicated real miss vetoes the claim. Write the result under `## Overturn`.

Apply the stop rule: if every decision is yours and the goal confirmed, approve with a note; otherwise send its open decisions and meanwhile do the independent work.

Done when: `design.md` has every section, `--step 8` exits 0, and the design is approved or with the user.

## 9. Review the run

A fresh agent given the run file, this run's session logs and `retrospective` runs that skill, adding steps 3–8 meant against done; a finding on this skill is a proposed edit to it.

Done when: the report exists and `check_pathfind.py <workdir>` exits 0, every loose end closed.
