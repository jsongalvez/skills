---
name: diagnose
description: Use for unknown root causes, DB/state pollution, CI/trace forensics, missing-capability claims, or enforcement layers; skip known 1-line fixes. Isolates counterexamples, bans silent fallbacks, and enforces derive > block > warn > text.
---

# Diagnose

Eliminate the **failure class** at its true owning layer on the **first concrete failure** with a plausible systemic mechanism (auto-cued on 2nd repeat; keep the 1-line known-fix exemption).

## 1. Locate Causes, Isolate State, & Capture Counterexample
Skip bisection if failure is directly observed or space is tiny (2–3 checks), but always verify state hygiene and the first divergent event:
- **DB/state-pollution isolation first:** before patching product code, verify whether stale/shared DB rows, dirty scratch dirs, lingering locks, or leftover env state caused or masked the failure; reproduce on a clean isolated scratch state.
- **Minimal counterexample & first divergent event:** pin the smallest failing input and the **first real trace event** where observed state diverges from expected state.
- **Calibrate probe & bisect:** confirm probes fire on positive controls and stay steady on baseline noise (noisy miss = inconclusive, never "absent"). Map coarse mass across stages/cohorts to clear barren regions, keep >=2 rivals, and run the cheapest probe eliminating the most rivals.
- **Captured-trace forensics vs live measurement:** treat captured traces/dumps separately from live runs. Source attribution requires the **captured build's exact symbols and commit** — never match by function name against a different checkout; missing build-to-symbol mapping stays a hypothesis.
- **CI first-error extraction:** on failing CI jobs, pull and inspect the **actual job log** to extract the **first actionable error** before pushing speculative fixes.
- **Diffuse/coupled exit:** when calibrated probes show a diffuse failure with no isolable cause, record why local fixes cannot separate causes and pivot to structural redesign or route choice.

Done when: clean-state repro, minimal counterexample / first divergent event (or CI first error), and ruled-out suspects are logged (or diffuse handoff recorded).

## 2. Live Environment Lookups & Lifecycle/Opaque Routing
- Run live lookups (`python3 tools/deps/deps.py snapshot`, [environment-inventory.md](references/environment-inventory.md), local CLIs, `--help`, docs/source) instead of memory; test optional imports. Claim absence only when the layer probed ok (`EMPTY` or `ORPHANED`); `UNKNOWN` (probe failed/timed out) and `UNOBSERVED` (out of scope) keep last-known evidence and prove nothing absent. For opaque behaviour with absent/untrusted source, switch to inverse reconstruction; for scattered flags, collapsed statuses, or implicit lifecycles, open `explicit-states`.
- **Depleted provider/key/quota:** run live usage calls across open-plan providers and update affected plans/briefs.
- **Before claiming paid-only or owner-only:** try free local routes/CLIs and authorized third-party free APIs first; ask only if all free routes are recorded unavailable (`principles` Owner authority).
- **Native switches first:** check the owning layer's docs/flags before building.

Done when: live lookups ran and native switches/free routes were checked.

## 3. Name the Failure Class & Halt Patching
- **Evidence:** state mechanism (action, assumption, ground truth with `file:line`/log), separating **damage** from **cost**.
- **Halt & propose now:** group recurring false flags, retries, and limit raises into **one failure class**, **immediately stop active patch or limit-raise runs**, and **in this reply** propose removing it at its source (drop silent fallbacks + require the dependency, or narrow what the check may decide) — even when wider redesign is also requested.
- **2nd fix for one failure:** state the shared premise behind failed fixes and run a crucial observation testing it before another edit; if repeats hit a workflow, pipeline, or plan, run a read-only branch-by-branch workflow audit (see [enforcement-layer.md](references/enforcement-layer.md)).
- **Owning layer & prior art:** name the layer controlling the guarantee and its field term; check >=2 outside fields (`research`) for the shared structural move.

Done when: mechanism, damage vs cost, class, owning layer, and outside move are stated (and patching halted).

## 4. Proof Ladder (`derive > block > warn > text`) & Anti-Masking
Pick the highest machine-sensed rung via [enforcement-layer.md](references/enforcement-layer.md) (if a consequential failure is invisible to machinery, create the smallest reliable machine-readable signal before settling for prose, or reuse an existing signal):
1. **Derive** — eliminate impossible states by construction (`explicit-states` / `verify` single-source).
2. **Block at owner boundary** — enforce inside the actual DB, dispatch, client, schema, or CI owner (ratchet legacy code via `skills-maintain install-hooks`).
3. **Warn on heuristics** — non-blocking sensed flag or hook sensor (never treated as proof).
4. **Text** — short judgment prose only when unenforceable.

- **Ban failure masking:** never mask failures with mocks, swallowed exceptions, silent retries, silent fallbacks, or coercing uncertain spend/status to zero or green. Delete silent fallbacks, require the dependency loudly now, and strip excuse text (`fallback`, `temporary`, `hack`, `workaround`).
- **Differential gating:** isolate, meter, or gate the offending sub-case — never shrink a global cap breaking healthy callers.
- **Cost & contrast guard:** state fix cost; prove bad-event detection without blocking an adjacent valid event (Bypass A/B); scope permanent tests via `minimum-work`.

Done when: rung, true owner, sensor, cost, and bad-vs-clean contrast guard are stated and all failure-masking paths/excuses are deleted.

## 5. Prove the Class Gone
Reproduce original + one sibling member on clean scratch state, apply the fix, and verify both pass (else mark "not verified" with exact steps).

Done when: original + sibling pass on clean state, or unproven status is recorded.
