---
name: execute-safely
description: Use before live, shared, irreversible, or costly actions (deploys, hooks/enforcement, live processes/data/remotes, paid/long batches, live creds), fanning out parallel workers or writing briefs, or handing off interrupted work. Enforces host/aggregate quota admission, point-of-work isolation, live escapes, compartmented waves, child stop-scopes, tiny real-path sentinels, and durable I-PASS checkpoints.
---

# Execute Safely

**Skip when:** solo 1–2 file, single-session, reversible local work with zero shared, live, credential, paid, or parallel exposure (mark `solo` in one line).

## 1. Capacity & Aggregate Nested Quota
- Measure live host headroom (CPU, RAM, disk, load) and shared quota windows **at plan time before approval** (`worker-dispatch preflight` / `worker-dispatch plan`). Without shell access, flag it as a pre-approval blocker — never defer to "after go."
- **Aggregate nested quota:** static worker counts fail when workers run inner loops (e.g., nested judge calls). Enforce one **shared call-boundary quota ledger/budget cap** across every worker and nested call.
- **Prompt-cache continuity:** batch waves on one warm model/prefix to preserve cache TTL — never cold-swap models mid-wave on rate limits (pause inside the shared cap instead).

Done when: live headroom sits in the plan, nested calls share one cap, and waves preserve cache.

## 2. Point-of-Work Isolation & Live Escape (Prove-Test-Prove)
- Inspect exact live target identity (PID, host, branch/remote, DB, path) — never broad patterns or assumed switches. Audit risky diffs via `verify`.
- Isolate test copies and **strip live-reaching defaults** (`auto-resume`, prod endpoints/queues, real creds) before launch; print and verify what the child runtime *actually* resolves.
- Verify a **live escape/rollback path** stops active sessions/jobs before engaging. Gate irreversible acts (public push, spend, deletion, external sends) up front (`principles` Owner authority).

Done when: target identity, stripped defaults, child effective config, and live stop/rollback path are verified.

## 3. Compartmented Waves, Verified Briefs, & Stop-Scopes
- **Physical wave split before approval:** offload broad read-only scouting (>5 files) to a helper returning compact summaries. Give parallel workers isolated workspaces/branches and **disjoint `--own` write ownership** — never concurrent edits in one checkout. Serialize shared ledgers/indexes/IDs into one collector step.
- **Live-verified compact briefs:** point to files by path; verify paths, flags, and tool permissions live (`ls`, `--help`); resolve contradictions before spawning; name the receiver and what completion unlocks.
- **Explicit stop-scope & deadline:** classify children as `attached` or `detached-with-deadline`. Detached `nohup`/`setsid` grandchildren escape normal parent kills — bind every wave/child under an explicit stop-scope (cgroup/scope or tracked wave kill) + deadline (`timeout` ~1.5× expected time) with exit-event reporting. No polling or sleep loops.

Done when: wave split passes `worker-dispatch plan`, briefs are live-verified, and detached/long children carry stop-scopes and deadlines.

## 4. Observe-Only Shadow or Tiny Real-Path Sentinel
- Before enabling blocking enforcement or launching full paid/long batches, run **observe-only** or a **tiny real-path sentinel** (1–few live items) against pre-stated output, scale, and cost bounds.
- Exercise the **real user-facing surface end-to-end** (rendered pages, navigation, live actions) — never synthetic tests or bare HTTP 200 alone.
- Scale only on passing evidence; on any leak/failure, trigger Step 2's escape immediately and hand the concrete failure to `diagnose`.

Done when: observe-only or sentinel cleared bounds on the live surface, or halted cleanly.

## 5. Durable Trap-Carrying Handoffs (I-PASS)
On any pause, quota stop, cancellation, or transfer, write a checkpoint file on disk carrying:
- **State:** completed vs remaining items (paths, commits, artifacts).
- **Action list:** ordered next steps.
- **Traps & contingencies:** gotchas, env flags, prerequisites with if/then mitigations.
- **Receiver startup check:** command confirming live state before resuming.

Done when: checkpoint file sits on disk with state, actions, traps, and startup check.
