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
| **Architectural freeze** | Feasibility return plus carried prior rulings | Depth Architect locks contract, per-store custody state, and required proof → admit implementation. |
| **Implementation** | Positive admission, active freeze, and scoped brief | [Implementer](../../implementer/SKILL.md) builds candidate + proof in isolated workspace with required Git author identity → pass the local-proof portion of Implementation Return Gate before apply or authorized draft publication; settle any bound post-publication receipts before marking ready, downstream benchmarks, or dispatching independent acceptance. |
| **Adversarial acceptance** | Implementation Return Gate clear, verified remote candidate/base, required `DRAFT`/`READY` state, and freeze | One independent exact-head [Reviewer](../../reviewer/SKILL.md) acceptance pass per candidate by default; recover existing valid reviews rather than stacking equivalent reviews. Post anchored verdict on canonical target record → route **both** clean passes and holds to Depth Architect adjudication. New material contrary evidence, missing/stale/malformed proof, or changed authority still goes to the Architect on unchanged `HEAD`. |
| **Architectural adjudication** | Verbatim exact-head acceptance return and current candidate | Depth Architect filters churn, catches substrate mismatches, and issues one closed verdict → route per §3. |

- **Bounded-repair exception:** Implementation may re-enter under an existing freeze **only** when the Depth Architect's adjudication ruling explicitly authorizes a bounded repair on that exact reviewed candidate. A reviewer `HOLD`, a narrow diff, or urgency never authorizes skipping adjudication to patch inline or dispatch coding directly.

### Implementation Return Gate

After verifying subject, active freeze, and exact revision, inspect the **full durable Step 3 return** and its check receipts. Before coordinator patch apply or authorized draft publication, require the local proof below; before marking ready, `submit_acceptance`, downstream benchmark spend, Step 4 wake, or Step 5 adjudication, require the full return and all receipts due at that boundary. Launcher exit 0/`status="ok"`, a truncated answer excerpt, patch-file presence, or substring grep is not proof. Admit only when all are true for the boundary:

1. At local proof before authorized draft publication, accept only complete exact-head local evidence with any pending hosted receipts explicitly freeze-preassigned by owner and due stage; this intermediate evidence is not a closed readiness verdict. At Step 3 return require closed disposition explicitly `READY_FOR_ACCEPTANCE` (reject `BLOCKED`, missing/malformed disposition, or Step 3 self-reported `HOLD`).
2. Candidate SHA, base SHA, target/PR/branch state and Git authorship match the active assignment (§4); stale, duplicate and wrong-head returns do not advance or double-wake.
3. Account for every Step 3 producer-owned `Lock Now` and coupled `Delete Now` item at its required tier and mandatory substrate. Verify each item’s local proof before publication; at closed return require `LANDED` (implemented and proven at exact candidate `HEAD`), including all due producer-owned hosted receipts. Admit disclosed [Compatible Local Equivalence](../../implementer/SKILL.md) only when the repo/runner/freeze intersection holds, same real engine and isolation are preserved, the effective executable/lock/checkout is verified for pre-installed environments, and zero invariants are weakened. Require exact observed versions, isolation and rationale with secrets/private paths redacted. No withheld lever, unapproved `DROPPED`/`HELD`, retrospective `NOT RUN`/`N/A`, missing check, wrong engine/mock substitution, bypassed lock-install gate, or undisclosed substitution.
4. All applicable Step 3 always, active-stage, and triggered method `Done when` checks cleared at the exact candidate `HEAD` for the assigned boundary (including [optimize](../../optimize/SKILL.md) live matched-regime A/A + interleaved A/B for producer-owned performance gates, and [PR evidence](../../observability/references/pr-evidence.md) read-back for observable changes).
5. Separate local pre-publication proof from explicitly freeze-preassigned hosted post-publication receipts: verify receipts due at each bound stage before advancing past it. Later-stage gates (independent Step 4, coordinator/shared-infrastructure/deployed gates) remain pending their assigned owners, never demanded of Step 3 to self-certify, silently waived, or retrospectively reassigned. Where coordinator owns publication, verify the authorized local-only target state, publish only after local proof, and complete publication-dependent receipts due before downstream advancement.

Route every return by the first applicable blocking condition (revision freshness first), not by launcher status:

