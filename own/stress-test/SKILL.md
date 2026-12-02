---
name: stress-test
description: Use when auditing the blast radius of a diff, PR, or migration beyond static grep ("what could this break"), verifying a brief's assertion about existing code ("make X public", "Y already handles Z") before designing on top of it, or running an adversarial review ("tear this apart", "find blind spots"). Finds the load-bearing safety fact, traces non-grep boundaries, attacks adversarially, and keeps only findings proven by running real code.
---

# Stress test

**Gate — skip when:**
- You need formal or exhaustive invariant verification (TLA+/SMT/property checking), mutation non-vacuity checks, or living proof-code sync (`prove`).
- You are gating a live/shared deploy or production rollout (`safe-step`), or making a trivial isolated local edit with zero cross-boundary callers (`minimum-work`).

A plausible blast-radius writeup sounds convincing whether it is true or false, and static grep misses every contract carried over the wire, database, cache, timing boundary, or third-party library. Audit changes and design assertions through **Non-Grep Boundary Census × Load-Bearing Safety Fact × Run-Proven Adversarial Findings**: isolate the one fact safety rests on, trace where symbol search stops, try to break the change adversarially, and admit **only** findings proven by running real code on the explicit evidence ladder.

## Steps

1. **Read the change or assertion whole and treat every claim as a hypothesis.**
   - Inspect the exact diff, modified/deleted symbols, and implicit behavioral shifts (null vs. throw, ordering, default values, serialization, side effects) from real source/PR commits — never a summary alone. Default to the active branch diff from its merge base through the working tree (`git diff`) when no target is named; start inspecting immediately rather than asking the user to send the branch.
   - When a brief asserts something about existing code (*"endpoint X already enforces tenant isolation"*, *"callers fall through cleanly"*), treat it as an unverified hypothesis to prove or falsify **before** designing on top of it.
   Done when: the exact behavioral delta (explicit and implicit) and every assumed safety claim are written down.

2. **Isolate the one load-bearing safety fact.**
   - Name the single core fact whose truth clears most risk (e.g., *"every downstream reader tolerates the new cache serialization and falls through identically on `null`"*).
   - Concentrate audit effort on proving or breaking this load-bearing fact rather than padding a speculative list of maybes.
   Done when: the load-bearing safety fact is stated as one falsifiable claim.

3. **Trace blast radius where static grep stops.**
   - Follow every boundary symbol search misses:
     - wire, HTTP, JSON, cookie, header, message-queue, and serialization formats (including other services or languages reading the same bytes/keys);
     - database schemas, migrations, caches, TTL/invalidation, and feature flags;
     - middleware, async/microtask, teardown, retry, and lifecycle ordering;
     - pinned third-party library source code and local patches (read the actual installed version, not memory);
     - callers and consumers two or three hops downstream.
   - Cite exact `file:line` for every boundary inspected; a search that finds nothing is still a record — list checked-and-cleared paths separately.
   Done when: every non-grep boundary relevant to the change is traced with real `file:line` citations, separating confirmed risks from cleared paths.

4. **Attack adversarially and prove every claim by running real code.**
   - Try to break the change or design across edge cases, malformed inputs, concurrent/out-of-order states, and consumer mismatches (for large or high-stakes diffs, fan out independent adversarial reviewers/models in isolated workspaces via `coordinate` and re-verify every finding).
   - Prove the load-bearing safety fact — or reproduce each failure — with an **executable run against the real code or installed library** (a focused repro script, failing test, or live command showing actual vs. intended output).
   - **Drop every unrun finding:** exclude speculation, style/naming nits, and hypotheticals unsupported by an execution. Report verified findings without silently editing product code during an audit unless asked.
   Done when: the load-bearing safety fact and every reported finding are backed by an executable run (or explicitly marked **unproven**), and unrun speculation is dropped.

5. **Report on the explicit evidence ladder (`plain-report`).**
   - Grade the load-bearing safety fact and every risk by the exact evidence tier reached:
     `claimed (worthless alone) < cited (file:line) < walked (step-by-step trace) < executed code (script/test on real code) < live system (reproduced end-to-end)`.
   - Hand back five tight parts: (1) **what actually changed** (including implicit behavior); (2) **the load-bearing safety fact** with its evidence tier and proof (or explicit **unproven**); (3) **verified findings only** (repro command, observed vs. intended output, `file:line`, likelihood and harm); (4) **checked and cleared** (plus count/reason of dropped unrun items); and (5) **cheapest pre-merge check** or repro to lock in.
   Done when: every safety claim names its evidence tier, every reported defect carries an executable repro, and cleared vs. dropped items are separated cleanly.

## Examples

- **Shared-auth PR & pre-design brief assertion:** A 12-line PR makes `parseAuthToken` return `null` instead of throwing, or a brief claims the export API endpoint already enforces tenant isolation so it can be exposed publicly. *Stress test:* treat the claim as an unverified hypothesis (Step 1); isolate the load-bearing safety fact (Step 2); trace gateway middleware ordering, cached responses, cookie/wire formats, downstream services, and pinned library source beyond grep (Step 3); run a real repro script against the actual handler/library proving whether cross-tenant access or auth fallthrough fails, dropping unrun guesses (Step 4); report the verified repro, cleared paths, and exact evidence tier reached (Step 5).
- **Non-software format/protocol change (warehouse or clinical ops):** A site proposes switching shipping barcode payloads from ASCII to a compact binary encoding after local scanner tests pass. *Stress test:* pin the exact payload change and assumed safety claim (Steps 1–2); trace non-local consumers (downstream carrier scanners, customs archival systems, manual fallback forms, label printers) (Step 3); run physical end-to-end scan tests across every downstream station and drop unrun guesses (Step 4); report verified incompatibilities, cleared stations, and exact evidence level reached (Step 5).
