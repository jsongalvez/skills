---
name: explicit-states
description: Use for flags, statuses, nulls, timers, retries, leases, rate limits, quota exhaustion, or any multi-step lifecycle where different conditions could collapse into one default. Names each real state, puts every allowed change in one table, and proves on the real system that bad combinations are refused and late events change nothing.
---

# Explicit states

When the state of something is spread over booleans, nulls, and defaults, two things go wrong. Impossible combinations exist, such as finished and still running. And "we do not know" gets read as "fine". Name the real states once, in one place, and let everything else use them.

Skip this for a plain calculation with nothing to remember, such as a rolling average or a threshold filter. Do not invent states for it.

## 1. List everything that stands in for state

Include flags, status columns, nullable fields, counters, timestamps, leases (a claim on a job that runs out), exit codes, and signals made of nothing: silence, an empty list, no error. For each one, list everything that reads it and everything that writes it, including scheduled jobs, cleanup scripts, and migrations. One forgotten writer defeats the whole model.

## 2. Name the states that matter

Two conditions are different states if they call for different actions, and the same state if they do not. Merge labels that lead to the same handling.

The ones that most often go missing:

- **Unknown, missing, stale, or estimated,** as opposed to measured just now.
- **Undecided,** as opposed to passed or failed. A judge or check that timed out, or sent back nothing usable, has not decided.
- **Work done but not yet accepted,** as opposed to finished.
- **A short rate limit,** as opposed to a used-up quota. Wait and retry the first. Never retry the second against the same provider: stop, and keep what is needed to resume.
- **Each way of ending:** succeeded, failed, canceled, gave up.

Never turn a stand-in into the thing itself. A timeout is not a success, an old row with no record is "unknown", and a missing cost is not zero. Before the strongest action, such as blocking, deleting, or spending, require a fresh, direct reading, and decide separately what each weaker reading does.

## 3. Make bad combinations impossible to store

Replace the loose fields with one value that can be only one state at a time, carrying only the data that state has: a tagged union, an enum with its own fields, or a database constraint. A run that stopped early carries what is done, what is left, why it stopped, and when it can resume.

Read outside input into that shape once, at the edge. When you write, check that the state is still what you read, so a slow writer cannot overwrite a newer change.

## 4. Put every allowed change in one table

One function or table says what each event does in each state. Callers send events; they never set a state directly. Decide on purpose what happens to:

- a repeated event
- a late one, or one out of order
- anything that arrives after the end. Cancelling a finished run does nothing, and must not wake it up. A result that arrives after a cancel does not turn it into a success.
- an event you do not recognize. Refuse it loudly.

Limit the retries, and say which state comes after the last one.

## 5. Prove it on the real system

- Use the real storage and code path. Try to store a bad combination: it must be refused. Send a late event: the final state must stay as it was.
- Where two workers can act at once, or a crash can leave things half done, test every order of a short list of events, including one repeat and one late arrival. It should show both that a good path reaches the end and that nothing else changes the state.
- Build dashboards and status pages from the same states. A page that works the state out again from raw fields will eventually disagree with it.

## Done when

- Every condition that leads to a different action has its own name, and unknown never reads as zero, clean, or done.
- One table covers every event in every state, including repeated, late, and unrecognized ones.
- On the real system, a bad combination was refused and a late event changed nothing.
