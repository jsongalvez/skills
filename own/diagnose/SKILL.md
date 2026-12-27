---
name: diagnose
description: Use for unknown root causes, systemic or repeated failures, DB/state pollution, failing CI, choosing where to enforce a rule, or before telling the user something is impossible, paid-only, or needs their hands. Reproduces on clean state, halts symptom patching on the first systemic failure, probes live routes with closed states, bans silent fallbacks, and enforces derive > block > warn > prose.
---

# Diagnose

Eliminate the **failure class** at its true owning layer on the **first concrete failure** with a plausible systemic mechanism (auto-triggered on any 2nd repeat; skip only for obvious 1-line local fixes with a directly visible cause).

## 1. Isolate State, Reproduce Clean, & Capture Counterexample

- **Rule out DB/state pollution first:** stale/shared DB rows, dirty scratch folders, lingering locks, leftover env vars, or competing jobs can cause or mask a failure. Reproduce in a clean, isolated scratch environment before patching product code.
- **Minimal counterexample & first divergent event:** pin the smallest failing input and the earliest real trace event where observed state diverges from expected state. On failing CI jobs, pull the actual job log and extract the **first actionable error** before pushing fixes.
- **Calibrate the probe:** prove your detector fires on a known bad control and stays quiet on a clean baseline (a noisy miss is inconclusive, never "absent").
- **Captured-trace forensics vs. live measurement:** read crash dumps and captured traces strictly with the **exact build's symbols and commit**—never match by function name against a different checkout; missing build-to-symbol mapping stays a hypothesis.

## 2. Narrow Causes Before Editing

- **Treat every suggested cause as one suspect**—including your own first guess.
- **Map coarse mass first:** compare failing vs. healthy stages, machines, cohorts, or periods to clear barren regions; check for billing, volume, or load shifts.
- **Keep >=2 rival explanations alive** and run the cheapest test that eliminates the most rivals; log what each probe ruled out.
- **A restart destroys evidence:** if service must recover now, capture logs and state first and never call the restart a fix.
- **Diffuse/coupled exit:** when calibrated probes prove no single isolable cause exists, log why local fixes cannot separate causes and pivot to [design](../design/SKILL.md).

## 3. Probe Live Capabilities & Free Routes Before Claiming Impossible / Paid-Only

Before telling the user something is impossible, costs money, or requires manual hands:
- **Probe live, never memory:** check installed commands (`--help`), native tool switches/settings, optional imports, other reachable machines/devices, and live account/quota status calls.
- **Depleted provider/key/quota:** run live usage calls across remaining open-plan providers in the same turn and update affected plans/briefs.
- **Try every authorized free route first:** free local CLIs, other reachable machines, and authorized third-party free-tier APIs (confirming no auto-charge and respecting ToS; never scrape behind login walls).
- **Keep four probe states strictly separate ([explicit-states](../explicit-states/SKILL.md)):**
  - `PRESENT` — verified live now.
  - `EMPTY` / `ORPHANED` — layer probed cleanly and the item is absent.
  - `UNKNOWN` — probe failed or timed out; retains last-known evidence and **proves nothing absent**.
  - `UNOBSERVED` — outside probed scope; **proves nothing absent**.
- **Secrets:** look for a local secret-intake helper (one-time link, password manager) rather than asking for keys in chat.
- **Bounded stop:** set a probe limit, try each discovered route once, report "found no free route" (never "none exists") with what failed, give the price, and ask per [principles](../principles/SKILL.md).

## 4. Name the Failure Class & Halt Patching

- **State mechanism with `file:line`/log**, separating **damage** from **cost**.
- **Halt & propose removal now:** group recurring false alarms, retries, and raised limits into **one failure class**, stop active patch or limit-raise runs immediately, and propose removing it at its owning source in the same reply—even when wider redesign is also discussed.
- **On a 2nd fix for one failure:** state the shared premise behind both failed fixes and run a crucial observation testing it before another edit. If repeats hit a written workflow or runbook, run a read-only branch-by-branch audit ([workflow-audit](../distill/references/workflow-audit.md)).
- **Owning layer & outside prior art:** name the layer that owns the guarantee, check >=2 outside fields ([research](../research/SKILL.md)) for the structural move.
- **Routing:** scattered flags/collapsed statuses → [explicit-states](../explicit-states/SKILL.md); opaque artefact with absent/untrusted source → [reconstruct](../reconstruct/SKILL.md).
- **RESHAPE:** If the substrate or boundary makes the failure class inherent, take it to the [Principal Architect](../principal-architect/SKILL.md#4-standing-architectural-laws).

## 5. Proof Ladder (`derive > block > warn > prose`) & Anti-Masking

Enforce on the highest machine-sensed rung at the **true owner boundary** (not outer wrapper theater; reuse existing signals, or emit the smallest reliable machine-readable signal before settling for prose):
1. **Derive:** eliminate impossible states by construction (single source, generated artifact, unforgeable type, closed state model).
2. **Block at owner boundary:** DB constraint/role/transaction, dispatcher permit, client constructor, schema check, CI, or commit hook.
3. **Warn on heuristics:** non-blocking sensed flag or heuristic check—never treated as proof.
4. **Prose:** short judgment only when no machine can distinguish right from wrong.

- **Ban failure masking:** never hide failures with mocks, swallowed exceptions, silent retries, or silent fallbacks. Require dependencies loudly and strip excuse comments. Keep [unknown distinct from zero or green](../explicit-states/SKILL.md).
- **Differential gating:** route cap/trade-off fixes to [optimize](../optimize/SKILL.md).
- **Cost & contrast guard:** state enforcement cost, scope permanent tests via [minimum-work](../minimum-work/SKILL.md), and prove detection catches a seeded bad event without blocking an adjacent valid event.

## 6. Prove the Class Gone

Reproduce the original failure **plus one sibling member of the same class** on clean scratch state, apply the fix, and verify both pass (otherwise mark `not verified` with exact steps).

## Done when
- Clean-state reproduction, minimal counterexample / first divergent event (or CI first error), and ruled-out suspects are logged.
- Live lookups used closed probe states (`PRESENT`/`EMPTY`/`UNKNOWN`/`UNOBSERVED`) and checked native switches + free routes before escalating.
- Failure class, true owner, Proof Ladder rung, cost, and bad-vs-clean contrast guard are stated, failure-masking paths are deleted, and original + sibling pass on clean state (or unproven status is explicit).
