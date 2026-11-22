---
name: reconstruct
description: Use when you must understand, interoperate with, alter or recreate an opaque artefact or finished system whose source or blueprint is absent (compiled binaries, undocumented APIs, rendered videos, physical products, legacy workflows). Extracts ground-truth structure and live boundary behavior, perturbs to test necessity, separates observed from inferred and unobserved scope, and verifies differentially against the original.
---

# Reconstruct

**Gate — skip when source exists:** If readable white-box source, editable project files or authoritative specs already exist, **skip this skill** (read directly, or use `decompose` to factor written instructions). Also skip when the system model is already understood and you only need *where* a single defect or bottleneck hides (`locate`).

Recovering an unknown design from a finished or opaque artefact is an ill-posed inverse problem: many plausible stories fit a shallow glance. Resolve it through two coupled loops (`Bounded Extraction × Differential Proof`): capture ground-truth anatomy and live boundary behavior, perturb one factor at a time to establish *necessity* while keeping observed facts, inferences and unobserved scope strictly apart, then run your recovered model forward against the original as an oracle to establish *sufficiency*.

## Steps

1. **Pin purpose, fidelity bar and authorization.**
   - State why you are reversing the artefact (*explain, interoperate, alter or recreate*), which exact properties must match the original, and which may be approximated or ignored.
   - Treat every surface guess or rough summary—including the requester's (filenames, sparse screenshots, exterior photos, happy-path logs)—as an unverified hypothesis, never as a specification.
   - Confirm authorization and record exact target identity (version, hash, dimensions or endpoint). Before probing a live or shared system, run `safe-step`.
   Done when: target identity, purpose, required matching properties, allowed approximations and challenged assumptions are written down.

2. **Measure ground truth and dissect structure non-destructively.**
   - Measure exact outer parameters and static anatomy directly from the original artefact first (container/format metadata, dimensions, exact or fractional rate, exact cut/transition timestamps, physical measurements, file/symbol inventory) before theorizing.
   - Separate modular layers to rebuild from atomic sub-assets kept intact, and sample densely across consecutive frames or boundary transitions where sparse snapshots miss short events. If you do not yet know *where* a feature lives inside a huge target, run `locate` first.
   Done when: exact outer specs, structural layers/inventory and dense transition or boundary observations are recorded directly from the artefact.

3. **Observe across the boundary and perturb for necessity.**
   - Static files prove what is packaged, never what runs. Whenever the artefact can execute or communicate, observe real inputs, outputs, wire traffic and state transitions across its live boundary.
   - Passive happy-path observation hides internal modes and mixes load-bearing rules with coincidence. Vary inputs across non-happy-path modes (expiry, errors, load, state transitions) and subtract, alter or mock one part, field, header or step at a time—then restore it—to prove causal *necessity* (what breaks vs. what is decorative).
   Done when: uncertain dependencies and hidden modes are settled by live boundary runs and single-factor perturbation (or explicitly marked untestable when live interaction is unavailable).

4. **Separate observed facts, inferences and unobserved scope.**
   - Keep a finding record with three explicit buckets: **Observed** (direct measurement or capture with its source/ordinal), **Inferred** (hypothesized rule derived from observations) and **Unobserved / Undetermined** (inputs, origins, layers or states outside your inspection window).
   - Bind every absence claim to what was actually inspected; an uncaptured origin, filter exclusion, missing static declaration or untested flow is unobserved scope, never proof of non-existence.
   Done when: every claim is tagged observed or inferred with its source, and every absence claim names its exact inspection boundary.

5. **Verify differentially against the original oracle.**
   - Run your recovered specification, client, formula or modular rebuild forward on identical inputs (render and diff frame-by-frame, replay against the live endpoint, or bench-test side-by-side) and compare outputs against the original—never settle for eyeballing or static inspection alone.
   - Treat every systematic residual or counterexample as an unrecovered rule; refine and re-check until discrepancies clear Step 1's fidelity bar, then log all remaining accepted approximations and unverified bounds and stop.
   Done when: automated or controlled differential checks clear the fidelity bar against the original oracle, with accepted approximations and unverified bounds logged.

## Examples

- **Undocumented partner sync service:** Rebuilding a client for an undocumented webhook service. *Reconstruct:* pin fidelity to exact auth, payload and retry behavior while treating a colleague's guess about headers as unverified (Step 1); inspect captured payload schemas and dense retry transitions (Step 2); vary inputs across expiry/error modes and strip one header at a time—restoring it after—to prove which signing header is required (Step 3); mark uncaptured webhook event types as unobserved rather than absent (Step 4); replay synthesized requests side-by-side against the sandbox and refine until zero systematic response mismatches remain (Step 5).
- **Non-software finished artefact:** Matching a discontinued signature pastry or rendered motion graphic with no original recipe or project file. *Reconstruct:* lock exact outer specs directly from the original—weight/crumb density or resolution/fractional fps/exact cut frames—and inspect densely at seams/transitions rather than sparse snapshots (Steps 1–2); test necessity by omitting or swapping one candidate ingredient or layer at a time and restoring it (Step 3); separate measured facts from guessed techniques (Step 4); compare the rebuilt output directly against the original via blind difference testing or frame-by-frame diff, logging accepted substitutions once the fidelity bar clears (Step 5).
