---
name: execute-safely
description: Use when planning multi-step/multi-file waves, before live, shared, irreversible, or costly actions (deploys, hooks/enforcement, live processes/data/remotes, paid/long batches, live creds), adjudicating shared-artifact disputes/retractions, spawning parallel workers, or closing/handing off work. Enforces preflight, isolation, monotonic narrowing, independent adjudication, sentinels, I-PASS handoffs, and evidence-derived closeout.
---

# Execute Safely

**Skip when:** solo 1–2 file, single-session, reversible local work with zero shared, live, credential, paid, or parallel exposure (mark `solo` in one line).

## 1. Capacity & Aggregate Nested Quota
- Measure live CPU, RAM, disk, load, and shared quota windows **at plan time before approval** via `worker-dispatch preflight` / `worker-dispatch plan`. Without shell access, explicitly flag `worker-dispatch plan` / `preflight` as an **unverified pre-approval blocker** — never defer to "after go."
- **Aggregate nested quota:** static worker counts fail when workers run inner loops (e.g., nested judge calls). Enforce one **shared call-boundary quota ledger/budget cap** across every worker and nested call.
- **Prompt-cache continuity:** batch waves on one warm model/prefix to preserve cache TTL — never cold-swap models mid-wave on rate limits (pause inside the shared cap instead).

Done when: live headroom sits in the plan, nested calls share one cap, and waves preserve cache.

## 2. Point-of-Work Isolation & Live Escape (Prove-Test-Prove)
- Inspect exact live target identity (PID, host, branch/remote, DB, path) — never broad patterns or assumed switches. Audit risky diffs via `verify`.
- Isolate test copies and **strip live-reaching defaults** (`auto-resume`, prod endpoints/queues, real creds) before launch; print and verify what the child runtime *actually* resolves.
- Verify a **live escape/rollback path** stops active sessions/jobs before engaging. Gate irreversible acts (public push, spend, deletion, external sends) up front (`principles` Owner authority).

Done when: target identity, stripped defaults, child effective config, and live stop/rollback path are verified.

## 3. Compartmented Waves, Verified Briefs, & Stop-Scopes
- **Read-only multi-wave split before approval:** Wave 0 read-only scouting helper(s) (>5 files or web scans) returning compact summaries out of main context; parallel workers in isolated workspaces/branches with roles and **disjoint `--own` file ownership** (never concurrent edits in one checkout); one serialized collector step for shared files/registries/IDs; and a **downstream review wave** before landing.
- **Live-verified compact briefs:** point to files by path; verify paths, flags, and permissions live (`ls`, `--help`); resolve contradictions before spawning; name receiver and what completion unlocks.
- **Explicit stop-scope, deadline, & monotonic narrowing:** classify children `attached` or `detached-with-deadline`. Bind detached `nohup`/`setsid` grandchildren under an explicit stop-scope (cgroup/scope or wave kill) + deadline (`timeout` ~1.5× expected) with exit-event reporting. Narrow child permissions monotonically (equal-or-lesser scope enforced outside the model) and log refusals in the run ledger. No polling or sleep loops.

Done when: wave split passes `worker-dispatch plan`, briefs are live-verified, and detached/long children carry stop-scopes and deadlines.

## 4. Observe-Only Shadow or Tiny Real-Path Sentinel
- Before enabling blocking enforcement or launching full paid/long batches, run **observe-only** or a **tiny real-path sentinel** (1 live item/shard first) against pre-stated output, scale, and cost bounds. Scrutinize any discrepancy deeply rather than accepting exit-0, and optimize an avoidable inner-loop bottleneck before full launch if the sentinel projection shows it dominates total time or compute cost.
- Exercise the **real user-facing surface end-to-end** (rendered pages, navigation, live actions) — never synthetic tests or bare HTTP 200 alone.
- Scale directly once the 1-item sentinel clears bounds (do not stack extra intermediate pilot stages); on any leak/failure, trigger Step 2's escape immediately and hand the concrete failure to `diagnose`.

Done when: observe-only or sentinel cleared bounds on the live surface (with no unoptimized inner-loop bottleneck), or halted cleanly.

## 5. Independent Adjudication & Scoped Retraction
- **Conflict-of-interest bar:** never let an artifact's submitter or owners of dependent artifacts vote on or decide a dispute over a shared artifact.
- **Evidence-gated enforcement:** route disputes to an **uninvolved independent reviewer/adjudicator** who rules directly on the failing evidence (not peer votes). When a failing check already reproduces, enforce the ruling immediately in tooling (never warning-only, and never leave the failed artifact live pending extra re-checks): retract the bad artifact, mark every downstream dependent stale for re-verification, apply any written repeat-offender exclusion rule, and record the dispute, ruling, retraction, and every stale mark in an append-only audit log.
- **Clean-complaint dismissal:** reject unsupported complaints lacking a failing input, check output, or counterexample against verified work — do not retract, penalize, rerun, or freeze; record closure briefly and invite reopening with a single concrete failing input.

Done when: disputes are adjudicated independently on evidence, retractions stale dependents, and unsupported complaints close cleanly.

## 6. Durable Handoffs (I-PASS) & Evidence-Derived Closeout
- **I-PASS handoff:** on any pause, quota stop, cancellation, or transfer, write a checkpoint file on disk carrying: **State** (completed vs remaining paths/commits/artifacts), **Action list** (ordered next steps), **Traps & contingencies** (gotchas, env flags, if/then mitigations), and **Receiver startup check** (command confirming live state).
- **Evidence-derived closeout (naming is not use):** before declaring multi-step work done, run `skills-maintain loose-ends --plan <plan.md>` to screen git/workers/scratch and unclosed promises, then verify every promised step directly against real commits or resolving artifacts (`LANDED`/`USED`) — or explicitly close it as `DROPPED`/`HELD` with its reason. Resolve flagged items via [references/closeout.md](references/closeout.md). Report only reader-actionable state (`theirs` vs `instrument`).

Done when: checkpoint or closeout verifies every promised item from artifacts, leaving zero silent open ends.
