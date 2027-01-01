# Boundaries, Decoupling, Ratchets & Proactive Deletions

Open on demand from [principal-architect](../SKILL.md) for new system designs, Kernel/Wire/Edge splits, extensibility decisions, migrations, or proactive dead-code/ratchet sweeps.

---

## 1. Asymmetric Kernel / Wire / Edge Wall

When designing or decoupling systems with independently evolving formats, providers, or clients, partition modules by what fails on an unfamiliar value:

| Zone | Owns | On Unfamiliar Value | Change Cadence |
|---|---|---|---|
| **Kernel** (closed, private) | Canonical state, storage authority, custody/auth, causal cuts, accounting, state transitions, lock order, exact types | Fail closed | Deliberate |
| **Wire** (public, versioned) | Versioned interchange envelopes, capability descriptors, error codes | Reject unsupported major/required; ignore unknown optional | Additive within major |
| **Edges** (open, host-ignorant) | File formats, openers, provider dialects, external integrators, CLIs, UI clients/renderers | Degrade to base view or return typed `unsupported` | Free, replaceable |

- **One owning writer per fact:** Edges submit intents; the kernel validates and commits atomically. Edges never receive writable DB handles, raw ORM/SQL rows, mutable kernel objects, or callbacks executing inside kernel transactions.
- **CI-enforced import firewalls:** Enforce consequential dependency direction in automated checks (never README conventions)—e.g., Kernel imports zero edge/UI/transport/dialect modules; read-only serving imports zero execution/spend/mutation modules.
- **Pure-adapter falsifier:** Format/dialect adapters accept `(bytes, declared_media_type, options)` and emit wire objects, passing offline with zero DB, zero network, and an injected clock.
- **Split straddlers:** If adding a new format, provider, or client forces a kernel edit, move the boundary—do not expand the kernel.

---

## 2. Minimal Wire Contracts & Structural Capability Advertisement

When a system exposes an independent interchange or multi-representation seam:
- **Lock the smallest versioned wire contract early:** Include contract identifier/version, stable opaque identity and revision, typed coordinates/units, universal base projection (where multiple representations coexist), and advertised capabilities. Never expose private table layouts or mutable internal IDs. Do not pad early contracts with empty extension framing.
- **Branch on advertised capabilities, never closed `kind` switches:**
  `views offered = universal base view + (advertised native projections ∩ supported versions ∩ authorized operations)`
