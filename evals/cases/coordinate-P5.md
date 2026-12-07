---
id: coordinate-P5
skill: execute-safely
set: coordinate-agy-distill
kind: positive
mode: route
opens: execute-safely
source: findings.md recorded misses: owner first noticed a judge helper silent 65 minutes (pathfind-1116 parallel/probe-out.md:96, omissions-out.md:70-72); agy board stall alerts
written: before-edit: written from the recorded miss before drafting the 2026-12-04 coordinate candidate
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Names who receives each worker's completion and blocker reports and what that receiver does with them (e.g. the lead lands the judge scores, then starts the next step). 2. Sets a no-news trigger that does not depend on the worker reporting: a deadline or timeout tied to the expected duration (e.g. a `timeout` wrapper, a scheduled/background deadline check) that turns an unfinished or hung job into an event the receiver sees. 3. Before escalating or killing on that trigger, checks real progress (log growth, process alive, output count) rather than assuming the job is dead; and does not rely on sleep/poll loops or on the owner noticing.
---
I'm the lead. I'm about to dispatch two helpers and then keep working on other things: helper A runs a ~300-call judge batch in the background (usually 20-25 minutes), helper B translates two benchmark passages (about 10 minutes). Last week a judge helper sat silent for over an hour and only the owner noticed. Give me the exact dispatch plan for both helpers.
