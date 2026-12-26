# External Handoffs, Decision Continuity

Open on demand from [dispatch](../SKILL.md) when packaging an external Architect or reviewer bundle, reconciling prior commitments across waves.

---

## 1. Cross-Wave Decision Continuity (Anti-Zombie Check)

Across multi-PR waves, agreed deletions, algorithmic replacements, linked issues, and paid research plans vanish or get overwritten by stale branches. Before every Architect bundle and milestone closeout:

1. **Recover prior commitments:** Inspect recent merged changes, governing issues, prior Architect rulings, completed research artifacts, and authorized session history when an earlier agreement is absent from current files. Treat remembered agreements as leads until anchored to a primary record.
2. **Reconcile in both directions** against exact `HEAD`, reusing [execute-safely](../../execute-safely/SKILL.md)'s closeout dispositions (`LANDED`/`USED`, `DROPPED` with reason, `HELD` with date/why, `OPEN` with owner + next step) with canonical locators rather than maintaining a second standalone ledger:
   - **Missing action:** an agreed ruling, replacement, companion audit, or linked issue has no implementation, proof, or explicit superseding disposition.
   - **Silent resurrection:** a previously retired pattern has returned in `HEAD` without a new Architect ruling.
3. **Surface discrepancies prominently:** Put every unresolved omission or resurrection at the top of the handoff before treating any dependent milestone as complete.

---

## 2. Self-Contained Single-File Handoff Contract

When an external or upload-only specialist lacks live workspace access, assemble **one** self-executing artifact via the installed packager (raw primary evidence first, actionable brief last) so the owner drops one file and presses Enter—zero file gathering or manual prompt assembly. Keep source scope relevant to the decision boundary rather than bloating bundles with unrelated generated files.

Include in order:
1. **Section 0: Governing material.** Resolve the composed role set, applicable `upload_base` and `upload_refs` under [dispatch §2](../SKILL.md). Include their verbatim text and pins once each, or the admitted exclusion or no-seat record. Select this section independently of the primary-source file list below.
2. **Metadata & revision scope:** Repository, base and exact `HEAD` SHA, branch or PR identifier, `DRAFT`/`READY` state, clean/dirty status, and compact diff stat.
3. **Prior freeze, linked issues, & continuity discrepancies:** Active frozen spec or prior ruling, full verbatim body and material comments of governing issues and promised companion audits, plus any §1 continuity discrepancies.
4. **Verbatim reviews & raw measurements:** Exact-head adversarial acceptance output, breadth leads explicitly labeled non-gating, and raw profiler or benchmark output—never paraphrased summaries.
5. **Verbatim numbered primary source:** Exact-head line-numbered files with `sha256` digests whenever the receiver cannot directly read full repository files (a metadata-only connector or file list is not source access).
6. **Executable brief & return contract:**
   - Exact decision requested (`design` | `merge` | `milestone` | `release`) and verified per-store Data Custody State from its authoritative record—explicitly stating clean-slate deletion freedom only for verified `ZERO` stores (never auto-defaulting `LIVE` or `UNKNOWN` stores).
   - Applicable reviewer or adversarial-input calibration notes (single-sourced, attached only when that input class is present).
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
- Inspect the rendered artifact against [dispatch §2](../SKILL.md): each required Section 0 pin is present verbatim once, or the admitted record is present and the exclusion holds in the effective payload. The primary-source file list must neither omit required Section 0 material nor re-emit it or reintroduce excluded bytes. Confirm exact revision and digests, linked issues, prior freeze, and all promised companion audits are present and readable.
- Recurring footers and calibration notes have **one** producer—never paste into the request text what the packager already emits automatically.
- Zero artificial word, line, byte, or token caps anywhere in the brief.
- Separate artifact preparation from transport transfer and state advancement; verify the file arrived cleanly at the configured drop target. If requirements change before pickup, name the superseding artifact clearly.

## Done when

- Prior rulings, linked issues, and agreed companion audits were reconciled in both directions against exact `HEAD` with zero silent drops or resurrections.
- The rendered handoff artifact passed pre-send inspection (complete primary inputs, single-source footers, zero artificial caps, verified stage semantics, clear return block) and arrived cleanly at its target.
