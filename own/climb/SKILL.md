---
name: climb
description: Use when you are about to commit substantial effort or quota to one component, feature or experiment series, and while it runs when its own metric improves but the goal does not, gains shrink pass after pass, no stop rule is written, a published alternative was never tried, or one model both produces and judges the output. Climbs from the work to the goal it serves and looks sideways for cheaper routes.
---

# Climb

Solving the wrong problem well is a **Type III error**: the answer is fine, the framing is wrong, and nothing breaks, so no failure ever reports it. Improving one part while the whole stays flat is a **local optimum**. Both are invisible from inside the work. This skill climbs up from the chosen problem to the goal it serves, sideways to other routes to that goal, then back down to a decision.

A **line of work** (a *line*) is an ongoing effort aimed at one sub-goal: a component being tuned, an experiment series, a feature. Each line gets a **route file**, `ROUTE.md` in its work directory, holding the goal, the rival routes, the constraint, the stop criteria and the decision. It lives in a file because a summary keeps the goal sentence and drops the constraints, and then the goal is recited but not applied.

Two modes:
- **Before**: a line is about to get substantial work. Climb once, write `ROUTE.md`, then start.
- **In flight**: re-read `ROUTE.md` when a trigger below fires, or on the date its stop criteria name.

Related skills: if the goal itself turns out unclear, hand back to pathfinder. `eliminate-the-class` needs a concrete failure, and a wrong route produces none.

## The rule under every step

A check that only re-reads the doer's own work measures nothing. Every climb reads something **outside** the line: the written goal, a rival route, the records (metrics, git history, logs), or a reviewer who did not do the work. When models judge output, the judge should come from a different model family than the producer, because a model tends to prefer its own style of output.

## Triggers (in flight)

Read each from the records, not from impression. When one fires, climb to the layer named.

| Signal | Climb to |
|---|---|
| The line's own metric improves while the goal's metric (value per cost) is flat or falling | route |
| Successive improvements to the same part each gain less | problem, route |
| Gains appear only in polish, none in what the goal measures | problem |
| A second pass pays less than the first, or nothing | component |
| The bottleneck of the whole system moved since the line started | route |
| A published alternative with a measured result was never tried on your data | problem, route |
| The same kind of fix was needed a second time | not here: the `principles` line "Second fix for the same failure" routes it |
| Many changes to one part, and no end-to-end run since | route |
| No written stop criteria, or they were never re-read | line |
| The same model family produced and judged the output, or verdicts flip when the order of options is swapped | the check |
| The user's attention keeps going into this line | goal |
| All effort this period refined the line; none tried an alternative | route |
| Proposing or scaling bulk production while the method, effort tier, or harness is still un-audited in R&D | goal (`orient`) |

## Steps

### 1. Write the goal, with no method in it

In `ROUTE.md`, write what the line is ultimately for as an end (`orient`'s **end** and **phase-fit** audits, the one home of those tests). Then the problem in three parts: the undesirable state; the actions and resources available; the criteria that say the problem no longer exists. Put the line's own metric and the goal's metric side by side.

Done when: the file has the goal, the three parts and both metrics, and the criteria are numbers or observations.

### 2. Climb up, then generate routes from the goal

Ask "what is this for?" from the line upward until you reach the goal; each answer is a rung. At each rung, generate routes from the objective itself, not from the options already on the table. Then ask: if the system were designed from scratch today, would this line exist?

Search outside for how the task is done today: the closest field's published approaches with measured results, plus at least one other field with the same shape. Cite URLs; label your own knowledge as such. A route that exists with a measured result and was never tried is **untried**, not rejected.

For a deeper cross-field search, run `field-map`.

Done when: the file lists at least two rival routes, each with its source or the objective it came from.

### 3. Find the constraint and rank the line

Name what limits the whole system's output right now: work away from that constraint cannot move the goal's metric. If the bottleneck is unknown or guessed, run `locate` to measure where mass concentrates first. Rank this line against the rivals by expected goal-value per unit of the scarce resource, ignoring what has already been spent. When two routes are close and cheap to sample, run both on the same small sample and cut the loser early instead of arguing.

Done when: the constraint is named with its evidence, and the line has a rank among its rivals.

### 4. Write the stop criteria before the work

Write the observation that stops the line: a number with a threshold, a mid-way check that shows progress, and the date or event at which they are re-read. A line already running without them gets them now. A criterion that fires stops the line; continuing needs a new route file with a new reason, not a softer criterion.

Done when: each criterion can be checked by someone who never saw the work.

### 5. Decide and record

Choose one: continue, switch route, run a rival head-to-head, or stop. Record the choice, the rivals and why they lost in `ROUTE.md` and wherever the project keeps decisions. Switching routes within the goal is your call; changing the goal itself is the user's, asked as one question with one recommendation.

Done when: the decision and its losing rivals are recorded, and the next action has started or is queued by name.

## Reply

In plain words: the goal, the routes found and where each came from, the constraint, the decision and what would reverse it. If a trigger fired, name it and the record it came from.

Use `plain-report` to keep internal machinery out of the reply.

## Example

A team has spent three weeks tuning the reranker of a document search tool; its ranking score rose 6%. Climb: the goal is "users find the answer in the first page, per unit of compute"; the reranker is a means. Rivals from outside: better chunking of documents before indexing, and hybrid keyword-plus-vector retrieval (published comparisons report recall gains). Constraint: the logs show 40% of failed searches never retrieved the right document at all, so no reranker can fix them. Triggers that fired: the line's metric rose while answer-found rate stayed flat; no end-to-end evaluation in two weeks. Decision: run hybrid retrieval head-to-head against the current setup on 200 logged queries before any further reranker work; stop criterion: if hybrid does not raise answer-found rate by 5 points, return to the reranker.

## Signs the skill has become ritual

Every climb ends in "continue" and no rival is ever run; route files are never re-read on their dates; triggers fire and nobody climbs. If so, move the trigger into a script that reads the records and blocks the work, rather than asking for more discipline.
