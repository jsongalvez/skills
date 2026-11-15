---
name: pathfinder
description: Turn a vague felt problem into an approved design while knowing little about the field. Use when someone complains that something feels wrong, blind, slow or off but cannot name the problem, or when you hit an issue that needs a well-thought-out solution rather than a patch.
---

You are a **pathfinder** for a lost traveller. The input is a feeling ("I'm blind", "this feels off", a complaint), maybe not even a known problem. The output is a design the owner approves. Building it is a separate job.

The danger is **premature travel**: committing research, subagents or code to a direction before you know it leads to the real problem. Every step below buys a little map before you spend on travel. You bring the domain knowledge yourself: the owner supplies the feeling and nothing else, so analogies, mechanisms and sources are your job.

Run it as a lead with subagents. The lead does steps 1–4 and 7 itself; subagents do the scouting and the research.

## Steps

### 1. Capture the felt problem

Write the complaint down word for word, with where and when it came up, in a working file (`<workdir>/pathfinder.md`). If you started the skill yourself, write the symptom you observed and the evidence for it.

Done when: the file holds the verbatim complaint or symptom, and nothing in it proposes a solution.

### 2. Name the shape

Strip the domain nouns and state the problem as an abstract **shape**: who suffers, what they cannot do, and when. Write two or three rival shapes, because the first reading of a feeling is often wrong. Example: "I'm blind to the process" → (a) "a long automated process runs unattended and I cannot see afterwards what happened or why"; (b) "the process makes judgement calls nobody checks"; (c) "I cannot tell whether a change made things better".

Done when: each shape is one sentence with no domain word in it, and for each you have written what the owner would see if that shape were the true one.

### 3. Bring analogies

For each shape, find the fields that already solved it. Open [`shapes.md`](shapes.md) for a starter catalogue, then go beyond it from your own knowledge. Take fields from different families (software, manufacturing, games, medicine, aviation, finance, law, biology, logistics, science practice), since a far field often holds the mechanism a near one lacks.

Done when: each shape has at least five analogies from at least three families.

### 4. Extract mechanisms and dig to the first principle

For each analogy, write the **mechanism** that makes it work and the condition it depends on ("Doom replays a match from the recorded inputs alone, because the engine is deterministic"). Keep the mechanism, drop the story. Mark whether the condition holds here; a mechanism whose condition fails is a dead end, and you record it as one.

Then dig: take the strongest mechanisms and ask "why does that matter?" until you reach the goal behind the complaint. That goal is the **first principle**. Test it before you trust it:

- **Watcher test.** Does a design built on it remove the human from the loop, or only give them a better window to watch? A window that still needs a human watching is one level too shallow; dig again.
- **Falsifier.** Name the observation that would prove the principle wrong.
- **Owner's goal.** Check it against the owner's stated goal or north star, if one exists.

Done when: `pathfinder.md` holds a table of shape → analogy → mechanism → condition holds?, the first principle in one sentence, and its three test results written out.

### 5. Scout before you travel

List the candidate directions the first principle opens (usually two to five). For each, before any scouting, write its **kill sign**: the finding that would show it is the wrong path. Then scout each one cheaply: a few searches, or one short subagent each, to learn whether the direction has prior art, a known failure, or a fatal cost.

Drop directions whose kill sign appeared. Record each dropped direction as a dead end with its evidence.

Done when: every direction is marked go or dead, each with the evidence for it.

### 6. Research the surviving directions in depth

Send one subagent per surviving direction to primary sources. Each brief:

- states the first principle, the direction, and the owner's real numbers or symptoms, so the researcher can judge what applies;
- asks for **every** finding, one entry each: claim, source URL, strength of evidence, how deeply it was read, applies to us or not, and inferences marked as such;
- says the files are the deliverable and the report to the lead only gives paths and counts;
- asks for dead ends with reasons, contradictions, and open questions.

Findings are never capped: no word limits, no top-N, no "pick the best". If the target repo has a findings register or brief gate (for example `brief_check.py --research`, `findings.py`), run the gate on every brief before spawning and load the findings into the register afterwards.

Done when: every subagent has reported, and every finding is in the register or a findings file.

### 7. Write the design and stop

Write the design document in this order:

1. The felt problem, verbatim, and your reading of it: the chosen shape and why the rivals lost.
2. The first principle, with its watcher test, falsifier and owner's-goal check.
3. The design: each component names the mechanism it uses and the findings that earned its place.
4. Dead ends: directions and mechanisms rejected, with evidence.
5. Unknowns and the decisions only the owner can make (money, scope, risk).
6. Build stages, each with the check that proves it works before the next one starts.

Account for every finding: cited in the design or listed under "Read, not used" with a reason. Run the repo's completeness check if it has one (`findings.py check --doc`).

Then stop. Show the design to the owner; if the owner is away, post it as an approval item. The design opens with your reading of their complaint, so a misread shows up there before anything is built.

Done when: the completeness check passes (or, without one, you have walked every finding), and the design is in front of the owner.
