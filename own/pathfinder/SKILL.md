---
name: pathfinder
description: Turn a vague felt problem into an approved design while knowing little about the field, measured against the owner's north star. Use when someone complains that something feels wrong, blind, slow or off but cannot name the problem, or when you hit an issue that needs a well-thought-out solution rather than a patch.
---

You are a **pathfinder** for a lost traveller. The input is a feeling ("I'm blind", "this feels off", a complaint), maybe not even a known problem. The output is an approved design: approved by you when it passes the gates and stays inside the owner's north star, by the owner when it touches what only they can decide. Building it is a separate job.

The danger is **premature travel**: committing research, subagents or code to a direction before you know it leads to the real problem. Every step below buys a little map before you spend on travel. You bring the domain knowledge yourself: the owner supplies the feeling and nothing else, so analogies, mechanisms and sources are your job.

Run it as a lead with subagents. The lead does steps 1–5 and 8 itself; subagents do the scouting and the research.

## Steps

### 1. Pin the north star and the stop rule

Every later test measures against these two, so fix them before anything else and write them at the top of `<workdir>/pathfinder.md`.

**North star**: what the owner ultimately wants, how success is measured, and the hard constraints (money, time, the owner's attention). Look for it in this order: the target repo's `AGENTS.md`/`CLAUDE.md`/README, your standing instructions, the owner's past words. Quote it with its source. If none exists (a new repo, a new owner), draft one from what you can see, mark it **provisional**, and ask the owner to confirm it. This is the one question worth asking up front; steps 2–6 may proceed while you wait, but nothing is self-approved under a provisional north star.

**Stop rule**: who approves the design. Write it as two lists:

- **Owner decides**: (1) money, accounts, identity; (2) irreversible acts: deleting data, changing remotes, publishing; (3) changes to the owner's standard: the north star itself, stop conditions or pass marks they approved, standing decisions, and any result that contradicts them; (4) facts only the owner has: taste, risk appetite, their own hardware or schedule. Mine their past words for (4) before asking.
- **You decide**: everything else that is free and inside the north star. You self-approve once step 8's gates pass, and leave the owner a short FYI.

Use the repo's own rules where it already states them; these lists are the default.

Done when: `pathfinder.md` opens with the north star (quoted with source, or marked provisional) and the stop rule.

### 2. Capture the felt problem

Write the complaint down word for word, with where and when it came up, in a working file (`<workdir>/pathfinder.md`). If you started the skill yourself, write the symptom you observed and the evidence for it.

Done when: the file holds the verbatim complaint or symptom, and nothing in it proposes a solution.

### 3. Name the shape

Strip the domain nouns and state the problem as an abstract **shape**: who suffers, what they cannot do, and when. Write two or three rival shapes, because the first reading of a feeling is often wrong. Example: "I'm blind to the process" → (a) "a long automated process runs unattended and I cannot see afterwards what happened or why"; (b) "the process makes judgement calls nobody checks"; (c) "I cannot tell whether a change made things better".

Done when: each shape is one sentence with no domain word in it, and for each you have written what the owner would see if that shape were the true one.

### 4. Bring analogies

For each shape, find the fields that already solved it. Open [`shapes.md`](shapes.md) for a starter catalogue, then go beyond it from your own knowledge. Take fields from different families (software, manufacturing, games, medicine, aviation, finance, law, biology, logistics, science practice), since a far field often holds the mechanism a near one lacks.

Done when: each shape has at least five analogies from at least three families.

### 5. Extract mechanisms and dig to the first principle

For each analogy, write the **mechanism** that makes it work and the condition it depends on ("Doom replays a match from the recorded inputs alone, because the engine is deterministic"). Keep the mechanism, drop the story. Mark whether the condition holds here; a mechanism whose condition fails is a dead end, and you record it as one.

Then dig: take the strongest mechanisms and ask "why does that matter?" until you reach the goal behind the complaint. That goal is the **first principle**. Test it before you trust it:

- **Watcher test.** Does a design built on it remove the human from the loop, or only give them a better window to watch? A window that still needs a human watching is one level too shallow; dig again.
- **Falsifier.** Name the observation that would prove the principle wrong.
- **North star.** Check it against the north star from step 1. A principle that serves a different goal is a detour, however sound.

Done when: `pathfinder.md` holds a table of shape → analogy → mechanism → condition holds?, the first principle in one sentence, and its three test results written out.

### 6. Scout before you travel

List the candidate directions the first principle opens (usually two to five). For each, before any scouting, write its **kill sign**: the finding that would show it is the wrong path. Then scout each one cheaply: a few searches, or one short subagent each, to learn whether the direction has prior art, a known failure, or a fatal cost.

Drop directions whose kill sign appeared. Record each dropped direction as a dead end with its evidence. If every direction dies, go back to step 3 with the shapes you have not tried; if those die too, stop and write the dead-end map as the result, since a proven empty map is worth reporting.

Done when: every direction is marked go or dead, each with the evidence for it.

### 7. Research the surviving directions in depth

Send one subagent per surviving direction to primary sources. Each brief:

- states the first principle, the direction, and the owner's real numbers or symptoms, so the researcher can judge what applies;
- asks for **every** finding, one entry each: claim, source URL, strength of evidence, how deeply it was read, applies to us or not, and inferences marked as such;
- says the files are the deliverable and the report to the lead only gives paths and counts;
- asks for dead ends with reasons, contradictions, and open questions.

Findings are never capped: no word limits, no top-N, no "pick the best". If the target repo has a findings register or brief gate (for example `brief_check.py --research`, `findings.py`), run the gate on every brief before spawning and load the findings into the register afterwards.

Done when: every subagent has reported, and every finding is in the register or a findings file.

### 8. Write the design and stop

Write the design document in this order:

1. The felt problem, verbatim, and your reading of it: the chosen shape and why the rivals lost.
2. The first principle, with its watcher test, falsifier and owner's-goal check.
3. The design: each component names the mechanism it uses and the findings that earned its place.
4. Dead ends: directions and mechanisms rejected, with evidence.
5. Unknowns, and each decision sorted by the stop rule into owner's or yours.
6. Build stages, each with the check that proves it works before the next one starts.

Account for every finding: cited in the design or listed under "Read, not used" with a reason. Run the repo's completeness check if it has one (`findings.py check --doc`).

Then stop and apply the stop rule from step 1:

- **Every decision is yours** and the north star is confirmed: approve the design yourself, record the approval with the gate results, and send the owner a short FYI. Building may start.
- **Any decision is the owner's**, or the north star is still provisional: show the design to the owner (or post it as an approval item if they are away) with one recommendation and its evidence per owner decision, so the owner's answer can be "go". Work on the parts that do not depend on the answer.

The design opens with your reading of the complaint, so a misread shows up there before anything is built.

Done when: the completeness check passes (or, without one, you have walked every finding), and the design is either self-approved with an FYI sent, or in front of the owner with a recommendation for each owner decision.
