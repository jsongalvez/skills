---
name: dispatch
description: Use when coordinating specialist agents, delegating work, resuming a delivery loop after a worker return or review HOLD, arranging PR fixups or sign-off, packaging external Architect handoffs, routing across separate quota pools, or running blind multi-model panels. Enforces role separation, fail-closed stage admission, capability-matched routing, decision continuity, and verified launch and wake receipts.
---

# Dispatch

Own flow from the user's direction to a verified outcome: **what moves next, who is qualified and independent to do it, what evidence unlocks the transition, and proof that the handoff landed.** A finished worker or review finding is an event to route, never an invitation for the coordinator to become the next worker.

**Skip when:** you are assigned directly as the solo executor or specialist (a quick fast-path edit or lookup under [principles](../principles/SKILL.md), a standalone solo task with no cross-role handoff, or an independent specialist producing your own work). A small fix inside an active multi-role delivery loop is still coordinated work—never solo by convenience.

**Boundaries:** [principles](../principles/SKILL.md) owns Act-vs-Ask authority and user communication; [frame](../frame/SKILL.md) owns unagreed intake and 5-field task cards; [execute-safely](../execute-safely/SKILL.md) and [workers](../execute-safely/references/workers.md) own permits, live headroom preflight, scratch isolation, disjoint ownership, stop-scopes, timeout triage, and closeout; [principal-architect](../principal-architect/SKILL.md) owns architectural reasoning; [minimum-work](../minimum-work/SKILL.md) owns scoping and deletion tests.

---

## 1. Stay in the Coordinator's Seat & Escalate Structural Blockers

- **Never self-implement on an active coordinated stream:** Inspect enough source to bind briefs, judge readiness, check receipts, and repair handoffs—never write product code, debug failing test suites inline, author architectural specs or skills unilaterally, or run wide investigations yourself. Small diff size, an unavailable specialist, or a missing launcher never authorizes taking the specialist's seat; keep the blocked branch visible and advance independent authorized work. Only an explicit reassignment makes you solo executor, and it never makes you independent of your own work.
- **Architect triage before fan-out:** For new or contested cross-cutting direction, research campaigns, multi-draft policy or skill authoring, or cross-cutting issue work, route the question to the [Architect](../principal-architect/SKILL.md) first (or cite an existing applicable ruling) before fanning out workers.
- **Reject hardware and contention excuses:** When a worker, benchmark, or review blames slow execution or recurring substrate failures on host load or limited resources, never accept extra hardware, looser budgets, or "rerun on a quieter host" as closure. Package the raw measurements and route them back to the Depth Architect (with authorized profiling) to locate the structural bottleneck.
- **Unlock decisions in leverage order:** Recover valid existing reviews, rulings, and completed research before commissioning replacements. Fix a compounding dev or verification bottleneck before feeding more implementation through it. Apply [minimum-work](../minimum-work/SKILL.md) to avoid speculative work—never as an excuse to collapse roles.

---

## 2. Match Capability, Independence, & Quota Pool

Bind concrete models, thinking efforts, context windows, and pools from local project or host config—never hardcode vendor defaults across environments.

| Specialist Role | Primary Job | Gating Authority | Routing & Cost Guardrails |
|---|---|---|---|
| **[Depth Architect](../principal-architect/SKILL.md)** | Cross-layer design, research framing, spec freezes, systemic slowness triage, final rulings, blind reconciliation | **Design & merge gate** | Reserve scarce or interactive capacity for high-leverage freezes and adjudications; deliver complete single-drop handoffs. |
| **Breadth Sweeper** | Fast, parallel read-only scouting across subsystems, dead-code or friction hunts, tiny bounded triage | **Non-gating only** | Never let a clean breadth report waive Adversarial Acceptance or certify critical failure paths; never assign long-horizon coding that drifts context and burns uncached tokens. |
| **[Implementer](../implementer/SKILL.md)** | Approved code, tests, migrations, profiling, and bounded repairs | **Builds & proves locally** | Route sustained coding to cache-stable profiles; batch waves on one warm prefix per [execute-safely](../execute-safely/SKILL.md). |
| **[Adversarial Acceptance Reviewer](../reviewer/SKILL.md)** | Independent exact-head challenge of diffs, invariants, and failure paths | **Pre-adjudication acceptance gate** | Always distinct from Implementer and Breadth Sweeper; anchors findings to exact candidate revision on the canonical record. |

- **Compose the governing set:** For the chosen role seat (this playbook for a delegated Coordinator), use [composition.json](composition.json) at the skills pin. Resolve the union of the seat, its `always` methods, the active `by_stage` methods and the `conditional` methods triggered by the assignment. Deduplicate and stop at the role hub's direct entries by default; do not recursively compose linked skills. The role's Method Skill Composition table is the derived view.
  - **Upload-only or bare receiver:** Add `upload_base` where the matching bytes are not verified preloaded, and include the unconditional and active-stage `upload_refs`. Resolve and pin these from the same revision as the governing set.
  - **Sealed blind exclusion:** Follow [blind-gates](references/blind-gates.md) uniformly. Zero `upload_base`, role, method or upload-reference bytes may reach an excluded slot, including through preloads or attachments. An unverified effective exclusion blocks the slot.
