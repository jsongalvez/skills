---
name: locate
description: Use when a cause, bottleneck, cost sink or target is unknown, intermittent or elusive across a large or noisy space (before guessing a fix, optimizing a component or launching a deep scout). Calibrates a repeatable probe above noise, maps where mass concentrates coarsely, and narrows by diagnostic elimination.
---

# Locate

Finding an elusive target is the product of *where you look* and *whether your probe can see it* (`Containment × Detection`). Guessing a culprit, tweaking plausible parts or restarting a symptom wastes effort when the real driver hides in a large or noisy space. Calibrate a sharp probe first, measure coarsely across the whole space, then shrink the remaining space by elimination.

## Steps

1. **Define the sighting and calibrate the probe (Detection).**
   - Write the exact observable criterion for the target or discrepancy (separate the real phenomenon from nearby symptoms or proxies).
   - Pick or build the fastest repeatable **probe** that responds to it, and verify detection before searching: confirm it triggers on a known-present case (positive control) and stays quiet or steady on a known-absent baseline (negative control / noise floor).
   - For rare, noisy or intermittent phenomena, isolate confounds and amplify rate or repeat within a closed window until a negative result is trustworthy; treat a miss from a noisy or low-detection probe as inconclusive (`explicit-states`), never as "not there".
   Done when: one repeatable probe distinguishes target-present from baseline noise on real evidence (or a blind/noisy detector is flagged to fix first).

2. **Map where mass concentrates at coarse scale (Containment).**
   - Before hypothesizing a culprit or drilling into one part, measure cheaply across the **whole** candidate space (stages, resources, time windows, regions, cohorts or inputs) to see where time, cost, loss, variation or sightings actually cluster.
   - Use broad, cheap sensing first to clear barren regions; reserve deep inspection or expensive probes for regions where coarse data concentrates.
   Done when: the candidate space is partitioned with real measurements showing where most of the mass or anomaly sits, clearing the rest from immediate focus.

3. **Split and eliminate by diagnosticity.**
   - List the rival regions or explanations that survive Step 2 (at least two; resist anchoring on one pet theory).
   - Choose the cheapest next probe (`pathfinder` "Price it first") with the highest **diagnosticity** — one whose outcome eliminates the largest share of remaining candidates (halving/bisection, pooling groups to clear clean sets at once, contrasting known-good against known-bad, or testing a prediction where rivals disagree).
   - Skip checks whose result fits every surviving explanation (`pathfinder` "Price it first"; confirming facts without elimination power).
   Done when: sequential probes eliminate rivals until one concrete location, factor or boundary accounts for the sighting.

4. **Update the map, record the trail, and hand off.**
   - After every high-detection negative probe, lower that region's standing and shift effort to the remaining space; if splits never isolate a hotspot because the effect is diffuse across many coupled factors, stop narrowing and hand off to `pathfinder` (systemic redesign) or `climb` (switch route).
   - Record the pinned-down driver **and every ruled-out suspect** with the probe that cleared it, so later runs do not re-chase dead ends.
   - Hand the concrete finding to its owning skill: `eliminate-the-class` (remove the fault class), `climb` (switch route around a measured bottleneck), `explicit-states` (collapsed modes) or `make-it-visible` (ongoing views).
   Done when: the target is isolated and verified (or bounded as diffuse), ruled-out suspects are logged with evidence, and the next owning skill is named.

## When to skip

Skip when the candidate space is tiny and transparent (2–3 cheap checks where direct inspection costs less than calibrating a probe or coarse survey), or when the concrete failure is already directly observed (`eliminate-the-class`).

## Examples

- **Intermittent drop:** A billing sync silently drops ~2% of records and someone suspects a recent parser tweak. *Locate:* build a fast synthetic batch that triggers drops reliably above baseline noise (Step 1); break drop counts down coarsely by source, payload size and time window (Step 2) — 95% occur during a 5-minute midnight batch window regardless of parser version; split that window in halves and contrast dropped vs succeeded records to pinpoint a downstream rate-limit timeout (Step 3); log the ruled-out parser suspect and hand off the timeout class to `eliminate-the-class` (Step 4).
- **Non-software cost surge:** Monthly facility energy costs jumped 40% across a 6-zone building and a memo blames old lobby lighting. *Locate:* verify utility meter accuracy and normalize for weather/occupancy baseline (Step 1); measure coarse kWh draw per zone and hour (Step 2) — 85% of the jump sits in Zone 4 overnight when the floor is empty; split Zone 4's circuits in half while watching draw to isolate a stuck HVAC damper (Step 3); log the ruled-out lighting guess and repair the fault class (Step 4).
