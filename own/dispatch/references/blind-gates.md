# Blind Multi-Model Panels & Fresh Reconciliation

Open on demand from [dispatch](../SKILL.md) before commissioning independent blind drafts, audits, or competing implementation races. This is a decision mechanism for consequential work, not an evaluation benchmark or a standing reason to multiply routine reviews.

---

## 1. Choose the Lightest Effective Tier

| Tier | Structure | Use When |
|---|---|---|
| **Standard (`1`)** | 1 specialist pass | Routine bounded work inside an already-frozen architecture. |
| **Double-Blind (`2+1`)** | 2 independent blind slots → 1 fresh reconciler | Heavy design freezes, high-risk refactors, competing implementation races, or contested root causes. |
| **Triple-Blind (`3+1`)** | 3 independent blind slots → 1 fresh reconciler | Milestone gates, core skill or policy design, ratchet retirements, pre-spend readiness gates, or cross-cutting substrate reshapes. |

Tiers describe independence structure, not spend permission; confirm grants and capacity per [execute-safely](../../execute-safely/SKILL.md).

---

## 2. Common Evidence Boundary, Parity, & Ratchet Scrubbing

- **Identical pinned inputs:** Pin one exact `HEAD` and common evidence set (source cuts, bindings, evidence packet, obligations) before any slot starts. Delivery format may vary across environments, but **effective access must be equivalent**—giving one slot raw source while another sees only a summary breaks parity.
- **Common governing-skill contract:** Default to including the common governing skill (shared exact pin and equivalent primary evidence). Before any blind slot starts, seal the identity and pinned revision/digest, or explicitly declare a uniform exclusion for every blind peer when inclusion would anchor independent discovery and seal the excluded skill identity. Once a peer starts, inclusion/exclusion cannot change mid-flight. This declared blind exclusion is the sole exception to role-skill inclusion. Before launching, verify each slot's effective context against the declaration and its peers, including implicit host preloads, inherited prompts, CLI presets, attached files, and workspace-readable role copies. A violated exclusion, mismatched pin, exposure asymmetry, or unobservable material preload path is an unverified parity failure: disclose it and do not certify the affected slots as independent. Uniform omission leaves unrelated project safety, custody invariants, and primary source intact.
- **Sacred invariants vs. lifted conventions:** State explicitly which outcome invariants every candidate must preserve (custody, correctness, public hygiene, zero-overlap boundaries, hard obligations) and which legacy structural conventions are lifted so candidates can propose cleaner designs.
- **Scrub artificial ratchets before fan-out:** Inspect every outgoing brief—including draft prompts suggested by an upstream Architect—and strip or resolve arbitrary word, line, byte, LOC, or token caps via [frame](../../frame/SKILL.md) before sealing. Preserve verbatim historical evidence intact, but never impose artificial output caps on candidates.

---

## 3. Independence & Pre-Comparison Seal

- **Strict isolation:** Run blind audits and drafts in isolated read-only contexts (and blind implementation races in separate isolated clones per [workers](../../execute-safely/references/workers.md)) with zero visibility into sibling outputs, verdicts, rankings, or hints.
- **No coordinator competition or silent edits:** The coordinator assembles sealed inputs and collects unchanged returns—never writes a competing blind draft itself or edits a contributor's output before reconciliation.
- **Seal before opening comparisons:** Store each unchanged return in its authorized location and record its exact path, byte length, `sha256` digest, source revision, and effective slot metadata (`model`, `effort`, `quota_pool`, `read_only`, and any `FAILED` or `TIMEOUT` status—never omit failed slots or treat silence as agreement per [audit](../../verify/references/audit.md)). Disclose any broken blindness, extra source exposure, or parity gap before reconciliation. Record exposed, failed, and timed-out slots unchanged in the seal; they block comparison rather than silently disappearing or downgrading a `2+1`/`3+1` tier. Restore a slot only with a fresh isolated replacement under the original seal, preserving the original record. Any changed seal or tier requires a separately authorized new comparison; never pass an exposed rerun off as independent.

---

## 4. Fresh Evidence-Based Reconciliation

Commission a fresh reconciler that neither authored a blind contribution nor observed sibling runs mid-flight. Admit it through normal [dispatch §2](../SKILL.md); the reconciler is not a blind peer. Neither fresh reconcilers nor ordinary packets inherit peer omission. Supply one complete handoff ([handoffs](handoffs.md)) containing:

1. Governing reconciliation skill with exact pinned skills revision/digest, and exact pinned `HEAD`;
2. Sealed common evidence boundary and primary source;
3. All blind returns verbatim, neutrally labeled (`Blind A`, `Blind B`, ...), with seal digests, byte counts, and any applicable adversarial-input calibration warnings;
4. Relevant prior commitments so earlier agreed decisions are not silently discarded.

Instruct the reconciler to synthesize **subtractively against primary source**: verify contested claims directly against raw source, keep unique necessary minority insights, delete bloat and overlapping rules, resolve conflicts on evidence rather than majority vote, and account for rejected material claims. A reconciled result still requires its normal stage authorization before implementation, spend, or publication.

## Done when

- All blind slots ran on equivalent pinned primary evidence and verified effective governing-skill context (common pin or sealed uniform exclusion) in isolated contexts with artificial output caps scrubbed.
- Each return was sealed with path, byte length, and `sha256` before comparison; exposed, failed and timed-out slots were recorded unchanged, with no silent seal change or tier downgrade.
- A fresh reconciler admitted through normal governing-skill verification produced a source-verified subtractive result with prior commitments and material disagreements accounted for.
