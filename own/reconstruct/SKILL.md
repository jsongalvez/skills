---
name: reconstruct
description: Use when you must understand, interoperate with, alter, or recreate an opaque artefact or finished system whose source or blueprint is absent (compiled binaries, undocumented APIs, rendered videos, physical products, legacy black-box workflows). Measures ground-truth outer specs, perturbs live boundaries for causal necessity, separates observed from inferred and unobserved scope, and verifies differentially against the original oracle.
---

# Reconstruct

Recovering an unknown design from an opaque artefact is an ill-posed inverse problem: shallow clues fit many wrong stories. Solve it with two coupled loops (**Bounded Extraction × Differential Proof**): measure ground-truth anatomy and live boundary behavior, perturb one factor at a time for *necessity* while keeping observations apart from inferences and unobserved scope, then verify forward against the original as an oracle for *sufficiency*.

**Skip when source exists:** If readable white-box source, editable project files, or authoritative specs already exist, skip this skill and read them directly.

## 1. Pin Purpose, Quantitative Fidelity Bar, & Scope

- State why you are reversing the artefact (*explain*, *interoperate*, *alter*, or *recreate*), pin concrete quantitative matching properties and tolerances (never unpinned placeholders), and list allowed approximations.
- Treat surface guesses or rough summaries (filenames, sparse screenshots, exterior photos, happy-path logs) as unverified hypotheses, never specifications.
- Record exact target identity (version, hash, dimensions, endpoint). Check external authorization only before probing unowned third-party live services (and apply [execute-safely](../execute-safely/SKILL.md) on live/shared systems); proceed directly on owned, local, or bench-test artefacts without adding invented approval blockers.

## 2. Measure Ground Truth & Dissect Non-Destructively

- Measure exact outer specs and static anatomy directly from the original first (container/format metadata, dimensions, exact or fractional frame rate, exact cut/frame timestamps, physical measurements, file/symbol inventory) before theorizing. Derive every rebuild or diff parameter from those measured values—never hard-code guessed specs or constant frame rates.
- Separate modular layers to rebuild from atomic sub-assets kept intact, and sample densely across consecutive frames or boundary transitions where sparse snapshots miss short events.

## 3. Observe Live Boundary & Perturb for Causal Necessity

- Static files prove what is packaged, never what executes. Whenever the artefact is executable or interactive, observe real inputs, outputs, wire traffic, and state transitions across the live boundary.
- Vary inputs across non-happy-path modes (expiry, errors, mutations, load), then subtract, alter, or swap one part, field, header, or step at a time—and restore it—to prove causal *necessity* (load-bearing vs. decorative).

## 4. Separate Observed, Inferred, & Unobserved Scope

- Tag every finding into three buckets:
  - **Observed:** direct measurement or capture with exact source/command.
  - **Inferred:** hypothesized rule or mechanism.
  - **Unobserved / Undetermined:** inputs, origins, or states outside the inspection window.
- Bind every absence claim strictly to what was inspected; uncaptured scope is unobserved, never proof of non-existence.

## 5. Verify Differentially Against the Original Oracle

- Run the recovered spec, client, or rebuild forward on identical inputs (frame-by-frame diff, live endpoint replay, or side-by-side bench test) against the original—never settle for eyeballing or static inspection alone.
- Treat systematic residuals as unrecovered rules; iterate until the quantitative fidelity bar clears, then record accepted approximations and remaining unverified bounds.

## Done when
- Target identity, purpose, concrete quantitative fidelity bar, and allowed approximations are pinned.
- Exact outer specs, modular layers, and live-boundary necessity perturbations are measured (or marked untestable), with every claim split cleanly into Observed, Inferred, and Unobserved scope.
- Forward differential checks against the original oracle clear the fidelity bar with remaining bounds logged.