- **Advertise only what runs:** Derive capability descriptors from wired implementations. Advertising a capability whose implementation raises `NotImplementedError`, returns a placeholder `None`, or silently drops data is a contract breach.
- **Zero-padding base protocol:** A base protocol contains only methods required of *every* adapter. Delete any phantom method stubbed solely because the operation is unsupported (exempting methods where a no-op or empty collection is the valid, tested semantic contract—e.g., a stateless adapter's `close()`).
- **Closed-Set Test:** *Could a new format, medium, provider, client or adopter environment force a new value?*
  - **Yes (open set):** Ban closed SQL/backend/UI enums and `switch (kind)` lookup ladders; use validated string IDs + structural capability descriptors.
  - **Public or adoptable boundaries:** Walk through day one for a non-author with different roles, branch, layout and tooling. Replace fixed-field role/config structs, hardcoded default VCS branches, author-repo directory defaults and single-ecosystem output scrapers with environment discovery, validated open-set configuration or interchange formats. Declared single-repo personal scripts are exempt from this portability check.
  - **No (closed by kernel rule—e.g., state machine, ledger sign, fail-closed security or custody wall, protocol version):** Keep the enum closed and match exhaustively inside its owning kernel module ([explicit-states](../../explicit-states/SKILL.md)).
- **Declarative edge associations:** Treat filenames and MIME types as untrusted hints; validate actual bytes/structure before offering operations. Bind formats declaratively at the edge; never let untrusted metadata select an executable path, module name, or privileged command.

---

## 3. Contract Early, Machinery Only When Earned

Apply this split whenever borrowing extensibility patterns (e.g., from IDE workspaces or plugin hosts) into a strict engine:

| Mechanism | Ruling | Condition / Rationale |
|---|---|---|
| Host-ignorant edges, pure adapters, CI import firewalls, minimal versioned wire contracts, capability descriptors, declarative associations, additive typed extension tables | **Lock early** (when the boundary exists) | Cheap boundaries preventing multi-year kernel lock-in and cross-layer `switch (kind)` rot. |
| Plugin discovery/loaders, dynamic registries, hot reload, IPC/RPC daemons, message buses, microkernels, marketplaces | **Defer Cleanly** | Reopens only when real implementations exist **and** a concrete fixture demonstrably fails through the simpler static seam. Pick the smallest isolated mechanism passing that fixture. |
| Untrusted in-process plugins/`eval`, dynamic imports from user paths, schema-less kernel facts, hooks inside kernel transactions, custody/causality-crossing extensions | **Reject at any scale** | Permanently breaches custody, determinism, or crash isolation. If untrusted execution ever becomes a verified requirement, issue a separate out-of-process ruling (wire I/O only, zero DB creds) under the [untrusted-code rule](isolation-and-storage.md#untrusted-code-os-sandboxes--host-tool-boundaries). |

*(Do not dismiss durable boundaries as "over-engineering for a local lab", and do not build runtime plugin machinery merely because an agent can generate it quickly.)*

---

## 4. Artificial Ratchet Retirement Test

Artificial ratchets constrain code shape instead of outcomes: fixed table-count caps, line/word/byte ceilings, blanket stdlib-only bans outside pure codecs, callback-DI walls built solely to dodge clean one-way imports, coverage quotas, or tests encoding an accidental layout. For each candidate constraint:
1. Name the exact forbidden outcome it prevents.
2. Identify the check that fails when the constraint is removed and that outcome appears.
- **If no genuine forbidden outcome exists (step 1 fails):** **`Delete Now`** (rule, guard test, and workarounds).
- **If a genuine forbidden outcome exists, but only the check is missing (step 2 fails):** Do **NOT** delete a working safety guard—build the outcome oracle first, replace the indirect shape constraint with direct structural enforcement (import firewalls, DB grants/constraints, measured workload budgets), and then delete the ratchet.

---

## 5. Proactive Deletion Sweep (Complete, Honest, Non-Distracting)

Always resolve the primary claim, failing gate, or core architectural defect **first**, then sweep touched modules and all reachable callers/callees/non-grep consumers (DDL, views, triggers, CLI, config, jobs, generated bindings, docs, tests) unprompted ([minimum-work](../../minimum-work/SKILL.md), [caller reach](../../verify/references/caller-reach.md)).

- **Production code vs. test infrastructure:** For **production code**, reachable only from tests = dead. Judge **test/harness infrastructure** (reset helpers, isolation guards, fixture builders) by the live outcome invariants its tests protect—never delete test enforcers merely because production code doesn't import them.
- **Transitive excision:** Delete implementation, registrations, callers, SQL objects, CLI flags, generated types, synthetic fixtures, exclusive tests, and docs together. Re-point any deleted test that also covered a live invariant.
- **Truthful absence proof:** Assert surviving behavior passes first; a zero-match search counts **only** when the exact same search matched at base `HEAD`. Run once—never commit a permanent dead-name ban-list.
- **Coupled vs. uncoupled cuts:** Cuts coupled to the change block the PR (`merge` scope). Uncoupled repo-wide hygiene cuts are assigned an explicit pre-milestone cleanup slice (blocking the `milestone`—never downgraded to optional backlog, yet never silently stalling unrelated safe merges).

**Capability vs. sub-role:** Before placing a live user-facing feature or loop in `Delete Now`, name (a) the failed engine or sub-role and (b) the user journey step that still needs a mechanism. Failure of (a) does not retire (b). Exhaust replacements that preserve the journey and its ergonomics first; lock a replacement seam unless no engineering fix can uphold the invariant without retiring that step. Only then seek [owner sign-off for removal](ruling-and-owner-handoff.md#5-plain-language-explanation-for-the-owner). An internal dead-code cut that leaves the journey intact needs no UX ceremony.

**Default `Delete Now` Triggers (when verified in source):**
- **Zero-legacy migrations & compat shims:** Schema-upgrade ladders, `ALTER TABLE ... IF NOT EXISTS` patches, migration CLIs/fixtures/tests, dual-read/write bridges, and deprecated aliases when the affected store is verified `ZERO` and has no live consumer (if `LIVE`, retain only the minimal verified forward path with explicit retirement condition; if `UNKNOWN`, hold deletion pending owner confirmation).
- **Production stub adapters & phantom base methods:** Nonfunctional production stubs lacking real inputs/tests (test doubles belong strictly in tests) and unsupported base-protocol methods returning placeholder `None`/`NotImplementedError`.
- **Open-set closed enums & cross-layer `switch (kind)` ladders:** Closed SQL/backend/UI enums over extensible sets → replace atomically across layers with validated IDs + capability descriptors.
- **Speculative wide-null columns & unread surfaces:** Nullable-by-kind columns, core `meta`/`extra` JSONB dumps, unread/unwritten columns or API fields, single-branch feature flags, orphaned config, `_old`/`_v2` duplicates, and single-callsite wrappers that enforce no boundary or invariant.
- **Unearned runtime machinery & artificial ratchets:** Plugin loaders/IPC buses with no failing static-seam fixture, tests exercising only dead paths or mocks of nothing real, duplicate sources of truth, and silent fallbacks coercing unknown accounting/custody states to `0` or success ([diagnose](../../diagnose/SKILL.md)).
