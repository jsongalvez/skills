---
name: retrospective
description: Use to review past sessions for waste and missed skills, to work through a review report nobody has acted on, to turn a repeated miss or an outside idea into code, a hook, or a skill edit, and to write, merge, or prune skills and agent instructions such as AGENTS.md. Reads session logs without changing them, and needs no separate records.
---

# Retrospective

Look at what agents really did, find the waste and the repeated misses, and fix each one where it will stop happening. Fix what let the agent go wrong. The next agent will not remember a scolding.

To write or restructure a skill, an `AGENTS.md`, or a workflow, or to use an idea from outside, go straight to [references/authoring.md](references/authoring.md).

## 1. Get the facts

Run `skills-digest`. It reads the last day of Claude Code, pi, and Antigravity sessions on this machine and prints spending, failures, the user's own messages, and how often each skill was opened, with the log line behind each. `skills-digest --days 7` covers a week, and `--help` lists the rest, including other log locations. If the command is missing, run `digest.py` in the `scripts` folder next to this file. If you cannot run commands, read the newest log files directly. If there are no logs you can read, work from what you can see and say so.

It counts and does not judge. Read the log lines before you decide what a number means. Digests quote the user, so keep them out of every repo.

If there is an earlier report, first check each of its fixes: gone, back again, or cannot tell.

## 2. Weigh spending against results

Take the most expensive sessions and every one that failed or stopped. For each, set what it cost beside what came of it: an accepted result, a decision, a change that landed. Look for high cost with little to show, a cheaper way that was there, output nobody read, a stop nobody could resume, and the user having to say the same thing twice.

## 3. Check the skills

For each skill whose moment came up, was it opened and followed, opened with a step skipped, or not opened? Zero opens can mean a skill is useless or that nobody could find it, so look for the moments it was meant for. A correction from the user points to a miss. It is not a grade.

## 4. Two strikes before you change a skill

- **First time:** fix the cause in the project where it happened, in code, types, tests, or a hook. Note it in that project, not in the repo these skills come from, which is public. Do not edit a skill. Rules added for one-off events pile up, and every later reader pays for them.
- **Same kind again:** find out why it repeated.
  - **The skill was not opened:** sharpen its row in the [router](../principles/SKILL.md) and its `description`, using words that fit the moment it was needed.
  - **It was opened but unclear, or lacked the rule:** edit that one skill. If a machine could check the rule, [enforce it](../diagnose/SKILL.md) in code instead.

Say in the commit message what kind of failure it was and why the rule changed. `git log -p` on a skill's file is then its whole history, and no other ledger is needed.

## 5. Act, or leave it ready

With the user present, make the changes that can be undone and [ask about the rest](../principles/SKILL.md). In a scheduled run with nobody there, change nothing, because nobody would see the change before other agents rely on it. Write the report and list the fixes. When you find a report nobody has worked through, close every item in it as done, dropped with a reason, or needing the user.

## When a new model arrives, or every few months

Read each skill as if for the first time. Delete rules the current model follows without being told, and skills whose moment never came. Keep safety rules, decisions the user made, and facts nobody could guess. Search for whatever links to a rule before you remove it. Finding nothing to delete is a fine result. Git keeps the old text.

## Done when

- The expensive, failed, and stopped sessions each have a cost, a result, and the log line behind it, or you said which logs you could not read.
- Every miss is treated as a first or a repeated one, and is either fixed in one place or listed for someone who can.
- Earlier fixes were checked, and nothing private was copied into a repo.
