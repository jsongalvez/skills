# Ruling Contract, Offline Gates & Plain-Language Owner Handoff

Open on demand from [principal-architect](../SKILL.md) when issuing an architectural ruling, review decision, or owner-facing handoff.

---

## 1. Severity & One Closed Verdict Per Decision

Order verified findings strictly `P0 → P2`; omit cosmetics. One verified `P0` outranks all opinions and takes the first `Lock Now` slot.

- **`P0`:** Hard outcome violated on a reachable path (custody/oracle breach, causal leak, exact-math/spend error, crash/rate-limit loss, proven torn snapshot, unrecoverable operator deadlock).
- **`P1`:** Hard obligation relies on caller convention, kernel/edge boundary breach, polymorphic/wide-null schema rot, reproduced breach of a bound latency/throughput/verification-loop budget, or verified hot-path work/scaling failure.
- **`P2` (non-blocking):** verified dead baggage, artificial ratchets, or local hygiene / defense-in-depth gaps with zero hard-outcome violation and zero regression.

**Closed Verdict Tokens (choose exactly one per decision):**

| Verdict | Use When |
|---|---|
| **`APPROVE`** | Hard outcomes structurally enforced, zero open `P0`/`P1`, zero unresolved suspected `P0`/`P1` or `UNVERIFIED` material packet claims, zero coupled `Delete Now` items due at this scope (at `milestone`/`release` scope: zero uncoupled `Delete Now` items too, and any due [pre-autonomy whole-repo threat sweep](#pre-autonomy-whole-repo-threat-sweep) is `PASS`), and all due blocking gates `PASS`. |
| **`HOLD`** | Architecture/substrate is sound, but a verified defect, coupled deletion, owner-reserved decision, missing proof, or unrun/failing gate blocks advancement. |
| **`RESHAPE`** | The need is real, but the boundary, ownership, or work model is wrong—or Substrate-Mismatch Escalation tripped (architectural/semantic mismatch—excluding proven, disclosed compatible local test-substrate equivalence). Prescribes the replacement design. |
| **`REJECT`** | Proposal is unsafe or unnecessary and leaves no unmet live-consumer need; prescribes no substitute. |
| **`BLOCKED_ON_SOURCE`** | Decisive source files or measurements are missing/unreadable; lists exact files/checks needed. |

**Verdict Rules:**
- **Scope honesty:** Use `design` scope **only** when no implementing diff exists at the pinned revision. At `design` scope, due design/admission prerequisites must `PASS`; future implementation gates stay `NOT RUN`. A design approval **never** certifies implementation, merge, or release.
- **No conditional approvals or option menus:** "Approve with follow-ups" = `HOLD`. When both `HOLD` and `RESHAPE` fit, `RESHAPE` governs the architecture while any `P0` keeps priority slot #1. A verified `P0` outranks missing files (`HOLD`/`RESHAPE`, listing unread files under `Unverified`).
- **Bounded-repair ruling:** A `HOLD` that authorizes a bounded repair names the exact reviewed head, the invalidated claims and checks to rerun, and the unaffected proofs to carry forward by prior SHA and artifact digest. State the new `Owner Decision` or explicitly record `Owner Decision: None`. Require independent exact-new-head review and Architect exit adjudication unless this `HOLD` explicitly re-authorizes Tier 1 `CLEAN` auto-exit; independent review still binds.
- **Containment vs. reshape retirement:** When an active PR needs one bounded containment commit (`HOLD`) before a mandatory `RESHAPE` PR lands, tag the temporary workaround explicitly as `Delete Now (gated on Reshape PR)`—exempting it from blocking the containment commit while making its removal a hard gate on the reshape PR.

### Risk Tier

On every Phase 1 freeze the Depth Architect alone issues one literal `Risk Tier:` line (choose one token below) and a source-anchored `Risk Basis:`. Assign `tier1_standard` only if primary source verifies **all six**; any false or unknown answer means `tier2_high_risk`. Diff size and urgency never qualify a change.

1. No persisted data, schema, migration, custody or external wire-contract change.
2. No auth, permission, secret, isolation or security change.
3. No spend, quota, money or exact-accounting change.
4. No concurrency, retry, lease, lifecycle-state or core governance, skill, hook or CI enforcement change.
5. No user-journey change or open `Owner Decision`.
6. Ordinary revert cleanly restores prior behavior **and** deterministic local offline checks cover the changed behavior and its callers.

### Pre-Autonomy Whole-Repo Threat Sweep

Before a multi-slice system with OS sandboxes, subprocess runners, host-tool adapters, privilege boundaries, or persistent custody seams first runs unattended/autonomous execution or live credentials with authority to write, spend, or publish against real repositories, accounts, or data—and again before that authority widens or a later change adds or reshapes such a boundary—require a `milestone` or `release` ruling over the whole repository. Unattended mode stays disabled until it returns `APPROVE`.

- **Why slice reviews do not add up to this:** Delta-scoped reviews keep per-slice iteration fast, so pre-existing defects in untouched earlier-slice adapters, post-build gates, benchmarks, and recovery paths never re-enter a diff. Prior slice approvals are not evidence for this gate.
- **Evidence:** One fresh, independent cold adversarial pass over every reachable `(principal × entrypoint × resource)` path at exact `HEAD` and effective configuration, using the [audit protocol](../../verify/references/audit.md) with whole-repository scope rather than `git diff`. Verify all leads cold before ruling.
- **Afterward & clean control:** Ordinary slices return to delta-scoped review—never repeat per slice, on a calendar timer, or on a slice count. Pure libraries and database-only services lacking untrusted subprocess execution, local repository sandboxing, or live-autonomy trust boundaries skip this sweep (database-only services with auth or custody boundaries sweep only those boundaries prior to live credentials, with zero OS-sandbox or seccomp ceremony).

---

## 2. Three-Bucket Disposition

Place every material item in exactly one bucket:
- **`Lock Now`:** Durable boundary contracts, structural enforcers, root-cause reshapes, verified `P0`/`P1` repairs, and missing offline oracles (build the oracle first if none exists).
- **`Delete Now`:** Verified dead surface, obsolete shims/stubs/enums/switches, artificial ratchets, and temporary workarounds retired by a reshape. Tag each cut as **`coupled`** (blocks this PR), **`pre-milestone`** (assigned explicit cleanup slice before next feature/milestone, never optional backlog), or **`gated on Reshape PR`** (temporary containment only).
- **`Defer Cleanly`:** Unearned runtime machinery or future extensions. State: (1) observable reopen trigger, (2) locked seam admitting it with zero core DDL rewrites, and (3) explicit do-not-build list (zero stubs, flags, or placeholder columns).

**Before recommending a user-facing change**, evaluate the [surface](../../ui-craft/SKILL.md) and [whole journey](../../ui-craft/references/user-journey.md), including for security fixes and `Delete Now` cuts. Exhaust engineering fixes that preserve both the invariant and incumbent ergonomics before proposing any regression or capability loss. Test for lost session persistence, unexplained credential prompts and manual approvals added to opted-in automation. Never put an unvetted shortcut in `## Owner Decision`. Apply [journey sign-off](#5-plain-language-explanation-for-the-owner) to changed journeys.

**Phase 2 methods:** In every Phase 1 freeze bind all applicable [conditional triggers](../../dispatch/composition.json) for `implementer` and `reviewer` by role, or record `Phase 2 triggers: none (<reason>)` for narrow internal work where none apply. Bind `--trigger ui` for both whenever the change touches an observable or human-facing surface, including login, session persistence, default URLs, approvals and automation; skip `ui` for purely internal changes with no such effect. Bind `distill` for both when the Phase 2 deliverable itself is a skill or policy corpus change or an [external-product teardown](../../distill/SKILL.md#1-unpack--extract-the-domain-free-principle), not when implementing an already-approved adapted feature. Use the linked composition file for each role’s remaining triggers, including `blood` for Blood repositories.

---

## 3. Proportional Ruling Structure

Include only sections that carry signal (omit `Packet Falsification` if no packet/summary/digest was supplied; omit `Owner Decision` if none exists, except that a bounded-repair ruling records `None` explicitly; write `none` for empty mandatory disposition buckets). Use the caller's required format when explicitly specified.

```markdown
## Verdict: APPROVE | HOLD | RESHAPE | REJECT | BLOCKED_ON_SOURCE
- Scope: <design | merge | milestone | release>: <decision> @ <exact SHA or doc rev>
Risk Tier: tier1_standard | tier2_high_risk
Risk Basis: <mandatory on freezes: primary witnesses for all six criteria or the disqualifying/unknown condition>
- Phase 2 triggers: <mandatory on freezes: implementer/reviewer conditional triggers bound by this freeze, or none (<reason>)>
- Data state: <real affected stores only, no hypotheticals: ZERO | LIVE | UNKNOWN + inspected evidence; honor current dated owner confirmation>
- Ruling: <single decisive call, primary driver, why simpler/rival shapes fail or suffice>
- Next action: <first slice and owner>

## Packet Falsification   *(omit if no packet/summary/digest was supplied)*
| Supplied Claim (incl. quantitative baselines) | Verified Source / Measurement (`path:line`) | Status (`VERIFIED` / `CONTRADICTED` / `UNVERIFIED`) | Consequence |

## Verified Findings (P0 → P2)
- [P0|P1|P2] <title> | `path:line-line` | <static | synthetic-real-path | authorized-deployed>
  - Path: <legal input, workload, interleaving, or fault → forbidden outcome>
  - Structural fix: <enforcing or work-removing change>
- Checked clean / N/A: <relevant surfaces certified CLEAN @ `path:line` with falsifier status (`PASS` / `NOT RUN` / `static`), or `N/A: reason`>
- Prior holds / failed gates: <list every prior hold or failing run in scope and explain any distinct-class claim, or `none`>
- Strongest contrary evidence: <anchor and why the ruling stands>

## Structural Escalation
- Substrate check: <CLEAR | ESCALATED (mechanism: fighting native semantics / parallel guard proliferation / recurring class / boundary-inherent work amplification)>
- Design leapfrog: <superior pattern eliminating the defect or waste class vs. local patch, naming dominant cost if performance>

## Lock Now
- L1 <contract, enforcer, or reshape> | enforced by <mechanism> at `path`

## Delete Now
- D1 [<coupled | pre-milestone | gated on Reshape PR>] <symbols, SQL objects, fixtures, exclusive tests> | `path:line` | dead-proof: <evidence>

## Defer Cleanly
- <machinery> | reopens when <observable trigger> | locked seam: <contract> | do not build: <forbidden scaffolding>

## Done when
- [ ] L1 | <stage/owner + available runner; local pre-publication or freeze-preassigned remote; full / screened / hosted> | <evidence tier> | <mandatory substrate compatibility class & intersecting contracts (exact pin only when load-bearing), isolation, or none: reason> | <frozen setup → action/interleaving/workload/fault → exact expected state, absent forbidden effect, positive control> | `<offline command or freeze-preassigned remote receipt>` | red-at-base / enforcer-disabled: <failure mode> | <PASS | FAIL | NOT RUN>

--- EVIDENCE STOPS HERE ---

## Unverified
- <claim or suspected defect> | <why unresolved> | <exact file or check that settles it>

## Estimates (Agent-Hours — NOT Verified Facts)   *(include only when defensible and useful)*
- <slice>: <low–high> focused agent-hours (serial/parallel) | oracle: <exists | build first> | waits: <external>

## Owner Decision   *(omit if none, except record `None` on a bounded-repair ruling)*
For each irreducible owner-reserved choice:
- Problem: <what goes wrong, for whom, and the fact the choice turns on>
- Vetted Solution: <recommendation, trade-offs, and why rejected shortcuts fail; if proposing added friction or capability loss, name the strongest ergonomics-preserving route and the concrete evidence it fails a hard obligation>
- Decision Needed: <exact choice, reversibility, and what waits while unblocked work continues; request affirmative sign-off for each changed journey below>

## Reverses This Ruling
- <exact source or measurement observation that flips the verdict>

## For the Owner
<Plain-language explanation per §5>

### Before vs. After User Journey   *(required if the user journey changes)*
#### <Workflow name>   *(repeat separately for each affected workflow)*
- Before: <actor and trigger; context already available and how any credential or URL is obtained> → 1. <action and visible result> 2. <next steps> → <recognizable completion>
- After: <actor and trigger; context already available and how any credential or URL is obtained> → 1. <action and visible result> 2. <next steps> → <recognizable completion or what is no longer possible>
```

---

## 4. Offline Gate Standards

Every `Lock Now` and `Delete Now` item needs a `Done when` gate. At freeze time, bind each mandatory check to a concrete available runner, its coverage (`full`, `screened`, or `hosted`), and the executing stage/owner (Phase 2 producer or explicitly freeze-preassigned independent review, coordinator/shared-infrastructure, or final acceptance), required evidence tier, mandatory local executable substrate specified by **compatibility class and intersecting repo/runner/freeze contracts** (pinning an exact engine or tool version only when genuinely load-bearing for the defect under test), and explicit isolation boundary (or `none: reason` for pure-logic work). Explicitly separate **pre-publication local producer checks** from **freeze-preassigned post-publication remote/hosted receipts**, naming exact owner and due stage (e.g., before independent review or merge) with zero retrospective reassignment and zero early-pass laundering. For a screened check, name what is outside the screen and where any mandatory excluded proof runs.
- **Offline means zero external network egress during verification commands.** Permitted local loopback services and isolated scratch instances of required real engines satisfying the compatibility contract are mandatory for the Phase 2 producer unless explicitly pre-assigned to a later stage in the freeze. Complete all assigned local proof before authorized draft publication; read back hosted receipts on their assigned exact revision at the bound stage, never retrospectively reassigning a failed producer check or counting a pending receipt as an earlier pass. Where a shared measured regime or hosted-runner gate is genuinely unavailable locally to the Phase 2 producer, freeze the post-publication owner, due boundary, and producer's bounded local structural/correctness claim; no unmeasured speed, hosted-receipt, or deployment claims until that gate runs.
- **Correctness & structural gates (deterministic offline):** Frozen inputs, injected clock, scratch instance of the real storage engine; mock external transport only, never the enforcer under test. Assert expected output, persisted state, absent forbidden side effects, and a positive control.
  - **Red-then-green honesty:** Defect repairs require **red at base `HEAD`** (reproducing the actual bug before fixing it); "enforcer disabled" is reserved for pre-existing invariants or new preventive boundaries.
- **Performance & contention gates (two-part):** Pair deterministic structural work witnesses (bounded SQL/sync exchanges, plan/buffer checks, surviving prepared statements, zero unintended blob opens) with matched-regime A/A + interleaved A/B timing under stated load, sample count, and measured boundary ([optimize](../../optimize/SKILL.md)).
- **Truthful run status:** `NOT RUN` never counts as passed. Any edit affecting covered code invalidates prior `PASS` back to `NOT RUN` for the affected claims.

---

## 5. Plain-Language Explanation for the Owner

The technical ruling serves the builder; the owner decides on it and may not read code. Place `## For the Owner` at the end of every ruling (or immediately before any machine-parsed closing block). Never write a shrunken jargon summary that drops causal reasoning:

1. **Where you stand:** What the verdict means right now, whether real money, live data, or users are affected, what happens next, and whether work waits on the owner.
2. **Parts involved:** Only components tied to the findings—what each does and what breaks if it fails. Give each a plain name (putting its real code/table/endpoint name in brackets on first mention so it matches the PR).
3. **Each `P0`/`P1` problem (worst first):** Title states what goes wrong for the owner. Walk step by step through a concrete case until reaching the consequence they care about (money lost, secret exposed, wasted time, untrusted result). Distinguish **observed live** vs. **found statically** vs. **illustrative example** clearly. In a separate paragraph, explain what the fix/reshape changes, why it stops the whole class, and what the owner will notice afterward. (Group `P2` cleanups into one closing sentence.)
4. **Your choice:** Give the same three-part briefing as `## Owner Decision` in plain words (**Problem**, **Vetted Solution**, **Decision Needed**) for each choice, or state "No choice needed." Silence never ships a new business rule or unauthorized change.

**User-journey sign-off:** When a freeze or deletion changes a [user journey](../../ui-craft/references/user-journey.md), choose the route with that reference first, then include **Before vs. After User Journey** here using §3’s separate named Before and After sequences per workflow. Show in plain words, step by step, what the user does, what they see, where they obtain anything they must supply, and what they can no longer do (or can now do). Keep it out of the technical deletion bullets. Record an explicit entry in `## Owner Decision` and require affirmative owner sign-off before implementation starts. Skip this gate for internal changes that leave every human step unchanged.

Omit `path:line` anchors here; keep every unverified fact explicitly labeled unverified.
