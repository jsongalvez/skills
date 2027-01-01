# Governing Skill Delivery & Launch Evidence

Open from [dispatch](../SKILL.md) §§2–3 before binding a specialist route, rendering its actual launch payload, or accepting its load/return evidence.

## 1. Compose, Pin & Bind the Effective Route

Use the composed set in dispatch §2. For an upload-only or bare receiver, add `upload_base` where matching bytes are not verified preloaded, and include unconditional and active-stage `upload_refs` from the same pinned revision. For an external handoff Section 0, include each required pinned byte sequence verbatim once, or the admitted exclusion/no-seat record. Select governing instructions independently of primary-source evidence and never re-emit governing material in the raw source list.

**Classify conditional triggers explicitly.** For every role with `conditional` methods in pinned [composition.json](../composition.json), assess each trigger against the actual subject, touched surfaces and intent. Record all selected triggers or explicit `none` with a one-line rationale (e.g. a narrow internal arithmetic fix needs no extra skill). An unexamined empty list is [unclassified](../../explicit-states/SKILL.md) and blocks launch; it is not `none`.

For the governing-skill element of the effective launch tuple, record each required skill or upload reference's identity, pinned revision or content SHA-256 digest, and verified mode (`embedded` or `pinned-pointer`). For a uniformly excluded blind slot verify and record the [blind exclusion](blind-gates.md); for a permitted bounded no-seat lookup record its explicit marker. A role label, preset name, inherited parent context, mutable branch name, or target product repository HEAD is not skill evidence.

## 2. Verify the Actual Launch Payload

- **Verify trigger fit independently of byte delivery:** Compare the final selection with the task's domain, surfaces and intent and any active freeze's Phase 2 bindings for that role. Block launch on a mismatch, an unclassified selection or `Triggers: none` without an explicit reason that holds for the actual work.
- **Verify governing-skill delivery before every specialist launch:** Resolve the canonical bytes from the authorized skills source and inspect the actual final launch payload or rendered envelope for completeness, absence of truncation, and absence of conflicting duplicates across in-process, CLI, board assignment and external handoff transports.
  - **Embedded:** For upload-only/no-workspace-access receivers ([handoffs](handoffs.md)) and whenever verifiable receiver-side read/startup telemetry is unavailable, verbatim injection of every required pinned skill and upload reference into the actual starting payload is mandatory (directly embedded or via a verified host context-injection mechanism resolving to the same bytes). Reuse verified bytes that the packager already emits.
  - **Pinned-pointer:** Admit only a workspace-capable receiver with a verified receiver-readable path to the exact pinned bytes and an explicit read-first instruction, on a route with verifiable receiver-side read/startup telemetry ([workers](../../execute-safely/references/workers.md)) matching that pin before substantive work. Without that observability, use verified verbatim injection instead; if neither mode is possible, block the route.
  - Block launch on a missing required pin, unreadable or unresolvable target, revision/digest mismatch, incomplete/truncated payload, conflicting duplicates, or unverified effective payload. Verify any declared exclusion via [blind-gates](blind-gates.md) or permitted no-seat lookup marker in the effective brief; silence is not an exception. Changing the skill pin, role, renderer/route, or target revision/assignment before pickup or on reassignment invalidates prior delivery and startup witnesses; re-verify before advancing.

## 3. Separate Delivery, Load & Return Compliance

- **Delivery, load, and compliance are different evidence:** Track `pinned & resolved`, `delivered / injected`, `load observed`, and `contract verified on return` separately ([explicit-states](../../explicit-states/SKILL.md)). Where receiver read/startup telemetry exists, verify it against the same pin; missing required reads or byte mismatches block/invalidate the output. Verified verbatim injection (`embedded`) on a telemetry-free surface may proceed with read telemetry recorded as `unavailable`; that is not permission for a telemetry-free pinned-pointer. A launch ID, wake receipt, or worker self-assertion does not prove observed load. Neither delivery nor read telemetry proves internal model compliance; verify the actual outputs and the governing set's applicable `Done when` checks on return.

## 4. Calibration vs. Authority

- **Universal Zero-Trust:** Every return enters [Architect review](../../principal-architect/SKILL.md) as an untrusted claim regardless of model or pool. Calibration notes flag known biases (including hyper-nitpicky discovery), never confer trust on unlabeled inputs or change policy. Read-only red teams have zero write, approval or merge authority; require a runnable repro or `path:line` witness for each lead.