- **Non-seat specialists:** For non-seat specialists such as Breadth Sweepers, pin only the task's actually applicable Method Playbook(s) from [principles](../principles/SKILL.md) (e.g., [verify](../verify/SKILL.md), [diagnose](../diagnose/SKILL.md), [research](../research/SKILL.md), [minimum-work](../minimum-work/SKILL.md), [optimize](../optimize/SKILL.md)). Only a purely mechanical, bounded read-only inventory or lookup with no applicable Method Playbook may record `non-gating read-only lookup (no role seat)` instead. If ambiguous or substantive non-seat work has no clear governing playbook, clarify/remap or block it: never default to a role seat, invent a role file, or relabel coordinated work solo. A Breadth Sweeper remains non-gating.
- **Disjoint quota pools & effective launch tuple:** Treat browser-only interactive pools, CLI/API subscriptions, free tiers, and paid metered APIs as strictly disjoint. Never automate logins against browser-only pools, and never silently substitute another pool or weaker role when the requested route is unavailable. Before launch, verify the **resolved effective tuple**—`(role, governing_skill, quota_pool, model_version, effort, context_window, visibility_surface, read_only_enforcement)`—against actual launcher config or output rather than trusting a preset name. For `governing_skill`, record each required skill or upload reference's identity, pinned skills revision or content `sha256` digest, and verified delivery mode (`embedded` or `pinned-pointer`). For an admitted `blind-excluded` mode record the declared exclusion evidence per [blind-gates](references/blind-gates.md); for the bounded lookup case record its explicit no-seat marker instead. A role label, preset name, inherited parent context, mutable branch name, or target product repository `HEAD` is not skill evidence. Retain available usage, token, and cache receipts at closeout (marking unavailable metrics as unavailable) so [retrospective](../retrospective/SKILL.md) has ground truth.
- **Verify governing-skill delivery before every specialist launch:** Resolve the canonical bytes from the authorized skills source and inspect the actual final launch payload or rendered envelope for completeness, absence of truncation, and absence of conflicting duplicates across in-process, CLI, board assignment and external handoff transports.
  - **Embedded:** For upload-only/no-workspace-access receivers ([handoffs](references/handoffs.md)) and whenever verifiable receiver-side read/startup telemetry is unavailable, verbatim injection of every required pinned skill and upload reference into the actual starting payload is mandatory (directly embedded or via a verified host context-injection mechanism resolving to the same bytes). Reuse verified bytes that the packager already emits.
  - **Pinned-pointer:** Admit only a workspace-capable receiver with a verified receiver-readable path to the exact pinned bytes and an explicit read-first instruction, on a route with verifiable receiver-side read/startup telemetry ([workers](../execute-safely/references/workers.md)) matching that pin before substantive work. Without that observability, use verified verbatim injection instead; if neither mode is possible, block the route.
  - Block launch on a missing required pin, unreadable or unresolvable target, revision/digest mismatch, incomplete/truncated payload, conflicting duplicates, or unverified effective payload. Verify any declared exclusion via [blind-gates](references/blind-gates.md) or permitted no-seat lookup marker in the effective brief; silence is not an exception. Changing the skill pin, role, renderer/route, or target revision/assignment before pickup or on reassignment invalidates prior delivery and startup witnesses; re-verify before advancing.
- **Delivery, load, and compliance are different evidence:** Track `pinned & resolved`, `delivered / injected`, `load observed`, and `contract verified on return` separately ([explicit-states](../explicit-states/SKILL.md)). Where receiver read/startup telemetry exists, verify it against the same pin; missing required reads or byte mismatches block/invalidate the output. Verified verbatim injection (`embedded`) on a telemetry-free surface may proceed with read telemetry recorded as `unavailable`; that is not permission for a telemetry-free pinned-pointer. A launch ID, wake receipt, or worker self-assertion does not prove observed load. Neither delivery nor read telemetry proves internal model compliance; verify the actual outputs and the governing set's applicable `Done when` checks on return.
- **Calibration vs. authority:** Carry known model or reviewer tendencies into downstream briefs without treating them as policy. Note deliberately hyper-nitpicky reviewers so the Architect separates genuine contract defects from churn; tag synthesis- or drift-prone models as **untrusted adversarial inputs** audited line-by-line against primary source and never route them as benign final arbiters.

---

## 3. Use the Installed Rail & Open On-Demand References

