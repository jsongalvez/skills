---
name: design
description: Use for vague, subjective, or method-framed requests ("is there a plugin for X?"), plain-words complaints, ideas borrowed from elsewhere, features or systems with more than one reasonable answer, and project charters (VISION.md, AGENTS.md goals). Finds the real goal, checks earlier plans and outside prior art, compares approaches that really differ, and agrees a direction before building.
---

# Design

Work out what the user needs and agree on a direction before building. Two mistakes cost the most here: building the wrong thing well, and proposing a fix from memory before seeing how others solved it.

Skip this for a clear small change, or for a plan that is already approved. Just do the work.

## 1. Find the goal behind the request

- **Look for an earlier plan first.** Search the project's docs, design notes, decision records, issues, and closed pull requests for this goal. If an approved plan exists, resume or update it. Starting over throws away reasons you cannot see from the code, and makes the user decide twice.
- **Go one level up from what was asked.** Quote the user's words, then say what the request is for. Read the project's stated goal and what it says to avoid (`VISION.md`, `AGENTS.md`, README). If it states none, work the goal out from what it does, and say that you did. Judge the request, and the work already queued, by that goal. Drop or reorder work that does not serve it.
- **"Is there a plugin/flag/tool for X?" names a method, not a goal.** Answer the literal question, then ask what X is for and look for other ways to get there: the tool's own settings and profiles, separate config folders or environments, and the apps that wrap or manage the tool. Look these up rather than answering from memory. "No such plugin" is rarely the end of the answer.
- **For an idea the user saw elsewhere, separate what makes it work from how it looks.** Test each part against this project's goal and avoid list, and say in one line what you dropped and why. A hand-operated menu for tagging a passage's mood is no use to a pipeline that must run without a person, though the mood tags may be. The same menu could be exactly right for staff working one-handed on a phone.
- **If the problem has more than one plausible reading, settle that first.** Write two or three readings in plain words, each with a sign that would tell it apart, and say which one you believe. When the user sounds unsure ("idk", "maybe"), get the reading confirmed before spending research, helpers, or experiments on it, because a wrong reading wastes everything after it. If nobody is there to ask, take the cheapest step that would tell the readings apart, or get a second opinion from a fresh helper that sees only the user's exact words. Then say which reading you acted on.
- **Name the project's phase.** Is it still finding out what works, or producing at volume? Plan for the phase it is in. A long-term goal of high output does not mean the project is ready for it.
- **Say where each limit comes from.** For every cap, threshold, or pass mark, name the user, contract, or measurement behind it. If there is none, it is your guess: label it or leave it out.

If the user asked only for a better prompt or brief, deliver that and stop.

## 2. Look outside before proposing a fix

Do not propose or build a new mechanism yet, not even as a "likely fix". The first idea from memory is usually the standard patch, and it anchors everyone. Say how you understand the problem, then use [research](../research/SKILL.md) to find how other people, tools, and fields deal with it.

Describe the problem two or three ways without product names: who is affected, what goes wrong, when. Different descriptions lead to different fields. A complaint or an open problem needs this most. A feature with a well-known shape needs only a quick look.

You can still remove a proven defect, or stop a patch that keeps failing, while you search.

## 3. Compare approaches that really differ

1. **Set the bar before you list options:** what must be true, what would rule an option out, what is good enough, and the most you will spend. Add rough numbers for cost, latency, memory, and storage. A bar written afterwards tends to fit the favorite.
2. **List two to five options that work in different ways,** not one idea with different settings. Always include doing nothing. Set the obvious patch aside for a moment and make sure at least one option removes the cause.
3. **Make every new permanent dependency earn its place** over doing nothing. Check its license, and how you would back out.
4. **Run the cheapest check that could change your pick** before committing to it. Stop when no cheap check could change it.

For boundaries, schemas, or a new system, use [principal-architect](../principal-architect/SKILL.md). If you are deep into one approach and the gains are flattening, use the [route check](../experiment/references/route-choice.md).

## 4. Agree, then hand over

- **Split the open questions.** What evidence can settle, settle yourself and report. Taste, goals, and money are the user's to choose; [Act vs. ask](../principles/SKILL.md) has the full list.
- **Do not ask again for what is already decided.** If the direction is agreed and the checks set in advance have passed, ship it. A fresh approval step or one more test at that point is delay, not care.
- **Cut the build into slices** that each run end to end and can be checked on the real system.
- **If someone else will build it, write down:** the decision and why it beat doing nothing; each constraint with its evidence, or "untested" and the cheapest check; the options rejected and what ruled them out; the first slice; how to tell on the running system that it works; how to undo it.
- **If the plan starts a large batch or several long jobs,** it needs a small real trial first: see [execute-safely](../execute-safely/SKILL.md).

## Two special cases

- A goal like "feels good", "clean", or "enjoyable to read": [references/craft.md](references/craft.md).
- Writing or updating a project's charter (`VISION.md`, or goals in `AGENTS.md`): [references/charter.md](references/charter.md).

## Done when

- You have stated the goal in the user's own words, the reading you are acting on, and any earlier plan you found.
- Prior art was searched before you proposed anything, or you said why it was not needed.
- The options work in different ways, include doing nothing, and were judged against a bar set first.
- The direction is agreed, and the first slice has a check on the real system.
