# Safe-Step Live Isolation, Stacked Readback, & Sentinel Protocol

Open on demand from `execute-safely` §2/§4 before live, shared, irreversible, or costly actions (deploys, enabling blocking hooks/enforcement, mutating live processes/data/remotes, paid/long batches, authorized stacked pushes/merges, or when a detector will authorize promotion).

## 1. Prove the Detector & Isolate Scratch State Before Trusting Clean Runs
- **Known-live positive control first:** before trusting an isolation or safety detector's "clean" reading, prove the detector actually catches a **known-live target** (exact PID, live endpoint, real prod DB/credential marker).
- **Exact target identity & isolated scratch DBs:** inspect exact target identity (PID, host, branch/remote, path, DB). Run all tests against **isolated scratch DBs and directories**; strip or disable live-reaching defaults (`auto-resume`, prod endpoints/queues, real credentials) in any test/staging copy.
- **Verify child effective config:** print and verify what the child process/runtime *actually* resolves (effective env, endpoints, credentials, DB path), not merely what a flag name claims.

## 2. Verify Live Escape / Rollback Before Permanent Rollout
- Name and test the exact live revert/stop step before engaging — verify whether active sessions, running jobs, or cached workers actually stop/unload and restore state when rolled back.
- For irreversible acts (public push, spend, data deletion, external sends), treat isolation + sentinel + explicit scoped permit as the hard pre-execution gate because live retreat does not exist.

## 3. Tiny Representative Sentinel With Stated Stop Limits
- Run observe-only (logging without blocking/mutating) or a **tiny real-path sentinel** (1–few real items) exercising the actual user-facing or runtime surface end-to-end (never bare HTTP 200 or synthetic mocks alone).
- State explicit expected output bounds, scale/cost projections, and hard stop limits *before* launch; scrutinize any discrepancy rather than accepting exit-0, and optimize any dominant inner-loop bottleneck before full launch.
- **Safety ≠ scale permission:** a passing sentinel proves execution safety, **not** R&D maturity or permission to launch bulk production — check [reframe-and-recover.md](../../frame/references/reframe-and-recover.md) §3 before scaling.

## 4. Authorized Stacked Work & Closed Review Gates
- **Head + base check and remote readback:** before advancing a dependent step in authorized stacked work (stacked branches, PRs, migrations, or chained deploys), verify **both the target head and its base** and **read back the actual remote outcome** (merged commit SHA, remote branch tip, deployed version). Treat `queued`, `pending`, or `unknown` as **not landed** — never advance downstream steps on optimistic fire-and-forget assumptions.
- **Closed-review gate on invariant edits:** when a step edits security, custody, spend-authority, or data-integrity invariants, enforce a **fail-closed review gate** — if the required independent reviewer or verifier is unavailable, halt and leave the step blocked/unverified rather than silently waiving review.

Done when: detector caught a known-live control, scratch isolation + verified rollback hold, sentinel cleared pre-stated bounds, stacked head+base remote outcomes are read back, and invariant review gates stayed fail-closed.
