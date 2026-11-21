---
name: principles
description: Always-on router from the moment you are in to the skill that covers it (editing something shared, spending effort, saying done, asking the user, ending a turn, handling a failure, a vague problem). Use every turn; it only works if its list is in context, so `install.sh --context <file>` copies it into your global agent context file.
---

# Principles

At each moment, load the named skill and follow it (if uninstalled, do the step as written or use the local skill beside it; `pstack X` = pstack skill X).

Editing something shared
- Adding, changing, copying, moving or removing a rule, setting, threshold, path or format others rely on: find every copy and reader first; `single-source`. A shared topic has one owner ([references/owners.tsv](references/owners.tsv)); elsewhere, point to it.
- Adding a rule, check or guarantee, failure or not: text decays; put it where a machine can sense the error (derive > block > warn > text); `strongest-layer`.
- Modelling or changing flags, statuses, lifecycles or conditional phases: replace implicit state with one closed, 1-to-1 state and transition model; `explicit-states`.
- Writing a skill, AGENTS.md or brief: `writing-for-agents`. A brief retells nothing the helper already loads or can open: point to the file (goal, plan, run file, `grants.md`) and name the step.

Spending effort
- Taking on a goal, task or target, before planning or spending on it: read it with its purpose and what to avoid, and check it serves the purpose; `orient`.
- Committing effort to one component, experiment series or idea: climb to its goal, look for cheaper routes; `climb`.
- Scoping implementation, guards, tests, cleanup or review findings: admit only work whose deletion leaves the contract unmet or unproven; `minimum-work`.
- Letting a score decide: first show it catches a recorded case of the target failure; pstack `principle-explain-the-number`, locally `orient`'s measured-right line.
- Building something the user uses himself: check how he will reach and use it.

Saying done
- Saying done, pushed or green: check the real state and exit code, not your echo; pstack `principle-prove-it-works`, locally `loose-ends` (derive, don't recall).
- Writing an update, closeout, PR note or decision request: drop internal machinery and unexplained IDs before drafting; `plain-report`.

Asking the user
- Saying only the user or one machine can do a step: name each other route and why it fails, untested apart from unavailable; `environment-inventory`.
- Asking him anything: only money, deleting his data, changing a remote, accounts, identity, his standard (goals, pass marks) or facts only he has. Decide the rest, tell him after.

Ending a turn
- Ending the turn: do every next step you are already allowed to do, start slow waits in the background, never poll; `loose-ends`.

Handling a failure
- Something failed, slowed down or looks elusive: if the cause or bottleneck is unknown, calibrate a probe and narrow first (`locate`); once concrete, fix the class where it starts (redesign beats minimal edit; `eliminate-the-class`).
- Second fix for the same failure, or a skill's second edit for the same miss: test the premise both shared (pstack `principle-attack-the-premise`), then `decompose` for a process, plan or skill, else `pathfinder`.
- Big work ended, or the newest review report has no triage: `retrospective`.

A vague problem
- A complaint or wish in plain words, or a fix forming before prior art: `pathfinder`.
- Guessing how a system behaves, or status only in chat or logs: record it, give it a view; `make-it-visible`.

Why each line exists and how to add or retire one: [references/evidence.md](references/evidence.md).
