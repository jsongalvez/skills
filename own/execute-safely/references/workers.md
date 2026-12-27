# Parallel Workers, Verified Briefs, & Timeout Recovery

If you cannot launch helper agents in this environment and the assignment permits solo execution, execute the slices serially yourself and skip worker dispatch. For role-separated delivery, follow [dispatch](../../dispatch/SKILL.md).

## 1. Pre-Approval Capacity, Shared Quota, & Prompt-Cache Continuity
- **Measure live headroom before approval (never defer to "after go"):** For parallel, live, paid or substrate-bearing dispatch, verify applicable live capacity and shared quota windows; for required host execution include CPU load, cgroup-aware RAM (`min(host_avail, cgroup_avail)`, excluding swap), free disk and competing processes. Discover installed launcher/preflight/plan capabilities with live `--help` and verify actual output. Missing required preflight evidence (including shell access when the check needs it) is an **unverified pre-approval blocker**. Pure-logic/no-substrate work needs no invented host check; its actual route capacity/quota and authorization still bind. The [principles](../../principles/SKILL.md) fast path governs obvious local work with no cross-boundary callers or external risk.
- **One shared call-boundary quota ledger:** Before any metered or mutating dispatch issue an explicit scoped permit; count every nested worker and judge call against that permit/cap (3 helpers × 300 calls = 900) and leave headroom for the user's own sessions.
- **Preserve prompt cache:** batch similar waves on one warm model/prefix rather than cold-swapping models mid-wave on rate limits (pause inside the shared cap instead).

## 2. Compartmented Waves & Disjoint Ownership
- **Wave 0 (read-only scouting):** Offload broad cross-boundary source hunts or wide web scans whose independent evidence gathering and context cost justify a helper, not simple local lookups with an obvious answer and no cross-boundary callers. Return compact source-anchored summaries out of main context; only the coordinator assembles shared delivery records, preserving specialist authorship.
- **Disjoint copies & file ownership:** Give each parallel author its own isolated repo copy (clone or worktree per repo/host rules) and non-overlapping owned files; a branch alone does not isolate working-tree files.
- **Serialized shared-file collector + review wave:** route shared registries, ledgers, and sequential IDs through one serialized collector step, followed by a downstream review wave.

## 3. Live-Verified Scoped Briefs
- Set explicit **model and effort level** on every helper (never inherit an unexpectedly expensive default).
- Bind the **5-field scoped task card** owned by [frame](../../frame/SKILL.md), naming the receiver and what completion unlocks. For upload-only/no-workspace receivers, deliver the resolved card values inline and verify they are present, not merely an unreadable link.
- Point to files by path (do not paste raw chat transcripts); verify every path, CLI flag, role, required local executable substrate, and effective scratch permissions live before launch (`ls`, `--help` where applicable); resolve contradictions before launch (e.g., read-only helper cannot push or spawn writers).
- Enforce read-only modes and permission narrowing **outside the model** and log refusals.

## 4. Stop-Scopes, Deadlines, & Timeout Triage (No Blind Restarts)
- Classify every child job `attached` or `detached-with-deadline`. Bind detached grandchildren (`nohup`/`setsid`) under an explicit stop-scope and external deadline (~1.5× expected runtime) with exit-event reporting. Never poll in sleep loops.
- When a deadline fires, **read durable progress first** (logs, stdout/stderr tail, partial outputs, clone diff, checkpoint) and classify into one closed state ([explicit-states](../../explicit-states/SKILL.md)):
  - **`slow`:** genuinely advancing on real work (growing verified output, no stall/loop) → allow at most one justified extension/resume with stated progress evidence.
  - **`dead`:** crashed, OOMed, killed, or stalled with zero durable progress → **never blind-restart**; find the cause via [diagnose](../../diagnose/SKILL.md), fix the brief/env/bug, or reassign.
  - **`blocked`:** waiting on input, quota, permissions, or broken dependency → record blocker, resolve or escalate per [principles](../../principles/SKILL.md), and pause/reassign cleanly.

## 5. Cold Handoff Resolvability
On pause, quota stop, cancellation or transfer, write a durable checkpoint from the receiver's normal locator (repo-relative path, pushed branch or shared workspace, never an unshared temporary folder): state (done vs remaining with paths/commits), ordered actions (first checked against live state), traps/if-then contingencies, and receiver startup-check command. Verify every path, diff, branch and checkpoint resolves there; run the startup check to prove the first queued action still matches live HEAD, branch, locks and prerequisites.
