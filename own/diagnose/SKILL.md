---
name: diagnose
description: Use when a failure's root cause or structural class is unknown/unfixed, on missing-capability or owner-only claims, or choosing enforcement layers; skip when the cause is already a known 1-line typo/config fix. Calibrates probes, runs live lookups, names the failure class, removes silent fallbacks, and enforces derive > block > warn > text.
---

# Diagnose

Eliminate the **failure class** at its owning layer on the **first concrete failure** with a plausible systemic mechanism (auto-cued on 2nd repeat; keep the 1-line known-fix exemption).

## 1. Locate Elusive Causes (Containment × Detection)
Skip if failure is directly observed or space is tiny (2–3 checks).
- **Calibrate probe:** confirm probe fires on positive control and stays steady on baseline noise (noisy miss = inconclusive, never "absent").
- **Map coarse mass:** measure cheaply across stages, cohorts, windows, or resources to clear barren regions first.
- **Bisect by diagnosticity:** keep >=2 rivals; run cheapest probe eliminating most rivals. Log driver and ruled-out suspects.
- **Diffuse/coupled exit:** when calibrated probes show a diffuse failure with no isolable cause, record why local fixes cannot separate the causes and pivot to structural redesign or route choice instead of random bisection.

Done when: driver is isolated above noise (or bounded diffuse and handed off) with suspects logged.

## 2. Live Environment Lookups & Lifecycle/Opaque Routing
- Run live lookups (`python3 tools/deps/deps.py snapshot`, [environment-inventory.md](references/environment-inventory.md), local CLIs, `--help`, docs/source) instead of memory; test optional imports. Claim absence only when the layer probed ok (`EMPTY` or `ORPHANED` for a previously seen item); `UNKNOWN` (probe failed/timed out) and `UNOBSERVED` (layer or tool outside requested scope) keep last-known evidence and prove nothing absent. When diagnosing opaque behaviour whose source is absent or untrusted, switch to inverse reconstruction; when failure stems from scattered flags, collapsed statuses, or implicit lifecycles, open `explicit-states`.
- **Depleted provider/key/quota:** run live usage calls across open-plan providers and update affected plans/briefs.
- **Before claiming paid-only or owner-only:** try free local routes/CLIs and authorized third-party free APIs first; ask only if all free routes are recorded unavailable (`principles` Owner authority).
- **Native switches first:** check owning layer's docs/flags before building.

Done when: live lookups ran and native switches/free routes checked.

## 3. Name the Failure Class & Halt Patching
- **Evidence:** state mechanism (action, assumption, ground truth with `file:line`/log), separating **damage** from **cost**.
- **Halt & propose now:** group recurring false flags, retries, and allowance/limit raises into **one failure class**, **immediately stop any active patch or limit-raise run**, and **in this reply** propose removing it at its source (drop silent fallbacks + require the dependency, or narrow what the check may decide) — even when wider redesign/pathfinding is also requested; never defer that proposal to later research.
- **2nd fix for one failure:** state the shared premise behind failed fixes and run a crucial observation testing it before another edit; if repeats hit a workflow, pipeline, or plan, run a read-only branch-by-branch workflow audit (see [enforcement-layer.md](references/enforcement-layer.md)).
- **Owning layer & prior art:** name the layer controlling the guarantee and its field term; check >=2 outside fields (`research`) for the shared structural move.

Done when: mechanism, damage vs cost, class, owning layer, and outside move are stated (and patching halted).

## 4. Strongest Layer (`derive > block > warn > text`)
Pick the highest machine-sensed layer via [enforcement-layer.md](references/enforcement-layer.md) (when a consequential failure is invisible to machinery, create the smallest reliable machine-readable signal before settling for prose, or reuse an existing adequate signal):
1. **Derive** — enforce by construction (`explicit-states` / `verify` single-source).
2. **Block** — sensed hook, guard, type, or constraint (ratchet legacy code via `skills-maintain install-hooks`).
3. **Warn** — sensed status flag.
4. **Text** — short judgment prose only (instructions to an actor who failed are patches).

- **A silent fallback that hides a missing dependency or error is a defect:** delete it, require the dependency loudly now, and strip excuse text (`fallback`, `temporary`, `hack`, `workaround`).
- **Differential gating:** isolate, meter, or gate the offending sub-case — never shrink a global cap breaking healthy callers.
- **Cost & contrast guard:** state fix cost; prove bad-event detection without blocking an adjacent valid event (Bypass A/B); scope permanent tests via `minimum-work` (resource/integrity risk).

Done when: layer, sensor (existing or new), cost, and bad-vs-clean contrast guard are stated and silent fallbacks/excuses are deleted.

## 5. Prove the Class Gone
Reproduce original + one sibling member, fix, and verify both pass (else mark "not verified" with steps).

Done when: original + sibling pass, or unproven recorded.
