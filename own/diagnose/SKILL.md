---
name: diagnose
description: Use the moment something fails (tool call, test, CI, wrong number, stale read), when a cause/bottleneck is unknown or intermittent, before claiming a capability is missing or owner-only, or when picking the strongest enforcement layer. Calibrates probes, runs live environment lookups, names the failure class, removes silent fallbacks, and enforces derive > block > warn > text.
---

# Diagnose

Triggered on any failure, unknown cause, missing-capability claim, or 2nd repeat failure (auto-cued by hooks). Eliminates the **failure class** at its owning layer instead of patching one case.

## 1. Locate Elusive Causes (Containment × Detection)
Skip if the failure is directly observed or the space is tiny (2–3 cheap checks).
- **Calibrate probe:** define the sighting; confirm fastest probe fires on a positive control and stays steady on baseline noise (noisy miss = inconclusive, never "absent").
- **Map coarse mass:** measure cheaply across stages, cohorts, windows, or resources to clear barren regions first.
- **Bisect by diagnosticity:** keep >=2 rivals; run the cheapest probe eliminating the most rivals (skip checks fitting every rival). Log driver and ruled-out suspects.

Done when: driver is isolated above noise (or bounded diffuse) with ruled-out suspects logged.

## 2. Live Environment Lookups
- Run live lookups (`python3 tools/deps/deps.py snapshot`, local CLIs, `--help`, docs/source) instead of memory; test optional imports.
- **Depleted provider/key/quota:** run real usage calls this turn across every open-plan provider and update affected plans/briefs.
- **Before claiming paid-only or owner-only:** try free local routes (including local helper CLIs) and authorized third-party free-tier APIs first; ask only when every free route is recorded unavailable (`principles` Owner authority).
- **Native switches first:** inspect the owning layer's docs/flags for an existing switch before building.

Done when: live lookups ran and native switches/free routes were checked before building or asking.

## 3. Name the Failure Class & Halt Patching
- **Evidence:** state mechanism (action, assumption, ground truth with `file:line`/log), separating **damage** from **cost**.
- **Unify & halt:** group symptoms, retries, and limit raises into **one failure class** and **immediately stop any active patching or limit-raise run**.
- **2nd fix for one failure:** state the shared premise behind failed fixes and run a crucial observation testing it before another edit.
- **Owning layer & prior art:** name the layer controlling the guarantee and its field term; check >=2 outside fields (`research`) for the shared structural move.

Done when: mechanism, damage vs cost, class, owning layer, and outside move are stated (and patching halted).

## 4. Strongest Layer (`derive > block > warn > text`)
Pick the highest machine-sensed layer:
1. **Derive** — enforce by construction (`verify` closed states/single-source).
2. **Block** — sensed hook, guard, type, or constraint (ratchet legacy code via `skills-maintain install-hooks`).
3. **Warn** — sensed status flag.
4. **Text** — short judgment prose only (instructions to an actor who failed are patches).

- **A silent fallback that hides a missing dependency or error is a defect:** delete it, require the dependency loudly now, and strip excuse text (`fallback`, `temporary`, `hack`, `workaround`).
- **Differential gating:** isolate, meter, or gate the offending sub-case — never shrink a global cap breaking healthy callers.
- **Cost & contrast guard:** state fix cost; pair any new ban/filter with an adjacent clean contrast check (Bypass A/B); keep permanent tests only for resource/integrity risk.

Done when: layer, sensor, cost, and contrast guard are stated and silent fallbacks/excuses are deleted.

## 5. Prove the Class Gone
Reproduce the original failure plus one sibling member, apply the fix, and verify both pass (else mark "not verified" with steps).

Done when: original + sibling repro pass, or unproven status is recorded.
