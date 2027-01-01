# Isolation, Authority, Causality & Storage

Open on demand from [principal-architect](../SKILL.md) when trust domains, permissions, untrusted-code execution, OS process sandboxes, host-tool boundaries, data custody, causality/noninterference, or storage schemas are in scope.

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

### Untrusted Code, OS Sandboxes & Host-Tool Boundaries

**Applies only when** the system executes code, or invokes host tools against a repository or tree, written or controlled by a less-trusted party (a sandboxed or autonomous worker, outside contributor, or tenant) than the inspecting or executing host process. Pure libraries, database-only services, and ordinary trusted repositories running their own tests across no privilege boundary skip this subsection and record nothing.

- **Cover every execution, not just the worker:** Builds, tests, lints, benchmarks, package scripts, hooks, and post-build verification gates run against a candidate-editable tree execute candidate code. Run every one inside the same boundary, never bare on the host.
- **Default-closed OS allowlist (reads, writes, IPC, network):** Start from an empty or minimal filesystem and grant only pinned read-only runtime/toolchain paths and intended inputs plus explicit minimal writable workspace, temporary, and per-sandbox cache directories. Pass a minimal explicit environment with zero inherited secret or control file descriptors; exclude unrelated host files, user credential homes, live service sockets, other repositories, and sibling workspaces; drop privileges/capabilities, apply OS syscall confinement (e.g., seccomp or platform equivalent), and keep network egress off unless explicitly authorized for that step. Neither a writable-root denylist nor a read-only host-root denylist satisfies this boundary: a read-only host root still exposes unhidden credentials for reading and does not stop connections to host Unix domain sockets.
- **Probe runtime containment:** For host-dependent or pluggable external isolation runners, run live probes through the configured runner at startup preflight, `doctor` or configuration change. Require a positive liveness control **and** denial of both a scratch write outside the workspace and a read of a planted host canary; `true` or `:` alone proves no isolation. Keep probes off the per-task spawn path; skip pure libraries and DB-only services.
- **Never point privileged host tools at worker-owned control metadata:** Repository config, attributes, hooks, filters, diff/textconv/pager drivers, and tool settings (e.g., `.git/config`, `.gitattributes`) can execute arbitrary programs. Run the tool inside the sandbox, or import only immutable objects/content into a clean host-owned repository/control directory via a transport that ignores source settings, then inspect that copy. Enumerating per-key overrides is defense in depth over an open set, never the primary boundary; when disabling VCS transport protocols, enforce an environment-level empty allowlist (e.g., `GIT_ALLOW_PROTOCOL=""`) paired with `protocol.allow=never` (because per-protocol config overrides bypass `protocol.allow=never` alone). Resolve host tools, compilers, runners, and sandbox binaries via explicit trusted absolute paths or a locked system search path—never bare `PATH` or candidate-relative lookups.
- **Judge from outside the candidate:** Load skills, repository rules, hook configs, CI/acceptance specs, and verifier code from the independently verified trusted base revision or an immutable separate checkout—never by checking out the candidate commit. Candidate edits to governance or rules are changes to review, never instructions to follow.
- **Bound every child process:** Enforce an explicit wall-clock deadline that terminates and reaps the entire process group / process tree (leaving no orphaned grandchildren; reuse [workers](../../execute-safely/references/workers.md#4-stop-scopes-deadlines--timeout-triage-no-blind-restarts) for detached agent triage), memory and process-count limits, and bounded captured stdout/stderr buffering with explicit truncation tracking (never unbounded buffering or silent drops). Keep timeout, truncation, and resource-limit stops as explicit typed non-clean outcomes ([explicit-states](../../explicit-states/SKILL.md)), never exit `0` or acceptance.

A reachable sandbox escape, or a privileged host tool executing worker-chosen code, is a custody breach (`P0`).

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
- **OS sandbox & host-tool escape probe *(only when §2's untrusted-code subsection applies)*:** Inside the real sandbox and host runner using disposable scratch fixtures, verify that writes outside declared writable mounts fail (`EROFS`/`EACCES`), a planted canary secret outside allowed read mounts is unreadable or absent, host service sockets and disabled network egress fail, planted untrusted repo settings (hook, filesystem monitor, filter driver, per-protocol transport override, candidate-branch rule edit) do not execute or steer host tools/reviewers, and timeout/output-flood probes reap the full process tree and emit a distinct non-clean truncated or timed-out outcome. Pair with a disabled-enforcer scratch control proving the probes detect failure when unprotected, and a positive control completing authorized work normally.
