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
| **Implementation** | Positive admission, active freeze, and scoped brief | [Implementer](../../implementer/SKILL.md) builds candidate + proof in isolated workspace with required Git author identity → verify target contract and dispatch independent acceptance. |
| **Adversarial acceptance** | Verified remote candidate/base, required `DRAFT`/`READY` state, and freeze | Independent exact-head [Reviewer](../../reviewer/SKILL.md) posts anchored verdict on canonical target record → route **both** clean passes and holds to Depth Architect adjudication. |
| **Architectural adjudication** | Verbatim exact-head acceptance return and current candidate | Depth Architect filters churn, catches substrate mismatches, and issues one closed verdict → route per §3. |

- **Bounded-repair exception:** Implementation may re-enter under an existing freeze **only** when the Depth Architect's adjudication ruling explicitly authorizes a bounded repair on that exact reviewed candidate. A reviewer `HOLD`, a narrow diff, or urgency never authorizes skipping adjudication to patch inline or dispatch coding directly.

---

## 3. Route the Architect's Verdict

Follow the [verdict contract](../../principal-architect/references/ruling-and-owner-handoff.md) strictly on return:

- **`APPROVE`:** Verify independent acceptance and current remote `HEAD` match the approved scope, advance authorized merge or release, and read back actual remote state (`queued`/`pending` is not landed).
- **`HOLD`:** Route missing proof to its producer, an authorized bounded repair to the Implementer, or an owner-reserved choice to the owner. Repaired candidates return through acceptance and adjudication, rechecking only affected claims per [minimum-work](../../minimum-work/SKILL.md).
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
- Every Architect verdict routed to its exact legal successor, any remote wake was read back on the verified live surface, and canonical review evidence sits on the target record.
