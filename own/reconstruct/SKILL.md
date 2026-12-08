---
name: reconstruct
description: Use when you must understand, interoperate with, alter, or recreate an opaque artefact or finished system whose source or blueprint is absent (compiled binaries, undocumented APIs, rendered videos, physical products, legacy workflows). Extracts ground-truth structure and live boundary behavior, perturbs to test necessity, separates observed from inferred and unobserved scope, and verifies differentially against the original.
metadata:
  discovery: index-only
---

# Reconstruct

**Gate — skip when source exists:** If readable white-box source, editable project files, or authoritative specs already exist, **skip this skill** and read directly.

Recovering an unknown design from an opaque artefact is an ill-posed inverse problem: shallow clues fit many wrong stories. Resolve it through two coupled loops (**Bounded Extraction × Differential Proof**): measure ground-truth anatomy and live boundary behavior, perturb one factor at a time for *necessity* while keeping observations separate from inferences and unobserved scope, then verify forward against the original as an oracle for *sufficiency*.

## 1. Pin Purpose, Fidelity Bar, & Scope
- State why you are reversing the artefact (*explain, interoperate, alter, or recreate*), pin concrete quantitative matching properties and tolerances (never unpinned placeholders), and name allowed approximations.
- Treat every surface guess or rough summary (filenames, sparse screenshots, exterior photos, happy-path logs) as an unverified hypothesis, never a specification.
- Record exact target identity (version, hash, dimensions, endpoint). Only check external authorization before probing unowned third-party live services (and run `execute-safely` on live/shared systems); proceed directly on owned, local, or bench-test artefacts without adding approval blockers.

Done when: target identity, purpose, concrete fidelity bar, allowed approximations, and challenged assumptions are written.

## 2. Measure Ground Truth & Dissect Non-Destructively
- Measure exact outer specs and static anatomy directly from the original first (container/format metadata, dimensions, exact or fractional fps, exact cut/frame timestamps, physical dimensions, file/symbol inventory) before theorizing, and derive every rebuild/diff parameter from those measured values rather than hard-coding guessed specs or constant frame rates.
- Separate modular layers to rebuild from atomic sub-assets kept intact, and sample densely across consecutive frames or boundary transitions where sparse snapshots miss short events.

Done when: exact outer specs, modular layers, and dense transition observations are measured directly.

## 3. Observe Live Boundary & Perturb for Necessity
- Static files prove what is packaged, never what runs. Whenever executable or interactive, observe real inputs, outputs, wire traffic, and state transitions across the live boundary.
- Vary inputs across non-happy-path modes (expiry, errors, mutations, load) and subtract, alter, or swap one part, field, header, or step at a time — then restore it — to prove causal *necessity* (load-bearing vs decorative).

Done when: hidden modes and dependencies are settled by live boundary runs and single-factor perturbation (or marked untestable).

## 4. Separate Observed, Inferred, & Unobserved Scope
- Tag every finding into three buckets: **Observed** (direct measurement/capture with source), **Inferred** (hypothesized rule), and **Unobserved / Undetermined** (inputs, origins, or states outside the inspection window).
- Bind every absence claim to what was actually inspected; uncaptured scope is unobserved, never proof of non-existence.

Done when: every claim carries observed/inferred provenance and absence claims name their inspection boundary.

## 5. Verify Differentially Against the Original Oracle
- Run the recovered spec, client, or rebuild forward on identical inputs (frame-by-frame diff, live endpoint replay, or side-by-side bench test) against the original — never settle for eyeballing or static checks alone.
- Treat systematic residuals as unrecovered rules; refine until the fidelity bar clears, then log accepted approximations and unverified bounds.

Done when: differential checks clear the fidelity bar against the original oracle with remaining bounds logged.
