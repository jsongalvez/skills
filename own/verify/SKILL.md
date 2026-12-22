---
name: verify
description: Use to prove that a fix or invariant really holds; to find every real caller before changing or deleting something shared; to audit a diff, claim, or agent report; to triage review comments; and to clean up code, docs, or config without deleting what matters. Keeps the work to what the request needs and the proof to what the change can affect.
---

# Verify

Prove that the change works for everything that really uses it, with no more work than that takes.

Skip this for a small local edit that nothing else uses. Make it, run its check, and stop.

## 1. Decide what must be true before you look at fixes

Write down the outcome asked for, what must not break, and the smallest check that would show both. Then test every planned edit, guard, test, option, and review comment with one question: **if I leave this out, is the outcome or a promise broken or unproven, on input that really occurs?**

- **No:** drop it in one line, with no follow-up ticket. That covers "in case we need it later", nearby refactors, and tests for input an earlier check already rejects. (In an [architecture review](../principal-architect/SKILL.md), looking for things to delete is the job itself.)
- **Yes:** do it, even if the reviewer called it a nit. The label does not decide; the broken promise does.

A one-line fix stays one line. Add a permanent test only for a failure that would cost something and that the design cannot rule out.

Before you finish, look for three kinds of tangle in what you touched: special cases bolted onto a shared path, wrappers that only pass a call along, and one logical change spread over places that can end up half done.

## 2. Find everything that uses a shared thing

Before you rename, delete, or change a shared value, path, format, or setting:

- **Look past this file and this language:** scheduled jobs, hooks, scripts, docs, other repos, dashboards, and data already stored in the old shape. "Unused in this file" does not mean unused.
- **Text search misses programs that load a different copy** because they start in another folder. When a value is read from a path, prove what each program really loads: [references/caller-reach.md](references/caller-reach.md).
- **Keep one home.** Point everything at it and delete the copies in the same change. A replacement is not finished while the old version still runs: move every caller, then remove it. The exception is something you cannot move yourself, such as data still stored in the old shape or a released client outside your control. Keep one path for it, and write down what has to happen before that path can go.
- **Leave nothing that exists only on one machine.** A scheduled job or a setting you changed by hand goes into the repo as a script or config. A trap you hit goes into the test setup, the script, or the docs, where the next person will meet it. A note in your reply disappears.

## 3. Prove it, and prove the proof can fail

- **Use the real path.** Exit code 0, a 200 response, and green tests show only what they check. A mock shows something about the code that calls it, and nothing about what it replaced.
- **Break it on purpose.** Remove the fix or the guard in a scratch copy and watch the check fail for the reason you expected, then put it back. A check that cannot fail proves nothing.
- **State the rule before you write the test, and keep its wording.** If it cannot be met, say so. Do not quietly test something weaker.
- **Say how strong each proof is:** read in the code, run on test data, run on the real system, or not checked. Never report one as another.
- **If there is no source to read,** run your version and the original on the same input and compare the results. Keep what you observed apart from what you guessed.
- **Match the effort to the risk.** Simple reads and writes need good types and one end-to-end run. State that changes over several steps needs a test that generates many orders of those steps and runs them against the real storage. Concurrency, money, and permissions may be worth a formal model: [references/formal-models.md](references/formal-models.md).
- **A proof belongs to the commit it ran on.** After a repair, check again only what that repair can affect. Rerunning a long unrelated suite proves nothing new.

## 4. Audit someone else's change or claim

Read the diff, logs, and output before the author's explanation or earlier reviews, and write down your own verdict first. Once you have read a good story it is hard to see the gap.

**Look for weakened promises:** a raised limit, a removed test case or role, a skipped check, a bypassed layer, or a "must" that became "may". Green tests and a tidy commit message do not excuse any of them. Block the change and list every one.

For a large or risky change, a security or money rule, or a report you have to rely on: [references/audit.md](references/audit.md).

## 5. Clean up without losing what matters

- **Check each statement against how things are now.** Fix or remove what is false: a moved path, a retired tool, a setting nothing reads, a rule the user has since changed. Correct the file itself, not only your own use of it, or the next reader is misled again.
- **Never tidy away** a decision the user made, a safety or billing limit, or the reason something is the way it is. "Nobody has mentioned it lately" is not evidence that it is out of date.
- **Put a new rule where everyone it applies to will meet it.** If a machine can check it, [enforce it there](../diagnose/SKILL.md) instead of writing it down.

## Done when

- Every item you kept names the outcome or promise it serves, and you have stopped adding.
- Every real user of a shared thing was found, moved, and checked. The old copies are gone, or the one that had to stay is written down.
- The check failed when you broke the thing, passes now, and is reported at its true strength.
