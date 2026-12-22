---
name: diagnose
description: Use for unknown root causes, repeated failed fixes, flaky or polluted state, failing CI, and deciding where to enforce a rule, or before telling the user something is impossible, paid-only, or needs them to do it by hand. Reproduces on clean state, isolates the cause, stops symptom patching, and fixes the whole class of failure where it can be enforced.
---

# Diagnose

Find the real cause, then fix the kind of failure rather than the one instance.

Skip this when the cause is in plain sight, such as an error naming a file that was just renamed. Fix it and run it.

## 1. Reproduce it on clean state

- **Rule out leftovers first.** Old database rows, temp folders, locks, environment variables, or another job on the same machine can cause a failure or hide one. Reproduce in a fresh, separate place.
- **Find the first thing that went wrong.** Shrink to the smallest failing input, then find the earliest point where what happened differs from what should have. In CI, read the job log and take the first real error, not the last one.
- **Test your detector.** It should fire on a known bad case and stay quiet on a good one. A noisy check that finds nothing has told you nothing. The same goes for a judge or metric you are about to blame something on.
- **Read traces and crash dumps with the symbols and commit of the build that made them.** A function with the same name in your checkout may not be the same code.

## 2. Narrow it down before you change anything

- **Treat every suggested cause as one suspect.** "Probably the database query", "that supplier has bad reviews", and "just restart it" are guesses, including when they are yours.
- **Map roughly before you dig.** See where the failures, time, or cost pile up by stage, machine, group, or period, and compare a bad group with a good one. Check that the numbers themselves hold up: billing changes, volume changes, and other load can all look like the problem.
- **Keep at least two explanations alive** and run the cheapest test that separates them. Write down what each test rules out. Do this before starting any long investigation of one of them.
- **A restart destroys evidence.** If service must come back now, save the logs and state first, and do not call it the fix.
- If good tests show the problem is spread out with no single cause, say so and go to [design](../design/SKILL.md).

## 3. Look before you say it cannot be done

Before telling the user something is impossible, costs money, or needs their hands:

- **Check what is here:** installed commands and their `--help`, the tool's own settings, other machines and devices you can already reach, and accounts and quotas with a live status call. Memory is out of date.
- **Try every free route you are allowed to use.** If a site blocks this server, another machine you can reach may not be blocked. If there is no GPU here, there may be a free quota elsewhere. If the official service has no free tier, look for authorized third parties that do, and check that they cannot charge automatically. Never get round a login or a site's terms.
- **"I could not check" is not "it is not there".** Report a failed lookup as unknown.
- **If the user must give you a secret,** use this machine's own tool for taking secrets if it has one. Never ask for a key in the chat.
- **When the free routes really are exhausted,** say which you tried and why each failed, give the price, and ask once with your recommendation. Do not go round the same failed routes again.

## 4. After a second failed fix, stop patching

- Say what both fixes assumed, and test that assumption before writing a third.
- Group repeated false alarms, retries, and raised limits into one class, and propose removing it at the source, in this reply.
- Name the class in general terms and see how other fields prevent it, using [research](../research/SKILL.md).
- If what keeps failing is a written workflow or instruction, another reminder will not help. Trace it step by step as described in [writing and maintaining instructions](../retrospective/references/authoring.md).

## 5. Fix it where it cannot come back

Use the highest rung that can actually see the error:

1. **Make it impossible.** One source instead of two, a generated file instead of a hand-kept copy, a type that cannot hold the bad value.
2. **Block it at the owner.** A database constraint, a transaction, the one client or dispatcher every call goes through, CI, or a commit hook.
3. **Warn.** Use this when the check is a guess. A warning never counts as proof.
4. **Write it down.** Use this only when no machine can tell right from wrong, because reminders get skipped.

- Put the rule in the part that owns the data or the action. A check in a wrapper only covers the callers that go through the wrapper.
- Use a signal that already exists before adding one. If the failure leaves no trace, first add the smallest record that would show it.
- Show that the rule catches a real bad case and lets a similar good one through, and say what it costs in time and false blocks.
- Limit only the case that misbehaves. Lowering a limit for everyone breaks the callers that were fine.

## 6. Never hide a failure

Do not swallow the error, retry until it passes, swap in a mock, fall back silently to something weaker, or record an unknown as zero or success. Each one turns a loud problem into a quiet one that surfaces later, further from its cause. If you find such a fallback behind the failure, remove it and make the missing piece required, along with the comment that justified it. Patching the fallback keeps the real defect.

## Done when

- The failure was reproduced on clean state, and evidence shows the cause.
- The original failure and one similar case both pass on clean state, or you say "not verified" and give the exact steps.
- The fix sits on the highest rung that works, and nothing hides a failure.