- **Tool-first, enforcement-verified:** Discover the project's and host's installed state gate, worker launcher, handoff packager, visibility surface, and notification rail from local instructions and live `--help`. Use supported tools instead of hand-rolling bundles, ad-hoc launchers, or parallel boards. Verify what each tool actually enforces: a zero exit code, an `untracked` allowance, or a dry-run preview is not proof of valid admission or delivery. Never invoke a stale CLI targeting an archived repository or deprecated notification surface; log missing tool capabilities explicitly rather than silently bypassing them.
- Open the matching reference on demand before acting:
  - **Gated delivery loops, PR reviews or HOLDs, verdict routing, or external wakes** → [references/delivery.md](references/delivery.md)
  - **External Architect or reviewer bundles, cross-wave decision continuity** → [references/handoffs.md](references/handoffs.md)
  - **Independent blind drafts, audits, or implementation races (`2+1` / `3+1`)** → [references/blind-gates.md](references/blind-gates.md)

---

## 4. Own the Return

- Keep distinct handoff boundaries separate—**prepared**, **delivered**, **wake verified**, **pickup observed**, **return received**, and **outcome accepted**—and never conflate an earlier boundary with completion ([explicit-states](../explicit-states/SKILL.md)). Draft, queued, prepared, delivered, and returned work are not automatically landed or accepted.
- On every return, verify the artifact matches the assigned subject and exact revision, route gated implementation returns through the Implementation Return Gate in [references/delivery.md](references/delivery.md) before applying, publishing, benchmarking, or advancing, advance the next eligible step automatically without waiting for a user status prompt, and keep independent authorized work moving while any owner-reserved decision waits ([principles](../principles/SKILL.md)).

- **Proactive verified owner status:** When concurrent tracks in the coordinated scope first become active, proactively give a compact verified track map. Include it on every owner-facing coordination update while multiple tracks remain active (material verified transitions, returns, blockers, handoffs) and on closing transitions, including those ending concurrency; batch concurrent events where possible without waiting for a status prompt. Give the same concise verified map whenever the owner asks where things stand, including single-track work. Do not create multi-track maps for standalone solo/fast-path work or pad a clean single-track completion.
  - Include every active track in scope, including blocked, paused and owner-waiting tracks; exclude closed tracks from active rows and exclude unrelated/proposed projects. Use a compact table or structured bullets/lines preserving **Track** (plain name), **Verified Stage / Baton Holder** (next automatic step where relevant), and **Owner Action Needed** (exact owner-reserved decision, approval, or transfer distinct from coordinator work, or `None`).
  - Derive each cell from fresh canonical read-backs matched to the current revision, never memory. If a witness is missing, stale, or contradictory, mark the track `unverified / stale` with the exact discrepancy or missing witness and recovery step; do not invent a baton holder. Name a required owner action precisely, not generic waiting. `None` means no established owner action is currently requested, not that an unverified track is clear.
  - Pair with a brief **Landed** summary when slices have landed (name and outcome), and say what continues unblocked in parallel whenever a track awaits the owner. Use plain language per [principles](../principles/SKILL.md); never leak sibling blind-slot or protected content into shared status updates. Create no side board or polling sleep loop.

<!-- derive:composition:start -->
## Method Skill Composition

| When | Skill or upload reference |
|---|---|
| Always | [execute-safely](../execute-safely/SKILL.md), [explicit-states](../explicit-states/SKILL.md) |
| Trigger: `diagnose` | [diagnose](../diagnose/SKILL.md) |
| Trigger: `intake` | [frame](../frame/SKILL.md) |
| Trigger: `observability` | [observability](../observability/SKILL.md) |
| Trigger: `perf` | [optimize](../optimize/SKILL.md) |
| Trigger: `retro` | [retrospective](../retrospective/SKILL.md) |
| Trigger: `scope` | [minimum-work](../minimum-work/SKILL.md) |
<!-- derive:composition:end -->

## Done when

- Coordinator stayed out of specialist production, debugging, and unilateral design or skill authoring; contested direction and environmental or contention excuses routed to the Depth Architect; valid existing work was recovered before commissioning replacements.
- Every dispatch matched the role capability and independence matrix (no non-gating sweeper clearing critical gates or running long-horizon coding), verified its resolved effective launch tuple including governing-skill delivery or an admitted exception, verified read/startup evidence before substantive pinned-pointer work and re-verified on invalidation, recorded actual load observability, verified the applicable governing contract on return, respected disjoint quota pools, and retained available usage and cache receipts.
- Always, active-stage and triggered [methods](#method-skill-composition) cleared their applicable `Done when` checks.
- Installed coordination tools were used with verified actual enforcement (no silent bypasses, stale CLIs, or fail-open untracked implementation); applicable delivery, handoff, continuity, and blind-gate checks cleared.
- Every claimed stage, bundle, or wake is backed by read-back evidence on the canonical surface, every required owner status map (including initial fan-out and closing transitions) contained all in-scope active tracks with verified stage/baton and precise owner action or `None` (unverified evidence plainly flagged, protected content withheld), and work either advanced to its next eligible step or exposed an exact blocker with owner and unblocking action.
