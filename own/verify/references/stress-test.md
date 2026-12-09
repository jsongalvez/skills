# Blast-Radius Audit (`stress-test`)

Open on demand from `verify` §5 or `execute-safely` §2 when a risky cross-boundary diff, migration, or design assertion (*"Y already handles Z"*) needs an adversarial blast-radius audit before merge or live execution.

**Skip when:** a trivial isolated local edit (e.g., renaming a private local variable inside one unexported function with zero cross-boundary callers) — make the edit directly via [minimum-work](../../minimum-work/SKILL.md) with **no ceremonial blast-radius report**.

## 1. Read the Exact Delta & Isolate One Load-Bearing Safety Fact
- Inspect the real diff (`git diff <base>...HEAD` + working tree) for explicit and implicit shifts (null vs throw, key rename, default value, serialization, ordering, side effects). Treat every brief assertion (*"endpoint X already enforces tenant isolation"*) as an unverified hypothesis.
- Name the **one load-bearing safety fact** whose truth clears most risk (e.g., *"every downstream service reading `sess:<id>` or signed cookies handles `roles[]` without defaulting to `guest` or denying admins"*).

## 2. Trace Non-Grep Boundaries
Search beyond symbol grep across every relevant boundary, citing exact `file:line`:
- Wire, HTTP, cookie, header, JSON, Redis/cache, and queue serialization contracts (including other languages/services reading the same bytes/keys).
- DB schemas, migrations, TTL/invalidation, and feature flags.
- Middleware, async/microtask, retry, and teardown ordering.
- Installed/pinned third-party library source (read the actual installed version) and 2–3-hop consumers.

## 3. Attack Adversarially & Prove With Real Runs
- Try to break the load-bearing fact with **concrete, copy-paste-runnable repro commands invoking the actual consumer modules/handlers/CLIs** on a real serialized fixture payload (never copy-paste a lookup expression into a standalone snippet, leave placeholder comments like `// call handler here`, or substitute a future test plan). When independent subsystems warrant it on large diffs, split read-only adversarial reviewers across disjoint boundaries ([worker-coordination.md](../../execute-safely/references/worker-coordination.md)); do not fan out workers for small single-boundary audits.
- **Drop unrun speculation:** exclude hypotheticals lacking a real code path or run (record dismissed claims and why). Do not silently edit product code during an audit unless asked.

## 4. Deliver the Practical 5-Part Blast-Radius Report
Grade every safety claim on the evidence ladder: `claimed < cited (file:line) < walked < executed code < live system`. Report:
1. **What actually changed** (explicit + implicit behavioral delta).
2. **Load-bearing safety fact** — exact evidence tier reached and proof (or explicit **`unproven`**).
3. **What was run & verified findings** — executable repro command/snippet, observed vs intended output, `file:line`, and harm (if an environment prevents running a command, write the exact runnable repro command and mark the finding **`cited/walked — unexecuted in this sandbox`** rather than pretending it ran).
4. **Affected vs checked-and-cleared paths + dismissed claims** — list unaffected paths verified clean (e.g. consumer reading only `email`) AND dismissed claims with the exact reason dropped (e.g. TLS handshake speed unaffected by JSON payload key).
5. **Cheapest remaining pre-merge check & residual uncertainty** — single smallest command/test to lock in before merge plus what remains unchecked.

Done when: non-grep boundaries are traced with `file:line`, findings carry concrete executable repros (or explicit unexecuted status), cleared paths and dismissed claims are separated, and the cheapest pre-merge check is named.
