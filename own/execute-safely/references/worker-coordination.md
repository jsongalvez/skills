# Worker Coordination & Timeout Recovery (`coordinate`)

Open on demand from `frame` (multi-wave plans) or `execute-safely` (parallel workers and timed-out/deadline-bound workers).

## 1. Pre-Approval Admission & Compartmented Waves
- Check live CPU, RAM, disk, load, and shared quota windows at plan time (`worker-dispatch preflight` / `worker-dispatch plan`); never defer capacity checks until after go-ahead.
- Isolate broad read-only scouting (>5 files or multi-query web scans) into a Wave 0 helper returning compact summaries out of main context.
- Give concurrent authors isolated workspaces/branches and **disjoint `--own` file ownership**; route shared registries, ledgers, and sequential IDs through one serialized collector step, followed by a downstream review wave.
- Verify every brief live (`ls`, `--help`, exact flags/roles, zero contradictions) and name the receiver + what completion unlocks.

## 2. Timeout & Deadline Triage (No Blind Restart)
Every child job that outlives one turn runs under an explicit deadline (`timeout` ~1.5× expected) and stop-scope, reporting on exit with zero polling/sleep loops. When a timeout or deadline fires:
1. **Read the last durable progress first** (logs, stdout/stderr tail, partial output count, clone diff, receipt/checkpoint) before deciding.
2. **Classify into one closed state** ([explicit-states](../../explicit-states/SKILL.md)):
   - **`slow`** — genuinely advancing on real work (growing verified outputs, no loop/stall) -> allow **at most one justified longer retry/resume** with stated evidence of progress and tighter scope if possible.
   - **`dead`** — crashed, OOMed, killed, or stalled with zero durable progress -> **never blind-restart**; diagnose root cause (`diagnose`), fix the brief/environment/bug, or reassign.
   - **`blocked`** — waiting on missing input, quota/rate-limit, permissions, or broken dependency -> record blocker, resolve or escalate per `principles` Owner authority, and pause/reassign cleanly.

## 3. Durable Handoff (I-PASS)
On any pause, quota stop, or transfer, write a checkpoint on disk carrying **State** (completed vs remaining paths/commits), **Action list**, **Traps & if/then contingencies**, and a **Receiver startup check** command.

Publish atomically. From a fresh receiver context, reopen the checkpoint using the normal locator, not an author's private path or chat. Resolve every needed artifact at its stated revision. Run the startup check read-only and compare the first action to live state and current authority. Repair stale directions or mark blocked before transfer.

Done when: waves have live admission + disjoint ownership, every timed-out worker is classified `slow`/`dead`/`blocked` from durable progress with zero blind restarts, and interruptions leave an I-PASS checkpoint verified from a cold start.
