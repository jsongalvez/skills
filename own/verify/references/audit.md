# Blast-Radius & Zero-Trust Audit Protocol

Open on demand from [verify](../SKILL.md) for risky cross-boundary diffs, untrusted claims/reports, security/custody/money changes, or brief assertions ("Y already handles Z"). Skip for trivial isolated local edits—no ceremonial report.

## 1. Anti-Anchoring & Atomic Claim Extraction
- **Independent verdict before prior chains:** read primary code, diffs, logs, and outputs first and **record your independent verdict before reading author narratives, PR summaries, or prior review threads**. Count one review chain as **one witness** regardless of reply count, and disclose any prior exposure.
- **Exact-head receipt:** start with `Reviewed SHA: <full head>` (`git rev-parse HEAD`), base SHA, and clean/dirty tree status; read back `HEAD` after auditing. Post-check edits void the receipt.
- **Atomic claims & omitted paths:** decompose the change or report into discrete falsifiable claims (who/what/input/revision/observable effect), explicitly adding required contract paths the author omitted. Classify each claim:
  - **`verified`** — backed by primary evidence at the declared tier;
  - **`disproven`** — falsified by a concrete counterexample or log;
  - **`unsupported`** — inspected scope lacked proof, or boundary remained unchecked (never fold into verified or disproven).

## 2. Isolate Load-Bearing Safety Fact & Trace Non-Grep Boundaries
Name the **one load-bearing safety fact** whose truth clears most risk, and attack it first. Then trace beyond symbol grep at exact `file:line`:
- Wire, HTTP, JSON, cookie, header, Redis/cache, TTL, and queue serialization contracts (including other languages/services reading the same keys/bytes).
- Human approval, diff and review displays (including CLI/TUI): check HTML/ANSI escaping and [bidi/invisible spoofing defenses](../../ui-craft/references/mobile-and-hardening.md#break-it-with-believable-extremes) without changing raw hashed bytes.
- DB schemas, constraints, migrations, roles/RLS, and feature flags.
- Middleware, async/microtask, retry, and shutdown ordering.
- Installed/pinned third-party library source and 2–3-hop consumers.
- Process sandbox, host-tool, and subprocess boundaries *(only when code launches untrusted/worker-controlled subprocesses or inspects a repository or tree writable by a less-trusted party)*: effective mount table and read/write allowlist (rejecting writable-root and read-only host-root denylists), excluded host sockets, credential homes, and inherited descriptors, privilege/syscall/network confinement, resolved absolute executable paths, isolation of host tools from worker-owned control metadata (`.git/config`, `.gitattributes`, hooks, drivers, protocol overrides), base-pinned governance reads, and subprocess deadline/process-tree reaping and bounded output handling ([untrusted-code rule](../../principal-architect/references/isolation-and-storage.md#untrusted-code-os-sandboxes--host-tool-boundaries)). For host-dependent or pluggable runners, verify runtime negative containment probes at preflight, `doctor` or configuration change, not liveness alone. Observe effective confinement outside the child; a "sandbox" label, planned `argv`, or child self-assertion clears nothing.

**Broad multi-layer audits only:** After the cold primary-source pass and the load-bearing fact, navigate outer contract → authority and storage/custody boundary → necessary implementation details. Mark each claim `cleared | not visited | overturned` and reorder as soon as source evidence contradicts your map. This is navigation, not serial per-layer approval or a reason to postpone raw code reads. Small local fixes and bounded repairs skip it.

## 3. Executable Replay, Sanity Bounds, & Outcome Taxonomy
- **Untouched-tree native replay:** invoke the actual consumer module/handler/CLI on a real serialized fixture payload in an untouched checkout (with isolated scratch data and inside any applicable isolation boundary). Classify bug outcomes strictly:
  - **`bug confirmed`** — reproduced natively on the untouched original tree through its real entrypoint with legal caller input;
  - **`bug suspected`** — reproduced only on an extracted/cut-down copy, or replay unavailable/missing detector (in unattended sweeps, omit unresolved leads rather than emitting a suspected list);
  - **`spurious`** — concrete proof the witness is impossible on source (never on a single flaky miss);
  - **`no counterexample found (not a search)`** — bounded/manual check that ran no exhaustive search.
- **Independent sanity bounds:** recompute totals, rates, numerators/denominators, duplicate IDs, and physical/I/O ceilings from raw data; reject any report violating conservation or physics.
- **Test-integrity & paired differential audit:** verify assertions test real production logic with a known-good case, an adjacent failing control, and an independent oracle (reject substituted clients or self-computed expected values). For paired runs, report `agreed`, `disagreed`, and `failed-to-run` separately—crashes and dropped outputs are `NOT RUN`, never agreement.
- **Weakened-promise check:** block and list every raised limit, removed test/role, skipped check, bypassed layer, or `MUST` → `may` softening. Leave product code untouched during audits unless asked.

## 4. Five-Part Audit Report & Fail-Closed Review Gate
Tag every witness by true evidence tier (`static < synthetic-real-path < authorized-deployed`; unverified = `missing`):
1. **Behavioral delta:** explicit and implicit changes (including what the author omitted).
2. **Load-bearing safety fact + evidence tier** (or explicit `unproven`).
3. **Verified findings & runnable commands:** copy-pasteable repros, `file:line`, observed vs. intended output, and harm (mark unexecutable sandbox repros `cited/walked — unexecuted`).
4. **Affected vs. cleared paths + dismissed claims** (separating `disproven` vs. `unsupported`).
5. **Cheapest remaining pre-merge check & residual uncertainty.**

**Fail-closed independent review gate:** changes modifying security, custody, spend-authority, or data-integrity invariants require an uninvolved independent reviewer/verifier at exact `HEAD`. If unavailable or conflicted, the change stays **blocked / unverified**—never waive or self-approve.
