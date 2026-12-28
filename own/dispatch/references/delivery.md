# Gated Delivery, Verdict Routing, & Remote Wakes

Open on demand from [dispatch](../SKILL.md) when coordinating a staged build, review, or repair loop, routing an Architect ruling, or waking an external specialist. Standalone investigations or drafts do not acquire a release loop merely by being delegated.

---

## 1. Recover Real State & Fail Closed

- Bind the change to its repository, governing spec or frozen ruling, branch or change request, base SHA, and exact candidate `HEAD`. Compare recorded gate state against live target evidence, and recover existing valid reviews or rulings rather than repeating them.
- **Fail closed on missing or untracked state:** For managed delivery work, `untracked`, stale, or contradictory state is **blocked** for implementation—even if an installed gate tool returns exit 0 on untracked subjects. Seed the record from real predecessor evidence on the supported path; never invent completed stages or use routine gate overrides to bypass prerequisites.
- **Respect existing state authority:** Bind these stage boundaries to the project's authoritative gate and canonical review record; never invent a second writable state table or side board.

---

## 2. Design-Gated Delivery Stages & Bounded-Repair Exception

For design-gated changes, preserve these decision boundaries in order:

| Stage | Required Evidence to Enter | Specialist Output & Next Handoff |
|---|---|---|
| **Feasibility challenge (read-only)** | Agreed scope and pinned source | Prospective [Implementer](../../implementer/SKILL.md) surfaces obstacles, assumptions, and counterexamples without coding → route to Depth Architect for freeze. |
| **Architectural freeze** | Feasibility return plus carried prior rulings | Depth Architect locks contract, per-store custody state, required proof and any owner decisions → check Implementation Admission below. |
| **Implementation** | Positive admission, active freeze, scoped brief, and Implementation Admission clear | [Implementer](../../implementer/SKILL.md) builds candidate + proof in isolated workspace with required Git author identity → pass Implementation Return Gate before coordinator apply/publication, marking ready, downstream benchmarks or independent acceptance. |
| **Adversarial acceptance** | Implementation Return Gate clear, verified remote candidate/base, required `DRAFT`/`READY` state, and freeze | Default to **one independent exact-head [Reviewer](../../reviewer/SKILL.md) acceptance pass per candidate `HEAD`**—recover existing valid reviews (§1) rather than stacking redundant equivalent passes. Post anchored verdict on canonical target record → route **both** clean passes and holds to Depth Architect adjudication. New material contrary evidence, missing/stale/malformed proof, or changed authority still routes to Depth Architect adjudication on an unchanged `HEAD` (never suppressing a newly recognized `P0`/`P1`). |
| **Architectural adjudication** | Verbatim exact-head acceptance return and current candidate | Depth Architect filters churn, catches substrate mismatches, and issues one closed verdict → route per §3. |

### Implementation Admission (Step 2 → 3)

