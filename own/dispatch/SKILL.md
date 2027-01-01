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

- **Never self-implement on an active coordinated stream:** Route cards and handoffs, reconcile inbound issues read-only, schedule disjoint pools, validate receipts, route true blockers and return incomplete handoffs to their producer. Inspect only enough source to bind briefs and judge readiness—never write product code, debug worker failures, prescribe code fixes, edit receipts by hand, author architectural specs or skills unilaterally, or run wide investigations yourself. Small diff size, an unavailable specialist, or a missing launcher never authorizes taking the specialist's seat; keep the blocked branch visible and advance independent authorized work. Only an explicit reassignment makes you solo executor, and it never makes you independent of your own work.
- **Architect triage before fan-out:** For new or contested cross-cutting direction, research campaigns, multi-draft policy or skill authoring, or cross-cutting issue work, route the question to the [Architect](../principal-architect/SKILL.md) first (or cite an existing applicable ruling) before fanning out workers.
- **Escalate structural bottlenecks:** Route raw measurements and authorized profiling to the [Depth Architect](../principal-architect/SKILL.md) under [performance and harness](../principal-architect/references/performance-and-harness.md). Authorized cadence/ratchet reframing is allowed; extra hardware, a quieter host, or looser real SLOs never substitute for proof in the required regime.
- **Unlock decisions in leverage order:** Recover valid existing reviews, rulings, and completed research before commissioning replacements. Fix a compounding dev or verification bottleneck before feeding more implementation through it. Apply [minimum-work](../minimum-work/SKILL.md) to avoid speculative work—never as an excuse to collapse roles.

---

## 2. Match Capability, Independence, & Quota Pool

Bind concrete models, thinking efforts, context windows, and pools from local project or host config—never hardcode vendor defaults across environments.

| Specialist Role | Primary Job | Gating Authority | Routing & Cost Guardrails |
|---|---|---|---|
| **[Depth Architect](../principal-architect/SKILL.md)** | Cross-layer design, research framing, systemic slowness triage, blind reconciliation | **Phase 1 freeze & Risk Tier; Tier 2 exit, `DISPUTE` and escalated adjudication** | Reserve scarce or interactive capacity for high-leverage freezes and adjudications; deliver complete single-drop handoffs. |
| **Breadth Sweeper** | Fast, parallel read-only scouting across subsystems, dead-code or friction hunts, tiny bounded triage | **Non-gating only** | Never let a clean breadth report waive Adversarial Acceptance or certify critical failure paths; never assign long-horizon coding that drifts context and burns uncached tokens. |
| **[Implementer](../implementer/SKILL.md)** | Optional read-only pre-freeze feasibility; Phase 2 autonomous build, diagnosis and repair | **Builds & proves; at most one automatic local repair per freeze** | Route sustained coding to cache-stable profiles; batch waves on one warm prefix per [execute-safely](../execute-safely/SKILL.md). |
| **[Adversarial Acceptance Reviewer](../reviewer/SKILL.md)** | Independent exact-head challenge of diffs, invariants, and failure paths | **`CLEAN` (auto-admit eligible Tier 1 only), `REPAIR_LOCAL` or `HOLD_ESCALATE`** | Always distinct from Implementer and Breadth Sweeper; anchors findings to exact candidate revision on the canonical record. |
| **Read-Only Red-Team / Loophole Hunter** | Parallel challenge with runnable repro or `path:line` witness per claim | **Non-gating only** | No write, approval or merge authority; never substitutes for independent review. |

Keep routine sweeps and blind peers off scarce Architect capacity where disjoint non-Architect pools are available.

- **Compose the governing set:** Resolve the chosen seat (this playbook for a delegated Coordinator), `always`, active `by_stage`, and triggered `conditional` methods directly from [composition.json](composition.json) at the skills pin; deduplicate, do not recursively compose links. Use [skill delivery](references/skill-delivery.md) for explicit conditional trigger classification (never default to `none`) and upload material, and [blind-gates](references/blind-gates.md) for verified uniform exclusion.
- **Non-seat specialists remain non-gating:** Pin only applicable Method Playbooks from [principles](../principles/SKILL.md); purely mechanical bounded read-only work with no applicable Method Playbook alone may record `non-gating read-only lookup (no role seat)`. Clarify/remap or block ambiguity; never invent a role, relabel coordinated work solo, or let sweepers clear critical gates.
- **Disjoint quota pools & effective launch tuple:** Keep browser-only, CLI/API subscription, free and paid pools strictly disjoint; no browser-pool login automation, silent pool or weaker-role substitution. Verify resolved `(role, governing_skill, quota_pool, model_version, effort, context_window, visibility_surface, read_only_enforcement)` against actual launcher evidence, not presets. Retain usage/token/cache receipts or mark unavailable.
- **Verify governing-skill delivery before every specialist launch:** Open [skill delivery](references/skill-delivery.md); verify trigger fit and inspect the final payload, exact pins and permitted mode/exclusion. Resolve missing or conflicting evidence before launch, never assume a path or launch ID proves delivery.
- **Delivery ≠ load ≠ compliance:** Keep resolved, injected, observed-load, and verified-return evidence separate. Follow [skill delivery](references/skill-delivery.md) for telemetry requirements, invalidation, and calibration; clear actual applicable governing checks on return.

