---
name: pathfinder
description: Turns a vague problem (a feeling, a complaint, a wish with no clear question yet) into an approved design before anything is built. Use when the problem cannot yet be written as a question one lookup or one experiment would settle; when you are about to ask the user a design or direction question; when the same kind of failure needs its second fix; when a report you are passing on names a risk with no plan for it; or when the user points out something your last output missed.
---

# Pathfinder

The input is a feeling ("I'm blind to what this does"), sometimes not yet a known problem. The output is an approved design; building it is a separate job.

The failure this prevents is **premature travel**: spending research, code or helper agents on a direction before you know it leads to the real problem. Each step buys a little map first. Analogies, mechanisms and sources are your job, not the user's.

**Run file.** Keep `pathfinder.md` in a scratch work directory and write each step's section before starting the next: a step that left nothing on disk cannot be checked, and its reasoning is lost when context is compacted. Use the headings `## Goal`, `## Problem`, `## Shapes`, `## Fields`, `## First principle`, which `scripts/check_pathfind.py` reads.

**Helpers.** If you can spawn subagents, use them for scouting (step 6), research (step 7) and the independent checks (steps 3 and 9). Otherwise do those yourself, running each independent check in a fresh session given only the files it names.

## 0. Gate

Pathfind only if both hold, each written as one line:

- (a) the problem cannot yet be written as a question a lookup or a run could settle;
- (b) you can write two rival readings, and the different next action each implies.

Otherwise look it up or measure it, and answer. Scale rigour to the cost of being wrong: an undoable step gets steps 1–3 and a cheap probe; an irreversible one gets everything. Doubt in the user's words ("idk", "maybe") means the reading is unconfirmed: run steps 2–3 in full first.

- **No fix before prior art.** Until step 6 has checked outside sources, tell the user the reading and what you are researching, never a "likely fix": an early fix anchors the user, every helper you brief, and you.
- **A correction is a signal.** When the user catches something you missed, or you must correct a helper's output, note what was missed and where the answer already was. If it shares a cause with an earlier correction, pathfind the cause instead of fixing the instance.
- **Shallow work.** If work came out shallow rather than small (a summary where a mechanism was needed, content lost to a length cap), follow [references/deepen.md](references/deepen.md) instead.

Done when: the run file holds (a), (b) and the rigour, or a direct answer went out.

## 1. Goal and stop rule

**Goal**: what the user ultimately wants, how success is measured, and the hard constraints, quoted with source and date from the project's `AGENTS.md` or README, your instructions, or the user's words. Audit it, because stated goals go stale and often name a method instead of an end:

