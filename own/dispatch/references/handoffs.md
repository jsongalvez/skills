# External Handoffs, Decision Continuity

Open on demand from [dispatch](../SKILL.md) when packaging an external Architect or reviewer bundle, reconciling prior commitments across waves.

---

## 1. Cross-Wave Decision Continuity (Anti-Zombie Check)

Across multi-PR waves, agreed deletions, algorithmic replacements, linked issues, and paid research plans vanish or get overwritten by stale branches. Before every Architect bundle and milestone closeout:

1. **Recover prior commitments:** Run [read-only inbound issue reconciliation](../SKILL.md#4-own-the-return); open issues alone miss closed or unlinked successors. Inspect recent merged changes, governing issues, prior Architect rulings, completed research artifacts, and authorized session history when an earlier agreement is absent from current files. Treat remembered agreements as leads until anchored to a primary record.
2. **Reconcile in both directions** against exact `HEAD`, reusing [execute-safely](../../execute-safely/SKILL.md)'s closeout dispositions (`LANDED`/`USED`, `DROPPED` with reason, `HELD` with date/why, `OPEN` with owner + next step) with canonical locators rather than maintaining a second standalone ledger:
   - **Missing action:** an agreed ruling, replacement, companion audit, or linked issue has no implementation, proof, or explicit superseding disposition.
   - **Silent resurrection:** a previously retired pattern has returned in `HEAD` without a new Architect ruling.
3. **Surface discrepancies prominently:** Put every unresolved omission or resurrection at the top of the handoff before treating any dependent milestone as complete.

---

## 2. Self-Contained Single-File Handoff Contract

When an external or upload-only specialist lacks live workspace access, assemble **one** self-executing artifact via the installed packager (raw primary evidence first, actionable brief last) so the owner drops one file and presses Enter—zero file gathering or manual prompt assembly. Keep source scope relevant to the decision boundary rather than bloating bundles with unrelated generated files. For a bounded repair, carry the changed source, invalidated claims, and exact-head delta review; keep governing Section 0 and exact-head receipts verbatim.

Include in order:
1. **Section 0: Governing material.** Follow [skill delivery](skill-delivery.md) for composition, explicit trigger disposition and fit, exact pins and embedded material or admitted exception; choose governing material independently of the raw primary-source list.
2. **Metadata & revision scope:** Repository, base and exact `HEAD` SHA, branch or PR identifier, `DRAFT`/`READY` state, clean/dirty status, and compact diff stat.
3. **Prior freeze, linked issues, & continuity discrepancies:** Active frozen spec or prior ruling, full verbatim body and material comments of governing issues and promised companion audits, plus any §1 continuity discrepancies.
4. **Verbatim reviews & raw measurements:** Exact-head adversarial acceptance output, verbatim `DISPUTE` witnesses, separately labeled non-gating breadth leads and Mode 2B red-team artifacts (including failed, timed-out or unavailable passes), and raw profiler or benchmark output—never paraphrased summaries. In a bounded-repair bundle, link unchanged proof by its prior SHA and artifact digest instead of repacking it.
5. **Verbatim numbered primary source:** Exact-head line-numbered files with `sha256` digests whenever the receiver cannot directly read full repository files (a metadata-only connector or file list is not source access). For bounded repairs include the changed files and source needed to settle the invalidated claims.
6. **Executable brief & return contract:** Require reading primary evidence before interpreting narrative, regardless of packet order. For Phase 1 freezes request the literal [Risk Tier](../../principal-architect/references/ruling-and-owner-handoff.md#risk-tier) and `Risk Basis:`.
   - Exact decision requested (`design` | `merge` | `milestone` | `release`) and verified per-store Data Custody State from its authoritative record—explicitly stating clean-slate deletion freedom only for verified `ZERO` stores (never auto-defaulting `LIVE` or `UNKNOWN` stores).
   - Applicable calibration from [skill delivery](skill-delivery.md), only for the input class present.
   - Output destination, plain-language owner handoff requirement ([ruling-and-owner-handoff](../../principal-architect/references/ruling-and-owner-handoff.md)), and any interrupted-session or tool-limit continuation instruction required by the external interface.
   - Ready closing relay block whenever manual transfer is used:

> **RETURN TO COORDINATOR**
> - Target & exact revision:
> - Closed verdict / completed result:
> - Durable output locator:
> - Blocking evidence or unresolved input:
> - Next eligible action:

---

## 3. Single-Source Footers & Pre-Send Inspection

Inspect the **rendered final artifact**—not just the request inputs—before transferring it:

- Built via the installed packager for the actual stage. If the packager lacks a required input type (such as linked issues), supply that material through a supported verified input and verify it appears in the rendered file. If a packager flag would advance the wrong delivery stage, stop or use a verified mode rather than mislabeling the stage or silently hand-rolling an incomplete substitute.
- For skill-corpus reconciliations, confirm all related open seeds and the deterministic pinned corpus map are attached per the [Whole-Corpus Check](../../distill/SKILL.md#whole-corpus-check).
- Verify final governing material, explicit trigger disposition and fit, and effective exclusions per [skill delivery](skill-delivery.md); verify raw source, exact revisions and digests, linked issues, prior freeze and promised audits are complete/readable. Do not duplicate governing bytes or reintroduce excluded bytes as instructions; an identical pinned source file explicitly scoped as inert evidence follows [blind-gates](blind-gates.md).
- Reuse the packager’s recurring footers and calibration; never paste a second copy into the request; scrub artificial caps via [frame](../../frame/SKILL.md), preserving historical evidence intact.
- Separate artifact preparation from transport transfer and state advancement; verify the file arrived cleanly at the configured drop target. If requirements change before pickup, name the superseding artifact clearly.

## Done when

- Prior rulings, linked issues, and agreed companion audits were reconciled in both directions against exact `HEAD` with zero silent drops or resurrections.
- The rendered handoff artifact passed pre-send inspection (complete primary inputs, single-source footers, zero artificial caps, verified stage semantics, clear return block) and arrived cleanly at its target.
