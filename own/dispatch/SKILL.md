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

- **Choose the governing skill:** The Depth Architect, Implementer, and Adversarial Acceptance Reviewer pin their linked role-seat playbooks in the matrix; a delegated Coordinator pins this Dispatch playbook. For non-seat specialists such as Breadth Sweepers, pin the task's governing Method Playbook(s) from [principles](../principles/SKILL.md) (e.g., [verify](../verify/SKILL.md), [diagnose](../diagnose/SKILL.md), [research](../research/SKILL.md), [minimum-work](../minimum-work/SKILL.md), [optimize](../optimize/SKILL.md)). Only a purely mechanical, bounded read-only inventory or lookup with no applicable Method Playbook may record `non-gating read-only lookup (no role seat)` instead. Never invent or substitute a role seat; a Breadth Sweeper remains non-gating.
- **Disjoint quota pools & effective launch tuple:** Treat browser-only interactive pools, CLI/API subscriptions, free tiers, and paid metered APIs as strictly disjoint. Never automate logins against browser-only pools, and never silently substitute another pool or weaker role when the requested route is unavailable. Before launch, verify the **resolved effective tuple**—`(role, governing_skill, quota_pool, model_version, effort, context_window, visibility_surface, read_only_enforcement)`—against actual launcher config or output rather than trusting a preset name. For `governing_skill`, record each skill's identity, pinned skills revision or content `sha256` digest, and verified delivery mode (`embedded` or `pinned-pointer`). For an admitted `blind-excluded` mode record the declared exclusion evidence per [blind-gates](references/blind-gates.md); for the bounded lookup case record its explicit no-seat marker instead. A role label, preset name, inherited chat context, or product repository `HEAD` is not skill evidence. Retain available usage, token, and cache receipts at closeout (marking unavailable metrics as unavailable) so [retrospective](../retrospective/SKILL.md) has ground truth.
- **Verify governing-skill delivery before every specialist launch:** Resolve the canonical bytes from the authorized skills source and inspect the actual launch surface, whether in-process, CLI, board assignment or external handoff.
  - For upload-only receivers without workspace access, include the verbatim pinned text in the rendered bundle per [handoffs](references/handoffs.md); reuse a packager's verified copy rather than appending another.
  - For in-process, CLI and board workers, inject the verbatim pinned text into the effective payload (preferred when host load telemetry is unavailable), use a verified host injection mechanism resolving to the same bytes, or give a workspace-capable receiver a verified receiver-readable pointer to the pinned skills revision or digest with an explicit read-first instruction.
  - Block launch on a missing required pin, unreadable or unresolvable target, revision/digest mismatch, or unverified effective payload. Verify any declared exclusion via [blind-gates](references/blind-gates.md) or permitted no-seat lookup marker in the effective brief; silence is not an exception.
- **Delivery, load, and compliance are different evidence:** Track `pinned & resolved`, `delivered / injected`, `load observed`, and `contract verified on return` separately ([explicit-states](../explicit-states/SKILL.md)). Where a host exposes read/injection telemetry or a receiver startup check ([workers](../execute-safely/references/workers.md)), verify it against the same pin; an observed missing required read or mismatched bytes is a blocker: do not accept ungoverned output. Without mid-flight load telemetry, record load observability as `unavailable`; that alone does not block verified pre-launch delivery. A launch ID, wake receipt, or worker self-assertion does not prove observed load. Delivery/injection proves the bytes reached the brief or transport, not internal model compliance; verify the actual outputs and governing skill's Done when criteria on return.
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
- On every return, verify the artifact matches the assigned subject and exact revision, advance the next eligible step automatically without waiting for a user status prompt, and keep independent authorized work moving while any owner-reserved decision waits ([principles](../principles/SKILL.md)).

- **Proactive verified owner status:** Whenever multiple tracks run concurrently, include a compact verified track table on every owner-facing coordination update (material verified transitions, returns, blockers, or handoffs) without waiting for a status prompt. Give the same concise map whenever the owner asks where things stand, including single-track work. Do not emit multi-track tables for standalone solo work or pad a clean single-track completion.
  - Include every active track, including blocked and owner-waiting tracks, using the columns **Track** (plain name), **Verified Stage / Baton Holder** (next automatic step where relevant), and **Owner Action Needed** (exact decision, approval, or transfer, or `None`).
  - Derive each cell from fresh canonical read-backs, never memory. If a witness is missing, stale, or contradictory, mark the track `unverified / stale` with the exact discrepancy or missing witness and recovery step; do not invent a baton holder. Name a required owner action precisely, not generic waiting. `None` means no established owner action is currently requested, not that an unverified track is clear.
  - Pair with a brief **Landed** summary when slices have landed (name and outcome), and say what continues unblocked in parallel whenever a track awaits the owner. Use plain language per [principles](../principles/SKILL.md); create no side board or polling sleep loop.

## Done when

- Coordinator stayed out of specialist production, debugging, and unilateral design or skill authoring; contested direction and environmental or contention excuses routed to the Depth Architect; valid existing work was recovered before commissioning replacements.
- Every dispatch matched the role capability and independence matrix (no non-gating sweeper clearing critical gates or running long-horizon coding), verified its resolved effective launch tuple including governing-skill delivery or an admitted exception, recorded actual load observability, verified the applicable governing contract on return, respected disjoint quota pools, and retained available usage and cache receipts.
- Installed coordination tools were used with verified actual enforcement (no silent bypasses, stale CLIs, or fail-open untracked implementation); applicable delivery, handoff, continuity, and blind-gate checks cleared.
- Every claimed stage, bundle, or wake is backed by read-back evidence on the canonical surface, every required owner status map contained all active tracks with verified stage/baton and precise owner action or `None` (unverified evidence plainly flagged), and work either advanced to its next eligible step or exposed an exact blocker with owner and unblocking action.
