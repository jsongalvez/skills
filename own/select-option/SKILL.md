---
name: select-option
description: Use when choosing, screening, or ranking off-the-shelf options (a purchase, appliance, vendor, cloud service, tool, contractor, or provider) outside your usual domain. Gathers independent practitioner failure criteria first, screens the full market with non-compensatory deal-breakers rather than ranking a pasted shortlist on label specs, compares survivors on lifecycle Total Cost of Ownership against the status-quo baseline, and separates objective facts from personal taste.
---

# Select option

**Gate — skip when:**
- You are mapping cross-field prior art, methodologies, or RRL to design a solution yourself (`field-map` or `pathfinder`).
- The choice is a routine in-domain coding detail (`dict.get` vs try/except) or a local workload benchmark you can measure directly (`optimize`, `minimum-work`).

**Hard gate — zero provisional ranking from pasted specs:** Issue **no** ranking, winner, or "provisional order" (*"A > C > B"*, *"Vendor X beats Y on the facts you have"*, *"buy #1"*) from a pasted shortlist or brochure/pricing table. Withhold every ranking and pick until Steps 1–4 complete: gather independent practitioner failure criteria first, screen the **wider market** inside hard constraints with non-compensatory deal-breakers, and compare surviving contenders on lifecycle Total Cost of Ownership against the status-quo baseline.

Manufacturer spec sheets and pasted shortlists hide what actually fails in real ownership. Select options outside your domain through **Practitioner Failure Criteria × Full-Space Lexicographic Screening × Lifecycle TCO**: gather real failure modes and serviceability criteria from independent practitioners before reading brochure specs, screen the **entire** candidate market inside hard constraints using non-compensatory deal-breakers (*lexicographic screening*), compare surviving contenders against the status-quo baseline (*Pugh matrix*) on **Total Cost of Ownership**, and leave only irreducible personal taste to the decision-maker.

## Steps

1. **Pin hard constraints, usage profile, and the status-quo baseline.**
   - State the non-negotiable envelope before looking at any vendor claims: hard budget ceiling, physical/technical compatibility limits, real usage intensity/environment, and required timeline.
   - Include **status quo** (keeping the current setup or doing nothing) as the explicit baseline datum every candidate must beat.
   Done when: hard constraints, real usage profile, and the status-quo baseline are written down.

2. **Gather independent practitioner criteria before reading label specs.**
   - Withhold any ranking of pasted options until you query practitioners who live with failures: repair technicians, independent testing labs (*Consumer Reports*, reliability surveys, teardown reports), local service/parts forums, and long-term operators (`field-map` when crossing unfamiliar domains).
   - Extract the criteria brochures omit: common failure modes and failure rates, real usable capacity/performance per the manual rather than headline marketing numbers, local spare-parts and service network availability, warranty/support responsiveness, and hidden recurring or exit/lock-in costs. Discount affiliate lists and vendor marketing pages.
   Done when: practitioner failure modes, serviceability/parts checks, and real-vs-label criteria are listed from independent sources.

3. **Screen the full option space with non-compensatory deal-breakers.**
   - Survey all major brands, models, or vendors inside the hard budget and compatibility envelope — **never rank only the shortlist pasted in front of you**.
   - Apply **lexicographic screening** first: eliminate any option failing a mandatory safety, reliability, local-serviceability, compatibility, or budget floor so a cheap sticker price or flashy extra cannot average away a deal-breaker.
   Done when: the wider market inside the hard envelope is screened, deal-breaker eliminations are named with reasons, and only viable contenders advance (including any surviving items from the user's pasted shortlist).

4. **Compare survivors on lifecycle Total Cost of Ownership against the baseline.**
   - Build the side-by-side comparison of surviving contenders against the status-quo baseline (`better / worse / same` across practitioner criteria) on full **Total Cost of Ownership**: acquisition price + installation/migration + energy/consumables/egress + expected repair/downtime cost over the ownership period + switching/exit cost.
   - Do not defer the lifecycle TCO table or collapse it to sticker/monthly price: compare all visible TCO factors now and mark unverified specs, missing baseline numbers, or absent local parts/reliability data explicitly as `unknown` (`explicit-states`) rather than assuming they are fine.
   Done when: every survivor has a lifecycle TCO and reliability/repairability comparison against baseline, with unknowns flagged explicitly.

5. **Separate objective lifecycle facts from personal taste and recommend cleanly.**
   - Partition what evidence settles (lifecycle TCO, verified reliability, local parts/support, real capacity) from irreducible personal taste or risk appetite (aesthetics, noise feel, brand comfort, feature extras; `formulate` empirical-vs-preference split).
   - Present the top pick (or a tight Pareto frontier of 2–3 distinct trade-offs), explicitly explaining why each originally pasted option won, lost, or was disqualified, and ask the user only the remaining taste/budget call (`principles` "Asking him anything"; `plain-report`).
   Done when: a clear recommendation (or 2–3 Pareto trade-offs) names why pasted and market options won or lost, with only personal taste left to the user.

## Examples

- **Personal appliance purchase (inverter AC or front-load washer under fixed budget):** A user pastes 3 e-commerce listings with headline specs ("Wi-Fi", "5-star", "steam") and asks which to buy. *Select option:* lock hard budget, room/load profile, and baseline (Step 1); query HVAC/appliance repair technicians and local parts availability (inverter PCB failures, drum bearings, service centers, real cooling/drum specs per manuals) before scoring listings (Step 2); screen all major brands under budget and cut units lacking local service/parts or reliable compressor/bearing records (Step 3); compare surviving models plus any viable pasted ones on 5-year TCO (purchase + install + electricity + expected repairs) flagging missing local data as `unknown` (Step 4); recommend the clear TCO/reliability winner and leave noise/aesthetic preference to the user (Step 5).
- **SaaS vendor selection (transactional email or managed database):** A teammate pastes 2 vendor pricing pages ("99.99% SLA", "dedicated IP"). *Select option:* pin monthly volume, budget cap, compliance/latency floors, and current setup as baseline (Step 1); gather independent ops reports on deliverability, outages, support, IP warm-up traps, and migration/egress lock-in (Step 2); screen the wider provider market using non-compensatory reliability/exit deal-breakers (Step 3); compare survivors on 2-year TCO including egress, support tier, and switching cost against baseline (Step 4); recommend the objective winner and surface only remaining team-preference trade-offs (Step 5).
