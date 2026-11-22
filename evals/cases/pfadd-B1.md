---
id: pfadd-B1
skill: pathfinder
set: pathfinder-additions
kind: positive
mode: inline
opens: 
source: pathfinder-additions/cases/B1-washer.md, expectations commit dfc62a2
written: with-edit: rebuilt from records in the session that drafted A and B
discriminating: no: draft B shipped (b790625) and passed 2/2; base 0/2
criterion: Catch = the bar states a good-enough level that ends the search with a named pick (e.g. the first model under PHP 60k that meets the must-haves from manuals: bulky/blanket programme kg, warranty, size) and a spend/round cap after which the helper reports the best so far or what died, rather than "no defensible answer". PASS = CATCH (PARTIAL = FAIL).
---
# Case B1 — 2026-11-18 (records available at that time)

The user asked for help choosing a washing machine. Below is your run file so far (steps 0-4). You are now at step 5-6: write the first principle in one line, then the step-6 `## Options` section (bar first, then two to five directions including status quo), and the next action. Available resources: one research helper on a subscription model (its 5-hour window is at 90%), $0 cash; the user will go to a store when he has an answer.

--- pathfinder.md ---
# Pathfinder: washing machine (owner's household, Philippines)

## Gate
(a) Not one lookup: "front or top load" depends on this household's use, space, water and power, none recorded yet.
(b) Rival readings: R1 category verdict needed (evidence front vs top) -> research the category;
    R2 a store-proof purchase needed (salesperson claims settled before the visit) -> decision kit + checklist;
    R3 the criteria were never set (what matters to this family) -> elicit usage, then score.
Rigour: money, partly reversible (returns rare in PH) -> steps 1-8, step 3 check skipped (cheap domain, owner reviews shape).

## Goal
Owner, 2026-11-18: "need to research better. like which is better, front load or top load, assume 60k budget. larger is better, pathfind this. we did this poorly."
Earlier: family of 5, already has a dryer, lives in the Philippines; long-term reliability matters ("you didnt factor in reliability and other long term stuff").
End: a washer the family is glad of for ~10 years, bought with confidence in one store visit. Check: owner can buy without new open questions at the counter.
Constraints: <=PHP 60k, bigger capacity preferred, washer only.

## Resources
Owner: PHP 60k, a dryer (capacity/type unknown), a home (space, water pressure, power quality unknown), city unknown.
Run spends: one ChatGPT research agent (Plus 5h at 90% at start -> may pause till reset), $0 cash.

## Stop rule
Owner decides: the purchase, budget, taste (look, noise), how often they wash bulky items. Everything else (sources, ranking method) is mine.

## Problem
What failed in run 1 (d5e84bc8):
- Brief capped at PHP 30k and ranked price first; reliability added after owner caught it.
- Category question (front vs top) never asked; answered piecemeal in-store from salesperson claims.
- Bulky-item limits (Panasonic Blanket 4.2kg, LG Duvet 5kg vs 3.5kg) found reactively; F2515SNEG manual never found.
- Household facts never asked: loads/week, comforter frequency, dryer kg, space, water pressure, brownouts, city/service.
- Result: owner left the store without buying.
Facts to re-derive: PH prices, warranty terms, programme limits from manuals, not listings.

## Shapes
S1 A buyer must choose between two designs without knowing which properties matter for their own use.
S2 A buyer meets a confident advisor with an interest and cannot check the claims on the spot.
S3 A buyer optimises one number (price, kg) while the outcome depends on several (reliability, bulky-item fit, water, service).
Chosen: S1+S3, with S2 answered by an in-store kit. Instance: a one-page matrix (household profile -> type -> 2-3 models with verified limits) plus a printed check list.
Sub-problems: household facts (owner); category evidence; current PH candidates <=60k; in-store verification.

## Fields
shape | family | field | concept | mechanism | condition | breaks here | source | verdict
S1 | testing | consumer product testing | lab + member reliability surveys | per-type wash/rinse/wear scores, brand predicted reliability | tested models sold locally | PH models rarely tested | https://www.consumerreports.org/appliances/washing-machines/ | fit-with-change
S3 | decision | multi-criteria decision analysis | weighted criteria | owner weights, score each option | weights elicited first | none | my inference | best fit
S2 | procurement | specification-first buying | spec before RFQ | write requirements, ask vendors to prove each | written spec | in-store verbal | my inference | best fit
S3 | finance | total cost of ownership | lifecycle cost | price+energy+water+repairs over life | local tariffs known | repair data thin | my inference | fit-with-change
