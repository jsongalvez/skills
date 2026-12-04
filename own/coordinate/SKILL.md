---
name: coordinate
description: Use before spawning parallel workers or heavy concurrent jobs, writing a subagent brief, or handing off interrupted/multi-session work. Checks shared CPU/RAM/quota headroom and reserves, assigns isolated non-overlapping workspaces and serialized shared writes, verifies brief claims against live tools/files, and writes durable trap-carrying checkpoints (I-PASS).
---

# Coordinate

Never cross shared ground uncontained. Parallel actors sharing one host, checkout, index, or quota window collide and starve each other; unverified briefs send helpers into impossible tasks; and interruptions lose progress and discovered traps unless written durably for the next actor.

## Steps

1. **Gate admission against shared capacity and reserves (Fuel Reserve / Admission Control).**
   - Measure live host headroom (CPU cores, RAM, load, disk) and remaining shared plan/quota windows (`environment-inventory` for live lookups) before launching concurrent or heavy work.
   - Respect owner-set caps or reserves (`orient` limit authority); serialize or throttle heavy CPU, memory, or quota jobs so concurrent runs cannot contend on the host or exhaust a shared window needed by other work or the user.
   Done when: live host and shared-window headroom are verified, and admitted concurrency fits inside them without contention or starvation.

2. **Partition into isolated compartments and serialize shared writes (Bulkheads / ICS).**
   - Give every admitted parallel worker its own isolated workspace/branch and non-overlapping file ownership—never let multiple concurrent actors edit one shared checkout.
   - Keep shared ledgers, indexes, and sequential ID assignments out of parallel writes: have each worker emit an isolated per-task artifact or update the shared index in one serialized collector/merge step.
   Done when: every concurrent worker has an isolated compartment and disjoint write scope, and no shared ledger or ID sequence is written concurrently.

3. **Verify each brief before dispatch (Living IAP).**
   - Write a compact, task-scoped brief instead of pasting raw parent chat history; point to files by path (`writing-for-agents`).
   - Check every requested step against the worker's real role and available tools, and resolve contradictions (such as requiring remote CI while forbidding pushes) before spawning.
   - Verify referenced files, paths, and CLI flags live (`ls`, `--help`, source) rather than assuming they exist.
   - Name the receiver: who gets each worker's completion and blocker reports, and what that report unlocks. "Launched in the background" or an ended turn with a live child job is unfinished, not done: keep it open until its output exists.
   - For work that outlives one turn, make silence an event with one deadline, not a watcher: wrap the job in `timeout` at about 1.5x its expected time and run it under the harness's background/exit report, so a hung job ends and reports to the receiver. When it fires, read progress (log, output count) before deciding: still advancing gets one longer rerun or resume, stuck gets fixed. No sleep loops, heartbeats or boards, and never leave the owner to notice.
   Done when: the brief is compact, contradiction-free, matches the worker's real toolset, its referenced paths and commands are verified live, and every dispatched item has a named receiver and, if it outlives the turn, a deadline that fires without its report.

4. **Write a durable, trap-carrying handoff on every interruption or transfer (I-PASS).**
   - Whenever work pauses mid-flight (quota stop, reset, cancellation) or transfers to another actor/session, write a durable checkpoint file on disk—not only a chat message—containing:
     - **State**: exact completed vs remaining items with file paths, commits, or artifacts.
     - **Action list**: ordered concrete next steps to resume cleanly.
     - **Traps and if/then contingencies**: every non-obvious gotcha, required env flag, or build prerequisite discovered along the way, recorded in the checkpoint and/or repo note where the next actor will actually read it.
     - **Receiver startup check**: the concrete verification command the incoming actor runs first to confirm live state before resuming.
   Done when: a durable checkpoint file exists on disk carrying exact completed/remaining state, discovered traps with contingencies, next actions, and a startup verification check.

## When to skip

Skip for solo, single-session, uninterrupted work with no parallel workers, shared-host/quota contention, or cross-session handoff.

## Examples

- **Parallel feature helpers:** Three subagents need to build separate features and add sequential rows to a shared registry file. *Coordinate:* check host/quota headroom (Step 1), give each helper its own branch/workspace with disjoint source files and emit per-feature registry fragments merged by one serialized step that assigns IDs (Step 2), and verify each compact brief's file paths and commands live before dispatch (Step 3).
- **Non-software clinical / ops shift handoff:** A team pauses mid-procedure at shift change after finding two non-obvious equipment quirks. *Coordinate:* write a durable shift-handoff record listing completed vs remaining steps, exact quirks and if/then mitigations, ordered next steps, and a quick startup check for the incoming shift to confirm state before continuing (Step 4).
