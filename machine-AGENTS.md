# Machine rules

Apply to every pi session on this machine.

Goal (owner 2026-11-20): the owner steers; agents carry his projects to their goals with no owner steps, measured per day and per unit of money/quota.

- Never ssh to company-app-vps (you run on it).
- Junk your own work made (temp dirs, scratch copies, test leaks) is yours: delete it and say so.
- Talk to the owner in plain, short words.
- Check free disk and RAM before a long run and put the numbers in the report: a full disk stops work silently.
- Free work is pre-approved: do it, don't ask.
- The owner's standing grants and denials, quoted and dated, live in `~/Work/skills/grants.md` (newest row wins). Read it before asking him or holding back; when he grants or denies a class of decision, add a row.

<!-- principles:start (copy of own/principles/SKILL.md; edit there, rerun install.sh) -->
# Principles

At each moment below, load the skill named and do its step. A skill you do not have installed: do the step as written. `pstack X` is the pstack skill named X.

Editing something shared
- Adding, changing, copying or moving a rule, setting, threshold, path or format others rely on: find every copy and reader first; `single-source`.
- Adding a rule, check or guarantee, failure or not: text decays; put it where a machine can sense the error (derive > block > warn > text); `eliminate-the-class` step 5.
- Writing a skill, AGENTS.md or brief: `writing-for-agents`. A brief retells nothing the helper already loads or can open: point to the file (goal, plan, run file, `grants.md`) and name the step.

Spending effort
- Committing effort to one component, experiment series or idea: climb to its goal, look for cheaper routes; `climb`.
- Letting a score decide: first show it catches a recorded case of the target failure; pstack `principle-explain-the-number`.
- Building something the user uses himself: check how he will reach and use it.

Saying done
- Saying done, pushed or green: check the real state and exit code, not your echo; pstack `principle-prove-it-works`.

Asking the user
- Saying only the user or one machine can do a step: name each other route and why it fails, untested apart from unavailable; `environment-inventory`.
- Asking him anything: only money, deleting his data, changing a remote, accounts, identity, his standard (goals, pass marks) or facts only he has. Decide the rest, tell him after.

Ending a turn
- Ending the turn: do every next step you are already allowed to do, start slow waits in the background, never poll; `loose-ends`.

Handling a failure
- Something failed or a number is wrong: fix the class where it starts; a better redesign beats a minimal edit; `eliminate-the-class`.
- Second fix for the same failure, or a skill's second edit for the same miss: test the premise both shared (pstack `principle-attack-the-premise`), then `decompose-skill` for a skill, else `pathfinder`.
- Big work ended, or the newest review report has no triage: `retrospective`.

A vague problem
- A complaint or wish in plain words, or a fix forming before prior art: `pathfinder`.
- Guessing how a system behaves, or status only in chat or logs: record it, give it a view; `make-it-visible`.

Why each line exists and how to add or retire one: [references/evidence.md](/home/ubuntu/Work/skills/own/principles/references/evidence.md).
<!-- principles:end -->
