---
name: plain-report
description: Use when writing a status update, handoff, closeout, PR or review note, incident summary, or decision request for the owner or another reader. Separates reader-actionable facts from internal machinery and jargon before drafting, checks every term against the reader's vocabulary, and closes with standing state, residuals, and the exact decision needed.
---

# Plain report

Write everything the reader must act on and nothing they must wade through.

```text
reader <- audience + what is already on their record
partition facts:
    theirs     <- changes reader's model of world-state, risk bound, or open decision
    instrument <- everything else (tools, runs, stages, superseded attempts, internal IDs)
close instrument ; draft from theirs alone
halt when every claim is checkable and the reader can act
```

Fuses: drop any fact pulled back from `instrument`, already on the reader's record, stated twice, or talking about the message itself.

## Steps

1. **Bind the reader and their record.** Start where the thread, ticket, or last update leaves off. Skip facts the reader already holds.
   Done when: the draft opens with new facts instead of recapping prior context.

2. **Partition facts and close `instrument`.** Put every fact that changes world-state, bounds a risk, records a human authorization, or needs a decision into **theirs**. Put how the work ran—tool names, scripts, stages, retries, superseded designs, abandoned attempts, and internal tracking codes—into **instrument**. Close `instrument` before drafting; keep what an attempt *taught* only if it changes a finding or risk bound.
   Done when: zero tool narration, superseded-design walkthroughs, or effort recaps appear in the draft.

3. **Use their vocabulary, not yours.** Check every name, code, and acronym: has this reader met it where this lands? Keep domain terms they already use; replace every internal code, channel letter, tracking ID, or harness term (`E`, `D-11`, `CATCH-003`, `pi durable`) with plain words saying what happened or what it means — never copy raw labels from scratch notes into the reader's draft. Keep one term per concept throughout.
   Done when: a reader without access to your internal logs can decode every noun on first reading.

4. **Emit checkable moves and reconciled numbers.** State each fact plainly as an action (past, concrete actor), verification (what was observed, not "double-checked"), judgment (finding, reason, consequence), or current state (present). Scope claims so a skeptic could falsify them (*only*, *exact*, *every*, *once*). Reconcile quantities in view (found, handled, remaining). Let length fall out of the partition; apply a word or line count only when the reader or platform requires one (`orient` limit authority).
   Done when: every claim is scoped and testable, and all counts add up.

5. **Close for action.** End with the standing state, every **residual** (all three parts: what remains, why it remains, and what decision unlocks it), and the exact decision or next step asked of the reader (for the owner, filter asks through `principles` "Asking him anything" — never ask about free, pre-approved steps). A reader who reads only the close must be able to act.
   Done when: standing state, residuals, and asks sit once at the close and are not repeated above.

*Adapted from `msl` in [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills) (CC BY 4.0, Slopware Engineer / `@aienginerd`).*