| Return event | Gate state | Required action | Forbidden action |
|---|---|---|---|
| Stale, duplicate, wrong-head | No state change | Ignore/reject with exact revision mismatch or duplicate receipt | Advance, overwrite newer state, double-wake |
| Post-local-proof publication or required hosted/PR-evidence read-back failed/uncertain | Stay `FROZEN_IMPL`; keep `DRAFT` | Read back actual remote SHA and existing receipts before retry; resolve handoff | Claim zero push, blindly re-push, double-wake, dispatch Step 4 on unverified state |
| Packaging/receipt omission on an actually proven exact `HEAD` (not missing proof) | Stay `FROZEN_IMPL` | Reject to Implementer for exact-head receipt repair | Apply, publish, benchmark, wake Reviewer, Step 5 |
| `BLOCKED` or rejected partial/self-`HOLD` (actual missing/unsafe/incompatible substrate, permission, conflicting invariant, withheld lever); any other malformed/incomplete proof | Stay `FROZEN_IMPL`; record blocked receipt on canonical record | Route scope/invariant conflicts to Depth Architect, missing environment to substrate owner, and other proof gaps to their owner with exact unblocking action | Fake `submit_acceptance`, cancel for pause, create side ledger, apply, publish, benchmark, Step 4/5 |
| Valid `READY_FOR_ACCEPTANCE`, all checks clear | Advance to independent acceptance (§2/§4) | Apply/publish if coordinator-owned, read back required receipts and target, submit exact-head acceptance, wake independent Step 4 Reviewer | Self-accept, skip Step 4, waive pre-assigned later gates |

The Step 3 restriction does not ban legitimate Step 4 Reviewer `HOLD` → Architect adjudication (§2/§3), Architect `HOLD` and explicitly authorized bounded repair/containment, or pure-logic slices with substrate `none`. This gate is **procedural coordinator enforcement**; launcher success or write admission (`FROZEN_IMPL`) does not prove return completeness unless the installed rail enforces typed return receipts.

---

## 3. Route the Architect's Verdict

Follow the [verdict contract](../../principal-architect/references/ruling-and-owner-handoff.md) strictly on return:

- **`APPROVE`:** Verify independent acceptance and current remote `HEAD` match the approved scope. Settle the actual repository merge policy and active freeze: every gate required by either binds. If full local exact-head proof, independent acceptance and Architect approval already cover all required merge gates, advance authorized merge without polling redundant non-blocking hosted CI. Never ignore a known material counterexample from even an optional check. Where the freeze assigns remote CI or branch protection/merge queue requires it, read back the required exact-head (or merge-queue checked) receipt before reporting landed; advance only through the authorized merge path and read back actual remote state (`queued`/`pending` is not landed).
- **`HOLD`:** Route missing proof to its producer, an authorized bounded repair to the Implementer, or an owner-reserved choice to the owner. Repaired candidates return through acceptance and adjudication, carrying forward valid unaffected proof and rechecking affected claims per [minimum-work](../../minimum-work/SKILL.md), without waiving any frozen exact-head check.
- **`RESHAPE`:** Return to Architect-directed design to lock the replacement contract before new implementation.
- **`REJECT`:** Halt the rejected path and close dependent assignments cleanly.
- **`BLOCKED_ON_SOURCE`:** Obtain the exact missing files or measurements and return to the blocked decision.

Never launder conditional language, a clean breadth sweep, or an unresolved material defect into `APPROVE`. Any new commit on the candidate invalidates prior candidate-bound acceptance until rechecked.

---

## 4. Target Contract, Author Attribution, & Verified Remote Wake

- **Commit authorship:** Include the repository's mandatory Git author identity (`user.name` and `user.email`) in every external implementer brief, and verify `git log` commit authorship on returned commits before marking a change ready or merging (use the authorized repair path on mismatch—never force-rewrite shared history without permission).
- **Pre-wake target check:** Before waking an external reviewer, verify remote `HEAD` and base match the assignment, the change's `DRAFT` vs. `READY` state satisfies the reviewer's preflight contract, and pinned inputs resolve cleanly.
- **Canonical record vs. side board:** Substantive reviews, verdicts, and ablation evidence belong directly on the canonical target record (such as the target PR) anchored to the exact full commit SHA. Side coordination boards carry lightweight pointers and receipts only.
- **Observable PR changes:** Keep [before/after evidence](../../observability/references/pr-evidence.md) on the target PR, never in off-PR phone/chat drops or orphan asset branches.
- **Verified wake receipt:** When pickup relies on a separate notification or wake trigger, persist the assignment, post the wake on the **verified live** surface (never an archived repository or wrong issue/PR comment surface), and read back the remote receipt. If delivery status is uncertain, check existing receipts before retrying so you never double-wake.

## Done when

- Live target revision, `DRAFT`/`READY` state, commit authorship, and gate record agree with zero fail-open bypasses or skipped adjudication.
- Every implementation return admitted to apply, publication, benchmark spend, acceptance wake, or adjudication cleared the applicable boundary of the Implementation Return Gate first; rejected returns did not advance.
- Every Architect verdict routed to its exact legal successor, any remote wake was read back on the verified live surface, and canonical review evidence sits on the target record.
