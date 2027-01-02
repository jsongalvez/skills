# Gated Delivery, Verdict Routing, & Remote Wakes

Open on demand from [dispatch](../SKILL.md) when coordinating a staged build, review, or repair loop, routing an Architect ruling, or waking an external specialist. Standalone investigations or drafts do not acquire a release loop merely by being delegated.

---

## 1. Recover Real State & Fail Closed

- Bind the change to its repository, governing spec or frozen ruling, branch or change request, base SHA, and exact candidate `HEAD`. Compare recorded gate state against live target evidence, and recover existing valid reviews or rulings rather than repeating them.
- **Fail closed on missing or untracked state:** For managed delivery work, `untracked`, stale, or contradictory state is **blocked** for implementation—even if an installed gate tool returns exit 0 on untracked subjects. Seed the record from real predecessor evidence on the supported path; never invent completed stages or use routine gate overrides to bypass prerequisites.
- **Respect existing state authority:** Bind these stage boundaries to the project's authoritative gate and canonical review record; never invent a second writable state table or side board.

---

## 2. Two-Phase Risk-Tiered Delivery Loop

### Phase 1: Architect plan, risk tier and immediate shift-left

- Pin scope, source and prior rulings. Routine Tier 1 skips serial feasibility; assign a read-only [Implementer](../../implementer/SKILL.md) challenge only when needed. For complex Tier 2, governance or cross-layer waves, fan out immediately across disjoint non-Architect pools via [sealed blind panels or non-blind specialist decomposition](blind-gates.md). The Depth Architect reconciles cold and subtractively against source, locking contract, per-store custody, proof and owner decisions.
- Only the Architect sets [Risk Tier](../../principal-architect/references/ruling-and-owner-handoff.md#risk-tier). Copy the literal `tier1_standard` or `tier2_high_risk` value into the state gate and read it back. Missing, malformed or conflicting tier means `tier2_high_risk`; never use a weaker persisted value. Resolve record mismatches before advancing.
- At first sighting (`N=1`), apply [Architect partitioning](../../principal-architect/SKILL.md#4-standing-architectural-laws): launch authorized disjoint fixes alongside Wave N+1; pause only contract-dependent work, including unproven independence.

### Phase 2: Build, prove and independently review

- **Mode 2A (default):** High-agency Implementer resolves failures in-seat → independent [Reviewer](../../reviewer/SKILL.md). Both tiers require fresh context and a distinct, uninvolved reviewer who authored no part of the candidate (`reviewer_id` distinct from every candidate producer). Require or recommend cross-family code review only when host or project policy explicitly enables it; otherwise fresh independent same-family review is valid. [Empirical ML/eval judge rules](../../experiment/references/judges.md#2-cross-family-order-swap--reference-calibration) govern evals, never default code-review routing.
- **Mode 2B (Tier 2 parallel verification):** Add an optional parallel read-only red team on the identical `HEAD`. Declare it before review starts. Before any transition out of review collect the return or explicitly record `FAILED`, `TIMEOUT` or unavailable. Store separately as non-gating `redteam_review`, never a substitute verdict. Verify leads cold; confirmed source or repro witnesses bind whoever found them.
- **Mode 2C (parallel implementation):** Use isolated copies, non-overlapping `--own` scopes, one serialized collector and integrated proof and review for a disjoint-module swarm. Alternatively, for high-ambiguity Tier 2 work, run a selective [sealed Best-of-2 race](blind-gates.md).

### Implementation Admission

- Before dispatching coding, verify explicit owner sign-off for **every** `## Owner Decision` in the active freeze, including any user-facing UX, interaction or capability substitution. A technical ruling is not that consent. If any is unsigned, block that implementation and continue independent authorized work; if the freeze contains no owner decision and other prerequisites hold, admit directly. An authorized bounded repair under the active freeze continues without a new prompt when there is no new `Owner Decision` and no [Act vs. Ask trigger](../../principles/SKILL.md#act-vs-ask). In the owner-facing dispatch summary state each changed user-visible flow in plain language, not buried under technical deletion shorthand.
- Bind publication and hosted-receipt ownership in the freeze before dispatch: if the Implementer owns a receipt requiring publication, authorize its draft publication after local proof; if the Coordinator owns publication, assign dependent receipts to the Coordinator or explicitly preassigned later owner. An incompatible ownership split requires a ruling before dispatch, never retrospective reassignment.
- Require positive gate admission, active freeze, scoped brief, isolated workspace and required Git identity. For `implementer` and `reviewer`, pass every Phase 2 conditional trigger the active freeze binds to that role (e.g. `distill`, `perf`, `states`, `observability`) or its explicit `none` with rationale per [skill delivery](skill-delivery.md); never default to empty. Include `--trigger ui` for both whenever the change touches observable or human-facing surfaces. Pre-authorize foreseeable coupled paths (sibling tests, direct importers, type stubs, derived manifests) inside enforced ownership; keep concurrent writers disjoint. Record explicit producer identity on **every** acceptance submission in both tiers. Re-enter only for an admitted local repair below or an Architect-authorized bounded repair on the reviewed head.

### Implementation Return Gate

Inspect the full durable return and receipts before applying, publishing, marking ready, spending on benchmarks or submitting for review. Launcher success, write admission (`FROZEN_IMPL`), a patch, excerpt or substring match never proves completeness. Verify procedurally even where tooling does not:

1. Require `READY_FOR_ACCEPTANCE` for candidate advancement; match assignment, base, exact candidate SHA, branch/PR state and commit authorship (§4). Reject partial candidates, self-`HOLD` and withheld levers.
2. Require every producer-owned `Lock Now` and coupled `Delete Now` item `LANDED` at the required evidence tier. Check [Implementer](../../implementer/SKILL.md) compatibility disclosures, `Disclosed Coupled Edits` against actual diff and ownership, and no deleted, skipped or weakened tests, assertions, guards, hooks or invariants. Reject substitutions, unapproved `DROPPED`/`HELD` and retrospective `NOT RUN`/`N/A`.
3. Check all applicable always, active-stage and triggered method gates at exact `HEAD`, including [optimize](../../optimize/SKILL.md) matched-regime A/A + interleaved A/B for producer performance gates and [PR evidence](../../observability/references/pr-evidence.md) for observable changes. Verify local proof before publication and due producer-hosted receipts read back at published `HEAD`. Coordinator-owned publication requires complete local-only proof first. Later receipts stay pending their designated owners, never waived, reassigned or self-certified early.

Route by **first match**; no candidate advancement except the final row:

| Return | Action |
|---|---|
| Stale, duplicate or wrong-head return | Ignore or reject with mismatch; never overwrite newer state or double-wake. Distinguish a current report of bad assignment facts from a stale return. |
| Valid localized `DISPUTE` (unchanged `HEAD`, zero edits/commits) | Send unchanged head, original review artifact and anchored dispute witness to Depth Architect adjudication. Never fabricate a commit or review, order the disputed repair anyway or refund credit. |
| Untyped `BLOCKED`, `RECOVERABLE_IN_SEAT`, malformed or unsupported disposition, actual missing proof, partial or self-`HOLD` | Apply the Anti-Babysitting Bounce Rule below. |
| Valid three-part `TRUE_HARD_BLOCKER` | For `OWNER_AUTHORITY` objective assignment facts only (wrong base/target, missing brief, admission, freeze, authorship or required coupled `--own`), correct assignment facts and relaunch after admission. Otherwise record on the canonical record and route to `architect`, `substrate_owner` or `owner` per class; continue independent tracks. |
| Packaging or receipt omission on an actually proven exact `HEAD` | Return to Implementer for receipt repair without advancing. |
| Valid `READY_FOR_ACCEPTANCE`, all producer checks clear | If Coordinator-owned, apply and publish as authorized. Verify remote target and read back all due receipts. Submit `submit_acceptance` with producer identity; recover valid review or wake independent Reviewer and any declared Mode 2B red team (§4). |

**Anti-Babysitting Bounce Rule:** Stay `FROZEN_IMPL`; give no debugging advice. Issue once: “Rejected non-blocker return: resolve recoverable failure in-seat via implementer + diagnose or supply a 3-part Typed Blocker Receipt”. If the same failure returns or the worker times out `dead`, reassign at most once per failure/freeze episode to a higher-capability eligible pool. Supersede the old assignment first; never overlap writers or reset repair credit. If replacement fails or none is eligible, stop reassignment and escalate the witnesses to the actual non-dispatcher owner.

On publication or receipt uncertainty keep `DRAFT`, inspect actual remote SHA and existing receipts before any bounded idempotent retry per [Implementer](../../implementer/SKILL.md); never assume zero push, blindly republish or advance without read-back.

### Reviewer verdict and tiered exit

Default to one independent pass per exact candidate. Verify live target (§4), fresh context and disjoint identity on **both tiers**; require explicit `reviewer_id != producer`, reviewed SHA and verdict on every return. Reject stale, unidentified or conflicted reviews without advancing. Collect declared Mode 2B evidence first. After an existing review, route new material contrary evidence, changed authority or missing/stale proof on an unchanged head to the Architect; never suppress a newly recognized P0/P1.

- **Escalation takes precedence:** `HOLD_ESCALATE`, legacy `HOLD`, suspected Tier 1 misclassification, or `REPAIR_LOCAL` outside review criteria or with exhausted or unknown credit → `acceptance_returned` → Depth Architect adjudication with verbatim review and current candidate.
- **`REPAIR_LOCAL`** meeting [review criteria](../../reviewer/SKILL.md) with `local_repairs_used < 1` → `local_repair_requested` → `FROZEN_IMPL`. Send anchored defects, invalidated claims, checks and hash-linked unaffected proof. Consume the sole automatic repair credit per active freeze; never reset on `adjudicate_hold`, commits, reassignment or dispute.
- **`CLEAN`** with verified Architect-frozen `tier1_standard`, disjoint reviewer, zero open `Owner Decision`s, no unresolved reproduced P0/P1 and no outstanding Architect exit requirement (§3) → `acceptance_clean_admit` (`APPROVED_TO_MERGE`) without exit Architect review. Apply §3 merge checks; admission is not merge authority.
- **All other `CLEAN`** (including Tier 2, missing or conflicting tier) → `acceptance_returned` → Depth Architect exit adjudication.

---

## 3. Route the Architect's Verdict

Follow the [verdict contract](../../principal-architect/references/ruling-and-owner-handoff.md) strictly on return. Before relaying any `## Owner Decision` to the owner, verify every required contract field is populated—including the strongest ergonomics-preserving route and concrete failure evidence whenever added friction or capability loss is proposed; return an incomplete decision to the Architect, not the owner, without redesigning the fix:

- **`APPROVE` (merge scope) or eligible Tier 1 auto-admission:** Verify independent acceptance and current remote `HEAD` match the approved scope. Settle actual repository and branch merge policy and active freeze: every gate required by either binds; never assume unknown policy optional or ignore known material failures. When full local exact-head verification, independent acceptance and required approvals cover all merge gates and hosted CI is redundant/non-blocking with no known counterexamples, advance authorized merge or release without polling redundant queues. Otherwise wait for and read back required exact-head (or merge-queue checked) remote receipts. Advance only through the authorized path and read back actual remote state (`queued`/`pending` is not landed).
  - **Program successor:** On verified merge, run [read-only inbound issue reconciliation](../SKILL.md#4-own-the-return) and inspect the canonical program plan and prior rulings before slice closeout. Immediately queue/open or durably register an already-authorized successor with exact prerequisites and owner/baton; start only when its bound prerequisites clear. For pending authorization record the prerequisite without launching. Deduplicate by program/wave identity against the same canonical record (recover existing queue, assignment or PR before creating anything); duplicate/late merge signals never create another item or wake. No agreed successor means one-off or program completion, not an invented wave. Keep between-wave visibility per [dispatch](../SKILL.md); no side board.
- **`HOLD`:** Route missing proof to its producer, an authorized bounded repair to the Implementer, or an owner-reserved choice to the owner. Send the repair's changed fragment, invalidated claims, strongest contrary witness, applicable checks, and hash-linked unaffected proof. After repair require independent exact-new-head review **and Architect exit adjudication** unless that `HOLD` explicitly re-authorizes Tier 1 `CLEAN` auto-exit. Independent review still binds. Rerun only affected checks and any others the active contract requires.
- **`RESHAPE`:** Return to Architect-directed design to lock the replacement contract before new implementation.
- **`REJECT`:** Halt the rejected path and close dependent assignments cleanly.
- **`BLOCKED_ON_SOURCE`:** Obtain the exact missing files or measurements and return to the blocked decision.

Never launder conditional language, a clean breadth sweep, or an unresolved material defect into `APPROVE`. Any new commit (`HEAD`) on the candidate invalidates prior candidate-bound acceptance until rechecked—carrying forward still-valid unaffected proof and rechecking affected claims per [minimum-work](../../minimum-work/SKILL.md) without waiving any frozen exact-head check.

---

## 4. Target Contract, Author Attribution, & Verified Remote Wake

- **Commit authorship:** Include the repository's mandatory Git author identity (`user.name` and `user.email`) in every external implementer brief, and verify `git log` commit authorship on returned commits before marking a change ready or merging (use the authorized repair path on mismatch—never force-rewrite shared history without permission).
- **Pre-wake target check:** Before waking an external reviewer, verify remote `HEAD` and base match the assignment, the change's `DRAFT` vs. `READY` state satisfies the reviewer's preflight contract, and pinned inputs resolve cleanly.
- **Canonical record vs. side board:** Substantive reviews, verdicts, and ablation evidence belong directly on the canonical target record (such as the target PR) anchored to the exact full commit SHA. Side coordination boards carry lightweight pointers and receipts only.
- **Observable PR changes:** Keep [before/after evidence](../../observability/references/pr-evidence.md) on the target PR, never in off-PR phone/chat drops or orphan asset branches.
- **Verified wake receipt:** When pickup relies on a separate notification or wake trigger, persist the assignment, post the wake on the **verified live** surface (never an archived repository or wrong issue/PR comment surface), and read back the remote receipt. If delivery status is uncertain, check existing receipts before retrying so you never double-wake.

## Done when

- Live target revision, `DRAFT`/`READY` state, commit authorship, tier, identities and gate record agree with zero fail-open bypasses or skipped required adjudication.
- Every implementation return passed through the Implementation Return Gate; rejected returns did not advance.
- Every Architect verdict routed to its exact legal successor, any remote wake was read back on the verified live surface, and canonical review evidence sits on the target record.
