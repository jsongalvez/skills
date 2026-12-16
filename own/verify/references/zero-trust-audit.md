# Zero-Trust Audit & Anti-Lying Protocol

Open on demand from `verify` when auditing agent outputs, PRs, test suites, benchmark/report claims, or changes touching security, custody, or data-integrity invariants. Treat every unverified claim, narrative summary, or green badge as untrusted until independently checked against primary artifacts.

## 1. Atomic Claim Extraction & Scope Coverage
- **Extract before checking:** decompose the report, PR description, or agent handoff into discrete, falsifiable **atomic claims** (behavior, scope, counts, performance, safety guarantees) before inspecting checks so subtle assertions are not swept under a single green summary.
- **Scope-coverage record (`disproven` vs `unsupported`):** classify every claim and audited boundary into one explicit outcome:
  - `verified` — backed by a primary witness matching the declared evidence tier;
  - `disproven` — checked and directly falsified by a concrete counterexample or log;
  - `unsupported` — inspected scope lacked proof, or boundary remained unchecked.
  Never collapse `unsupported` into `verified` or `disproven`; name exact inspected vs uninspected scope.

## 2. Exact-Head Receipts & Evidence-Tier Integrity
- **Exact-head SHA receipt:** bind every check receipt to `git rev-parse HEAD` of the exact evaluated tree (and dirty-tree status). Reject stale pre-edit SHAs, unpinned summaries, or post-check edits as unverified.
- **No synthetic/mock laundering:** tag every witness with its true tier (`static`, `synthetic-real-path`, `authorized-deployed`, `missing`). Mocks, dry runs, or synthetic fixtures never certify production behavior, live permissions, or deployed config; downgrade any overclaimed conclusion to its actual tier.

## 3. Independent Sanity Bounds & Test-Integrity Audit
- **Back-of-envelope sanity checks:** independently recompute totals, rates, memory/latency bounds, numerators/denominators, and conservation invariants from raw inputs. Reject polished or attractive outputs whenever an impossible invariant appears (e.g. >100% share, work faster than I/O ceiling, subset exceeding total).
- **DB/state-pollution audit:** verify tests and scripts run against isolated scratch DBs/directories and clean up; flag any run reading or mutating shared/live state, lingering fixtures, or pre-warmed caches that mask failures.
- **Tautological-test audit:** inspect assertions to confirm tests actually exercise production logic and fail when that logic is broken — reject mocked-out units testing their own stubs, circular self-comparisons, or vacuous empty-loop passes.

## 4. Independent Verdict & Closed Review Gate
- **Anti-anchoring (verdict before prior chains):** read primary code, diffs, logs, and artifacts first and **record your independent verdict before reading prior review threads, agent justifications, or prior approvals**. Repeated replies or endorsements inside one review chain are not independent witnesses.
- **Closed-review-gate rule:** on changes modifying security, custody, spend-authority, or data-integrity invariants, independent review/verification is **fail-closed**. If the required reviewer or verifier is unavailable, timed out, or unconfigured, the change remains **blocked / unverified** — never silently waive, downgrade to warning, or self-approve to keep momentum.

Done when: atomic claims carry exact-head receipts, evidence tiers, and `verified`/`disproven`/`unsupported` coverage; sanity bounds, DB isolation, and non-tautological tests are audited; the independent verdict preceded reading prior review chains; and security/custody/integrity gates stayed fail-closed.
