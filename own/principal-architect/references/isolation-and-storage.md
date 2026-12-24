# Isolation, Authority, Causality & Storage

Open on demand from [principal-architect](../SKILL.md) when trust domains, permissions, data custody, causality/noninterference, or storage schemas are in scope.

---

## 1. Principal × Entrypoint × Resource Matrix

Before certifying any security or custody boundary, map every relevant `(principal/role × entrypoint × resource)` across **allow**, **deny**, **error**, and **authorized recovery** paths:
- Include direct queries, mutations, background jobs, CLI recovery tools, exports, search/diff routes, logs, error payloads, counts, caches, and blob/object fetches.
- Verify **effective authority**, never nominal declarations: inspect role inheritance/memberships, object ownership, default ACLs, `SECURITY DEFINER` (or equivalent elevated) routines, triggers, connection-pool session resets, and alternate interfaces.
- **Capabilities ≠ Permission:** Structural descriptors, client-supplied IDs, filenames, or paths never grant authority; enforce authorization at the lowest shared effect boundary every reachable path must cross.
- **Recovery symmetry:** Hardening must never blind cross-domain operational checks (e.g., an ordinary role silently unfreezing a shared resource because it cannot see protected blockers) or permanently deadlock authorized operator recovery.

---

## 2. Default-Closed Physical Isolation

When distinct trust, custody, or lifecycle domains do not need to be queried together by ordinary or untrusted roles:
- **Separate them physically**—separate database schemas or databases, separate object/blob storage roots, and separate roles/processes with default-deny grants (`REVOKE ALL` on protected namespaces/roots from untrusted roles and `PUBLIC`)—rather than relying on row-level security (RLS) predicates inside shared tables and shared indexes.
- **Why shared-table row filters leak by default:** In relational engines (e.g., PostgreSQL), table-wide `PRIMARY KEY` / `UNIQUE` B-trees and owner-context `FOREIGN KEY` checks bypass RLS, turning shared tables, indexes, FKs, and elevated triggers into existence oracles and spawning fragile prefix-CHECK and column-grant workarounds.
- **Where high-cardinality multi-tenancy prohibits per-tenant physical partitions:** Require explicit threat-model acknowledgment, tenant-keyed composite PKs/UNIQUEs/FKs across every shared table, zero elevated cross-tenant lookup triggers, and an effective-privilege probe proving hidden-present vs. absent indistinguishability.
- **Narrow opaque shared operational bridges:** Confine genuinely cross-domain operational invariants (shared spend caps, rate-limit fences, one-way exposure flags) to one minimal opaque operational namespace exposing only narrow elevated entrypoints that:
  1. Reveal zero protected identifiers or payloads;
  2. Revoke direct `INSERT`/`UPDATE`/`DELETE` on underlying operational tables from untrusted roles;
  3. Inspect all relevant domains atomically when evaluating shared blockers; and
  4. Provide an authorized recovery path without granting broad read access.

---

## 3. Causality & Noninterference

Where outputs depend on a temporal, sequential, or knowledge cut (or domain split):
- Trace `admission → cut → retrieval/indexing → ranking/stats → dedupe/hash/cache key → output`.
- **Filter before deriving:** Restrict inputs strictly before computing corpus stats, rankings, aggregates, embeddings, digests, or cache entries. Never redact only the final presentation.
- Check boundary edge cases: `<` vs `<=` off-by-ones, mid-unit/partial-record cuts leaking suffix tails, cache keys omitting cut/revision/permission scope, wall-clock ordering, and indirect leaks through counts, neighbors, or shared notes.
- **One-way state transitions:** Confirm restrictive events (revocation, exposure, invalidation) only block adoption or further use—never silently unlock read paths or suppress required accounting.

---

## 4. Dense Typed Storage & Narrow Read Projections

- **Dense universal core:** Core tables hold only facts meaningful across all records (`NULL` means "not yet occurred", never "wrong kind").
- **Additive typed capability tables:** Store paradigm- or feature-specific persistent semantics in FK-linked typed extension tables (`1:1` or `1:N`) created only when a real producer, consumer, and falsifier exist—requiring zero `ALTER TABLE` edits on core tables for future capabilities.
- **Ban kernel JSONB predicates & polymorphic wide-null bags:** Opaque payloads belong stored by digest with zero kernel predicates on their interior; the first kernel predicate on a JSONB field promotes it to a typed column in the same change. Replace untyped `(target_type, target_id)` pairs with typed FKs; separate distinct workflows instead of packing polymorphic wide-null tables with circular deferred FKs.
- **Write-once setup vs. outcome separation:** Separate immutable setup/definition rows (revoking `UPDATE` from worker roles with one generic write-once guard) from append-only/write-once outcome child tables rather than granting broad `UPDATE` and maintaining hand-written column-enumeration immutability triggers.
- **Narrow read projections:** Separate narrow authorization/visibility relations from wide presentation views so hot read/graph queries do not repeatedly expand unused joins or fetch large JSON/blob columns (`SELECT *`) they discard.

---

## 5. Offline Isolation & Noninterference Witness

Prove boundaries in disposable scratch against the real enforcing engine (never mocking the enforcer):
- **Effective-privilege & bypass probe:** With app-layer checks bypassed, run the lowest reachable operations as the ordinary/untrusted role (checking inherited memberships, default ACLs, elevated routines, and alternate routes). Confirm identical observable results and error classes for hidden-present vs. absent IDs, zero leaked fields, and zero unauthorized blob opens.
- **Positive & recovery control:** Prove the authorized actor succeeds on normal reads/writes AND authorized operator recovery resolves cross-domain blockers cleanly without disclosing protected IDs.
- **Noninterference witness:** Perturb only excluded/post-cut inputs and confirm bit-identical admissible outputs and derived caches (cold and warm), paired with a positive control changing an allowed input so an inert implementation fails.
