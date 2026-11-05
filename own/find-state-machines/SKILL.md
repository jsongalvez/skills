---
name: find-state-machines
description: "Find every implicit state machine in an app (flags, status strings, timers, retries, cache drops that together track a phase) and check each for the perf bugs that hide in them: blank redraws, spinners where saved data exists, waits on the server before showing a tap, request waterfalls, duplicate fetches. Use for /find-state-machines, 'find all of the implicit state machines in my app', 'why does this screen flash or feel slow', or a perf sweep of a UI."
---

# Find the implicit state machines

An implicit state machine is state the code keeps by hand: `loading`, `saving`, `open`, a `status` string, a timer, a retry count, a cache entry someone drops. Nobody drew it, so nobody checked which combinations can happen. Many slow-feeling apps come from these machines: a refresh that throws away good data and shows "Loading...", a tap that waits for the server before it shows anything, two flags that both fire a fetch.

The skill gives one table of machines, each with its states, what moves it, and the perf bugs in it. It changes no code unless the user asks.

## 1. Scan

Run the scanner on the app's source:

```
python3 -I <skill dir>/scripts/scan.py <src dir> --min 3
```

It lists files by how much hand-kept state they hold: phase flags, compared status strings, timers, retries, cache drops, and awaits in a row. Use `--min 2` for a wider net and `--json` to keep the result. The scanner only points: a file that holds many `xOpen` flags may be one machine (which dialog is open) or none. Read each candidate before you count it.

Then look where a grep can't see:
- State spread over files: a store, the component that reads it, and the server route it calls. Follow one user action end to end.
- State on the server: rows with a `status` column, jobs, outboxes, sessions, locks.
- State in the network layer: a service worker, a request cache, a keepalive or idle timeout.

## 2. Write each machine down

For each machine, write:
- **States** in the user's words: "Showing saved list", "Updating", "Couldn't update". Name each from what a person sees.
- **The variables** that encode it, with file and line. Two booleans give four states. Say which of the four can happen and which shouldn't.
- **Events** that move it: a tap, a response, a timer, a tab coming back, going offline.
- **What the screen shows** in each state.

If two variables can disagree (`loading` false while `data` is null with no error), that is an illegal state. List it.

## 3. Check each machine for perf bugs

Ask each question of every machine and measure the answer where you can:

1. **Does a state throw away data the person already saw?** A refresh that clears the cache and then shows a spinner or a blank frame. Keep the old value on screen and mark it as updating.
2. **Does a tap wait on the server before the screen changes?** Count the round trips between the tap and the first change. If the result is predictable, show it at once and reconcile when the response arrives.
3. **Do two states fetch the same thing?** Two flags, two effects or two pages that each load the same data on one event.
4. **Does one state wait on another for no reason?** Awaits in a row where the second doesn't need the first. That is a waterfall, so run them together, or ask the server for both in one response.
5. **Does a timer or retry keep the machine busy?** Polling while hidden, retries with no backoff, a keepalive shorter than the server's idle timeout.
6. **Can it get stuck?** A state with no way out except a reload: a `busy` flag that a failed request never clears.

Before you call a state a bug, read the commit that made it (`git log -S '<the call>' --oneline`, then `git show`). A cache drop or a wait added on purpose is a design to weigh, not a finding.

For each finding, give the user-visible cost in numbers: blank frames, ms to first change, requests per tap. Get them from a trace, a filmstrip, request logs or a timing test, not a guess. Follow `principle-explain-the-number` before you report one. To measure, use the instruments in `../phone-perf/SKILL.md`.

## 4. Report

One table, worst measured cost first. Findings whose cost is only read in code or inferred go below the measured ones, labelled so:

| Machine | Where | States | Bug | Cost (measured) | Fix |
|---|---|---|---|---|---|

Then, for the top one to three machines:
- Draw it with `/statechart` when it has more than three states or a race. Model the code as it is, put each rule the user agrees to in as an invariant, and let TLC find the paths that break it.
- Propose the fix as a smaller machine, ideally one explicit state value (a union or enum) instead of several flags, so the illegal states can't be written.

Say for each claim whether you measured it, read it in code, or inferred it.

## 5. If the user says fix it

1. Write a test that fails on the bug first, from the outside: a filmstrip that counts blank frames, a request count per tap, a timing bound. Show it failing.
2. Replace the flags with one state value, and fix the bug.
3. Show the same test passing, with before and after numbers.
4. Keep the test, so the machine can't drift back.
