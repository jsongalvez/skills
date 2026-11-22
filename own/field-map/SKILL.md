---
name: field-map
description: Use at pathfinder step 4; when choosing or ranking options (a purchase, vendor, tool) outside your usual domain; or when the user names an analogy, field or idea your last output lacked. Maps the professions and disciplines that already do the job, in their own terms and mechanisms, from outside sources.
---

# Field map

You search with the words you already have, so you find the fields you already know. This skill reaches the fields whose daily work *is* the problem's job and brings back each field's own term and mechanism as a **field map**; whoever reads it designs, usually `pathfinder` (its step 4, `## Fields` table). When choosing or ranking options outside your usual domain (a purchase, vendor or tool), jump straight to `## Choosing among options` below — never rank offered models on label specs alone before practitioner criteria and full-space screening.

## Budget and exit

Every research brief or pass starts with a cap (tool calls, tokens or minutes) and a no-answer exit: when the cap is hit, or sources show the question has no defensible answer, report what was found and why, then stop. Prevents uncapped research on an unanswerable question (retro 2026-11-18 C3, ~$6.5).

## Steps

### 1. Name every actor

List everyone who reads, writes, maintains or must trust the thing: the person asking, the builder, and the maintainer who keeps it working after it ships (often you, the agent). The person asking describes only their own seat; the maintainer's jobs are the ones most often missed.

Done when: the list has the asker and a builder or maintainer.

### 2. Strip the complaint to jobs, per actor

For each actor, rewrite each complaint sentence as solution-neutral jobs: what must be kept, transformed, judged, ordered, shown or re-checked; for whom; triggered by what; how often. Write verbs and objects, without product nouns (page, dashboard, tool). Analogies in the complaint are clues: write what the analogy does.

Done when: 3–8 job lines per actor, each traceable to complaint words or to that actor's role, and every complaint sentence feeds at least one job.

### 3. Guess, then search outward

Write down the fields you would name now, unaided: your **first guess**. Then, for each job, search from the job line for at least three professions or disciplines whose daily work is that job, from different families (manufacturing, medicine, aviation, logistics, law, libraries). Follow what you read: each source's own terms seed the next search.

Done when: every job has three or more candidate fields, and the map holds at least one field absent from the first guess.

### 4. Read practitioners and take their term

For each candidate, read a primary practitioner source: a standard, guideline, vendor documentation or textbook. Record the field's own name for its mechanism (medallion layers, triage, andon) as practitioners write it, and search with that term too. Drop a field with no practitioner source and list it as dropped.

Done when: each kept field has its named concept and at least one source you actually read, with its URL.

### 5. Extract the mechanism

For each kept field, in its own vocabulary:

- the stages material moves through, and what is checked at each;
- who decides, with what training or authority;
- what triggers action, how priority is set, and when a decision is revisited;
- the failure it prevents, and the practice's own known failure modes.

Spell the term out as its steps (medallion = keep raw input, check each record, summarise only checked records); a label or category list is only a name.

Done when: every kept field has stages, decider, trigger and priority, recheck and failure mode, each cited.

### 6. Tie back and bound

For each field, quote the complaint words it answers and the actor it serves, and state the transfer limit: what it assumes (staff, training, regulation, scale, a human in the loop) that this setting lacks.

Done when: each field has a quote, actor and limit, and every step-2 job is answered by a field or listed unanswered.

### 7. Hand over

Write the map as one table, `job | actor | field | family | concept | mechanism | limit | source`, then the dropped fields, the unanswered jobs, and the first guess beside what the search added. The map ranks nothing; the reader chooses and designs from it.

## Choosing among options

Withhold any ranking of options (a purchase, vendor, tool) in a domain you do not work in until both steps run (washer purchase 2026-11-19: ranked offered models on label specs, missed reliability and lifetime cost):

1. Search practitioner sources (repair technicians, independent testing reviewers, standards) and list the questions they ask: e.g. reliability and local repairability/parts, total cost over the ownership period, real capacity per the manual rather than label specs.
2. Screen the full option space (all major brands or models within budget) on those questions before scoring the named options — never rank only the shortlist pasted in front of you.

Done when: no ranking is issued on label specs alone; practitioner criteria are gathered or queried first and the shortlist comes from screening the full space.

## Example (one job, condensed)

Complaint: "Our support inbox is chaos; urgent tickets sit behind trivial ones." Job (support lead): *order incoming requests by harm-if-delayed, re-checked as they wait*. First guess: help-desk software, queueing theory.

| job | actor | field | family | concept | mechanism | limit | source |
|---|---|---|---|---|---|---|---|
| order by harm-if-delayed | support lead | emergency medicine | medicine | triage (e.g. Manchester Triage System) | a trained nurse assigns one of five urgency levels from fixed discriminators, each with a maximum wait (e.g. 10 or 60 minutes); patients are re-triaged in case they worsen | assumes trained triagers and fixed discriminators per complaint | https://en.wikipedia.org/wiki/Manchester_Triage_System |
| order by harm-if-delayed | support lead | IT service management | software | ITIL incident priority matrix | priority = impact × urgency, each from a short fixed scale | needs agreed definitions of impact | https://www.pagerduty.com/resources/learn/incident-priority-matrix/ |

Added beyond the first guess: *re-triage while waiting*.
