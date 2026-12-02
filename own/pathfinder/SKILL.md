---
name: pathfinder
description: Use when a complaint, feeling or wish arrives in plain words; when a fix is forming before you have read outside sources; when a failure outside a skill needs its second fix; when a report you pass on names a risk with no plan; or when the user points out something your last output missed. Turns the vague problem into an approved design before any build.
---

# Pathfinder

Pathfinder prevents **premature travel**: spending on a direction before knowing it leads to the real problem. A worked run: [references/example.md](references/example.md).

**Run file.** Write each step into a scratch-directory `pathfinder.md` before the next under the headings `scripts/check_pathfind.py --help` names. Every exit runs `loose-ends` and records its `Loose ends:` line.

**Helpers.** Non-blind briefs (other than 3, 9) give the run file's path first and the step's skill (`coordinate` for multi-worker headroom/briefs); the helper does that step only and returns framing and design decisions to you.

**Loop back.** When evidence breaks an assumption, return to that step and revise it, keeping the original bar and result.

## 0. Gate

First search earlier pathfinds, plans and decision records (`check_pathfind.py --past "<goal>"`, `docs/`, `ROUTE.md`, `design.md`, open job plans); resume or update any earlier approved plan instead of redoing it.

Pathfind only if both hold: (a) the problem cannot yet be written as a question a lookup or a run could settle; (b) two rival readings exist, and the different next action each implies. Otherwise route it by the always-loaded `principles` list; shallow work (a summary where a mechanism was needed) goes to `formulate`; anything else: look it up or measure it, and answer.

A routed problem that shows rival readings comes back here; a routed measurement still passes step 1's **measured right**.

Scale rigour to the cost of being wrong: undoable gets steps 1–3 and a cheap probe; irreversible gets everything; doubt in the user's words ("idk", "maybe") means steps 2–3 in full.

**No fix before outside prior art**: until step 6 checks outside sources, propose **zero** fixes or likely directions in your reply (only halt active patching per `eliminate-the-class` if one is running); state the reading and the specific outside-source prior-art research you will run (how other fields solve it), and say design follows outside sources.

Done when: the run file holds (a), (b) and the rigour, or the routed answer went out and `check_pathfind.py <workdir> --exit` exits 0.

## 1. Goal and stop rule

