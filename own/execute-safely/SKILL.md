---
name: execute-safely
description: Use when planning multi-step/multi-file waves, before live, shared, irreversible, or costly actions (deploys, hooks/enforcement, live processes/data/remotes, paid/long batches, live creds), spawning parallel workers or writing briefs, or handing off interrupted work. Enforces host/quota preflight, point-of-work isolation, live escapes, compartmented waves, stop-scopes, sentinels, and I-PASS checkpoints.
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
- **Explicit stop-scope & deadline:** classify children `attached` or `detached-with-deadline`. Bind detached `nohup`/`setsid` grandchildren under an explicit stop-scope (cgroup/scope or wave kill) + deadline (`timeout` ~1.5× expected) with exit-event reporting. No polling or sleep loops.

Done when: wave split passes `worker-dispatch plan`, briefs are live-verified, and detached/long children carry stop-scopes and deadlines.

## 4. Observe-Only Shadow or Tiny Real-Path Sentinel
- Before enabling blocking enforcement or launching full paid/long batches, run **observe-only** or a **tiny real-path sentinel** (1–few live items) against pre-stated output, scale, and cost bounds.
- Exercise the **real user-facing surface end-to-end** (rendered pages, navigation, live actions) — never synthetic tests or bare HTTP 200 alone.
- Scale only on passing evidence; on any leak/failure, trigger Step 2's escape immediately and hand the concrete failure to `diagnose`.

Done when: observe-only or sentinel cleared bounds on the live surface, or halted cleanly.

## 5. Durable Trap-Carrying Handoffs (I-PASS)
On any pause, quota stop, cancellation, or transfer, write a checkpoint file on disk carrying: **State** (completed vs remaining paths/commits/artifacts), **Action list** (ordered next steps), **Traps & contingencies** (gotchas, env flags, if/then mitigations), and **Receiver startup check** (command confirming live state).

Done when: checkpoint file sits on disk with state, actions, traps, and startup check.
