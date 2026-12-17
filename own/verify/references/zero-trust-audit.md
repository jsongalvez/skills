# Zero-Trust Audit & Anti-Lying Protocol

Open on demand from `verify` when auditing agent outputs, PRs, test suites, benchmark/report claims, or changes touching security, custody, or data-integrity invariants. Treat every unverified claim, narrative summary, or green badge as untrusted until independently checked against primary artifacts.

## 1. Atomic Claim Extraction & Scope Coverage
- **Extract before checking:** decompose the report, PR description, or agent handoff into discrete, falsifiable **atomic claims** (who did what, on which input, at what revision, with what observable effect), explicitly adding required contract paths omitted by the author so subtle assertions are not swept under a single green summary.
- **Scope-coverage record (`disproven` vs `unsupported`):** record one row per claim and audited boundary with one explicit outcome:
  - `verified` — backed by a primary witness matching the declared evidence tier;
  - `disproven` — checked and directly falsified by a concrete counterexample or log;
  - `unsupported` — inspected scope lacked proof, or boundary remained unchecked.
  Never collapse `unsupported` into `verified` or `disproven`; report covered vs required scope explicitly.
- **Untouched-tree replay & bug outcome taxonomy:**
  - `bug confirmed` — reproduced natively on the **untouched original tree** through its real entrypoint with a legal caller input (verified `git status` / SHA);
  - `bug suspected` — reproduced only on an extracted/scratch copy, or replay unavailable/unobserved/missing detector;
  - `spurious` — only when concrete evidence proves the witness impossible on source (never on a single flaky or nondeterministic miss);
  - `no counterexample found (not a search)` — bounded or manual check that ran no exhaustive search.
  In unattended sweeps, omit unresolved leads rather than emitting a "Suspected, not confirmed" list.

## 2. Exact-Head Receipts & Evidence-Tier Integrity
- **Exact-head SHA receipt:** start every audit receipt with `Reviewed SHA: <full head>` (`git rev-parse HEAD`), pin base SHA and clean/dirty tree status, identify the exact artifact under test (deployed builds require their own revision binding), and read back current head after auditing. Reject stale pre-edit SHAs, unpinned summaries, or post-check edits as unverified.
- **No synthetic/mock laundering:** tag every witness with its true tier (`static`, `synthetic-real-path`, `authorized-deployed`, `missing`). A stub or mock can support a claim about its caller, never the replaced effect or production behavior; downgrade any overclaimed conclusion to its actual tier.

## 3. Independent Sanity Bounds & Test-Integrity Audit
- **Back-of-envelope sanity checks:** independently recompute totals, rates, memory/latency bounds, numerators/denominators, duplicate IDs, and conservation invariants from raw inputs. Reject polished outputs whenever an impossible invariant appears (e.g., >100% share, work faster than I/O ceiling, or 8 distinct completions from 6 unique assignments).
- **DB/state-pollution audit:** verify effective DB identity, initial rows, caches, and worker state in disposable scratch isolation; compare before/after and repeat clean. Flag shared/live state access or unexplained residue as contamination.
- **Tautological-test & paired differential audit:** confirm assertions exercise production logic using a known passing outcome and an adjacent failing control with an independent oracle — reject substituted clients, assertions computed by the implementation under test, or vacuous empty-loop passes. For differential/oracle runs, report `agreed`, `disagreed`, and `failed-to-run` separately (1-to-1 paired outputs); crashes, dropped outputs, or missing sanitizers/detectors count as `NOT RUN`, never agreement.

## 4. Independent Verdict & Closed Review Gate
- **Anti-anchoring (verdict before prior chains):** read primary code, diffs, logs, and artifacts first and **record your independent verdict before reading prior review threads, agent justifications, or prior approvals**, then reconcile disagreements against primary evidence. Count one review chain as one witness regardless of reply count, and disclose any prior exposure.
- **Closed-review-gate rule:** on changes modifying security, custody, spend-authority, or data-integrity invariants, independent review/verification is **fail-closed**. If an uninvolved reviewer or verifier is unavailable, conflicted, timed out, or unconfigured for the exact head, the change remains **blocked / unverified** — never silently waive, downgrade to warning, or self-approve.

Done when: atomic claims carry exact-head receipts, evidence tiers, and `verified`/`disproven`/`unsupported` coverage; sanity bounds, DB isolation, and non-tautological tests are audited; the independent verdict preceded reading prior review chains; and security/custody/integrity gates stayed fail-closed.