**Goal**: run `orient` (commander's intent: purpose, avoid list, right-goal and measured-right audit; a failing goal stays provisional) and write its output here.

Orient first. **Resources**: run `environment-inventory` on touched layers (an existing capability is prior art and may route back to the gate); write what the user has, will not spend, and this run spends ("unknown" means find out), plus standing rules with re-checked facts.

**Stop rule.** Follow `principles` ("Asking him anything") for what the user decides (plus taste, risk appetite, schedule). A tool inside an approved condition is a means, yours to change; its bar is theirs. Ask only what is theirs: "if you answer X, I do Y" + one recommendation.

**Idea climb** (`climb`), before the first spend on the idea: name the goal number it moves, how far, on how many real cases, and any cheaper route. No number, or a cheaper route wins: park or route it, and tell the user which.

Done when: the run file opens with the audited goal, resources, stop rule and idea climb verdict.

## 2. Problem and facts

Write the complaint verbatim with its source (or symptom and evidence); read back in one line any requirement- or bug-like sentence.

- Sort its solution words: **taste** is spec; a named **mechanism** is a clue: write the outcome it buys. When the input cites an **outside inspiration** (another tool, demo, or post), apply **structure-mapping** against step 1's Goal and Avoid: drop any Avoid-ruled-out host medium/UI in one line (no UI research, shapes or asks) and carry only the transferable mechanism into steps 3–6.
- Re-derive its facts and numbers.
- Check earlier fixes run (installed, enabled, on the real path); one that does not is first suspect.
- Concrete failure: `eliminate-the-class` names class and layer, `strongest-layer` the rung; fixes wait for step 6.
- Guessed fact or chat/log-only state: `make-it-visible`; unrecordable ones become sub-problems.

Done when: the section holds all five.

## 3. Shapes

A **shape** is the problem with domain nouns stripped: who suffers, what they cannot do, when. Write two or three genuinely rival readings **of the transferable mechanism inside step 1's Goal and Avoid** (e.g., upstream control vs. downstream detection vs. offline calibration—never pad with an Avoid-ruled-out UI/workflow): shapes implying one artefact are one shape. For each, write what the user would see if true and one instance of solving it. Send the user the rival shapes and your lean in one line; wait for the user only when taste or goal is hard to undo—never block `$0` read-only outside research on owner approval.

Independent check: before spawning any scout or research on a shape (especially on doubt like "idk"/"maybe"), run a fresh helper given only the verbatim complaint and your shapes to name the best-supported one and any words pointing elsewhere; wait for its verdict (or user confirmation) before step 4.

Split the chosen shape into sub-problems across steps 4–6 so the most visible never hides the rest.

Done when: each shape is a domain-free sentence with its instance, the shape is confirmed (by the independent check's result or the user, before any step-4 scout spawns), and sub-problems are listed.

## 4. Fields that already have this shape

Run `field-map` on each sub-problem; [references/shapes.md](references/shapes.md) is a starter catalogue.

Write the `## Fields` table with the columns and verdicts `check_pathfind.py --help` names. Keep dead rows.

Done when: `check_pathfind.py <workdir> --step 4` exits 0.

## 5. Mechanisms and first principle

Add a `holds here?` column with reasons. Adopt or reject each mechanism by its steps: a label is not the idea. Ask "why does that matter?" of the strongest until you reach the goal behind the complaint: the **first principle**. Test it: **watcher** (removes human watching, or only gives a better window?), **falsifier** (what would prove it wrong?), **goal** (does it serve step 1's?).

Done when: `## First principle` holds one sentence and its three test results.

## 6. Scout before you travel

List two to five directions the principle opens that differ in **mechanism**, not parameters.

In `## Options`, write the **bar** first (criteria, pass marks, mandatory ones, **kill signs**, and the shared one: the problem no longer happens today), before any score. Mark each pass mark's **source** (per `orient`): the user's (quote, date) or yours, reported as "my bar", never as theirs. Include `status quo`. Add a **good-enough level**: the result at which you take the first concrete pick meeting it, and the spend cap at which you stop and report the best so far or what died.

Scout each cheaply (skip extra gates when the owner already set the bar and approved the run): tried before, at what cost, where did it fail? Prior art is outside sources cited by URL; a claim that nothing exists states the query and scope. When choosing among off-the-shelf vendors, purchases, or tools outside your domain, open `select-option`.

If all die, return to step 3 with untried shapes; if those die, the dead-end map is the result.

Done when: `--step 6` exits 0, every direction is go or dead with evidence, and the gate still holds.

## 7. Research the survivors

One helper or pass per survivor, on primary sources. Each brief gives the first principle, the direction, the user's real numbers and `field-map`'s cap and no-answer exit.

Done when: every finding is in a findings file.

## 8. Design, then stop

Write `design.md` with every section in [references/design.md](references/design.md); a long build stage first runs the full `climb`.

Run `single-source` on any shared rule/setting/path/format and `minimum-work`'s deletion test on every proposed component and stage before approval.

**Overturn check**: before approval, open `gauge` to test unverified claims against independent truth on real positive and negative cases (re-stating steps 1–2 probes is not one). **Price it first**: what each result changes and its quota share; run the cheapest check that could flip the choice—none on cheap reversible changes whose listed tests settle it—and stop once none can. Untested parts of a killed design go to open work. Write under `## Overturn`.

Apply the stop rule: approve with a note if every decision is yours and the goal is confirmed; else send open decisions and continue independent work.

Done when: `--step 8` exits 0, and the design is approved or with the user.

## 9. Review the run

A fresh agent given the run file, this run's session logs and `retrospective` runs that skill, adding steps 3–8 meant against done; a finding on this skill is a proposed edit to it.

Done when: the report exists and `check_pathfind.py <workdir>` exits 0, every loose end closed.