- Before dispatching coding, verify explicit owner sign-off for **every** `## Owner Decision` in the active freeze, including any user-facing UX, interaction or capability substitution. A technical ruling is not that consent. If any is unsigned, block that implementation and continue independent authorized work; if the freeze contains no owner decision and other prerequisites hold, admit directly. An authorized bounded repair under the active freeze continues without a new prompt when there is no new `Owner Decision` and no [Act vs. Ask trigger](../../principles/SKILL.md#act-vs-ask). In the owner-facing dispatch summary state each changed user-visible flow in plain language, not buried under technical deletion shorthand.
- Bind publication and hosted-receipt ownership in the freeze before dispatch: if the Implementer owns a receipt requiring publication, authorize its draft publication after local proof; if the Coordinator owns publication, assign dependent receipts to the Coordinator or explicitly preassigned later owner. An incompatible ownership split requires a ruling before dispatch, never retrospective reassignment.

- **Bounded-repair exception:** Implementation may re-enter under an existing freeze **only** when the Depth Architect's adjudication ruling explicitly authorizes a bounded repair on that exact reviewed candidate. A reviewer `HOLD`, a narrow diff, or urgency never authorizes skipping adjudication to patch inline or dispatch coding directly.

### Implementation Return Gate

After verifying subject, active freeze, and exact revision, inspect the **full durable Step 3 return** and its check receipts before any coordinator patch apply, publication/marking ready, `submit_acceptance`, downstream benchmark spend, Step 4 wake, or Step 5 adjudication. Launcher exit 0/`status="ok"`, a truncated answer excerpt, patch-file presence, or substring grep is not proof. Admit only when all are true:

1. Closed disposition explicitly `READY_FOR_ACCEPTANCE` (reject `BLOCKED`, missing/malformed disposition, or a Step 3 self-reported `HOLD`).
2. Candidate SHA, base SHA, target/PR/branch state and Git authorship match the active assignment (§4); stale, duplicate and wrong-head returns do not advance or double-wake.
3. Every producer-owned `Lock Now` and coupled `Delete Now` item is `LANDED` at exact candidate HEAD and required evidence tier: local proof before publication plus due producer-assigned hosted receipts. Admit Compatible Local Equivalence only with the full primary-source compatibility and redacted witness required by [implementer](../../implementer/SKILL.md); reject any True Hard Blocker, undisclosed substitution, withheld lever, unapproved `DROPPED`/`HELD`, missing check or retrospective `NOT RUN`/`N/A`.
4. All applicable Step 3 always, active-stage, and triggered method `Done when` checks cleared at the exact candidate `HEAD` (including [optimize](../../optimize/SKILL.md) live matched-regime A/A + interleaved A/B for producer-owned performance gates, and [PR evidence](../../observability/references/pr-evidence.md) read-back for observable changes).
5. Check due receipts by freeze-assigned owner and boundary (Implementation Admission above). A producer-owned hosted receipt must be read back at exact published HEAD before its closed return; if publication is Coordinator-owned, require the complete producer-local proof and authorized local-only state first, then publish and read back its assigned receipts before downstream advancement. Later gates remain pending their named owners, never waived, retrospectively reassigned, or self-certified by Step 3.

Route every return by the first applicable blocking condition (revision freshness first), not by launcher status:

| Return event | Gate state | Required action | Forbidden action |
|---|---|---|---|
| Stale, duplicate, wrong-head | No state change | Ignore/reject with exact revision mismatch or duplicate receipt | Advance, overwrite newer state, double-wake |
| Post-local-proof publication or required hosted/PR-evidence read-back failed/uncertain | Stay `FROZEN_IMPL`; keep `DRAFT` | Read back actual remote SHA and existing receipts before retry; resolve handoff | Claim zero push, blindly re-push, double-wake, dispatch Step 4 on unverified state |
| Packaging/receipt omission on an actually proven exact `HEAD` (not missing proof) | Stay `FROZEN_IMPL` | Reject to Implementer for exact-head receipt repair | Apply, publish, benchmark, wake Reviewer, Step 5 |
| `BLOCKED` or rejected partial/self-`HOLD` (actual missing/unsafe/incompatible substrate, permission, conflicting invariant, withheld lever); any other malformed/incomplete proof | Stay `FROZEN_IMPL`; record blocked receipt on canonical record | Route scope/invariant conflicts to Depth Architect, missing environment to substrate owner, and other proof gaps to their owner with exact unblocking action | Fake `submit_acceptance`, cancel for pause, create side ledger, apply, publish, benchmark, Step 4/5 |
| Valid `READY_FOR_ACCEPTANCE`, all producer checks & receipts clear | Advance through any Coordinator-owned publication and due receipts to independent acceptance (§2/§4) | If Coordinator owns publication, verify exact local-only state, apply/publish, read back target and all due receipts; otherwise verify published target. Submit exact-head acceptance and wake independent Reviewer, recovering valid same-head pass | Self-accept, skip Step 4, stack redundant passes, waive preassigned gates or advance before due receipts |

The Step 3 restriction does not ban legitimate Step 4 Reviewer `HOLD` → Architect adjudication (§2/§3), Architect `HOLD` and explicitly authorized bounded repair/containment, or pure-logic slices with substrate `none`. This gate is **procedural coordinator enforcement**; launcher success or write admission (`FROZEN_IMPL`) does not prove return completeness unless the installed rail enforces typed return receipts.

---

## 3. Route the Architect's Verdict

Follow the [verdict contract](../../principal-architect/references/ruling-and-owner-handoff.md) strictly on return:

- **`APPROVE`:** Verify independent acceptance and current remote `HEAD` match the approved scope. Settle actual repository merge policy and active freeze: every gate required by either binds; never assume unknown policy optional or ignore known material failures. When full local exact-head verification, independent acceptance and Architect approval cover all required merge gates and hosted CI is redundant/non-blocking with no known counterexamples, advance authorized merge or release without polling redundant queues. Otherwise wait for and read back required exact-head (or merge-queue checked) remote receipts. Advance only through the authorized path and read back actual remote state (`queued`/`pending` is not landed).
  - **Program successor:** On verified merged state, close the slice but inspect the canonical program plan for its agreed successor. Immediately queue/open or durably register an already-authorized successor with exact prerequisites and owner/baton; start only when its bound prerequisites clear. For pending authorization record the prerequisite without launching. Deduplicate by program/wave identity against the same canonical record (recover existing queue, assignment or PR before creating anything); duplicate/late merge signals never create another item or wake. No agreed successor means one-off or program completion, not an invented wave. Keep between-wave visibility per [dispatch](../SKILL.md); no side board.
- **`HOLD`:** Route missing proof to its producer, an authorized bounded repair to the Implementer, or an owner-reserved choice to the owner. Send the repair's changed fragment, invalidated claims, strongest contrary witness, applicable checks, and hash-linked unaffected proof. Repaired candidates return through acceptance and adjudication at the exact new head; rerun only the affected checks and any others the active contract requires.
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

- Live target revision, `DRAFT`/`READY` state, commit authorship, and gate record agree with zero fail-open bypasses or skipped adjudication.
- Every implementation return admitted to apply, publication, benchmark spend, acceptance wake, or adjudication cleared the Implementation Return Gate first; rejected returns did not advance.
- Every Architect verdict routed to its exact legal successor, any remote wake was read back on the verified live surface, and canonical review evidence sits on the target record.
