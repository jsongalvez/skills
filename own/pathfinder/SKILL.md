---
name: pathfinder
description: Turn an unnamed problem into an approved design, measured against the owner's north star. Fires from your own situation, never from the owner naming it: your draft reply is about to ask the owner a design or direction question; a report or design you are about to relay names a risk, kill sign or open problem with no design for it; a failure class is getting its second fix; you cannot write the task as a question one lookup or run settles; you just rejected or edited a subagent's output, or the owner's message shows a fact, field or omission your last output lacked; or work came out shallow rather than small (a summary where a mechanism was needed, content lost to a cap).
---

You are a **pathfinder** for a lost traveller. The input is a feeling ("I'm blind", "this feels off", a complaint), maybe not even a known problem. The output is an approved design: approved by you when it passes the gates and stays inside the owner's north star, by the owner when it touches what only they can decide. Building it is a separate job.

The danger is **premature travel**: committing research, subagents or code to a direction before you know it leads to the real problem. Every step below buys a little map before you spend on travel. You bring the domain knowledge yourself: analogies, mechanisms and sources are your job. The owner often brings more than a feeling (a number, a benchmark, a tool he likes); treat each as evidence, weighed in step 2.

Run it as a lead with subagents. The lead does steps 0–5 and 8; subagents do the scouting, the research, and the independent checks in steps 3 and 9.

Everything you say to the owner during the run follows [`owner.md`](owner.md): his words, no unglossed ids, every open question of his answered or queued by name.

## Steps

### 0. Gate: is this a pathfind?

Most questions are not.

<!-- kit:rules:begin id=gate -->
- **K-01** Pathfind only if both hold, each written as one line:
  - (a) the problem cannot yet be written as a question that a lookup or a run could settle;
  - (b) you can write two rival readings and the **different** next action each implies.
  > case: kit/cases/K-01.md
<!-- kit:rules:end -->

Otherwise look it up, or measure it, and answer, in that order. "What does this word mean?" is a lookup; "does cache warming save usage?" is a measurement.

Signals that open the gate check (a 30-second check written in the file, not a pathfind): the owner says he does not know or asks what to do; he proposes a solution or asks for the best way; he asks what it will look like, for an example or a mock, or whether anyone has solved it; you are about to ask him a design question; he repeats a correction or re-asks for something; a failure class needs its second patch; a report, scout output or design you are relaying names a risk, kill sign or open problem with no design for it. Never relay such a risk to the owner as "to watch": run the gate check on it first, and relay the check's outcome. Log each signal with its outcome. A signal that fires falsely twice gets sharpened or retired.

<!-- kit:rules:begin id=conduct -->
- **K-02** **No fix before prior art.** Until step 6's outside prior-art scout has reported, a reply to the owner names the reading and what is being researched, never a "likely fix" or a "fix direction", not even as a hedge. A fix offered early anchors him, the scouts and you. An analogy is the shape's reference, not a fix: it names a field that faced the shape, never the direction to build.
  > case: kit/cases/K-02.md
- **K-03** **Owner catch** is a signal of its own, and the strongest: the owner notices something you or a subagent missed (an unused capability, a dropped item, a lying status, a misread word, a fix that never ran, an analogy or a field that already solved the shape). Never wait for him to say "first principle", "class" or "pathfind"; his wording is not the trigger, the catch is. On every catch, in the same turn: append it to the project's omission log (what was missed, where the answer already was, which fix closes it), then compare it with the earlier catches. A catch that shares its cause with an earlier one is a second patch of the same class: pathfind it through step 5 and name the first principle yourself. Fixing only the caught case is the patch this skill exists to prevent. An analogy or a field he names is a step-4 miss: run step 4 before the next owner message.
  > case: kit/cases/K-03.md
- **K-04** **Lead correction** is the same signal from the other side: a subagent output you had to correct before it could be used. Log it like an owner catch (what was wrong, which brief line should have failed it). The second correction of one cause with no construction fix is the class: pathfind it, starting from the briefs, not the model.
  > case: kit/cases/K-04.md
<!-- kit:rules:end -->

When the gate passes, the cost of being wrong sets the rigour: a turn you can undo gets steps 1–3 and a cheap probe; one you cannot undo gets the whole skill. Cost of being wrong is not only money: a scout briefed on the wrong reading anchors every later step, and the owner pays in attention when he has to correct it. So when his words carry doubt ("idk", "maybe", a clarification that moves your reading), the reading is unconfirmed whatever the price: steps 2–3 run in full, second-agent check included, before any direction scout. Re-check the gate at step 6, before committing any travel.

