# Worker Coordination, Cold Handoffs, & Timeout Recovery (`coordinate`)

Open on demand from `frame` (multi-wave plans) or `execute-safely` (parallel workers, handoffs, and timed-out/deadline-bound workers).

## 1. Pre-Approval Admission & Compartmented Waves
- Check live CPU, RAM (cgroup-aware `min(host_avail, cgroup_avail)`, excluding swap), disk, load, and shared quota windows at plan time (`worker-dispatch preflight` / `worker-dispatch plan`); never defer capacity checks until after go-ahead.
- Isolate broad read-only scouting (>5 files or multi-query web scans) into a Wave 0 helper returning compact text reports out of main context; only the orchestrator writes final `REPORT.md` / shared artifacts. Bound verification/build retries with explicit compile/time ceilings that exit `inconclusive` rather than grinding.
- Give concurrent authors isolated workspaces/branches and **disjoint `--own` file ownership**; route shared registries, ledgers, and sequential IDs through one serialized collector step, followed by a downstream review wave.
- Verify every brief live (`ls`, `--help`, exact flags/roles, zero contradictions) and name the receiver + what completion unlocks.

## 2. Timeout & Deadline Triage (No Blind Restart)
Every child job that outlives one turn runs under an explicit deadline (`timeout` ~1.5× expected) and stop-scope, reporting on exit with zero polling/sleep loops. When a timeout or deadline fires:
1. **Read the last durable progress first** (logs, stdout/stderr tail, partial output count, clone diff, receipt/checkpoint) before deciding.
2. **Classify into one closed state** ([explicit-states](../../explicit-states/SKILL.md)):
   - **`slow`** — genuinely advancing on real work (growing verified outputs, no loop/stall) -> allow **at most one justified longer retry/resume** with stated evidence of progress and tighter scope if possible.
   - **`dead`** — crashed, OOMed, killed, or stalled with zero durable progress -> **never blind-restart**; diagnose root cause (`diagnose`), fix the brief/environment/bug, or reassign.
   - **`blocked`** — waiting on missing input, quota/rate-limit, permissions, or broken dependency -> record blocker, resolve or escalate per `principles` Owner authority, and pause/reassign cleanly.

## 3. Durable Cold Handoff (I-PASS + Resolvability Check)
On any pause, quota stop, or transfer, write a checkpoint on disk carrying **State** (completed vs remaining paths/commits), **Action list**, **Traps & if/then contingencies**, and a **Receiver startup check** command:
- **Cold handoff artifact resolvability:** verify every referenced checkpoint, diff, artifact, and branch path resolves cleanly from the **receiver's normal locator** (repo-relative path, pushed branch/commit, or shared workspace path — never an unshared `/tmp` path, local clipboard, or another session's hidden scratch dir).
- **First-action live-state verification:** before sending or resuming from a handoff, run the receiver startup check to confirm the **first queued action still matches live state** (current `HEAD`, branch, lock status, file existence, and upstream prerequisites); if live state drifted, reconcile the state delta before acting.

Done when: waves have live admission + disjoint ownership, every timed-out worker is classified `slow`/`dead`/`blocked` from durable progress with zero blind restarts, and every cold handoff artifact resolves from the receiver's locator with its first action verified against live state.
