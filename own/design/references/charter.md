# Project charter

A charter says what a project is for, what it refuses, and who can change that. With one, nobody argues the same values again on every change, and a newcomer can tell a good change from an off-mission one that happens to pass the tests.

Use this when asked to write or check a charter, or when direction matters in a project that has none. Skip it for single fixes.

## 1. Find its one home

Use what exists, in this order: `VISION.md`; a vision or charter section in `STRATEGY.md`; `Goal:` and `Avoid:` lines in `AGENTS.md`. If there is none, propose the place the project's agents already read.

If an approved charter exists, propose line edits based on what has happened since its approval date. Do not rewrite it. Approval looks like `<!-- charter: author-approved YYYY-MM-DD -->`, or `<!-- vision: author-approved YYYY-MM-DD -->` in older files. Link rules that already live elsewhere instead of copying them.

## 2. Read what the project has actually valued

Look at the README, what it has refused, and many merged pull requests and commits with their descriptions, not just the latest one. Tie each principle to a pull request, commit, or file. A value with no evidence is a platitude.

If the project has no history, say so and invent nothing. Go straight to step 4 and use hard cases to find out what the user wants.

## 3. Write it short enough to read in one sitting

- **Identity:** what it is, who it is for, what it owns.
- **Goal and phase:** the final goal, what the project is doing now, and what must be true, and decided by whom, before it scales up.
- **Who decides what:** what an agent may decide alone, and what needs the owner. Scope, phase, spending, custody of data, outside commitments, and the charter itself normally need the owner.
- **Accept and refuse:** tests concrete enough that a newcomer reaches the same answer without asking.

Each rule should prevent its own kind of mistake. If removing a rule would change no decision, remove it.

## 4. Try it on hard cases

Write cases where the answer is not obvious: a tempting feature that is off-mission, two principles in conflict, a slippery slope, scaling too early. Argue both sides fairly. Delete the ones with an obvious answer. Ask for a verdict on each: in, out, or it depends, and why.

## 5. Get approval, then write

- Do not write or stamp the file until the owner approves. Silence is not approval.
- Fold the reasons into the text. Do not commit the questions and answers. Report one line per verdict saying what it changed.
- In a shared file, leave every other section exactly as it was. List duplicates you found elsewhere and change them only if the owner agrees.
- Judge later changes against the charter separately from the test results. Passing tests do not make an off-mission change acceptable.

## Done when

Every rule prevents a distinct mistake and points to evidence or to a verdict from the owner, the hard cases have answers, and the approved text sits in one place with its approval date.