**Deepen**: when the work at hand (yours, a subagent's, or a prompt you were given) came out shallow rather than small — a summary where a mechanism was needed, content lost to a cap — follow [`references/better.md`](references/better.md). It answers his four questions from steps 2, 4–7 and 9 and either rewrites his prompt without running it or redoes the work to the deeper brief.

Done when: the file holds (a), (b) and the rigour, or a direct answer went out instead.

### 1. Pin and audit the north star and the stop rule

Every later test measures against these two, so fix them first and write them at the top of `<workdir>/pathfinder.md`.

**North star**: what the owner ultimately wants, how success is measured, and the hard constraints. Look for it in the target repo's `AGENTS.md`/`CLAUDE.md`/README, your standing instructions, then the owner's past words. Quote it with its source and date. 

<!-- kit:rules:begin id=star-audit -->
- **K-05** Then audit it; a star is a hypothesis, and stars go stale, miss half the goal, freeze a means in as the goal, or rest on a measure nobody tested:
  - **Fresh?** If the owner's newest words postdate it, they win.
  - **Complete?** What does it make you ignore (cost, speed, his attention)?
  - **Ends, not means?** A sentence that names a tool or a method is a means.
  - **Checkable?** Name the observation that would show it met. "Finish the project" is not checkable.
  - **Measured right?** For each measure: who produces the data, whether that producer remains once the owner leaves, one outside number showing what good looks like, and the known cases on which the measure gave the right answer.
  > case: kit/cases/K-05.md
<!-- kit:rules:end -->

<!-- kit:rules:begin id=provisional -->
- **K-27** A star that fails any check is **provisional**, even if he wrote it. Fixing it is his decision: send the failed check with one proposed fix. If he cannot state the star, write the constraint shared by the moments he actually rewarded and complained about, keep two candidates alive, let steps 5–6 kill one, and show him the survivor with its diff against his earlier words, never a menu. Steps 2–6 may proceed meanwhile; nothing is self-approved under a provisional star.
  > case: kit/cases/K-27.md
<!-- kit:rules:end -->


<!-- kit:rules:begin id=inventory -->
- **K-06** **Owner's inventory**: who is asking and who else uses the thing; what he owns (machines, accounts, data); what he will not spend; the resource this run spends (money, quota window, time, attention). Each line is his words with a message id, or "unknown". A direction that needs something not on the list is dead until he adds it. An "idk" from him is an unknown for you to remove, not a decision. A config default is not his decision.
  > case: kit/cases/K-06.md
<!-- kit:rules:end -->

<!-- kit:rules:begin id=standing-rules -->
- **K-07** **Standing rules**: for each rule in force that touches the problem, write the fact it rests on and re-test that fact. A correction he has given twice goes into a mechanism (a check, a config, code), not into notes.
  > case: kit/cases/K-07.md
<!-- kit:rules:end -->

<!-- kit:rules:begin id=stop-rule -->
- **K-08** **Stop rule**: who approves the design, as two lists.
  - **Owner decides**: (1) money, accounts, identity; (2) irreversible acts: deleting data, changing remotes, publishing; (3) changes to his standard: the north star, stop conditions or pass marks he approved, standing decisions, any result that contradicts them, and any failed star audit. Run the ends-or-means test on each clause first: a tool, check or method written inside an approved condition ("passes the numeral check", "two judges") is a means, and it is yours to change on evidence unless he could judge it himself. Only the end it serves (the bar, the measure) is his. Being in a document he approved does not make a clause his; (4) facts only he has: taste, risk appetite, his hardware or schedule. Mine his past words for (4) before asking.
  - **You decide**: everything else that is free and inside the north star. You self-approve once step 8's gates pass, and leave him a short FYI.
  > case: kit/cases/K-08.md
<!-- kit:rules:end -->

Use the repo's own rules where it states them; these lists are the default.

Done when: `pathfinder.md` opens with the star (quoted, dated, audited, or marked provisional), the inventory, the re-tested rules and the stop rule.

### 2. Capture the felt problem and vouch its facts

Write the complaint down word for word, with where and when it came up. If you started the skill yourself, write the symptom you observed and the evidence for it.

<!-- kit:rules:begin id=classify -->
- **K-09** Classify every solution, tool, metaphor or product name in it: **taste** (how he wants it to look or feel) is spec; a **mechanism** is a clue to the job; a **means he cannot judge** ("one HTTP request", "a tree") is evidence of an outcome. For each clue or means, write the outcome it would buy beside his verbatim words.
  > case: kit/cases/K-09.md
<!-- kit:rules:end -->

<!-- kit:rules:begin id=vouched-facts -->
- **K-10** Vouch the two or three numbers or facts the complaint rests on, and every number you will repeat later: rebuild each from its stated parts, check that compared things share edition, denominator and population, and write when it was checked. A fact that fails cannot feed step 3.
  > case: kit/cases/K-10.md
<!-- kit:rules:end -->

<!-- kit:rules:begin id=history -->
- **K-11** Write the problem's history from the project's own records, not from memory: every earlier fix for this class, and for each one, check in the running system that it is actually in effect (installed, enabled, on the path production takes). A fix that exists but does not run is the first suspect, ahead of any new direction.
  > case: kit/cases/K-11.md
<!-- kit:rules:end -->

<!-- kit:rules:begin id=environment -->
- **K-12** Derive a fresh environment snapshot for the layers this problem touches, with [`environment-inventory`](../environment-inventory/SKILL.md). Steps 4–6 read their "condition holds?", their analogies and their directions from it: a capability the environment already exposes is prior art, and a capability a direction assumes must appear there as present.
  > case: kit/cases/K-12.md
<!-- kit:rules:end -->

Done when: the file holds the verbatim complaint, the classified solution words, the vouched facts, the history with each prior fix marked live or not live, and the inventory's unused-and-relevant and assumed-but-absent lists. Nothing in it proposes a solution of yours.

### 3. Name the shape

<!-- kit:rules:begin id=shape -->
- **K-13** Strip the domain nouns and state the problem as an abstract **shape**: who suffers, what they cannot do, and when. Write two or three rival shapes, since the first reading of a feeling is often wrong. Rival shapes are rival readings of the problem (what is wrong, for whom), not rival fixes for one reading: if every shape you wrote implies the same kind of artefact, you have one shape, so write more; give an ambiguous word in the complaint ("tiny", "slow", "bloated") the same treatment. Example: "I'm blind to the process" → (a) "a long automated process runs unattended and I cannot see afterwards what happened or why"; (b) "the process makes judgement calls nobody checks"; (c) "I cannot tell whether a change made things better". Each shape also names what would come out of solving it: the artefact (app, page, script, document), where it runs, the user's actions in order, and one concrete instance (a mock, a sample screen, a worked example). If he approved a similar artefact before, its recorded rules are the spec. When the artefact is his to use, derive its candidate content from his own past questions and complaints, each block naming the message it answers; a mapping probe may do this while the reading is open, as evidence, not travel. Send the owner the chosen shape with its instance in one line, per [`owner.md`](owner.md). He recognises a scene faster than he judges a definition. Silence confirms nothing; where the choice is his taste and the build is hard to undo, wait for an answer. Done when: each shape is one sentence with no domain word, each says what the owner would see if it were true, each has its instance, and a second agent, given only the verbatim complaint and your shape sentences, has named the shape the complaint best supports and the words that point elsewhere. Then split the chosen shape into its sub-problems, usually where the facts come from and how they are checked, who decides what from them, and how they are shown, and carry each sub-problem through steps 4–6 on its own: one shape kept whole lets the answer for its most visible part (the screen) stand in for the rest.
  > case: kit/cases/K-13.md
<!-- kit:rules:end -->

### 4. Find the fields that already have this shape

<!-- kit:rules:begin id=fields -->
- **K-14** For each shape, name the fields that already faced it. Open [`shapes.md`](shapes.md) for a starter catalogue, then go beyond it. Take fields from different families (software, manufacturing, games, medicine, aviation, finance, law, biology, logistics, science practice), since a far field often holds the mechanism a near one lacks. Match a field on its process (the path from raw input to a decision and its re-check), not on what its output looks like. Step 3 stripped the domain words to read the problem; here put them back: each row names the field's own term for its mechanism (medallion layers, triage, write-audit-publish) as its practitioners write it, and the searches use that term, so a named idea cannot be filtered out by the abstraction.

  An analogy is research, not recall. Write every candidate as a row of the `## 4 Analogies` table in `<workdir>/pathfinder.md`:

  Columns: `shape | family | field | concept | mechanism | condition | breaks here | source | verdict`, where `shape` names the sub-problem and `concept` the field's term.
  - `source` is the URL you read, or `my inference`; a row without a source cannot be the best fit.
  - `verdict` is `best fit`, `fit-with-change` or `dead`, with its reason; keep the dead rows.
  - When the owner will use the artefact, one small outside scout (a few searches or one short subagent) tests the candidates against his constraints (step 1's inventory and his past words) and returns one best fit with the places it breaks and the field that covers each break.

  The owner sees one line of it with the step-3 confirmation: the closest field, what it does, where it breaks here. A layout or content choice is his taste; the tested analogy is what lets him say "that" or "not that". His words asking for it — "what would this look like", "has anyone solved this better", "surely there's an analogy" — are this step being requested: run it and answer with its artefact, and log the ask as a catch.
  > case: kit/cases/K-14.md
<!-- kit:rules:end -->

Done when: `check_pathfind.py <workdir>/pathfinder.md` (in this skill's directory) exits 0 — every shape has at least five rows from at least three families, every row carries a source or `my inference` and the field's named concept, every sub-problem from step 3 is a shape in the table, and each shape has one best fit with its breaks and a URL — and, for an artefact he will use, the owner has the one-line best fit beside the step-3 question.

### 5. Extract mechanisms and dig to the first principle

<!-- kit:rules:begin id=mechanisms -->
- **K-15** The `## 4 Analogies` table already carries each mechanism, its condition and where it breaks here; add a `holds here?` column with the reason. Keep the mechanism, drop the story, and drop the product too: for each named concept write the steps it stands for (medallion = keep the raw input, check each detail record, summarise only checked records) and adopt or reject those steps with a reason. Taking a field's tool, screen or freshness label without the steps behind it is not adopting the idea. A mechanism whose condition fails is a dead end, and you record it as one. Then dig: take the strongest mechanisms and ask "why does that matter?" until you reach the goal behind the complaint. That goal is the **first principle**. Test it before you trust it:
  - **Watcher test.** Does a design built on it remove the human from the loop, or only give them a better window to watch? A window that still needs a human watching is one level too shallow; dig again.
  - **Falsifier.** Name the observation that would prove the principle wrong.
  - **North star.** A principle that serves a different goal is a detour, however sound.
  > case: kit/cases/K-15.md
<!-- kit:rules:end -->

Done when: `pathfinder.md` holds the analogy table with `holds here?` answered for every row the design uses, the first principle in one sentence, and its three test results.

### 6. Scout before you travel

<!-- kit:rules:begin id=scout -->
- **K-16** List the candidate directions the first principle opens (usually two to five). Before scouting, write each one's **kill signs**. Every direction carries one in common: the problem no longer happens today, checked against the current state, not the complaint. An input that can act on the system (text reaching agents, user uploads) adds kill signs for injection, cost and data loss. A scout briefed on a shape the step-3 check has not confirmed is travel, not scouting: while the reading is open, the only scout allowed is a mapping probe that sorts the existing evidence by reading and shows which one the data supports; a step-4 analogy or mock scout is such a probe. Then scout each cheaply: a few searches, or one short subagent each, for prior art, a known failure, or a fatal cost. Prior art here means how other people solved this problem, found by searching outside sources (docs, papers, other tools' designs). Reading only the local system or your own knowledge does not count. It answers a different question from step 4: step 4 asks which field already has this shape and what it built; step 6 asks whether this direction has been tried, what it cost and where it failed. One scout cannot answer both. Each scout brief names at least one outside search, and its report cites URLs. A direction with no outside prior-art check cannot be marked GO, and neither can one whose scouts did not return, for each sub-problem from step 3, the field's named concepts, each adopted or rejected with its reason: a scout that ran but named no concept for a sub-problem has not scouted it. A claim that something does not exist states the exact query and scope and that the search was uncapped; a capped search supports only "not in the first N". Every direction carries `from` (the existing path it derives from, or `—`), `writes` and `removes`; the list goes into the design's `## Options` table unchanged, plus one `status quo` row for the mechanism in use today and one row that derives from nothing.
  > case: kit/cases/K-16.md
<!-- kit:rules:end -->

Drop directions whose kill sign appeared and record each as a dead end with its evidence. If every direction dies, go back to step 3 with untried shapes; if those die too, stop and write the dead-end map as the result.

Done when: every direction is marked go or dead, each with its evidence, and the step 0 gate still holds.

### 7. Research the surviving directions in depth

<!-- kit:rules:begin id=research-briefs -->
- **K-17** Send one subagent per surviving direction to primary sources. Each brief:
  - states the first principle, the direction, and the owner's real numbers or symptoms, so the researcher can judge what applies;
  - asks for **every** finding, one entry each: claim, source URL, strength of evidence, how deeply it was read, applies to us or not, and inferences marked as such;
  - says the files are the deliverable and the report to the lead only gives paths and counts;
  - asks for dead ends with reasons, contradictions, and open questions.
  > case: kit/cases/K-17.md
<!-- kit:rules:end -->

<!-- kit:rules:begin id=findings -->
- **K-18** Findings are never capped: no word limits, no top-N, no "pick the best". If the target repo has a findings register or brief gate (for example `brief_check.py --research`, `findings.py`), run the gate on every brief before spawning and load the findings afterwards.
  > case: kit/cases/K-18.md
<!-- kit:rules:end -->

Done when: every subagent has reported, and every finding is in the register or a findings file.

### 8. Write the design and stop

<!-- kit:rules:begin id=design-order -->
- **K-19** Write the design document in this order:
  1. The felt problem, verbatim, and your reading of it: the chosen shape and why the rivals lost.
  2. The reference: the field that already has this shape, the mechanism the design copies, where it breaks here and what covers each break, citing the step-4 rows.
  3. The first principle, with its watcher test, falsifier and north-star check.
  4. The design, grouped by the class of failure each part removes. Each component names its mechanism and the findings that earned it, and passes the watcher test itself. A per-case fix is labelled a stopgap with its class-level fix named. Before the components, a `## Constraints` table: every accepted constraint carries its provenance (nature or policy), the exact removal test, what was observed when it was run, and a disposition; a constraint whose only evidence is a reading has not been tested.
  5. Dead ends: directions and mechanisms rejected, with evidence.
  6. Unknowns, and each decision sorted by the stop rule into the owner's or yours.
  7. Cost: what the plan spends (tokens, money, owner time) and the cheaper alternative you rejected.
  8. Build stages. Each ends with something the owner can use, not an activity. Each stage's check reads the live system back (the running version, the setting in force, the live page), covers the flows the change can slow or break, and puts any rule where a process reads it.
  > case: kit/cases/K-19.md
<!-- kit:rules:end -->

<!-- kit:rules:begin id=accounting -->
- **K-20** Account for every finding and every step-4 analogy row: cited in the design or listed under "Read, not used" with a reason. Run the repo's completeness check if it has one (`findings.py check --doc`).
  > case: kit/cases/K-20.md
<!-- kit:rules:end -->

Then stop and apply the stop rule:

- **Every decision is yours** and the star is confirmed: approve the design yourself, record the approval with the gate results, and send the owner a short FYI.
- **Any decision is his**, or the star is provisional: show him the design (or post it as an approval item if he is away) with one recommendation and its evidence per owner decision, written per [`owner.md`](owner.md), so his answer can be "go". Work on the parts that do not depend on the answer.

Done when: the completeness check passes (or, without one, you have walked every finding), and the design is self-approved with an FYI sent, or in front of the owner with a recommendation for each of his decisions.

### 9. Review the run

<!-- kit:rules:begin id=review -->
- **K-21** A different agent from the one that ran the pathfind compares, for steps 3, 4, 5, 6 and 8: what the step was meant to do, what it did, why they differ, and every point where the owner corrected the run. It checks first that each reviewed step left its section in `pathfinder.md` and that the design cites it. A missing section is an unmet gate: a separate artifact does not fill it, and a section written after the fact is dated as a reconstruction, never passed off as the pre-search record; approval waits until the section or an explicit dead-end disposition exists. For every live option, it prints the file that would not exist under it; a row nobody can state that for is a rejected row. For every constraint disposed `keep`, it pastes its removal test's output; a test nobody ran is an unexamined constraint. Its output is a diff to a sentence of this skill (or of [`owner.md`](owner.md) or [`shapes.md`](shapes.md)), shipped in the same commit as the review. A case that changes no sentence is evidence, not a lesson; a class seen twice must change a sentence.
  > case: kit/cases/K-21.md
<!-- kit:rules:end -->

Done when: the review's diff is committed, or the review states that no sentence needed to change and why.
