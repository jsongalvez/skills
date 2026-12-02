---
name: safe-step
description: Use before executing a live, shared, irreversible, or costly action (deploying, enabling hooks or enforcement, mutating live processes/data/remotes, starting paid or long batches, or testing near live credentials/state). Verifies point-of-work isolation and a live escape path, then proves safety on a tiny real-path sentinel or observe-only shadow before scaling.
---

# Safe step

Never put full weight on untested live ground. Synthetic passes, assumed switches, and presence checks hide live failures until damage reaches production, shared state, or budget. Before committing full exposure, prove isolation at the exact point of action, secure a live escape path, and test a tiny slice on the real path first.

## Steps

1. **Verify isolation and exact target at the point of action (Prove-Test-Prove).**
   - Inspect the live target directly before mutating: exact process ID, host, branch/remote, file path, database, or snapshot—never rely on broad pattern matches or assumed switches. Before shipping a risky diff or acting on a safety claim about existing code, open `stress-test` to trace non-grep blast radius.
   - Freeze or isolate the execution copy and actively disable or strip live-reaching defaults (such as `auto-resume`, production endpoints/queues, or real credentials) before starting any test copy—never leave live-reaching defaults enabled on copied state.
   - Print and verify what the actual child process or runtime resolves (effective config, env, endpoints, credentials), not only what a setting name claims, and confirm your isolation check detects a real live target before trusting a clean reading.
   Done when: the exact target identity is verified live, live-reaching defaults are disabled/stripped in the isolated copy, and the child runtime's effective endpoints and credentials were verified before launch.

2. **Secure a live escape or rollback path before engaging.**
   - Name and verify the exact way to halt, disable, or revert the change *while it is live*—including whether in-flight sessions, running jobs, or cached processes actually unload or stop when you flip it.
   - For irreversible external acts (pushing a public/upstream remote, spending money, deleting data, sending external messages), treat isolation and Step 3 as the hard gate beforehand because there is no live retreat.
   Done when: the live revert/stop step is verified to work on active state (or the irreversible boundary is explicitly gated before execution).

3. **Run an observe-only shadow or tiny real-path sentinel before scaling.**
   - Before activating blocking rules/enforcement or launching a full paid/long batch, run observe-only (logging without blocking or mutating) or execute the smallest real slice (one to a few live items) under an explicit stop rule (`orient` for limit authority).
   - Exercise the actual user-facing surface end-to-end (real rendered pages, navigation links, displayed records, and completing a real user action through the live interface)—never substitute synthetic unit tests, bare presence signals (HTTP 200, health check, process exists), or a direct backend API call for the real user workflow.
   - Before running the sentinel, state explicit expected output/metric bounds (item counts, scale/quality sanity, and projected full-batch time/cost); scrutinize any discrepancy deeply rather than accepting exit-0/no-crash, and run `optimize` first if the projection exposes an avoidable inner-loop bottleneck.
   Done when: the observe-only pass or tiny sentinel succeeded on real inputs along the actual user-facing or runtime path, with its output checked against pre-stated expected bounds and stop signs.

4. **Escalate only on evidence, or halt cleanly.**
   - Expand to full load or live enforcement only after Steps 1–3 pass; if any unexpected side effect, leak, or target failure appears, trigger the Step 2 escape path immediately and hand the concrete failure to `eliminate-the-class`. A passing sentinel proves execution safety, not R&D maturity or permission to launch bulk production—check `orient` (`phase-fit`) before expanding from minimal judging slices to full-scale runs.
   Done when: either full execution is backed by passing sentinel evidence, or the action halted cleanly via its verified escape path.

## When to skip

Skip for small, isolated, cheaply reversible local work (editing a local branch file, running read-only commands, or local unit checks with zero shared, live, credential, or paid exposure).

## Examples

- **Enabling a live workflow gate:** Synthetic tests pass, and someone asks to turn the blocking hook on globally. *Safe step:* verify whether disabling the hook unloads in-flight sessions (Step 2), run it observe-only on real live sessions first to catch false blocks before blocking anything (Step 3), and activate blocking only after clean real-session evidence (Step 4).
- **Non-software clinical / ops rollout:** Before rolling a new drug protocol or factory line change to the full cohort, verify valve/line isolation on the physical equipment (Step 1), verify emergency stop/shutdown works live (Step 2), dose one sentinel or run one pilot batch through the real line and inspect results before full release (Step 3–4).
