---
name: climb
description: Climb above the problem you chose to the goal it serves, and look sideways for other routes there. Fires from your own situation: you are about to spawn a build or research brief, or write a task record, for a line whose work directory has no ROUTE-CARD.md; or the records show a climb trigger (the line's metric rises while goal-per-cost stays flat, gains shrink pass after pass, a second fix of the same class, a published rival never tried, no or unread kill criteria, the same model family producing and judging, owner attention going into the line); or a route card's re-read date has come.
---

Solving the wrong problem well is a **Type III error**: the answer is fine, the representation is wrong, and nothing breaks, so no failure ever reports it. Improving one part of a system while the whole stays flat is a **local optimum**. Both are invisible from inside the line of work. This skill **climbs**: up from the chosen problem to the goal it serves, then sideways to the other routes that reach that goal, then back down to a decision about this line.

It runs in two modes:
- **Before**: a problem, component or line is about to get work. Climb once, write the **route card**, then start.
- **In flight**: a line is running. Re-read its route card when a trigger below fires, or at each kill-criteria date it names.

What it is not: [`pathfinder`](../pathfinder/SKILL.md) turns a vague feeling into a design (climb can feed its options); [`eliminate-the-class`](../eliminate-the-class/SKILL.md) needs a concrete failure, and a wrong route has none; [`blind-spots`](../blind-spots/SKILL.md) closes items, not routes.

## The rule under every step

<!-- kit:rules:begin id=outside -->
- **L-01** A check that only re-reads the doer's own work measures nothing. Every climb reads something **outside** the line: the goal written down, a rival route, an artefact (records, metrics, git), or a reviewer who did not do the work and, when models judge, comes from another model family. Never let the producer of an output judge it. The route card lives in a file, never only in the lead's context: a summary keeps the goal sentence and drops the constraint, and then the goal is recited and not applied.
  > case: kit/cases/L-01.md
<!-- kit:rules:end -->

## Triggers (in flight)

Each one is read from an artefact, not noticed. When one fires, climb to the layer named.

| Signal in the records | Climb to |
|---|---|
| The line's own metric improves while the top metric (goal per cost) is flat or down | route |
| Two successive improvements to the same part, each with a smaller measured gain | problem, route |
| A repair or edit pass touches many units and its measured precision is under ~50%, or its precision was never measured | route |
| Gains show only in fluency, style or polish, none in correctness | problem |
| The second pass pays less than the first, or nothing | component |
| The bottleneck of the whole system moved since the line started | route |
| A published rival arrangement for the same task has a measured result and was never run on our data | problem, route |
| The same class needed a second fix | problem |
| No whole end-to-end output since N changes to one part | route |
| The line has no written kill criteria, or none was ever re-read | line |
| The plan's constraints were dropped or reworded by a summary | the card itself |
| The same model family produced and judged the output, or verdicts flip when the order swaps | the check |
| The owner's attention went into the line this period | goal |
| All effort this period went to refining; none to an alternative | route |

## Steps

### 1. Write the goal, with no method in it

<!-- kit:rules:begin id=goal -->
- **L-02** In the route card, write what the line is ultimately for in words that name no tool or method, then the problem it took on in three parts: the undesirable state, the actions and resources available, and the **criteria that say the problem no longer exists**. Name the line's own metric and the goal's metric side by side.
  > case: kit/cases/L-02.md
<!-- kit:rules:end -->

Done when: the card has the goal, the three parts and both metrics, and the stop criteria are numbers or observations.

### 2. Climb up, then generate routes from the goal

<!-- kit:rules:begin id=climb -->
- **L-03** Ask "what is this for?" up from the line until you reach the goal; each answer is a rung. At each rung, generate routes **from the objective**, not from the options on the table: the route that would best serve that objective alone, then the best for each pair of objectives. Then ask: if the whole system were designed from scratch today, would this line exist in it?
  > case: kit/cases/L-03.md
- **L-04** Search outside for how the task is done today: the closest field's published arrangements with measured results (for example, its standard workflow and its benchmark studies), plus at least one other field that met the same shape. Cite sources; label your own knowledge as such. A route that exists with a measured result and was never tried is **unknown**, not rejected.
  > case: kit/cases/L-04.md
<!-- kit:rules:end -->

Done when: the card lists at least two rival routes to the goal, each with its source or the objective it came from.

### 3. Find the constraint and rank the line

<!-- kit:rules:begin id=constraint -->
- **L-05** Name what limits the whole system's output right now; work off that constraint cannot move the goal's metric. Rank this line against the rivals by expected goal-value per unit of the scarce resource, sunk cost excluded. Where two routes are close and cheap to sample, run both on the same small sample and cut the loser early instead of arguing.
  > case: kit/cases/L-05.md
<!-- kit:rules:end -->

Done when: the constraint is named with the evidence, and the line has a rank among its rivals.

### 4. Write the kill criteria before the work

<!-- kit:rules:begin id=kill -->
- **L-06** Write, before work starts, the observation that stops the line: a number with a threshold, the mid-term check that shows progress, and the date or event at which they are re-read. A line already running with no kill criteria gets them now. A fired criterion stops the line; continuing needs a new card with a new reason, not a softer criterion.
  > case: kit/cases/L-06.md
<!-- kit:rules:end -->

Done when: each criterion is checkable by someone who never saw the work.

### 5. Decide and record

<!-- kit:rules:begin id=decide -->
- **L-07** Choose one: continue, switch route, run a rival head-to-head, or stop. Record the choice, the rivals and why they lost in the route card and the project's decision record. Switching routes inside the goal is the lead's call. Changing the goal itself goes to the owner, as one question with one recommendation.
  > case: kit/cases/L-07.md
<!-- kit:rules:end -->

Done when: the decision and its losing rivals are in the record, and the next action is started or queued by name.

## Reply

Say in plain words: the goal (step 1), the routes found and where each came from (step 2), where the constraint is (step 3), the decision and what would reverse it (steps 4–5). If a trigger fired, name it and the record it was read from.

## Example

A translation pipeline spends weeks improving its judges and repair loop. Climb: the goal is readable, faithful books per cost; the judges are a means. Rival routes from the field: a separate reviser with the source (the industry standard), document-level drafting then segment refinement (a published study across nine models: the robust recipe), and an editor sweep over the whole output (the same study: weaker alone). Constraint: draft quality, not judging. Triggers that would have fired: judge agreement rising while accepted output per cost stayed flat; repair passes with unmeasured precision. Decision: run refinement-after-draft head-to-head against the repair loop on one sample before another judge change.

## Kill signs for this skill

Each climb ends in "continue" with no rival ever run; route cards are written and never re-read at their dates; triggers fire and nobody climbs. Any of these means the check has become ritual: move the trigger into a script that reads the records and blocks, instead of asking more discipline of the lead.