---

## 3. Use the Installed Rail & Open On-Demand References

- **Tool-first, enforcement-verified:** Discover the project's and host's installed state gate, worker launcher, handoff packager, visibility surface, and notification rail from local instructions and live `--help`. Use supported tools instead of hand-rolling bundles, ad-hoc launchers, or parallel boards. Verify what each tool actually enforces: a zero exit code, an `untracked` allowance, or a dry-run preview is not proof of valid admission or delivery. Never invoke a stale CLI targeting an archived repository or deprecated notification surface; log missing tool capabilities explicitly rather than silently bypassing them.
- Open the matching reference on demand before acting:
  - **Specialist skill delivery, exact payload verification, observed load, or reassignment** → [references/skill-delivery.md](references/skill-delivery.md)
  - **Gated delivery loops, PR reviews or HOLDs, verdict routing, or external wakes** → [references/delivery.md](references/delivery.md)
  - **External Architect or reviewer bundles, cross-wave decision continuity** → [references/handoffs.md](references/handoffs.md)
  - **Independent blind drafts, audits, or implementation races (`2+1` / `3+1`)** → [references/blind-gates.md](references/blind-gates.md)

---

## 4. Own the Return

- Keep distinct handoff boundaries separate—**prepared**, **delivered**, **wake verified**, **pickup observed**, **return received**, and **outcome accepted**—and never conflate an earlier boundary with completion ([explicit-states](../explicit-states/SKILL.md)). Draft, queued, prepared, delivered, and returned work are not automatically landed or accepted.
- On every return, verify the artifact matches the assigned subject and exact revision, and route gated implementation returns through the [Implementation Return Gate](references/delivery.md) before applying, publishing, benchmarking, or advancing. Advance the next eligible step automatically, including authorized successor waves after verified merges, while independent authorized work continues and owner-reserved choices wait ([principles](../principles/SKILL.md)).

- **Proactive verified owner status:** Give a compact verified track map when multiple tracks first become active, on material owner-facing transitions, returns, blockers, handoffs and closing transitions (including those ending concurrency), and whenever the owner asks for status. Include agreed multi-wave program continuity even between slice cards. Batch events where possible without waiting for a status prompt; standalone solo/fast-path or clean one-off completion needs no padded map.
  - **In flight:** Include active slice/PR cards, including blocked, paused and owner-waiting tracks; exclude closed cards and unrelated/proposed projects from active rows. Preserve **Track** (plain name), **Verified Stage / Baton Holder** (next automatic step), and **Owner Action Needed** (exact reserved decision, approval or transfer, or `None`).
  - **Queued / Between-Waves:** Keep the same three fields for each continuing program, naming successor and prerequisite until completion or explicit owner parking. Recover agreed successors from program plans and prior rulings even without an open issue. Before slice closeout ensure each has an open tracked record or issue: reuse existing records, create only under separate existing authority or surface the exact owner action. Never invent or duplicate a wave.
  - Derive each cell from fresh canonical read-backs matched to the current revision, never memory. If a witness is missing, stale, or contradictory, mark the track `unverified / stale` with the exact discrepancy or missing witness and recovery step; do not invent a baton holder. Name a required owner action precisely, not generic waiting. `None` means no established owner action is currently requested, not that an unverified track is clear.
  - Pair with a brief **Landed** summary when slices have landed (name and outcome), and say what continues unblocked in parallel whenever a track awaits the owner. Use plain language per [principles](../principles/SKILL.md); never leak sibling blind-slot or protected content into shared status updates. Create no side board or polling sleep loop.

**Read-only inbound issue reconciliation:** On session entry/resume, before owner status reports and after merge, compare open issues in all managed repositories with canonical cards. Never write back to trackers or the ledger during reconciliation. List covered repositories, stale active legacy cards and active tracks without linked issues. Apply the first matching state:

| State | Evidence and status action |
|---|---|
| `UNVERIFIED` | Failed, timed-out, invalid or truncated repository probe: show `INCOMPLETE` with the gap; never report `0 orphaned`. |
| `IN_FLIGHT` | Active linked card wins even over both labels; flag stale queued or parked labels. |
| `QUEUED` | No active link, queued label only: show successor and prerequisite. |
| `PARKED` | No active link, parked label only: quiet summary count only. |
| `ORPHANED` | No active link and neither or both labels: call out repository, issue, reason and prior terminal cards. |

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
- Every claimed stage, bundle or wake is backed by canonical read-back; owner status maps include all in-scope in-flight tracks and Queued / Between-Waves programs with verified stage/baton, queued prerequisite and precise owner action or `None`. Unverified evidence is flagged and protected content withheld; each eligible successor advances once or exposes the exact blocker and owner/action.