- **Fresh?** Newer words from the user win.
- **Complete?** What does it make you ignore (cost, speed, the user's attention)?
- **Ends, not means?** A goal that names a tool or method is a means.
- **Checkable?** Name the observation that would show it met.

A goal that fails is **provisional**: send the user the failed check with one proposed fix, and approve nothing yourself until it is settled.

**Resources**: what the user has, what they will not spend, and what this run spends. "Unknown" is something to find out, not a decision.

**Standing rules** that touch the problem: write the fact each rests on and re-check it, since a rule outlives the fact that justified it.

**Stop rule.** The user decides money and accounts; irreversible acts (deleting data, publishing, changing a remote); changes to their standard (the goal, pass marks they set); and what only they know (taste, risk appetite, schedule). A tool or check named inside a condition they approved is a means, yours to change on evidence; the bar it serves is theirs. You decide everything else that is free and inside the goal.

Done when: the run file opens with the audited goal, the resources and the stop rule.

## 2. Problem and facts

Write the complaint word for word with its source, or, if you started this yourself, the symptom and its evidence. Then:

- Sort the solution words in it: **taste** (how it should look) is spec; a **mechanism** they name is a clue, so write the outcome it would buy.
- Re-derive the two or three facts or numbers the complaint rests on.
- List earlier fixes and check each is actually running (installed, enabled, on the path real use takes). A fix that exists but does not run is the first suspect.
- Inventory the environment layers this touches with the `environment-inventory` skill: a capability already present is prior art.

Done when: the section holds all four and proposes no solution of yours.

## 3. Shapes

A **shape** is the problem with the domain nouns stripped: who suffers, what they cannot do, and when. Write two or three rival shapes, since the first reading of a feeling is often wrong. They must be rival readings, not rival fixes: if every shape implies the same artefact, you have one shape. For example, "I'm blind to my overnight jobs" could be (a) nobody can see afterwards what happened or why; (b) the process makes judgement calls nobody checks; (c) nobody can tell whether a change made things better.

For each shape, write what the user would see if it were true and one concrete instance of what solving it produces (a mock, a sample screen). Send the user the chosen shape and its instance in one line: people recognise a scene faster than they judge a definition. If the choice is their taste and hard to undo, wait for the answer.

Independent check: a helper given only the verbatim complaint and your shape sentences names the shape the complaint best supports, and any words pointing elsewhere.

Split the chosen shape into sub-problems (usually: where the facts come from and how they are checked; who decides from them; how they are shown) and carry each through steps 4–6, so the answer for the most visible part does not stand in for the rest.

Done when: each shape is one domain-free sentence with its instance, the check has run, and the sub-problems are listed.

## 4. Fields that already have this shape

Run the `field-map` skill on each sub-problem; [references/shapes.md](references/shapes.md) is a starter catalogue. Take fields from different families (software, manufacturing, medicine, aviation, finance, logistics, games, science), since a distant field often holds the mechanism a near one lacks, and search with each field's own term for its mechanism (triage, write-audit-publish, andon).

Write the `## Fields` table: `shape | family | field | concept | mechanism | condition | breaks here | source | verdict`. `source` is a URL you read or `my inference`; `verdict` is `best fit`, `fit-with-change` or `dead` with a reason. Keep dead rows.

Done when: `python3 scripts/check_pathfind.py <workdir>` exits 0 (per sub-problem: at least five rows from three families, sources and concepts filled, one best fit with a URL).

## 5. Mechanisms and first principle

Add a `holds here?` column with reasons. Spell each concept out as its steps and adopt or reject the steps: copying a field's label or screen without its steps is not adopting the idea. Then ask "why does that matter?" of the strongest mechanisms until you reach the goal behind the complaint: the **first principle**. Test it:

- **Watcher test.** Does a design built on it remove the need for a human to watch, or only give them a better window? A better window is one level too shallow.
- **Falsifier.** Name the observation that would prove it wrong.
- **Goal.** A principle serving a different goal is a detour.

Done when: `## First principle` holds one sentence and its three test results.

## 6. Scout before you travel

List the two to five directions the principle opens. Before scouting, write each one's **kill signs**, the observations that would rule it out. Every direction shares one: the problem no longer happens today. Inputs that can act on the system (text reaching an agent, uploads) add injection, cost and data loss.

Scout each cheaply (a few web searches or one short helper): has this direction been tried, what did it cost, where did it fail? Prior art means outside sources cited by URL; your memory or the local code does not count. A claim that something does not exist states the query and scope.

Write an `## Options` table including a `status quo` row; mark each go or dead with evidence. If all die, return to step 3 with untried shapes; if those die too, the map of dead ends is the result.

Done when: every direction is go or dead with evidence, and the step 0 gate still holds.

## 7. Research the survivors

One helper or focused pass per surviving direction, reading primary sources. Each brief states the first principle, the direction and the user's real numbers, and asks for every finding as its own entry: claim, URL, strength, applies here or not, inferences marked. Do not cap findings: a "top 5" silently drops the finding that would have changed the design.

Done when: every finding is in a findings file.

## 8. Design, then stop

Write `design.md`: the problem verbatim and the chosen shape (why rivals lost); the field it copies and what covers each break; the first principle and its tests; the components, grouped by the class of failure each removes, each with its mechanism and evidence; dead ends; open decisions sorted by the stop rule; cost, with the cheaper option rejected; each constraint you accepted, with the test that would remove it and what that test showed (a constraint only read about is untested); build stages, each ending in something the user can use and checked against the running system. Cite every finding and field row, or list it under "Read, not used" with a reason.

Apply the stop rule. If every decision is yours and the goal is confirmed, approve it and send a short note. Otherwise show the design with one recommendation and its evidence per decision, so the answer can be "go", and meanwhile work on what does not depend on it.

Done when: every finding is accounted for, and the design is approved or in front of the user.

## 9. Review the run

A different agent or a fresh session compares, for steps 3–8, what each was meant to do with what it did, and lists each point where the user corrected the run. A step with no section in the run file failed its gate, even if its result appears elsewhere. The output is a proposed edit to this skill, or why none is needed.

## Talking to the user

- Before new work, answer every message since your last reply, or say what defers it.
- Ask only what the stop rule gives them, in their terms, with "if you answer X, I do Y" and one recommendation, not a menu.
- If they do not understand, show a concrete instance rather than rewording.
- Before acting on a sentence that could be a requirement or a bug report, read it back in one line.
- Explain every label or ID; mark what you attribute to them without their words as your inference.

## Example (condensed)

"I have no idea what my nightly data jobs actually do." Gate: no lookup answers it; reading (a) "can't see what happened" → build a run report, (b) "nobody checks the jobs' output" → add checks; different actions, so pathfind. Goal (README): "fresh, correct tables by 7am". Shape (b) wins the independent check: the complaint cites a bad load nobody noticed. Fields: data engineering's *write-audit-publish* (best fit, https://lakefs.io/blog/data-engineering-patterns-write-audit-publish/; breaks where a check has no threshold yet), manufacturing's *jidoka*, aviation's flight recorder, and two more. First principle: "bad data never reaches a published table"; passes the watcher test. Directions: an audit stage per job (go); a dashboard (dead: a better window); alerts alone (dead: still needs a watcher). The audit stage needs paid compute, so the design goes to the user with one recommendation.
