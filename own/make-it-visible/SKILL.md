---
name: make-it-visible
description: Use when you catch yourself guessing how a system, run or process behaves; when a past run cannot be replayed; when tracking ongoing status, expiry or usage; when status, a decision or a finished output lives only in chat, CLI, repo files or raw logs with no view the user can open; or when you build a process others must inspect. Records it as it happens and gives each audience a view they can open.
---

# Make it visible

What nobody can see is **invisible**, and what is invisible can be neither debugged nor improved. This skill finds blind spots and closes them in two moves: **record** at the source while things happen, then give each audience a **view** they can open without asking you.

Three audiences, three views:

- **The user** gets a **view where they already look** (a page, link or status line in the web app or status page they open — never only a CLI command or repo file they must remember).
- **You, the agent** get a **replay**: what each run actually did, step by step.
- **Others** (collaborators, readers, future agents) get a **written record**: decisions, their reasons, and where to look.

You see in order to **debug** (what went wrong in this run) and in order to **improve** (where time, money and failures go across runs, and what to change). Build views that serve both, or they get opened only after a crash.

A blind spot with rival readings goes back to pathfinder. `loose-ends` closes items someone already knows are open. To actively narrow down an unknown cause, bottleneck or elusive target rather than build ongoing views, run `locate`. This skill finds what nobody can see yet and builds the record and view that keep it visible.

## Mechanisms

These are borrowed from fields that do this job; sources and limits are in `fields.md`.

- **Contemporaneous recording.** A flight recorder runs on every flight, and lab records are written at the time of the work. Write an *intent* event before each external call and the result after it, so an interrupted call shows as an intent with no result.
- **Append-only.** A notebook never loses a page, and a superseded decision is kept and marked. Each fact is a new numbered event.
- **Derived views.** In event sourcing, state is rebuilt from the log. A view built from the records cannot disagree with them; a hand-kept page goes stale.
- **Andon.** Make the abnormal obvious: standard against actual, "unknown: no record" rather than a blank (`explicit-states`), "interrupted" or "record gap" rather than silence.
- **Routine reading.** Airlines analyse recorder data from normal flights to find trends before an accident; an obeya room's walls get walked at every meeting. A view nobody opens is still invisible.
- **Actionable numbers.** Open-book management: shared numbers are worthless unless people can read them and act on them. Show the one number that defines winning, against its target, broken down by the levers someone can pull.
- **Separate sensitive channels.** Secrets never go into a record. Private content stays in local views.

## Steps

### 0. Gate

Signs that something is invisible:

- you are about to write "probably" or "I assume" about how something behaves;
- knowing what happened would need a rerun;
- the answer is in chat or a raw log;
- you would have to assemble the answer to a question about status, cost or a decision.

If a single lookup answers the question now, do it and cite it.

Done when: the blind spot is named in one sentence, or answered by one cited lookup.

### 1. Inventory the invisible

Write one row per blind spot with four parts:

- *what* (behaviour, state, outcome, decision, progress, usage);
- *audience*;
- *where it lives now* (head, chat, raw log, nowhere);
- *the question its view must answer* ("which stage spent most last week?").

Done when: every guess you were making and every question the user has asked twice is a row with an audience and a question.

### 2. Find what is already recorded

Check logs, harness session files, git history, provider usage exports and CI history.

Done when: each row is marked *recorded (path)*, which needs only a view, or *not recorded*.

### 3. Record at the source

Add recording where the thing happens:

- one record per run: purpose, inputs (with hashes), settings, code version;
- one immutable, numbered event per fact: intent and result for each call, and a terminal event;
- for each call: stage, actor, tokens, cost and duration, with "unknown" where a value is missing, never a silent zero (`explicit-states`);
- large payloads stored once, by hash;
- each decision as context, decision, consequences and status.

Recording adds no paid calls.

Done when: after a fresh run (or a decision made now), every row's question can be answered from records alone, without chat or memory.

### 4. Give each audience a view

- **Replay:** steps through a run from its records with no network, checks that every payload is present, and ends with a verdict: whole, record gap, or no terminal event.
- **User view (web app / status page):** expose it directly in a surface the user already opens (a page, tab or status line in their web app or dashboard — never only a CLI command or hidden file), built from the records when opened, in a fixed order: what needs the user; outcome against plan; now and next; usage and cost against budget, per stage; changes since their last visit.
- **Written record:** decisions plus a short "how to see this" note, linked from where future readers start (README, agent instructions).

Done when: each user row lives in a page, link or status line in a place they already read (one click, no command or file path to remember), and each agent row has one command; every view is built only from records and answers the row's question.

### 5. Prove it cold

Open each view as its audience would, with no context. Then inject faults: interrupt a fake run, delete a payload, omit a cost.

Done when: every injected fault shows as abnormal, and none shows as blank or as fine.

### 6. Hand over

Each audience has one front door (the user's: his status page). Link every view from it, with what it answers, and build that list from what exists (the views directory, the route table), never by hand: a chat line scrolls away and a hand-kept list drops pages. Chat only announces. Commit the pointer where future agents start.

Done when: the pointer is committed and every view is one click from its audience's front door.

## Example: a pipeline whose runs you couldn't replay and whose spend nobody could see

A multi-stage text pipeline calls a paid model API. It had three blind spots.

1. **Behaviour.** A run produced odd output, and its only trace was a terminal that had scrolled away.
   - *Record:* a directory per run holding numbered events (plan, call intent, call result, checks, done) and payloads stored by hash.
   - *View:* `replay RUN` prints the timeline and verifies the payloads. An HTML version shows input beside output, with each call's checks, tokens and timings.
   - *Result:* the odd output became one line, a check that failed on chunk three.
2. **Progress.** The user asked "how far along?" every day.
   - *View:* a status page built from the same events: decisions needed, accepted against planned units, now and next, and cost.
   - Missing data reads "unknown: no record exists yet".
3. **Usage.** The budget ran out and nobody could tell where it had gone, so nothing could be cut.
   - *Record:* every call event carries stage, actor, tokens and cost.
   - *View:* spend per stage against budget, plus cost per accepted unit.
   - *Result:* most of the spend was retries in one stage, an improvement nobody could have aimed at before.

## Signs it is not working

- You still say "probably" about behaviour that is recorded.
- A page is edited by hand, or it disagrees with the records.
- Cost shows as zero where it is really unknown.
- Views are opened only after failures, never to choose what to improve.
